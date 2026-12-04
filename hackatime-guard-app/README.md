# Hackatime Guard

Keeps a **permanent copy of your own Hackatime heartbeats on your computer** and shows them in a
dashboard that looks and calculates like Hackatime's: totals, projects, languages, editors, coding
rhythm, a 24-hour day view, lines per 10 minutes, and a check of your copy against Hackatime's server.
No account, no cloud, nothing to install except the app itself.

---------------------------------------------------------------------------

## For users

### macOS
1. Open `HackatimeGuard.dmg`. A window shows the app and an Applications folder with an arrow: **drag the app onto Applications**, then eject the disk.
2. Open it from Applications. The first time, macOS may say it can't verify the developer
   (the app is not notarised): System Settings > Privacy & Security > scroll down > **Open Anyway**
   (older macOS: right-click the app > **Open**). You only do this once.
3. Your browser opens the dashboard. Follow the **Setup** card (below).

### Windows
1. Run `HackatimeGuard-Setup.exe`. It installs for your user (no admin password), adds a Start Menu entry and an uninstaller, and can start Guard when you sign in.
2. If Windows SmartScreen says "Windows protected your PC" (the app is not code-signed):
   click **More info** > **Run anyway**. Some antivirus tools also flag unsigned one-file apps;
   if yours does, use "allow" or build it yourself from the source (below).
3. Your browser opens the dashboard. Follow the **Setup** card.

Uninstall: Windows Settings > Apps > Hackatime Guard. The uninstaller first restores your original Hackatime setting.
On a Mac, turn copying **off** in the Setup card *before* dragging the app to the Trash, or your editor keeps pointing at a program that is gone.

### The Setup card (everything is a button; no Terminal)
1. **Copy heartbeats as they happen** > *Turn on*. Needs the Hackatime plugin already installed for
   your editor (so `~/.wakatime.cfg` exists). Guard only changes the `api_url` line, backs the file up,
   and *Turn off* restores it.
2. **Import your previous heartbeats**: on the Hackatime website open Settings > Imports & Exports,
   download your heartbeats export (a `.zip` or `.json`), then choose it here (or drop it on the row).
   Import as many exports as you like; duplicates are ignored.
3. **Start automatically at login**: so copying never stops after a restart.

### Good to know
- Your data lives in `~/.hackatime-guard/heartbeats.db` (Windows: `C:\Users\you\.hackatime-guard`),
  with the last 7 daily backups next to it. Closing the tab, quitting or restarting never deletes it.
- Opening the app again just reopens the dashboard. **Quit** is in the Setup card.
- While Guard is *not* running and copying is ON, your editor keeps heartbeats in its own queue and
  Guard picks them up when it starts again. Turn copying OFF to uninstall cleanly.
- Every 5 minutes Guard pulls your heartbeats from Hackatime with your API key (read from
  `~/.wakatime.cfg`, kept in memory, never saved) and matches them against its own copy.
- Guard only talks to `127.0.0.1` and to Hackatime. Other websites cannot control it
  (state-changing requests need a custom header and a local Host name).
- This app shows your data; it makes no judgements and has no flags or warnings.

---------------------------------------------------------------------------

## For whoever builds the installers

The `.dmg` and `.exe` can only be built on a Mac and on Windows respectively (PyInstaller does not
cross-compile). Two ways:

**A. GitHub builds both for you (easiest)**
1. Create a GitHub repository and upload everything in this folder, including the hidden `.github` folder.
2. Open the **Actions** tab > **Build installers** > **Run workflow**.
   (Or push a tag such as `v2.1.0`: the workflow then attaches both files to a Release.)
3. Download `HackatimeGuard.dmg` and `HackatimeGuard.exe` from the run's artifacts.

**B. On your own machine**
- Mac: `./build_macos.sh` produces `dist/HackatimeGuard.dmg`.
- Windows: `build_windows.bat` produces `dist\HackatimeGuard.exe`.

**No installer at all** (people who already have Python 3): double-click `run_mac.command`
(first run `chmod +x run_mac.command` if macOS refuses) or `run_windows.bat`; or `python3 guard.py`.

Notes
- The macOS build from GitHub's `macos-latest` runs on Apple-silicon Macs. For Intel Macs build on an
  Intel Mac or with a universal2 Python.
- Removing the "unknown developer" warnings needs an Apple Developer ID + notarisation (paid) and a
  Windows code-signing certificate (paid). Not included.
- Files: `guard.py` (all logic, standard library only), `dashboard.html` (the UI),
  `assets/` (icons), `build_*`, `.github/workflows/build.yml`.
- Verified here: a frozen Linux build with the same PyInstaller options starts with no arguments,
  serves the bundled dashboard, logs to a file, reopens instead of starting twice, and quits from the
  dashboard. The macOS/Windows builds themselves have not been run here.
