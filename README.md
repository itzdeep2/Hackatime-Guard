
<div align="center">

  <img src="hackatime-guard-app/assets/icon.png" width="130" alt="Hackatime Guard">

  # Hackatime Guard

  **Your coding time. Your data. Your backup.**

  A local companion for Hackatime that keeps a copy of your coding activity on your computer.

  Website: (https://itzdeep2.github.io/Hackatime-Guard/)

  [Download](https://github.com/itzdeep2/Hackatime-Guard/releases/latest) · [Hackatime](https://hackatime.hackclub.com/) · [Contact](https://hackclub.slack.com/team/U0A2SSMH456) · [Report a Bug](https://github.com/itzdeep2/Hackatime-Guard/issues)

  ![Python](https://img.shields.io/badge/Python-3776AB?style=flat-square&logo=python&logoColor=white)
  ![SQLite](https://img.shields.io/badge/SQLite-003B57?style=flat-square&logo=sqlite&logoColor=white)
  ![macOS](https://img.shields.io/badge/macOS-000000?style=flat-square&logo=apple&logoColor=white)
  ![Windows](https://img.shields.io/badge/Windows-0078D4?style=flat-square)
  ![Hack Club](https://img.shields.io/badge/Hack_Club-EC3750?style=flat-square)
  ![Downloads](https://img.shields.io/github/downloads/itzdeep2/Hackatime-Guard/total?style=flat-square)
  ![Release](https://img.shields.io/github/v/release/itzdeep2/Hackatime-Guard?style=flat-square)
  [![License: MIT](https://img.shields.io/badge/License-MIT-yellow.svg?style=flat-square)](LICENSE)
  ![Stars](https://img.shields.io/github/stars/itzdeep2/Hackatime-Guard?style=flat-square)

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

| Platform | Download | Type |
|---|---|---|
| Windows | [HackatimeGuard.exe](https://github.com/itzdeep2/Hackatime-Guard/releases/latest/download/HackatimeGuard.exe) | Portable application |
| macOS | [HackatimeGuard.dmg](https://github.com/itzdeep2/Hackatime-Guard/releases/latest/download/HackatimeGuard.dmg) | Disk image |

You don't need to install Python to run the prebuilt applications.

[View all releases](https://github.com/itzdeep2/Hackatime-Guard/releases)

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

## Installation

### Windows

1. Download `HackatimeGuard.exe`.
2. Open the downloaded application.
3. The dashboard should automatically open in your browser.
4. Follow the instructions in the Setup section.

The Windows version is portable, so there's no installer required.

### macOS

1. Download `HackatimeGuard.dmg`.
2. Open the DMG file.
3. Drag Hackatime Guard into your Applications folder.
4. Open the application and follow the setup instructions.

The applications are currently unsigned and the macOS app is not notarised. Your operating system may display a security warning. Verify your download and review the source code before running the application.

## Getting started

Make sure Hackatime is already configured in your code editor.

1. Open Hackatime Guard.
2. Open the Setup section.
3. Turn on **Copy heartbeats as they happen**.
4. Import your previous heartbeats if needed.
5. Enable **Start automatically at login** if you want Guard to start whenever you sign in.

Your local dashboard is available at:

http://127.0.0.1:8787/_guard/

## Import your previous heartbeats

Already have coding hours on Hackatime? You can import your previous heartbeats into Guard.

### Step 1: Open Hackatime

Go directly to:

[Hackatime Imports & Exports](https://hackatime.hackclub.com/my/settings/imports_exports)

Alternatively, open the Hackatime dashboard and navigate to:

**Settings → Imports & Exports**

### Step 2: Export your heartbeats

Click **Export all heartbeats**.

Hackatime will prepare your heartbeat export and send you an email when it is ready.

### Step 3: Download your export

Open the email from Hackatime and download your heartbeat export file.

### Step 4: Import into Guard

1. Open Hackatime Guard.
2. Scroll down to the Setup section.
3. Find **Import your previous heartbeats**.
4. Click **Choose export file**.
5. Select your downloaded ZIP or JSON file.

Guard will import your previous heartbeats into its local database.

You can import the same file again without creating duplicate records.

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

Guard is designed to preserve genuine coding activity, not generate artificial heartbeats or modify coding hours.

## Your data

Your heartbeat database is stored at:

```text
~/.hackatime-guard/heartbeats.db
```

The last seven daily backups are stored locally alongside your database.

Hackatime Guard reads your existing Hackatime API key when needed without saving a separate copy of it.

## Privacy policy

Hackatime Guard is designed to keep your coding history on your own computer.

- Heartbeats and coding statistics are stored locally.
- There is no additional cloud database.
- No additional account is required.
- Guard does not operate a separate analytics or advertising service.
- Your heartbeat data is forwarded to Hackatime as part of its normal operation.
- Imported heartbeat files are processed locally.
- Users can disable heartbeat copying and remove their local database.

Hackatime Guard communicates with Hackatime to forward heartbeats and synchronize coding records.

Third-party service: [Hackatime](https://hackatime.hackclub.com/)

Please do not share your API keys, private heartbeat exports or sensitive coding activity in public GitHub issues.

## Code signing policy

Hackatime Guard is currently distributed as unsigned software.

The project intends to use [SignPath Foundation](https://signpath.org/) for trusted Windows code signing, subject to approval and successful integration.

The currently published executables are not signed by SignPath Foundation.

### Project responsibilities

- Author and maintainer: [Dhritideep Pathak](https://github.com/itzdeep2)
- Code review: [itzdeep2](https://github.com/itzdeep2)
- Release approval: [itzdeep2](https://github.com/itzdeep2)

Release files are built from the project's source code. Users can inspect the source and build scripts in this repository.

## Download verification

You can verify the integrity of your downloaded files using SHA-256 checksums.

### Release V1

**Windows — HackatimeGuard.exe**

```text
3a45d63ff8d6a8809465cd62c2e9d263da8c58a2a50fb7c1643bb59a284c2d8b
```

**macOS — HackatimeGuard.dmg**

```text
da216d2d9dbedac411227bd12871d0ec75e0e13a653da1b9498979952debcc6d
```

### Verify on Windows

Open PowerShell in the folder containing the downloaded file:

```powershell
Get-FileHash -Algorithm SHA256 .\HackatimeGuard.exe
```

### Verify on macOS

Open Terminal in the folder containing the downloaded file:

```bash
shasum -a 256 HackatimeGuard.dmg
```

Compare the output with the corresponding checksum above.

These checksums apply specifically to release V1. For newer releases, use their corresponding checksums.

Checksums verify file integrity but do not replace trusted code signing.

## Run from source

Requirements: Python 3.9 or newer.

```bash
git clone https://github.com/itzdeep2/Hackatime-Guard.git
cd Hackatime-Guard/hackatime-guard-app
python guard.py
```

The dashboard should automatically open in your browser.

## Build from source

### Windows

```bat
cd hackatime-guard-app
build_windows.bat
```

The portable executable will be generated at:

```text
dist/HackatimeGuard.exe
```

Inno Setup is optional and is only required if you want to generate a Windows installer.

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

Before removing Hackatime Guard:

1. Turn off heartbeat copying from the Setup section.
2. Disable automatic startup if enabled.
3. Quit Hackatime Guard.
4. Delete the EXE on Windows or remove the application from Applications on macOS.

Turning off heartbeat copying restores your original Hackatime configuration so your editor can communicate directly with Hackatime.

Your local backups will remain on your computer unless you manually delete the `.hackatime-guard` folder.

## Tech stack

- Python
- SQLite
- HTML, CSS and JavaScript
- Hackatime API
- PyInstaller
- Inno Setup

## Need help?

Having trouble setting up Guard, importing heartbeats or running the application?

Feel free to DM me on the Hack Club Slack.

- Slack: [@itzdeep2](https://hackclub.slack.com/team/U0A2SSMH456)
- Slack member ID: `U0A2SSMH456`
- GitHub: [@itzdeep2](https://github.com/itzdeep2)
- Bug reports: [Open an issue](https://github.com/itzdeep2/Hackatime-Guard/issues/new)

## Contributing

Found a bug or have an idea for something I should add?

Feel free to open an issue or submit a pull request. Contributions are always welcome!

If you find this project useful, consider giving it a star :)

## License

This project's original source code is licensed under the [MIT License](LICENSE).

Third-party assets, trademarks and dependencies may be subject to their own licenses and terms.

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

  [GitHub](https://github.com/itzdeep2) · [Hack Club](https://hackclub.com) · [Contact on Slack](https://hackclub.slack.com/team/U0A2SSMH456)

</div>
