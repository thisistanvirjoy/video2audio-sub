# Fix: ModuleNotFoundError: No module named 'tkinter'

## Problem
When running the application, you may see:
```
ModuleNotFoundError: No module named 'tkinter'
```

## Solution

On Ubuntu/Debian systems, tkinter is provided by a separate system package called `python3-tk`.

Install it with:
```bash
sudo apt install python3-tk
```

## Why?
- Tkinter is part of Python's standard library, but on Linux it requires system packages
- It cannot be installed via pip - it must be installed as a system package
- The GUI application requires tkinter to function

## Verification

After installing, verify it works:
```bash
python3 -c "import tkinter; print('tkinter is available')"
```

If it prints "tkinter is available", you're good to go!

## Full Setup Command

To install all required system dependencies at once:
```bash
sudo apt update
sudo apt install ffmpeg python3-tk
```
