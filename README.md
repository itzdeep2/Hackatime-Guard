
<div align="center">

  <img src="hackatime-guard-app/assets/icon.png" width="130" alt="Hackatime Guard">

  # Hackatime Guard

  **Your coding time. Your data. Your backup.**

  A local companion for Hackatime that keeps a copy of your coding activity on your computer.

  [Download](https://github.com/itzdeep2/Hackatime-Guard/releases/latest) · [Hackatime](https://hackatime.hackclub.com/) · [Report a Bug](https://github.com/itzdeep2/Hackatime-Guard/issues)

  ![Python](https://img.shields.io/badge/Python-3776AB?style=flat-square&logo=python&logoColor=white)
  ![SQLite](https://img.shields.io/badge/SQLite-003B57?style=flat-square&logo=sqlite&logoColor=white)
  ![macOS](https://img.shields.io/badge/macOS-000000?style=flat-square&logo=apple&logoColor=white)
  ![Windows](https://img.shields.io/badge/Windows-0078D4?style=flat-square)
  ![Hack Club](https://img.shields.io/badge/Hack_Club-EC3750?style=flat-square)
  ![Downloads](https://img.shields.io/github/downloads/itzdeep2/Hackatime-Guard/total?style=flat-square)
  ![Release](https://img.shields.io/github/v/release/itzdeep2/Hackatime-Guard?style=flat-square)

  <img src="https://assets.hackclub.com/flag-standalone.svg" width="100" alt="Hack Club">

</div>

## What's Hackatime Guard?

Hackatime Guard is a little desktop app I built for people who use Hackatime.

It keeps a local copy of your heartbeats while forwarding your coding activity to Hackatime as usual. You can view your coding stats, compare your local records with Hackatime and import your previous heartbeats.

I wanted my coding history to have a backup on my own computer instead of relying entirely on a server.

No additional accounts, subscriptions or cloud storage required.

## Download

<div align="center">

  <a href="https://github.com/itzdeep2/Hackatime-Guard/releases/latest/download/HackatimeGuard.exe">
    <img src="https://img.shields.io/badge/Download_for_Windows-0078D4?style=for-the-badge&logoColor=white" alt="Download for Windows">
  </a>

  <a href="https://github.com/itzdeep2/Hackatime-Guard/releases/latest/download/HackatimeGuard.dmg">
    <img src="https://img.shields.io/badge/Download_for_macOS-000000?style=for-the-badge&logo=apple&logoColor=white" alt="Download for macOS">
  </a>

</div>

| Platform | File | Type |
|---|---|---|
| Windows | [HackatimeGuard.exe](https://github.com/itzdeep2/Hackatime-Guard/releases/latest/download/HackatimeGuard.exe) | Portable application |
| macOS | [HackatimeGuard.dmg](https://github.com/itzdeep2/Hackatime-Guard/releases/latest/download/HackatimeGuard.dmg) | Disk image |

You don't need to install Python to run either of the prebuilt applications.

[View all releases](https://github.com/itzdeep2/Hackatime-Guard/releases)

## Installation

### Windows

1. Download `HackatimeGuard.exe`.
2. Open the downloaded file.
3. The dashboard should automatically open in your browser.
4. Follow the instructions in the Setup section.

The Windows version is portable, so there's no installer required. You can keep the EXE anywhere on your computer.

### macOS

1. Download `HackatimeGuard.dmg`.
2. Open the DMG file.
3. Drag Hackatime Guard into your Applications folder.
4. Open Hackatime Guard and follow the setup instructions.

**Note:** The applications are currently unsigned and the macOS app is not notarised. Windows SmartScreen or macOS Gatekeeper may display a security warning. Review the source code and verify the download before running it.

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
- Windows and macOS support

## Getting started

1. Open Hackatime Guard.
2. Make sure Hackatime is already configured in your editor.
3. Open the Setup section in the dashboard.
4. Turn on heartbeat copying.
5. Import your previous heartbeats if needed.
6. Start coding!

Your dashboard is available locally at:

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

Hackatime Guard keeps a local copy of your heartbeats before forwarding them to Hackatime.

It also periodically compares its local records with Hackatime's server.

## Your data

Your heartbeat database is stored at:

```text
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
python guard.py
```

The dashboard should automatically open in your browser.

## Build from source

If you'd rather compile the application yourself, build scripts are included in the repository.

### Windows

```bat
cd hackatime-guard-app
build_windows.bat
```

The portable executable will be generated at:

```text
dist/HackatimeGuard.exe
```

Inno Setup is optional and is only required if you want to build a Windows installer.

### macOS

```bash
cd hackatime-guard-app
chmod +x build_macos.sh
./build_macos.sh
```

The DMG will be generated at:

```text
dist/HackatimeGuard.dmg
```

For more information, see the [build guide](hackatime-guard-app/BUILD.md).

## Uninstalling

Before removing Hackatime Guard, turn off heartbeat copying from the Setup section and disable automatic startup if enabled.

This restores your original Hackatime configuration so your editor can communicate directly with Hackatime.

Close the application before deleting the EXE on Windows or removing it from Applications on macOS.

Your local heartbeat backups will remain on your computer unless you manually delete the `.hackatime-guard` folder.

## Tech stack

- Python
- SQLite
- HTML, CSS and JavaScript
- Hackatime API
- PyInstaller
- Inno Setup

## Contributing

Found a bug or have an idea for something I should add?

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
