#!/usr/bin/env python3
"""
Hackatime Guard — a permanent, local copy of YOUR OWN Hackatime heartbeats, with a dashboard.

Double-click the app (or run `python3 guard.py`): it starts, opens the dashboard in your browser,
and everything else (copying, importing old heartbeats, start-at-login) is a button on that page.

  editor -> wakatime-cli -> [Guard: copy first, then forward] -> Hackatime
                                  |--> ~/.hackatime-guard/heartbeats.db   (never deleted)
                                  +--> http://127.0.0.1:8787/_guard/      (dashboard)

Optional commands for people who like a terminal:
  python3 guard.py            open the dashboard (starts Guard if needed)
  python3 guard.py run        start without opening a browser (used for start-at-login)
  python3 guard.py enable | disable | status | sync | import FILE | install-service | demo

Pure Python 3.9+ standard library (certifi/tzdata are bundled in the installers).
"""
from __future__ import annotations

import argparse
import hashlib
import http.client
import io
import json
import math
import os
import re
import sqlite3
import statistics
import ssl
import struct
import subprocess
import sys
import threading
import time
import urllib.parse
import urllib.request
import webbrowser
import zipfile
from collections import Counter, defaultdict
from datetime import datetime, timedelta, timezone
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path

try:
    from zoneinfo import ZoneInfo
except ImportError:  # pragma: no cover
    ZoneInfo = None

HOME = Path.home()
DATA_DIR = HOME / ".hackatime-guard"
DB_DEFAULT = DATA_DIR / "heartbeats.db"
STATE_FILE = DATA_DIR / "state.json"
WAKA_CFG = HOME / ".wakatime.cfg"
WAKA_DIR = HOME / ".wakatime"
FROZEN = bool(getattr(sys, "frozen", False))
VERSION = "2.1.0"
PORT = 8787


def resource(name):
    """Files bundled next to the program (works from source and from a PyInstaller build)."""
    return Path(getattr(sys, "_MEIPASS", Path(__file__).resolve().parent)) / name


DASH_HTML = resource("dashboard.html")
DEFAULT_UPSTREAM = "https://hackatime.hackclub.com"
API_SUFFIX = "/api/hackatime/v1"

# ---- constants mirrored from the Hackatime source -------------------------
TIMEOUT = 120                      # Heartbeatable.heartbeat_timeout_duration (2 min)
GAP_TOL = TIMEOUT + 20             # editors send every ~2 min (120-130 s in practice): still "continuous"
EPOCH_SANE_MIN, EPOCH_SANE_MAX = 1_000_000_000, 2_000_000_000
MAX_VALID_TIME = 253402300799
MAX_BULK_HEARTBEATS = 100
BROWSER_EDITORS = {
    "arc", "brave", "chrome", "chromium", "edge", "firefox", "floorp", "librewolf",
    "microsoft-edge", "opera", "opera-gx", "safari", "vivaldi", "waterfox", "zen",
}
WINDOW = 600                       # "lines typed in 10 minutes" window
GRACE = 600                        # seconds a local copy may take to appear on the server


# ============================================================================
# Minimal read-only BoltDB reader (wakatime-cli's offline queue is a Bolt file)
# ============================================================================
def read_bolt(path) -> dict:
    """-> {bucket_name: [(key_bytes, value_bytes), ...]}.  Never writes."""
    b = Path(path).read_bytes()
    if len(b) < 64:
        return {}
    ps = struct.unpack_from("<I", b, 24)[0]

    def meta(off):
        o = off + 16
        magic = struct.unpack_from("<I", b, o)[0]
        root = struct.unpack_from("<Q", b, o + 16)[0]
        txid = struct.unpack_from("<Q", b, o + 48)[0]
        return magic == 0xED0CDAED, root, txid

    ms = [m for m in (meta(0), meta(ps)) if m[0]]
    if not ms:
        return {}
    root = max(ms, key=lambda m: m[2])[1]

    def leaf(buf, base):
        _, fl, cnt, _ = struct.unpack_from("<QHHI", buf, base)
        out = []
        for i in range(cnt):
            eo = base + 16 + i * 16
            f, pos, ks, vs = struct.unpack_from("<IIII", buf, eo)
            out.append((f, buf[eo + pos:eo + pos + ks], buf[eo + pos + ks:eo + pos + ks + vs]))
        return fl, out

    def items(pid, depth=0):
        if depth > 40 or pid * ps + 16 > len(b):
            return []
        o = pid * ps
        fl, cnt = struct.unpack_from("<HH", b, o + 8)
        if fl & 0x02:
            return leaf(b, o)[1]
        out = []
        if fl & 0x01:
            for i in range(cnt):
                _, _, child = struct.unpack_from("<IIQ", b, o + 16 + i * 16)
                out += items(child, depth + 1)
        return out

    res = {}
    for f, k, v in items(root):
        if not (f & 1):
            continue
        broot = struct.unpack_from("<Q", v, 0)[0]
        its = leaf(v[16:], 0)[1] if broot == 0 and len(v) > 32 else (items(broot) if broot else [])
        res[k.decode(errors="replace")] = [(kk, vv) for _, kk, vv in its]
    return res


def read_bdb_heartbeats(path) -> list:
    out = []
    for _name, its in read_bolt(path).items():
        for _k, v in its:
            try:
                obj = json.loads(v)
                if isinstance(obj, dict) and "time" in obj:
                    out.append(obj)
            except Exception:
                pass
    return out


# ============================================================================
# storage
# ============================================================================
NEW_COLS = [("server_id", "INTEGER"), ("server_created_at", "REAL"), ("human_line_changes", "INTEGER"),
            ("ai_line_changes", "INTEGER"), ("in_local", "INTEGER DEFAULT 0"),
            ("in_server", "INTEGER DEFAULT 0"), ("source_type", "TEXT")]


class Store:
    def __init__(self, path: Path):
        path = Path(path)
        path.parent.mkdir(parents=True, exist_ok=True)
        self.path = path
        self.db = sqlite3.connect(str(path), check_same_thread=False)
        self.db.row_factory = sqlite3.Row
        self.lock = threading.RLock()
        with self.lock:
            self.db.executescript("""
            PRAGMA journal_mode=WAL;
            CREATE TABLE IF NOT EXISTS heartbeats(
              id INTEGER PRIMARY KEY AUTOINCREMENT,
              hkey TEXT UNIQUE, time REAL, entity TEXT, project TEXT, language TEXT,
              editor TEXT, operating_system TEXT, machine TEXT, category TEXT,
              type TEXT, branch TEXT, user_agent TEXT, ai_model TEXT,
              is_write INTEGER, lineno INTEGER, cursorpos INTEGER, lines INTEGER,
              first_received_at REAL, last_received_at REAL, attempts INTEGER DEFAULT 1,
              batch_id INTEGER, forwarded INTEGER DEFAULT 0, source TEXT);
            CREATE TABLE IF NOT EXISTS batches(
              id INTEGER PRIMARY KEY AUTOINCREMENT, received_at REAL, size INTEGER,
              upstream_status INTEGER, upstream_ms INTEGER, source TEXT);
            CREATE TABLE IF NOT EXISTS kv(k TEXT PRIMARY KEY, v TEXT);
            """)
            have = {r["name"] for r in self.db.execute("PRAGMA table_info(heartbeats)")}
            for name, typ in NEW_COLS:
                if name not in have:
                    self.db.execute(f"ALTER TABLE heartbeats ADD COLUMN {name} {typ}")
                    if name == "in_local":   # rows saved by v1 all came through the proxy
                        self.db.execute("UPDATE heartbeats SET in_local=1 WHERE source IN ('proxy','demo')")
            self.db.execute("CREATE INDEX IF NOT EXISTS hb_time ON heartbeats(time)")
            self.db.execute("CREATE INDEX IF NOT EXISTS hb_ent_time ON heartbeats(entity,time)")
            self.db.commit()

    # ---- key/value ----
    def kv_get(self, k, default=None):
        with self.lock:
            r = self.db.execute("SELECT v FROM kv WHERE k=?", (k,)).fetchone()
        try:
            return json.loads(r["v"]) if r else default
        except Exception:
            return default

    def kv_set(self, k, v):
        with self.lock:
            self.db.execute("INSERT OR REPLACE INTO kv(k,v) VALUES(?,?)", (k, json.dumps(v)))
            self.db.commit()

    # ---- ingest ----
    def _near(self, row, need_flag, missing_flag):
        t = row["time"]
        return self.db.execute(
            f"SELECT * FROM heartbeats WHERE entity IS ? AND time BETWEEN ? AND ? "
            f"AND {need_flag}=1 AND COALESCE({missing_flag},0)=0 ORDER BY ABS(time-?) LIMIT 1",
            (row["entity"], t - 1.0, t + 1.0, t)).fetchone()

    def ingest(self, hbs: list, ua_header: str, origin: str) -> int:
        """origin: proxy | bdb | api | export | demo.  Returns the batch id."""
        local = origin in ("proxy", "bdb", "demo")
        now = time.time()
        with self.lock:
            batch_id = None
            if origin in ("proxy", "export", "demo"):
                batch_id = self.db.execute("INSERT INTO batches(received_at,size,source) VALUES(?,?,?)",
                                           (now, len(hbs), origin)).lastrowid
            for hb in hbs:
                row = normalise(hb, ua_header)
                if row is None:
                    continue
                exact = self.db.execute("SELECT * FROM heartbeats WHERE hkey=?", (row["hkey"],)).fetchone()
                side = "in_local" if local else "in_server"
                other = "in_server" if local else "in_local"
                if exact and exact[side]:                      # same side re-sent: just count it
                    if origin == "proxy":
                        self.db.execute("UPDATE heartbeats SET attempts=attempts+1,last_received_at=?,batch_id=? "
                                        "WHERE id=?", (now, batch_id, exact["id"]))
                    continue
                match = exact or self._near(row, other, side)
                if match:
                    self._merge(match["id"], row, local, now, batch_id, origin)
                else:
                    row.update(in_local=1 if local else 0, in_server=0 if local else 1, source=origin,
                               batch_id=batch_id, forwarded=0 if local else 1)
                    if origin in ("proxy", "bdb"):          # bdb: first time Guard saw it sitting in the queue
                        row.update(first_received_at=now, last_received_at=now)
                    self.db.execute(f"INSERT OR IGNORE INTO heartbeats({','.join(row)}) "
                                    f"VALUES({','.join('?' * len(row))})", list(row.values()))
            self.db.commit()
        return batch_id

    def _merge(self, rid, row, local, now, batch_id, origin):
        fill = ("project", "language", "editor", "operating_system", "machine", "branch",
                "user_agent", "ai_model", "lineno", "cursorpos", "lines", "human_line_changes",
                "ai_line_changes", "source_type")
        sets = [f"{c}=COALESCE({c},?)" for c in fill]
        vals = [row.get(c) for c in fill]
        if local:
            sets += ["in_local=1", "batch_id=?", "time=?"]
            vals += [batch_id, row["time"]]                    # keep the precise local timestamp
            if origin in ("proxy", "bdb"):
                sets += ["first_received_at=COALESCE(first_received_at,?)", "last_received_at=?"]
                vals += [now, now]
        else:
            sets += ["in_server=1", "forwarded=1", "server_id=COALESCE(server_id,?)",
                     "server_created_at=COALESCE(server_created_at,?)"]
            vals += [row.get("server_id"), row.get("server_created_at")]
        self.db.execute(f"UPDATE heartbeats SET {','.join(sets)} WHERE id=?", vals + [rid])

    def mark_forwarded(self, batch_id: int, status: int, ms: int):
        with self.lock:
            self.db.execute("UPDATE batches SET upstream_status=?,upstream_ms=? WHERE id=?",
                            (status, ms, batch_id))
            if 200 <= status < 300:
                self.db.execute("UPDATE heartbeats SET forwarded=1 WHERE batch_id=?", (batch_id,))
            self.db.commit()

    def rows(self) -> list:
        with self.lock:
            return [dict(r) for r in self.db.execute("SELECT * FROM heartbeats ORDER BY time,id")]

    def batches(self, limit=40) -> list:
        with self.lock:
            return [dict(r) for r in self.db.execute(
                "SELECT * FROM batches WHERE source='proxy' ORDER BY id DESC LIMIT ?", (limit,))]

    def counts(self) -> dict:
        with self.lock:
            r = self.db.execute("SELECT COUNT(*) n, SUM(in_local) l, SUM(in_server) s, "
                                "SUM(in_local=1 AND in_server=1) b FROM heartbeats").fetchone()
        return {"total": r["n"] or 0, "local": r["l"] or 0, "server": r["s"] or 0, "both": r["b"] or 0}

    def backup(self, keep=7):
        d = DATA_DIR / "backups"
        d.mkdir(parents=True, exist_ok=True)
        dest = d / f"heartbeats-{datetime.now().strftime('%Y%m%d')}.db"
        if dest.exists():
            return
        with self.lock:
            out = sqlite3.connect(str(dest))
            self.db.backup(out)
            out.close()
        for old in sorted(d.glob("heartbeats-*.db"))[:-keep]:
            old.unlink()


UA_RE = re.compile(r"\((?P<os>[^)]*)\).*?\s(?P<ed>[A-Za-z0-9_.\-]+)/[\w.\-]+\s+[\w.\-]*(?:wakatime|hackatime)[\w.\-]*/", re.I)
UA_ALT = re.compile(r"^(?P<ed>[A-Za-z0-9_.\-]+)/[\w.\-]+\s+[\w.\-]*(?:wakatime|hackatime)[\w.\-]*/", re.I)
OS_NAMES = {"darwin": "macOS", "windows": "Windows", "linux": "Linux", "freebsd": "FreeBSD"}


def parse_ua(ua):
    if not ua:
        return None, None
    m = UA_RE.search(ua)
    if m:
        first = m.group("os").split("-")[0].lower()
        return m.group("ed"), OS_NAMES.get(first, first or None)
    m = UA_ALT.search(ua)
    return (m.group("ed"), None) if m else (None, None)


def _num(v):
    try:
        return None if v is None or v == "" else int(v)
    except (TypeError, ValueError):
        return None


def parse_time(v):
    if isinstance(v, bool) or v is None:
        return None
    if isinstance(v, (int, float)):
        return float(v)
    if isinstance(v, str):
        try:
            return float(v)
        except ValueError:
            pass
        try:
            return datetime.fromisoformat(v.strip().replace("Z", "+00:00")).timestamp()
        except ValueError:
            return None
    return None


def norm_os(v):
    return {"macos": "macOS", "mac": "macOS", "darwin": "macOS", "windows": "Windows",
            "linux": "Linux"}.get((v or "").lower(), v) if v else v


def normalise(hb: dict, ua_header: str = ""):
    if not isinstance(hb, dict):
        return None
    t = parse_time(hb.get("time"))
    if t is None:
        return None
    ua = hb.get("user_agent") or hb.get("plugin") or ua_header or ""
    ed, os_name = parse_ua(ua)
    created = parse_time(hb.get("created_at"))
    row = {
        "time": t, "entity": hb.get("entity"), "project": hb.get("project") or None,
        "language": hb.get("language") or None, "editor": hb.get("editor") or ed or None,
        "operating_system": norm_os(hb.get("operating_system") or os_name) or None,
        "machine": hb.get("machine") or None, "category": hb.get("category") or "coding",
        "type": hb.get("type") or hb.get("entity_type") or "file", "branch": hb.get("branch") or None,
        "user_agent": ua or None, "ai_model": hb.get("ai_model") or None,
        "is_write": 1 if hb.get("is_write") else 0,
        "lineno": _num(hb.get("lineno")), "cursorpos": _num(hb.get("cursorpos")), "lines": _num(hb.get("lines")),
        "human_line_changes": _num(hb.get("human_line_changes")),
        "ai_line_changes": _num(hb.get("ai_line_changes")),
        "source_type": hb.get("source_type") or None,
        "server_id": _num(hb.get("id")) if created is not None else None,
        "server_created_at": created,
    }
    ident = [round(t, 3)] + [row[k] for k in ("entity", "project", "category", "type", "branch",
                                              "lineno", "cursorpos", "lines", "language")]
    if row["server_id"] is not None:                 # server rows: Hackatime's own id is the identity
        ident = ["srv", row["server_id"]]
    row["hkey"] = hashlib.md5(json.dumps(ident, default=str).encode()).hexdigest()
    return row


def extract_heartbeats(payload):
    if isinstance(payload, list):
        return [x for x in payload if isinstance(x, dict)]
    if isinstance(payload, dict):
        for k in ("heartbeats", "data"):
            if isinstance(payload.get(k), list):
                return [x for x in payload[k] if isinstance(x, dict)]
        return [payload]
    return []


# ============================================================================
# analysis  (durations replicate app/models/concerns/heartbeatable.rb)
# ============================================================================
def tzinfo(name: str):
    try:
        return ZoneInfo(name)
    except Exception:
        return timezone.utc


def fmt_dur(s: float) -> str:
    s = int(s)
    h, m = s // 3600, (s % 3600) // 60
    return f"{h}h {m}m" if h else f"{m}m"


def fmt_ts(ts: float, tz) -> str:
    return datetime.fromtimestamp(ts, tz).strftime("%a %d %b, %H:%M:%S")


def durations(rows):
    d = [0.0] * len(rows)
    for i in range(1, len(rows)):
        d[i] = min(rows[i]["time"] - rows[i - 1]["time"], TIMEOUT)
    return d


def build_spans(rows, dur, by_project=False):
    """Coding sessions built from CREDITED time: each heartbeat is credited the gap before it
    (max 2 min), so session lengths add up exactly to the total.  Holes of <= 20 s between credited
    stretches are bridged because plugins send every ~122 s, not every 120 s."""
    segs = []
    for r, d in zip(rows, dur):
        if d <= 0:
            continue
        a, b, proj = r["time"] - d, r["time"], r.get("project") or "None"
        if segs and a - segs[-1]["end"] <= 20 and not (by_project and segs[-1]["last"] != proj):
            segs[-1]["end"] = max(segs[-1]["end"], b)
            segs[-1]["projs"][proj] += d
        else:
            segs.append({"start": a, "end": b, "projs": Counter({proj: d})})
        segs[-1]["last"] = proj
    return [{"start": s["start"], "end": s["end"], "duration": s["end"] - s["start"],
             "project": s["projs"].most_common(1)[0][0]} for s in segs]


def apply_interval(rows, q: dict, tz):
    now = time.time()
    interval = q.get("interval", "30d")
    lo = hi = None
    if interval == "custom" and q.get("from"):
        lo = datetime.fromisoformat(q["from"]).replace(tzinfo=tz).timestamp()
        hi = (datetime.fromisoformat(q.get("to") or q["from"]).replace(tzinfo=tz) + timedelta(days=1)).timestamp()
    elif interval == "today":
        lo = datetime.now(tz).replace(hour=0, minute=0, second=0, microsecond=0).timestamp()
    elif interval.endswith("d") and interval[:-1].isdigit():
        lo = now - int(interval[:-1]) * 86400
    return [r for r in rows if (lo is None or r["time"] >= lo) and (hi is None or r["time"] < hi)]


def apply_dims(rows, q):
    for key in ("project", "language", "operating_system", "editor", "category"):
        wanted = [x for x in (q.get(key) or "").split(",") if x]
        if wanted:
            rows = [r for r in rows if (r.get(key) or "") in wanted]
    return rows


def line_windows(rows, dur, tz):
    """Lines added/removed per 10-minute window.  Uses the plugin-reported
    human_line_changes when present, otherwise the change in total file length."""
    deltas, last, est_flags = [], {}, []
    reported = 0
    for r in rows:
        v = r.get("human_line_changes")
        est = False
        if v is not None:
            reported += 1
        else:
            prev = last.get(r.get("entity"))
            if prev and r.get("lines") is not None and r["time"] - prev[1] <= WINDOW:
                v = r["lines"] - prev[0]
                est = v != 0
        est_flags.append(est)
        if r.get("lines") is not None:
            last[r.get("entity")] = (r["lines"], r["time"])
        deltas.append(v)
    win = {}
    for r, d, v, est in zip(rows, dur, deltas, est_flags):
        k = int(r["time"] // WINDOW)
        w = win.setdefault(k, {"ts": k * WINDOW, "added": 0, "removed": 0, "secs": 0.0, "est": 0,
                               "proj": Counter(), "files": Counter(), "n": 0, "maxjump": 0})
        w["secs"] += d
        w["n"] += 1
        w["proj"][r.get("project") or "None"] += 1
        if r.get("entity"):
            w["files"][os.path.basename(r["entity"])] += 1
        if v:
            if v > 0:
                w["added"] += v
                w["est"] += v if est else 0
                w["maxjump"] = max(w["maxjump"], v)
            else:
                w["removed"] += -v
    out = sorted(win.values(), key=lambda w: w["ts"])
    return out, deltas, reported


def analyse(all_rows: list, q: dict, tz_name: str) -> dict:
    tz = tzinfo(tz_name)
    now = time.time()
    in_range = apply_interval(all_rows, q, tz)
    in_range = [r for r in in_range if 0 <= r["time"] <= MAX_VALID_TIME]
    in_range.sort(key=lambda r: (r["time"], r["id"]))

    # ---- reconcile: what Guard saw vs what the server has --------------------
    last_sync = STORE.kv_get("last_server_sync") if STORE else None
    loc = [r for r in in_range if r.get("in_local")]
    srv = [r for r in in_range if r.get("in_server")]
    both = [r for r in in_range if r.get("in_local") and r.get("in_server")]
    only_local = [r for r in in_range if r.get("in_local") and not r.get("in_server")]
    only_srv = [r for r in in_range if r.get("in_server") and not r.get("in_local")]
    cutoff = (last_sync or 0) - GRACE
    missing = [r for r in only_local if (r.get("first_received_at") or r["time"]) < cutoff] if srv else []
    sb = STORE.kv_get("statusbar_today") if STORE else None
    today0 = datetime.now(tz).replace(hour=0, minute=0, second=0, microsecond=0).timestamp()
    today_rows = [r for r in all_rows if r["time"] >= today0]
    reconcile = {
        "local": len(loc), "server": len(srv), "both": len(both),
        "local_only": len(only_local), "server_only": len(only_srv), "missing": len(missing),
        "local_total": round(sum(durations(loc))), "server_total": round(sum(durations(srv))),
        "merged_total": round(sum(durations(in_range))),
        "server_synced": bool(srv), "last_sync": last_sync, "sync_error": STORE.kv_get("sync_error") if STORE else None,
        "bdb_pending": STORE.kv_get("bdb_pending", 0) if STORE else 0,
        "statusbar": sb, "guard_today": round(sum(durations(sorted(today_rows, key=lambda r: r["time"])))),
        "origins": dict(Counter(r.get("source") for r in in_range)),
        "missing_samples": [fmt_ts(r["time"], tz) + " " + os.path.basename(r.get("entity") or "") for r in missing[:6]],
    }

    view = q.get("view", "merged")
    pool = {"merged": in_range, "server": srv, "local": loc}.get(view, in_range)
    options = {k: sorted({r[k] for r in pool if r.get(k)}) for k in
               ("project", "language", "operating_system", "editor", "category")}
    rows = apply_dims(pool, q)

    dur = durations(rows)
    total = sum(dur)

    def group(key):
        g = defaultdict(float)
        for r, d in zip(rows, dur):
            g[r.get(key) or ("None" if key == "project" else "Unknown")] += d
        return {k: round(v) for k, v in sorted(g.items(), key=lambda kv: -kv[1]) if v > 0}

    by_project, by_lang = group("project"), group("language")
    by_editor, by_os, by_cat = group("editor"), group("operating_system"), group("category")

    daily, slots = defaultdict(float), defaultdict(float)
    weekly = defaultdict(lambda: defaultdict(float))
    hours_by_day = defaultdict(set)
    for r, d in zip(rows, dur):
        dt = datetime.fromtimestamp(r["time"], tz)
        day = dt.date().isoformat()
        daily[day] += d
        slots[f"{dt.isoweekday()}-{dt.hour}"] += d
        weekly[(dt.date() - timedelta(days=dt.weekday())).isoformat()][r.get("project") or "None"] += d
        if d > 0:
            hours_by_day[day].add(dt.hour)

    spans = build_spans(rows, dur)
    vis_spans = build_spans(rows, dur, True)

    # ---- 24-hour day view: spans cut at local midnight -----------------------
    day_spans, hour_min = defaultdict(list), defaultdict(lambda: [0.0] * 24)
    for s in vis_spans:
        cur = s["start"]
        while cur < s["end"]:
            c = datetime.fromtimestamp(cur, tz)
            nxt_mid = (c.replace(hour=0, minute=0, second=0, microsecond=0) + timedelta(days=1)).timestamp()
            seg_end = min(s["end"], nxt_mid)
            day = c.date().isoformat()
            base = c.replace(hour=0, minute=0, second=0, microsecond=0).timestamp()
            day_spans[day].append([round(cur - base), round(seg_end - base), s["project"]])
            t = cur
            while t < seg_end:                       # split across hour boundaries
                hh = datetime.fromtimestamp(t, tz)
                h_end = (hh.replace(minute=0, second=0, microsecond=0) + timedelta(hours=1)).timestamp()
                e = min(seg_end, h_end)
                hour_min[day][hh.hour] += (e - t) / 60
                t = e
            cur = seg_end

    # ---- Terra-style: lines typed per 10 minutes -----------------------------
    wins, deltas, reported = line_windows(rows, dur, tz)
    active = [w for w in wins if w["added"] or w["removed"]]
    added_vals = sorted(w["added"] for w in active)
    top_wins = sorted(active, key=lambda w: -w["added"])[:10]
    lines10 = {
        "source": "plugin-reported (human_line_changes)" if reported >= len(rows) * 0.5 else "estimated from file length",
        "total_added": sum(w["added"] for w in wins), "total_removed": sum(w["removed"] for w in wins),
        "peak": top_wins[0]["added"] if top_wins else 0,
        "median": statistics.median(added_vals) if added_vals else 0,
        "series": [[w["ts"], w["added"], w["removed"], round(w["secs"])] for w in wins if w["added"] or w["removed"]],
        "top": [{"ts": w["ts"], "label": fmt_ts(w["ts"], tz), "added": w["added"], "removed": w["removed"],
                 "minutes": round(w["secs"] / 60, 1), "estimated": w["est"], "project": w["proj"].most_common(1)[0][0],
                 "file": w["files"].most_common(1)[0][0] if w["files"] else ""} for w in top_wins],
    }

    # ---- delivery lag --------------------------------------------------------
    lagpairs = []
    for r in rows:
        arrived = r.get("first_received_at") or r.get("server_created_at")
        if arrived:
            lagpairs.append((max(0.0, arrived - r["time"]), r))
    lags = [l for l, _ in lagpairs]
    lag_buckets = [("< 5 s", 5), ("5-30 s", 30), ("30 s-2 min", 120), ("2-10 min", 600),
                   ("10 min-1 h", 3600), ("1-24 h", 86400), ("> 24 h", math.inf)]
    lag_hist = [0] * len(lag_buckets)
    for l in lags:
        for i, (_, hi) in enumerate(lag_buckets):
            if l < hi:
                lag_hist[i] += 1
                break
    lag = {"count": len(lags), "median": statistics.median(lags) if lags else None,
           "p95": sorted(lags)[int(0.95 * (len(lags) - 1))] if lags else None,
           "max": max(lags) if lags else None,
           "hist": [{"label": b[0], "count": c} for b, c in zip(lag_buckets, lag_hist)]}

    return {
        "generated_at": now, "timezone": tz_name, "options": options, "view": view,
        "selected": {k: [x for x in (q.get(k) or "").split(",") if x] for k in options},
        "interval": q.get("interval", "30d"),
        "total_time": round(total), "heartbeat_count": len(rows),
        "first": rows[0]["time"] if rows else None, "last": rows[-1]["time"] if rows else None,
        "top": {"project": next(iter(by_project), None), "language": next(iter(by_lang), None),
                "operating_system": next(iter(by_os), None), "editor": next(iter(by_editor), None),
                "category": next(iter(by_cat), None)},
        "project_durations": by_project, "language_stats": by_lang, "editor_stats": by_editor,
        "operating_system_stats": by_os, "category_stats": by_cat,
        "daily": {k: round(v) for k, v in sorted(daily.items())},
        "slots": {k: round(v) for k, v in slots.items()},
        "weekly": {w: {p: round(s) for p, s in ps.items()} for w, ps in sorted(weekly.items())},
        "spans": {"count": len(spans), "longest": max((s["duration"] for s in spans), default=0)},
        "day_spans": {d: v for d, v in sorted(day_spans.items())},
        "hour_minutes": {d: [round(x, 1) for x in v] for d, v in sorted(hour_min.items())},
        "lines10": lines10, "lag": lag, "reconcile": reconcile,
        "batches": [{"received_at": b["received_at"], "size": b["size"], "status": b["upstream_status"],
                     "ms": b["upstream_ms"]} for b in STORE.batches()] if STORE else [],
    }


# ============================================================================
# talking to Hackatime itself
# ============================================================================
def read_api_key():
    try:
        sect = None
        for line in WAKA_CFG.read_text().splitlines():
            s = line.strip()
            if s.startswith("["):
                sect = s.lower()
            elif sect == "[settings]" and re.match(r"api_?key\s*=", s, re.I):
                return s.split("=", 1)[1].strip()
    except Exception:
        pass
    return None


_SSL = None


def ssl_context():
    global _SSL
    if _SSL is None:
        try:
            import certifi
            _SSL = ssl.create_default_context(cafile=certifi.where())
        except Exception:
            _SSL = ssl.create_default_context()
    return _SSL


def upstream_conn():
    base = urllib.parse.urlsplit(UPSTREAM)
    if base.scheme == "https":
        return http.client.HTTPSConnection(base.netloc, timeout=30, context=ssl_context()), base
    return http.client.HTTPConnection(base.netloc, timeout=30), base


def sync_server(store: Store, days: int = 30, quiet=False) -> int:
    """Pull your heartbeats from Hackatime's /api/v1/my/heartbeats, a day at a time."""
    key = read_api_key()
    if not key:
        store.kv_set("sync_error", "No api_key found in ~/.wakatime.cfg")
        return 0
    last = store.kv_get("last_server_sync")
    start = datetime.now(timezone.utc) - timedelta(days=days)
    if last:
        start = max(start, datetime.fromtimestamp(last, timezone.utc) - timedelta(days=1))
    start = start.replace(hour=0, minute=0, second=0, microsecond=0)
    end = datetime.now(timezone.utc)
    got, day = 0, start
    while day <= end:
        nxt = day + timedelta(days=1)
        qs = urllib.parse.urlencode({"start_time": day.strftime("%Y-%m-%dT%H:%M:%SZ"),
                                     "end_time": nxt.strftime("%Y-%m-%dT%H:%M:%SZ")})
        try:
            conn, _ = upstream_conn()
            conn.request("GET", f"/api/v1/my/heartbeats?{qs}",
                         headers={"Authorization": f"Bearer {key}", "Accept": "application/json",
                                  "Accept-Encoding": "identity"})
            resp = conn.getresponse()
            body = resp.read()
            conn.close()
            if resp.status != 200:
                store.kv_set("sync_error", f"Hackatime answered HTTP {resp.status} ({body[:120].decode(errors='replace')})")
                return got
            hbs = json.loads(body).get("heartbeats", [])
            if hbs:
                store.ingest(hbs, "", "api")
                got += len(hbs)
        except Exception as e:
            store.kv_set("sync_error", f"Could not reach Hackatime: {e}")
            return got
        day = nxt
    store.kv_set("last_server_sync", time.time())
    store.kv_set("sync_error", None)
    if not quiet:
        print(f"[guard] synced {got} heartbeats from Hackatime")
    return got


def bdb_scan(store: Store, path: Path):
    try:
        hbs = read_bdb_heartbeats(path)
    except Exception:
        return
    store.kv_set("bdb_pending", len(hbs))
    if hbs:
        store.ingest(hbs, "", "bdb")


def background(store: Store, wak_dir: Path, do_sync: bool, sync_days: int):
    def bdb_loop():
        while True:
            bdb_scan(store, wak_dir / "offline_heartbeats.bdb")
            time.sleep(30)

    def sync_loop():
        time.sleep(3)
        while True:
            try:
                sync_server(store, sync_days, quiet=True)
            except Exception as e:
                store.kv_set("sync_error", str(e))
            time.sleep(300)

    def backup_loop():
        while True:
            try:
                store.backup()
            except Exception:
                pass
            time.sleep(6 * 3600)

    for fn in (bdb_loop, backup_loop) + ((sync_loop,) if do_sync else ()):
        threading.Thread(target=fn, daemon=True).start()


# ============================================================================
# HTTP: proxy + dashboard API
# ============================================================================
STORE = None
UPSTREAM = DEFAULT_UPSTREAM
TZ_NAME = "UTC"
PROXY_ENABLED = True
HOP = {"host", "content-length", "connection", "accept-encoding", "transfer-encoding", "keep-alive"}


def find_key(obj, name):
    if isinstance(obj, dict):
        if name in obj and isinstance(obj[name], (int, float)):
            return obj[name]
        for v in obj.values():
            r = find_key(v, name)
            if r is not None:
                return r
    elif isinstance(obj, list):
        for v in obj:
            r = find_key(v, name)
            if r is not None:
                return r
    return None



# ============================================================================
# setup actions (called from the dashboard's Setup card)
# ============================================================================
PLIST = HOME / "Library/LaunchAgents/com.hackatimeguard.plist"
LINUX_DESKTOP = HOME / ".config/autostart/hackatime-guard.desktop"
WIN_RUN_KEY = r"Software\Microsoft\Windows\CurrentVersion\Run"


def local_api_url():
    return f"http://127.0.0.1:{PORT}{API_SUFFIX}"


def resolve_upstream():
    st = read_state()
    cur = cfg_get_set() if WAKA_CFG.exists() else None
    src = st.get("original_api_url") or (cur if cur and "127.0.0.1" not in cur and "localhost" not in cur else None)
    return (re.sub(r"/api/.*$", "", src) if src else DEFAULT_UPSTREAM).rstrip("/")


def do_enable():
    global UPSTREAM
    if not WAKA_CFG.exists():
        raise ValueError("Hackatime is not set up on this computer yet (no ~/.wakatime.cfg found). "
                         "Install the Hackatime plugin for your editor first, then come back.")
    if not read_api_key():
        raise ValueError("No api_key found in ~/.wakatime.cfg. Finish the Hackatime plugin setup first.")
    cur = cfg_get_set()
    if cur and cur.startswith(f"http://127.0.0.1:{PORT}"):
        return
    DATA_DIR.mkdir(parents=True, exist_ok=True)
    (DATA_DIR / "wakatime.cfg.backup").write_text(WAKA_CFG.read_text())
    STATE_FILE.write_text(json.dumps({"original_api_url": cur or (DEFAULT_UPSTREAM + API_SUFFIX)}))
    UPSTREAM = resolve_upstream()
    cfg_get_set(local_api_url())


def do_disable():
    st = read_state()
    if not st.get("original_api_url"):
        raise ValueError("Nothing to restore: copying was never switched on.")
    cfg_get_set(st["original_api_url"])


def launch_cmd():
    return [sys.executable, "run"] if FROZEN else [sys.executable, str(Path(__file__).resolve()), "run"]


def autostart_status():
    try:
        if sys.platform == "darwin":
            return PLIST.exists()
        if sys.platform.startswith("win"):
            import winreg
            with winreg.OpenKey(winreg.HKEY_CURRENT_USER, WIN_RUN_KEY) as k:
                winreg.QueryValueEx(k, "HackatimeGuard")
            return True
        return LINUX_DESKTOP.exists()
    except Exception:
        return False


def set_autostart(on: bool):
    """Takes effect at the next login. Never starts a second copy right now."""
    cmd = launch_cmd()
    if sys.platform == "darwin":
        if on:
            from xml.sax.saxutils import escape
            args = "".join(f"<string>{escape(c)}</string>" for c in cmd)
            PLIST.parent.mkdir(parents=True, exist_ok=True)
            PLIST.write_text(f"""<?xml version="1.0" encoding="UTF-8"?>
<!DOCTYPE plist PUBLIC "-//Apple//DTD PLIST 1.0//EN" "http://www.apple.com/DTDs/PropertyList-1.0.dtd">
<plist version="1.0"><dict>
<key>Label</key><string>com.hackatimeguard</string>
<key>ProgramArguments</key><array>{args}</array>
<key>RunAtLoad</key><true/>
<key>KeepAlive</key><dict><key>SuccessfulExit</key><false/></dict>
<key>StandardErrorPath</key><string>{escape(str(DATA_DIR))}/guard.log</string>
</dict></plist>""")
        elif PLIST.exists():
            PLIST.unlink()
    elif sys.platform.startswith("win"):
        import winreg
        with winreg.OpenKey(winreg.HKEY_CURRENT_USER, WIN_RUN_KEY, 0, winreg.KEY_SET_VALUE) as k:
            if on:
                winreg.SetValueEx(k, "HackatimeGuard", 0, winreg.REG_SZ, subprocess.list2cmdline(cmd))
            else:
                try:
                    winreg.DeleteValue(k, "HackatimeGuard")
                except FileNotFoundError:
                    pass
    else:
        if on:
            LINUX_DESKTOP.parent.mkdir(parents=True, exist_ok=True)
            LINUX_DESKTOP.write_text("[Desktop Entry]\nType=Application\nName=Hackatime Guard\n"
                                     f"Exec={subprocess.list2cmdline(cmd)}\nX-GNOME-Autostart-enabled=true\n")
        elif LINUX_DESKTOP.exists():
            LINUX_DESKTOP.unlink()


def setup_status():
    cur = cfg_get_set() if WAKA_CFG.exists() else None
    return {"version": VERSION, "platform": sys.platform, "port": PORT, "data_dir": str(DATA_DIR),
            "cfg_exists": WAKA_CFG.exists(), "api_key": bool(read_api_key()),
            "proxy_enabled": bool(cur and cur.startswith(f"http://127.0.0.1:{PORT}")),
            "autostart": autostart_status(), "upstream": UPSTREAM}


def load_bytes(name: str, data: bytes):
    """An uploaded Hackatime export (.zip or .json) or an offline_heartbeats.bdb."""
    nice = ValueError("That file doesn't look like a Hackatime heartbeats export (expected a .zip or .json).")
    try:
        if data[:2] == b"PK":
            hbs = []
            with zipfile.ZipFile(io.BytesIO(data)) as z:
                for n in z.namelist():
                    if n.lower().endswith(".json") and not n.startswith("__MACOSX"):
                        hbs += extract_heartbeats(json.loads(z.read(n).decode("utf-8-sig")))
            out = (hbs, "export")
        elif name.lower().endswith(".bdb"):
            tmp = DATA_DIR / "upload.bdb"
            tmp.write_bytes(data)
            try:
                out = (read_bdb_heartbeats(tmp), "bdb")
            finally:
                tmp.unlink()
        else:
            out = (extract_heartbeats(json.loads(data.decode("utf-8-sig"))), "export")
    except (ValueError, zipfile.BadZipFile, struct.error, KeyError):
        raise nice
    if not out[0]:
        raise ValueError("No heartbeats were found in that file.")
    return out


def ping(port: int) -> bool:
    try:
        with urllib.request.urlopen(f"http://127.0.0.1:{port}/_guard/api/ping", timeout=1.5) as r:
            return json.loads(r.read()).get("app") == "hackatime-guard"
    except Exception:
        return False


class Handler(BaseHTTPRequestHandler):
    protocol_version = "HTTP/1.1"
    server_version = "HackatimeGuard/" + VERSION

    def log_message(self, fmt, *args):
        if "/_guard/" not in (self.path or "") and "favicon" not in (self.path or ""):
            sys.stderr.write("[guard] %s\n" % (fmt % args))

    def _send(self, status, body: bytes, ctype="application/json", extra=None):
        self.send_response(status)
        self.send_header("Content-Type", ctype)
        self.send_header("Content-Length", str(len(body)))
        self.send_header("Cache-Control", "no-store")
        for k, v in (extra or {}).items():
            self.send_header(k, v)
        self.end_headers()
        self.wfile.write(body)

    def _host_ok(self):
        h = (self.headers.get("Host") or "").rsplit(":", 1)[0].strip("[]").lower()
        return h in ("127.0.0.1", "localhost", "")      # blocks DNS-rebinding from web pages

    def _json(self, code, obj):
        return self._send(code, json.dumps(obj).encode())

    def _guard(self, path, query, body=b""):
        if path in ("/_guard", "/_guard/"):
            return self._send(200, DASH_HTML.read_bytes(), "text/html; charset=utf-8")
        if path == "/_guard/api/ping":
            return self._json(200, {"ok": True, "app": "hackatime-guard", "version": VERSION})
        if path == "/_guard/api/analysis":
            q = {k: v[0] for k, v in urllib.parse.parse_qs(query).items()}
            try:
                data = analyse(STORE.rows(), q, q.get("tz") or TZ_NAME)
            except Exception as e:
                return self._json(400, {"error": str(e)})
            data["counts"] = STORE.counts()
            data["setup"] = setup_status()
            return self._json(200, data)
        if path == "/_guard/api/setup":
            return self._json(200, setup_status())
        if self.command == "POST":
            if self.headers.get("X-Guard") != "1":            # forces a CORS preflight, so web pages cannot POST here
                return self._json(403, {"error": "missing X-Guard header"})
            try:
                if path == "/_guard/api/sync":
                    threading.Thread(target=sync_server, args=(STORE, 30, True), daemon=True).start()
                    return self._json(202, {"started": True})
                if path in ("/_guard/api/setup/enable", "/_guard/api/setup/disable",
                            "/_guard/api/setup/autostart_on", "/_guard/api/setup/autostart_off"):
                    {"enable": do_enable, "disable": do_disable, "autostart_on": lambda: set_autostart(True),
                     "autostart_off": lambda: set_autostart(False)}[path.rsplit("/", 1)[1]]()
                    return self._json(200, setup_status())
                if path == "/_guard/api/import":
                    before = STORE.counts()
                    hbs, origin = load_bytes(self.headers.get("X-Filename", ""), body)
                    STORE.ingest(hbs, "", origin)
                    after = STORE.counts()
                    return self._json(200, {"read": len(hbs), "new": after["total"] - before["total"],
                                            "total": after["total"], "both": after["both"]})
                if path == "/_guard/api/quit":
                    threading.Thread(target=lambda: (time.sleep(0.4), os._exit(0)), daemon=True).start()
                    return self._json(200, {"bye": True})
            except ValueError as e:
                return self._json(400, {"error": str(e)})
            except Exception as e:
                return self._json(500, {"error": f"{type(e).__name__}: {e}"})
        return self._json(404, {"error": "not found"})

    def do_GET(self):
        if not self._host_ok():
            return self._json(403, {"error": "bad host"})
        u = urllib.parse.urlsplit(self.path)
        if u.path == "/":
            return self._send(302, b"", extra={"Location": "/_guard/"})
        if u.path == "/favicon.ico":
            return self._send(204, b"", "image/x-icon")
        if u.path.startswith("/_guard"):
            return self._guard(u.path, u.query)
        return self._forward(b"")

    def do_POST(self):
        n = int(self.headers.get("Content-Length") or 0)
        body = self.rfile.read(n) if 0 < n <= 600_000_000 else b""
        if not self._host_ok():
            return self._json(403, {"error": "bad host"})
        u = urllib.parse.urlsplit(self.path)
        if u.path.startswith("/_guard"):
            return self._guard(u.path, u.query, body)
        batch_id = None
        if PROXY_ENABLED and re.search(r"/heartbeats(\.bulk)?$", u.path):
            try:
                hbs = extract_heartbeats(json.loads(body or b"null"))
                batch_id = STORE.ingest(hbs, self.headers.get("User-Agent", ""), "proxy")   # copy FIRST
            except Exception as e:
                sys.stderr.write(f"[guard] could not copy batch: {e}\n")
        self._forward(body, batch_id)

    do_PUT = do_PATCH = do_DELETE = do_POST

    def _forward(self, body: bytes, batch_id=None):
        if not PROXY_ENABLED:
            return self._send(404, b'{"error":"proxy disabled"}')
        headers = {k: v for k, v in self.headers.items() if k.lower() not in HOP}
        conn, base = upstream_conn()
        headers["Host"] = base.netloc
        headers["Accept-Encoding"] = "identity"
        t0 = time.time()
        try:
            conn.request(self.command, self.path, body=body or None, headers=headers)
            resp = conn.getresponse()
            data = resp.read()
            status, ctype = resp.status, resp.getheader("Content-Type", "application/json")
            loc = resp.getheader("Location")
            conn.close()
        except Exception as e:
            status, ctype, loc = 502, "application/json", None
            data = json.dumps({"error": f"guard could not reach upstream: {e}"}).encode()
        if batch_id is not None:
            STORE.mark_forwarded(batch_id, status, int((time.time() - t0) * 1000))
        if status == 200 and "statusbar/today" in self.path:        # Hackatime's own "today" figure
            try:
                secs = find_key(json.loads(data), "total_seconds")
                if secs is not None:
                    STORE.kv_set("statusbar_today", {"seconds": secs, "at": time.time()})
            except Exception:
                pass
        self._send(status, data, ctype, {"Location": loc} if loc else None)


def serve(host, port):
    global PORT
    PORT = port
    try:
        srv = ThreadingHTTPServer((host, port), Handler)
    except OSError as e:
        print(f"[guard] cannot listen on port {port}: {e}. Is another program using it?")
        sys.exit(1)
    print(f"[guard] dashboard  http://{host}:{port}/_guard/")
    if PROXY_ENABLED:
        print(f"[guard] proxying   http://{host}:{port}{API_SUFFIX}  ->  {UPSTREAM}{API_SUFFIX}")
    print(f"[guard] database   {STORE.path}  (permanent; backups in {DATA_DIR / 'backups'})")
    try:
        srv.serve_forever()
    except KeyboardInterrupt:
        print("\n[guard] stopped")


# ============================================================================
# CLI
# ============================================================================
def read_state():
    try:
        return json.loads(STATE_FILE.read_text())
    except Exception:
        return {}


def cfg_get_set(new_value=None):
    text = WAKA_CFG.read_text() if WAKA_CFG.exists() else "[settings]\n"
    lines, in_settings, found, cur = text.splitlines(), False, False, None
    for i, line in enumerate(lines):
        s = line.strip()
        if s.startswith("["):
            in_settings = s.lower() == "[settings]"
        elif in_settings and re.match(r"(api_url|apiurl)\s*=", s, re.I):
            found, cur = True, s.split("=", 1)[1].strip()
            if new_value is not None:
                lines[i] = f"api_url = {new_value}"
    if new_value is not None:
        if not found:
            idx = next((i for i, l in enumerate(lines) if l.strip().lower() == "[settings]"), None)
            if idx is None:
                lines = ["[settings]"] + lines
                idx = 0
            lines.insert(idx + 1, f"api_url = {new_value}")
        WAKA_CFG.write_text("\n".join(lines) + "\n")
    return cur


def cmd_enable(a):
    global PORT
    PORT = a.port
    try:
        do_enable()
    except ValueError as e:
        print(e)
        return
    print(f"~/.wakatime.cfg api_url -> {local_api_url()}\nbackup: {DATA_DIR / 'wakatime.cfg.backup'}\n"
          "Keep Guard running (or turn on start-at-login).")


def cmd_disable(a):
    try:
        do_disable()
        print("api_url restored to your original value")
    except ValueError as e:
        print(e)


def load_any(path: str):
    """-> list of heartbeat dicts + origin, from .zip / .json / .bdb / stdin."""
    if path == "-":
        return extract_heartbeats(json.loads(sys.stdin.read())), "export"
    p = Path(path).expanduser()
    if p.suffix.lower() == ".bdb":
        return read_bdb_heartbeats(p), "bdb"
    if p.suffix.lower() == ".zip":
        with zipfile.ZipFile(p) as z:
            hbs = []
            for n in z.namelist():
                if n.lower().endswith(".json") and not n.startswith("__MACOSX"):
                    hbs += extract_heartbeats(json.loads(z.read(n)))
            return hbs, "export"
    return extract_heartbeats(json.loads(p.read_text())), "export"


def cmd_import(a):
    store = Store(Path(a.db))
    before = store.counts()
    hbs, origin = load_any(a.file)
    store.ingest(hbs, "", origin)
    after = store.counts()
    print(f"read {len(hbs)} heartbeats from {a.file} ({origin})")
    print(f"database now holds {after['total']} unique heartbeats "
          f"(+{after['total'] - before['total']} new, {after['both']} confirmed on both sides)")


def cmd_sync(a):
    global UPSTREAM
    store = Store(Path(a.db))
    st = read_state()
    UPSTREAM = (a.upstream or re.sub(r"/api/.*$", "", st.get("original_api_url", "")) or DEFAULT_UPSTREAM).rstrip("/")
    n = sync_server(store, a.days)
    err = store.kv_get("sync_error")
    print(f"pulled {n} heartbeats." + (f"  Problem: {err}" if err else ""))
    c = store.counts()
    print(f"database: {c['total']} unique, {c['both']} on both sides, "
          f"{c['local'] - c['both']} local-only, {c['server'] - c['both']} server-only")


def cmd_status(a):
    store = Store(Path(a.db))
    st = read_state()
    c = store.counts()
    print("api_url in ~/.wakatime.cfg :", cfg_get_set() or "(not set: CLI talks to Hackatime directly)")
    print("original api_url            :", st.get("original_api_url", "(guard enable never run)"))
    print(f"database                    : {store.path}")
    print(f"heartbeats stored           : {c['total']}  (local {c['local']} · server {c['server']} · both {c['both']})")
    ls = store.kv_get("last_server_sync")
    print("last server sync            :", datetime.fromtimestamp(ls).strftime("%d %b %H:%M") if ls else "never")
    print("last sync problem           :", store.kv_get("sync_error") or "none")
    print("API key found in cfg        :", "yes" if read_api_key() else "NO")
    bk = sorted((DATA_DIR / "backups").glob("*.db")) if (DATA_DIR / "backups").exists() else []
    print("backups                     :", len(bk), "(newest:", bk[-1].name + ")" if bk else ")")
    try:
        import urllib.request
        urllib.request.urlopen(f"http://127.0.0.1:{a.port}/_guard/", timeout=2)
        print(f"proxy running on port {a.port} : YES")
    except Exception:
        print(f"proxy running on port {a.port} : NO  -> run: python3 guard.py run")


def cmd_cleanup(a):
    """Undo everything Guard changed outside its own folder (run by the uninstaller)."""
    try:
        do_disable()
    except ValueError:
        pass
    try:
        set_autostart(False)
    except Exception:
        pass
    print("cleaned up: original Hackatime setting restored, start-at-login removed")


def cmd_service(a):
    set_autostart(True)
    print("Guard will now start automatically the next time you log in.")


def detect_tz():
    try:
        link = os.path.realpath("/etc/localtime")
        if "zoneinfo/" in link:
            return link.split("zoneinfo/")[1]
    except Exception:
        pass
    return "UTC"


def cmd_run(a, open_browser=False):
    global STORE, UPSTREAM, TZ_NAME, PROXY_ENABLED, PORT
    PORT = a.port
    url = f"http://127.0.0.1:{a.port}/_guard/"
    if ping(a.port):                                   # already running: just show it
        print("[guard] already running")
        if open_browser:
            webbrowser.open(url)
        return
    STORE = Store(Path(a.db))
    UPSTREAM = (a.upstream or resolve_upstream()).rstrip("/")
    TZ_NAME = a.tz or detect_tz()
    PROXY_ENABLED = not a.no_proxy
    background(STORE, Path(a.wakatime_dir).expanduser(), not a.no_sync, a.sync_days)
    if open_browser:
        threading.Timer(1.0, lambda: webbrowser.open(url)).start()
    serve("127.0.0.1", a.port)


def cmd_app(a):
    cmd_run(a, open_browser=True)


def setup_logging():
    """Windowed apps have no console; keep a small log file instead."""
    if sys.stdout is None or sys.stderr is None or (FROZEN and not sys.stdout.isatty()):
        DATA_DIR.mkdir(parents=True, exist_ok=True)
        lp = DATA_DIR / "guard.log"
        if lp.exists() and lp.stat().st_size > 5_000_000:
            lp.write_text("")
        sys.stdout = sys.stderr = open(lp, "a", buffering=1)


def cmd_demo(a):
    """Synthetic data: one honest stretch plus a few deliberately odd ones."""
    import random
    global STORE, TZ_NAME, PROXY_ENABLED
    random.seed(7)
    path = DATA_DIR / "demo.db"
    for ext in ("", "-wal", "-shm"):
        if Path(str(path) + ext).exists():
            Path(str(path) + ext).unlink()
    STORE = Store(path)
    TZ_NAME, PROXY_ENABLED = a.tz or detect_tz(), False
    tz = tzinfo(TZ_NAME)
    ua = "wakatime/v2.27.13 (darwin-24.0.0-arm64) go1.25 vscode/1.141.0 vscode-hackatime/30.2.2004"
    projects = {"PDFTools": ("app.js", "JavaScript"), "LumyDesk": ("index.html", "HTML"),
                "CyberDeck": ("main.py", "Python"), "Elementa": ("trainer.ts", "TypeScript")}
    base = datetime.now(tz).replace(hour=0, minute=0, second=0, microsecond=0)
    hbs = []

    def session(day, h, m, minutes, proj, lag=3, still=False, metronome=False, paste=False):
        ent, lang = projects[proj]
        t = (base - timedelta(days=day)).replace(hour=h, minute=m).timestamp()
        end, line, cur, nlines = t + minutes * 60, random.randint(5, 80), random.randint(100, 900), 200
        while t < end:
            step = 0
            if not still:
                step = random.randint(-2, 9)
                line = max(1, line + step)
                cur = max(0, cur + random.randint(-60, 90))
                nlines += step
            if paste and abs(t - (end - minutes * 30)) < 60:
                step, nlines = 420, nlines + 420
            hbs.append({"time": t, "entity": f"/Users/me/{proj}/{ent}", "project": proj, "language": lang,
                        "category": "coding", "type": "file", "is_write": (not still) and random.random() < 0.2,
                        "lineno": line, "cursorpos": cur, "lines": nlines, "human_line_changes": step,
                        "machine": "macbook", "user_agent": ua, "_lag": lag})
            t += 60 if metronome else random.choice([20, 35, 50, 75, 100, 118] if still else [20, 35, 50, 75, 100, 118, 150])

    for d in range(1, 15):
        if d in (13, 14):
            continue
        session(d, 16, random.randint(0, 40), random.randint(60, 150), random.choice(list(projects)))
        if random.random() < 0.6:
            session(d, 20, random.randint(0, 30), random.randint(30, 90), random.choice(list(projects)))
    session(3, 1, 0, 420, "PDFTools", still=True)
    session(2, 9, 0, 200, "LumyDesk", metronome=True)
    session(5, 12, 0, 90, "CyberDeck", lag=2 * 86400)
    session(4, 14, 0, 60, "Elementa", paste=True)
    hbs.sort(key=lambda h: h["time"])
    for i in range(0, len(hbs), 25):
        chunk = [{k: v for k, v in h.items() if k != "_lag"} for h in hbs[i:i + 25]]
        bid = STORE.ingest(chunk, ua, "demo")
        with STORE.lock:
            for h in hbs[i:i + 25]:
                row = normalise({k: v for k, v in h.items() if k != "_lag"}, ua)
                STORE.db.execute("UPDATE heartbeats SET first_received_at=?,last_received_at=? WHERE hkey=?",
                                 (h["time"] + h["_lag"], h["time"] + h["_lag"], row["hkey"]))
            STORE.db.commit()
        STORE.mark_forwarded(bid, 201, random.randint(80, 260))
    with STORE.lock:
        STORE.db.execute("UPDATE heartbeats SET in_server=1, forwarded=1, server_created_at=first_received_at+1 "
                         "WHERE abs(random()) % 100 < 97")
        STORE.db.commit()
    STORE.kv_set("last_server_sync", time.time())
    STORE.kv_set("statusbar_today", {"seconds": 5400, "at": time.time()})
    print(f"[demo] wrote {len(hbs)} synthetic heartbeats to {path}")
    serve("127.0.0.1", a.port)


def main():
    setup_logging()
    argv = [x for x in sys.argv[1:] if not x.startswith("-psn")] or ["app"]
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = p.add_subparsers(dest="cmd", required=True)

    def common(sp):
        sp.add_argument("--port", type=int, default=8787)
        sp.add_argument("--db", default=str(DB_DEFAULT))
        sp.add_argument("--tz", default=None, help="IANA timezone (default: your browser's)")

    def run_args(sp):
        common(sp)
        sp.add_argument("--upstream", default=None)
        sp.add_argument("--no-proxy", action="store_true")
        sp.add_argument("--no-sync", action="store_true", help="do not pull from Hackatime's API")
        sp.add_argument("--sync-days", type=int, default=30)
        sp.add_argument("--wakatime-dir", default=str(WAKA_DIR))
    r = sub.add_parser("run"); run_args(r); r.set_defaults(fn=cmd_run)
    ap = sub.add_parser("app"); run_args(ap); ap.set_defaults(fn=cmd_app)
    for name, fn in (("enable", cmd_enable), ("disable", cmd_disable), ("install-service", cmd_service),
                     ("status", cmd_status), ("cleanup", cmd_cleanup)):
        s_ = sub.add_parser(name); common(s_); s_.set_defaults(fn=fn)
    i = sub.add_parser("import"); common(i); i.add_argument("file"); i.set_defaults(fn=cmd_import)
    sy = sub.add_parser("sync"); common(sy); sy.add_argument("--days", type=int, default=30)
    sy.add_argument("--upstream", default=None); sy.set_defaults(fn=cmd_sync)
    d = sub.add_parser("demo"); common(d); d.set_defaults(fn=cmd_demo, port=8788)
    a = p.parse_args(argv)
    a.fn(a)


if __name__ == "__main__":
    main()
