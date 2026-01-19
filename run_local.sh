#!/bin/bash
# Quick run script for local testing

cd "$(dirname "$0")"

# Check if virtual environment exists
if [ ! -d "venv" ]; then
    echo "Virtual environment not found. Please run setup_local.sh first."
    exit 1
fi

# Activate virtual environment
source venv/bin/activate

# Check FFmpeg
if ! command -v ffmpeg &> /dev/null; then
    echo "ERROR: FFmpeg is not installed."
    echo "Please install it with: sudo apt install ffmpeg"
    exit 1
fi

# Check tkinter
if ! python3 -c "import tkinter" 2>/dev/null; then
    echo "ERROR: tkinter is not installed (required for GUI)."
    echo "Please install it with: sudo apt install python3-tk"
    exit 1
fi

# Run the application
echo "Starting video2audio-sub..."
python -m video2audio_sub.main
