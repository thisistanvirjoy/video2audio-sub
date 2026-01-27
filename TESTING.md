# Local Testing Guide

This guide will help you test the video2audio-sub application locally before creating Windows .exe and Ubuntu .deb packages.

## Prerequisites

1. **Python 3.9+** - Already installed ✓
2. **FFmpeg** - Required for audio processing
3. **python3-tk** - Required for GUI (Tkinter)
4. **Whisper.cpp binary + model** - Required for ASR mode

## Quick Start

### Option 1: Automated Setup (Recommended)

Run the setup script:

```bash
chmod +x setup_local.sh
./setup_local.sh
```

This script will:
- Check Python version
- Install FFmpeg if needed
- Create a virtual environment
- Install all dependencies
- Verify the installation

### Option 2: Manual Setup

1. **Install system dependencies:**
   ```bash
   sudo apt update
   sudo apt install ffmpeg python3-tk
   ```
   - `ffmpeg` - Required for audio processing
   - `python3-tk` - Required for GUI (Tkinter)
2. **Install whisper.cpp and model (ASR mode):**
   - Build or install whisper.cpp binary
   - Download a model (e.g., `ggml-base.bin`)
   - Provide model path in the GUI

2. **Create virtual environment (recommended):**
   ```bash
   python3 -m venv venv
   source venv/bin/activate
   ```

3. **Install dependencies:**
   ```bash
   pip install --upgrade pip
   pip install -e .
   ```
   
   Or using requirements.txt:
   ```bash
   pip install -r requirements.txt
   pip install -e .
   ```

## Running the Application

### Method 1: Using Python Module
```bash
# Make sure virtual environment is activated
source venv/bin/activate

# Run the application
python -m video2audio_sub.main
```

### Method 2: Using Entry Point (after installation)
```bash
# Make sure virtual environment is activated
source venv/bin/activate

# Run using the entry point
video2audio-sub
```

## Testing the Application

1. **Start the GUI:**
   - Run one of the commands above
   - A window should open with the title "YouTube Audio-Subtitle Extractor"

2. **Test with a YouTube video:**
   - Paste a YouTube URL (e.g., `https://www.youtube.com/watch?v=dQw4w9WgXcQ`)
   - Enable ASR or subtitles (or both)
   - Provide Whisper.cpp model path (ASR mode)
   - Set segment length (default: 30 seconds)
   - Click "Process"
   - Monitor the status log

3. **Check output:**
   - After processing, check the `output/` directory
   - You should see:
    - `audio/` folder with .wav files
    - `raw/` folder with raw full-length audio
    - `text/` folder with .txt files
    - `metadata.csv` file

## Troubleshooting

### FFmpeg not found
- Make sure FFmpeg is installed: `ffmpeg -version`
- If not installed: `sudo apt install ffmpeg`

### ModuleNotFoundError: No module named 'tkinter'
- Install python3-tk: `sudo apt install python3-tk`
- This is a system package, not installable via pip

### Import errors
- Make sure virtual environment is activated
- Reinstall dependencies: `pip install -e .`

### Whisper.cpp not found
- Ensure `whisper` binary is in PATH, or specify full path in GUI
- Ensure model file exists and path is correct

### No subtitles available
- Some YouTube videos don't have subtitles
- Try a different video or enable auto-generated captions

### Permission errors
- Make sure you have write permissions in the project directory
- Check that output directory can be created

## Next Steps

Once local testing is successful:
1. Package for Windows (.exe) using PyInstaller or similar
2. Package for Ubuntu (.deb) using debuild or similar
3. Create installation packages

## Development Notes

- Temporary files are stored in `/tmp/video2audio_sub_*`
- Output files are stored in `output/` directory relative to where you run the application
- The application uses Tkinter for GUI (included with Python)
