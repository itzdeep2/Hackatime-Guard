# How to build the installers (step by step)

You get two files: **HackatimeGuard.dmg** (Mac, drag-and-drop) and **HackatimeGuard-Setup.exe** (Windows installer).
A Mac can only build the Mac one and Windows only the Windows one, so the easy way is to let GitHub build both.

## Option A: GitHub builds both for you (recommended, no Windows PC needed)

1. Make a free account at github.com, click **New repository**, name it `hackatime-guard`, keep it **Public**, create it.
2. In Terminal, go into the project folder and push it (replace `itzdeep2` with your GitHub name):
   ```
   cd path/to/hackatime-guard-app
   git init
   git add -A
   git commit -m "Hackatime Guard"
   git branch -M main
   git remote add origin https://github.com/itzdeep2/hackatime-guard.git
   git push -u origin main
   ```
   (Use `git add -A` rather than dragging files in the browser: the hidden `.github` folder must be included.)
3. Open the repo > **Actions** tab > **Build installers** > **Run workflow**. Wait about 5 minutes for the green tick.
   Open the run and download the two files under **Artifacts**.
4. To publish a proper download page, make a release: in Terminal run
   ```
   git tag v2.1.0
   git push origin v2.1.0
   ```
   GitHub then builds again and attaches both files to **Releases**. The website's download buttons point at
   `releases/latest/download/HackatimeGuard.dmg` and `.../HackatimeGuard-Setup.exe`, so they work as soon as a release exists
   (and the `REPO` line in the website's `index.html` matches your repo).
   If the release step fails with a permissions error: repo **Settings > Actions > General > Workflow permissions > Read and write**.

## Option B: build on your own computer

**Mac (builds the .dmg):** needs Python 3 (python.org or `xcode-select --install`).
```
cd path/to/hackatime-guard-app
chmod +x build_macos.sh
./build_macos.sh
```
Result: `dist/HackatimeGuard.dmg`. Double-click it to see the drag-to-Applications window.

**Windows (builds the installer):** install Python 3 from python.org (tick "Add to PATH") and Inno Setup from jrsoftware.org/isdl.php, then:
```
cd path\to\hackatime-guard-app
build_windows.bat
```
Result: `dist\HackatimeGuard-Setup.exe` (and the plain `dist\HackatimeGuard.exe`).

## If something fails
- Read the last 20 lines of the output; send them to me and I will fix the script.
- Mac "permission denied": run `chmod +x build_macos.sh`.
- Windows `py` not found: reinstall Python and tick "Add to PATH".
- The DMG window layout is set by `dmg_settings.py`; the arrow picture is `assets/dmg-background.png`.
- The Windows installer is described in `installer.iss` (install folder, shortcuts, uninstall cleanup).
