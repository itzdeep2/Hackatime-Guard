
<div align="center">

  <img src="hackatime-guard-app/assets/icon.png" width="130" alt="Hackatime Guard">

  # Hackatime Guard

  **Your coding time. Your data. Your backup.**

  A local companion for Hackatime that keeps a copy of your coding activity on your computer.

  [Download](https://github.com/itzdeep2/Hackatime-Guard/releases) · [Hackatime](https://hackatime.hackclub.com/) · [Report a Bug](https://github.com/itzdeep2/Hackatime-Guard/issues)

  ![Python](https://img.shields.io/badge/Python-3776AB?style=flat-square&logo=python&logoColor=white)
  ![SQLite](https://img.shields.io/badge/SQLite-003B57?style=flat-square&logo=sqlite&logoColor=white)
  ![macOS](https://img.shields.io/badge/macOS-000000?style=flat-square&logo=apple&logoColor=white)
  ![Windows](https://img.shields.io/badge/Windows-0078D4?style=flat-square)
  ![Hack Club](https://img.shields.io/badge/Hack_Club-EC3750?style=flat-square)

  <img src="https://assets.hackclub.com/flag-standalone.svg" width="100" alt="Hack Club Flag">

</div>

## What's Hackatime Guard?

Hackatime Guard is a little desktop app I built for people who use Hackatime.

It keeps a local copy of your own heartbeats while forwarding your coding activity to Hackatime as usual. You can view your coding stats, compare your local records with Hackatime and import your previous heartbeats.

The idea is simple: your coding history should also have a place on your own computer.

No additional account, subscription or cloud storage required.

## Features

- Local heartbeat backups
- Automatic syncing with Hackatime every 5 minutes
- Daily database backups
- Project-wise coding statistics
- Language and editor statistics
- 24-hour coding activity timeline
- Lines written per 10 minutes
- Import previous heartbeat exports
- Automatic duplicate detection
- Start automatically at login
- Built-in browser dashboard
- macOS and Windows build support

## Download

| Platform | Download |
|---|---|
| macOS | [Download DMG](https://github.com/itzdeep2/Hackatime-Guard/releases/latest/download/HackatimeGuard.dmg) |
| Windows | Build from source |

The macOS app is currently available under Releases. Windows build scripts are included in the repository.

The installers are not officially code-signed or notarised. Review the source and verify downloads before installing.

## Getting started

1. Install and open Hackatime Guard.
2. Make sure Hackatime is already configured in your editor.
3. Open the Setup section in the dashboard.
4. Turn on heartbeat copying.
5. Import your previous heartbeats if needed.
6. Start coding!

Your dashboard will be available at:

http://127.0.0.1:8787/_guard/

## How it works

```text
Your Code Editor
       |
   WakaTime CLI
       |
 Hackatime Guard
       |
       +----> Local SQLite Database
       |
       +----> Hackatime Server
```

Guard keeps a local copy of your heartbeats before forwarding them to Hackatime.

It also periodically compares its local records with Hackatime's server.

## Your data

Your heartbeat database is stored at:

```
~/.hackatime-guard/heartbeats.db
```

The last seven daily backups are stored locally alongside your database.

Hackatime Guard reads your existing Hackatime API key when needed without saving a separate copy of it.

There is no additional cloud database or analytics service.

## Run from source

Requirements: Python 3.9 or newer.

```bash
git clone https://github.com/itzdeep2/Hackatime-Guard.git
cd Hackatime-Guard/hackatime-guard-app
python3 guard.py
```

The dashboard should automatically open in your browser.

## Build your own installer

### macOS

```bash
chmod +x build_macos.sh
./build_macos.sh
```

### Windows

```bat
build_windows.bat
```

Inno Setup is required to generate the Windows installer.

For more information, check out the [build guide](hackatime-guard-app/BUILD.md).

## Uninstalling

Before uninstalling, turn off heartbeat copying from the Setup section.

This restores your original Hackatime API configuration so your editor can continue communicating directly with Hackatime.

## Tech stack

- Python
- SQLite
- HTML, CSS and JavaScript
- Hackatime API
- PyInstaller
- Inno Setup

## Contributing

Found a bug or have an idea for a feature?

Feel free to open an issue or submit a pull request. Contributions are always welcome!

## Disclaimer

Hackatime Guard is an independent community project, not an official Hack Club product.

It is designed to back up genuine coding activity, not generate or modify coding time.

---

<div align="center">

  <a href="https://hackclub.com">
    <img src="https://assets.hackclub.com/icon-rounded.svg" width="60" alt="Hack Club">
  </a>

  **Made by a hacker, for hackers. ❤️**

  Built with love for the Hack Club community.

  [GitHub](https://github.com/itzdeep2) · [Hack Club](https://hackclub.com)

</div>
