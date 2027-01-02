# Kinect VMD Polish

Announcement: My first MMD music video is out now: Miku X Breaking Bad — https://youtu.be/N4g-5efodkQ

Clean up a Kinect-captured MikuMikuDance motion (.vmd) file.
Built for Kinect motion capture, works on any .vmd.
(Formerly VMD Fixer; renamed in v1.63.0.)

- Easy mode for beginners: Open, Auto (all), Save — advanced sliders,
  cuts, presets, and menus hidden; remembered between launches
- Trim the frozen start and the walk back to the PC (Start / End frame)
- Cut out sections, with undo/redo
- Foot lift and floor level, so feet stop tiptoeing and heels stay out
  of the floor
- Dynamic foot-lock: planted feet settle sole-flat onto the floor,
  using the model's sole geometry, foot pitch, and leg reach read
  from the .pmx; if the captured body sits too high for the model's
  legs to reach the floor, the whole body drops by the deficit
- Barefoot toggle: measures the sole with the model's
  shoes-off/barefoot morph applied (enable the same morph in MMD),
  so bare feet plant at the right level; estimated when the model
  has no such morph. Only turn it on if the model does NOT already
  fix its own height when barefoot in MMD — if it has a built-in
  height-correction morph and you use it, leave Barefoot off or
  the correction applies twice (the program says which morphs it
  counted when it finds them;
  the popup has a Don't-show-again checkbox, resettable in
  Settings > Reset popup preferences)
- Center lift and stabilize, smoothing for capture jitter, spike repair
  for one-frame glitches, keyframe thinning (smart mode keeps peaks)
- Mirror left-right, speed change, loop fade, linear interpolation,
  append motions (morphs/camera kept), motion stats
- Graph with foot contact markers; Ctrl+click sets cut frames
- Auto suggestions for End frame, foot lift, floor level, center lift,
  smoothing, and thinning — always shown for editing before they apply;
  Auto never changes Start frame. Selectable Auto algorithm:
  Classic (original heuristics), Precise (planted-frame foot lift,
  measured thinning error), Gentle (conservative caps)
- Menu bar (File / Edit / Presets / Tools / Options / Help), English/Japanese UI, recent
  motions and models, named presets with export/import, batch cleaning,
  and a settings note saved next to each output (optional: Settings /
  Options > Write settings note, or `--no-settings-note` on the CLI)
- Command-line mode: `--stats`, `--cuts`, `--preset`, `--model-name`,
  `--despike`, `--smart-thin`, `--barefoot`, `--no-settings-note`,
  `--selftest`, `--version`
- Originals are never overwritten by default (`<name>_fixed.vmd`, or `<name>_fixed_<Model>.vmd` when a model is loaded);
  saves are atomic and verified before replacing

## Versions

- **Portable**: `kinect-vmd-polish.py` — one Python file.
  Run: `python kinect-vmd-polish.py`
- **Windows installer**: `Kinect-VMD-Polish-Setup-x.y.z.exe`
- **Windows portable**: `Kinect-VMD-Polish.exe`
- **Debian/Ubuntu/Mint**: `kinect-vmd-polish_x.y.z_all.deb` (tested only in a Debian VM: package extracts, selftest passes, GUI launches. Not yet run on a real Linux desktop; reports welcome)
  (`sudo apt install ./kinect-vmd-polish_x.y.z_all.deb`)

## Install from the command line

### Linux (Debian/Ubuntu/Mint)
Download the `.deb` from the latest release, then:

```sh
sudo apt install ./kinect-vmd-polish_*_all.deb
kinect-vmd-polish
```

Or run the raw script (needs Python 3.9+ and Tkinter):

```sh
sudo apt install python3 python3-tk
python3 kinect-vmd-polish.py
```

### Windows
Download `Kinect-VMD-Polish-Setup-x.y.z.exe` from the latest release
and run it, or use the portable `Kinect-VMD-Polish.exe` directly.
From PowerShell, in your Downloads folder:

```powershell
.\Kinect-VMD-Polish-Setup-*.exe
```

Or run the raw script (Python from python.org includes Tkinter):

```powershell
py kinect-vmd-polish.py
```

Drag-and-drop is Windows-only for now; on Linux use File > Open
motion / Open model and File > Batch clean folder.

## Dependencies

- **Windows installer / portable exe**: none. Python and Tk are
  bundled inside with PyInstaller. Windows 10/11, 64-bit.
- **.deb**: `python3 (>= 3.9)` and `python3-tk`, pulled in
  automatically by apt.
- **Raw script**: Python 3.9+ with Tkinter
  (Windows: included with python.org Python;
  Debian/Ubuntu/Mint: `sudo apt install python3-tk`).
- No other libraries. Everything else is the Python standard library.

## Version numbers

- Three-part versions (`1.71.1`) are stable releases.
- Four-part versions with three dots (`1.70.5.1`) are unstable/test
  releases.
- A letter suffix (`1.71.2a`) means an automated release: built and
  published by an automated run without Ryan10123 reviewing it first.
  Bugs in letter-suffix releases are the AI's fault; Ryan10123 reviews
  and fixes in the morning.

## Settings

Settings (defaults, presets, Easy mode, recents, language) are saved
per user: `%APPDATA%\Kinect VMD Polish\settings.json` on Windows,
`~/.config/kinect-vmd-polish/settings.json` on Linux. Older versions
used `%APPDATA%\VMD Fixer\settings.json` (before the rename) and
`~/.fix-vmd.json` (before that); on first run the newest of those is
copied to the new location and left in place as a backup.

## Changelog

See `CHANGELOG.md` in this kit (full history in the source folder's `versions/CHANGELOG.md`) for the full history,
including the test evidence for each version.

## Building the Windows installer

Double-click `build.bat`. It runs the selftest, builds
`dist\Kinect VMD Polish.exe` with PyInstaller (icon included),
then builds the installer with Inno Setup 6 if it is installed
(https://jrsoftware.org/isinfo.php); if Inno Setup is missing it
says so and leaves you the exe. Needs Python with the `py`
launcher. Or push a `v*` tag on GitHub and the workflow builds
both.

Icon: Lucide "footprints" (ISC License, https://lucide.dev);
license text in `LICENSE-icon.txt`.

## AI disclosure

This tool is vibecoded: built with AI assistance (Muse by Meta wrote much of
the code), directed, tested, and shaped by Ryan10123 against real
Kinect captures. Design decisions, algorithm behavior, and what
shipped were his calls. It's free either way; the disclosure is
there so you know what you're downloading.
