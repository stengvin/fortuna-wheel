# Fortuna Wheel

A native wheel-of-choice application built with Python and Tkinter.

## Features

- Enter options one per line, remove duplicates, and restore picked options.
- Spin a smoothly animated wheel with colored sectors.
- Optionally remove the selected option after each spin.
- Use standard editing shortcuts: Ctrl+X, Ctrl+C, Ctrl+V, Ctrl+A, Ctrl+Z, and Ctrl+Y.
- Restore your option list and preferences between launches from `%APPDATA%\FortunaWheel\list.json`.

## Build the Windows executable

Requires Python with Tkinter and Pillow. Open PowerShell in the project directory and run:

```powershell
python -m pip install --upgrade pillow pyinstaller
.\build.ps1
```

The executable will be created in the `dist` directory.
