#!/bin/bash
# Local testing setup script for video2audio-sub

set -e

echo "========================================="
echo "Video2Audio-Sub Local Testing Setup"
echo "========================================="
echo ""

# Check Python version
echo "1. Checking Python version..."
python3 --version
PYTHON_VERSION=$(python3 -c 'import sys; print(".".join(map(str, sys.version_info[:2])))')
REQUIRED_VERSION="3.9"

if [ "$(printf '%s\n' "$REQUIRED_VERSION" "$PYTHON_VERSION" | sort -V | head -n1)" != "$REQUIRED_VERSION" ]; then
    echo "ERROR: Python 3.9 or higher is required. Found: $PYTHON_VERSION"
    exit 1
fi
echo "✓ Python version OK"
echo ""

# Check FFmpeg
echo "2. Checking FFmpeg installation..."
if command -v ffmpeg &> /dev/null; then
    echo "✓ FFmpeg is installed:"
    ffmpeg -version | head -n 1
else
    echo "⚠ FFmpeg is NOT installed"
    echo "  Please install FFmpeg:"
    echo "    sudo apt update && sudo apt install ffmpeg"
    echo ""
    read -p "Do you want to install FFmpeg now? (y/n) " -n 1 -r
    echo
    if [[ $REPLY =~ ^[Yy]$ ]]; then
        sudo apt update && sudo apt install -y ffmpeg
        echo "✓ FFmpeg installed"
    else
        echo "⚠ Please install FFmpeg before running the application"
        exit 1
    fi
fi
echo ""

# Check tkinter (required for GUI)
echo "2a. Checking tkinter (GUI library)..."
if python3 -c "import tkinter" 2>/dev/null; then
    echo "✓ tkinter is available"
else
    echo "⚠ tkinter is NOT installed (required for GUI)"
    echo "  Please install python3-tk:"
    echo "    sudo apt install python3-tk"
    echo ""
    read -p "Do you want to install python3-tk now? (y/n) " -n 1 -r
    echo
    if [[ $REPLY =~ ^[Yy]$ ]]; then
        sudo apt install -y python3-tk
        echo "✓ python3-tk installed"
    else
        echo "⚠ Please install python3-tk before running the application"
        echo "   Run: sudo apt install python3-tk"
        exit 1
    fi
fi
echo ""

# Create virtual environment (optional but recommended)
echo "3. Setting up Python environment..."
if [ ! -d "venv" ]; then
    echo "Creating virtual environment..."
    python3 -m venv venv
    echo "✓ Virtual environment created"
else
    echo "✓ Virtual environment already exists"
fi

echo "Activating virtual environment..."
source venv/bin/activate
echo "✓ Virtual environment activated"
echo ""

# Install dependencies
echo "4. Installing dependencies..."
pip install --upgrade pip
pip install -e .
echo "✓ Dependencies installed"
echo ""

# Verify installation
echo "5. Verifying installation..."
python3 -c "import yt_dlp; import pysrt; import webvtt; import tkinter; print('✓ All dependencies imported successfully')"
echo ""

echo "========================================="
echo "Setup Complete!"
echo "========================================="
echo ""
echo "To run the application:"
echo "  1. Activate virtual environment: source venv/bin/activate"
echo "  2. Run: python -m video2audio_sub.main"
echo "     OR: video2audio-sub"
echo ""
echo "To deactivate virtual environment: deactivate"
echo ""
