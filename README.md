# YouTube Audio–Subtitle Extractor for ASR Dataset Creation

A desktop GUI application that extracts fixed-length audio segments and aligned subtitles from YouTube videos for Automatic Speech Recognition (ASR) dataset creation.

## Features

- Extract audio and subtitles from YouTube videos
- VAD-based speech segmentation (2–30s)
- Whisper.cpp ASR transcription (Banglish-friendly)
- Support for single videos and playlists
- Automatic subtitle language detection (manual and auto-generated)
- Fixed-length audio-text segmentation (default: 30 seconds) or VAD-based segmentation
- Subtitle validation and quality checking
- Dataset-ready output format with metadata CSV
- Simple GUI for non-technical users

## Requirements

- Python 3.9 or higher
- FFmpeg (must be installed and available in PATH)
- Whisper.cpp binary + model file (for ASR mode)

### Installing FFmpeg

**Linux (Ubuntu/Debian):**
```bash
sudo apt-get update
sudo apt-get install ffmpeg python3-tk
```
Note: `python3-tk` is required for the GUI interface.

### Whisper.cpp Setup (ASR Mode)

Below is a clean, CPU-only, no-GPU way to install whisper.cpp on Linux (Ubuntu/Debian).
Windows/macOS differences are noted after the steps.

#### 1) Prerequisites

```bash
sudo apt update
sudo apt install -y git build-essential cmake ffmpeg
```

Check versions:
```bash
gcc --version
cmake --version
ffmpeg -version
```

#### 2) Clone whisper.cpp
```bash
git clone https://github.com/ggerganov/whisper.cpp.git
cd whisper.cpp
```

#### 3) Build whisper.cpp (CPU only)
Recommended: CMake build (enables optimizations automatically).

```bash
mkdir build
cd build
cmake ..
cmake --build . --config Release
```

After build, binaries will be in:
```
./bin/
```

Main binary:
```
./bin/whisper
```

#### 4) Download a model (IMPORTANT)
Models are not included. From the project root:

```bash
bash ./models/download-ggml-model.sh small
```

Available models:
- tiny (fastest, lowest accuracy)
- base
- small (recommended)
- medium
- large (slow on CPU)

Model will be saved as:
```
models/ggml-small.bin
```

#### Windows/macOS notes
- Windows: download a prebuilt whisper.cpp binary or build with CMake; ensure `whisper.exe` is in PATH.
- macOS: build with CMake and ensure the `whisper` binary is in PATH.

#### Use in this app
Provide the full path to the `whisper` binary and the model file in the GUI:
- Whisper.cpp Binary: `.../whisper.cpp/build/bin/whisper`
- Whisper.cpp Model Path: `.../whisper.cpp/models/ggml-small.bin`

**Windows:**
Download from [FFmpeg official website](https://ffmpeg.org/download.html) and add to PATH.

**macOS:**
```bash
brew install ffmpeg
```

### Windows Setup (Full)

This app requires Python, FFmpeg, and whisper.cpp (for ASR mode). Follow these steps on Windows.

#### 1) Install Python
- Download Python 3.9+ from https://www.python.org/downloads/
- During install, check **“Add Python to PATH”**

Verify:
```powershell
python --version
pip --version
```

#### 2) Install FFmpeg
- Download from https://ffmpeg.org/download.html (or gyan.dev builds)
- Extract to a folder, e.g. `C:\ffmpeg`
- Add `C:\ffmpeg\bin` to PATH

Verify:
```powershell
ffmpeg -version
```

#### 3) Install whisper.cpp (CPU-only)
Recommended: use CMake build (no GPU required).

**Prerequisites (MSVC + CMake):**
- Install Visual Studio Build Tools: https://visualstudio.microsoft.com/downloads/
  - Select **Desktop development with C++**
- Install CMake: https://cmake.org/download/

**Build whisper.cpp:**
```powershell
git clone https://github.com/ggerganov/whisper.cpp.git
cd whisper.cpp
mkdir build
cd build
cmake ..
cmake --build . --config Release
```

After build, binaries will be in:
```
build\bin\Release\
```

Main binary:
```
build\bin\Release\whisper.exe
```

#### 4) Download a model
From the whisper.cpp repo root:
```powershell
.\models\download-ggml-model.sh small
```

Model will be saved as:
```
models\ggml-small.bin
```

#### 5) Set PATH (optional)
Add the whisper binary folder to PATH:
```
<whisper.cpp>\build\bin\Release
```

Verify:
```powershell
whisper.exe -h
```

#### 6) Install this app
```powershell
cd <your-project>\video2audio-sub
python -m venv venv
.\venv\Scripts\activate
pip install --upgrade pip
pip install -e .
```

#### 7) Run the GUI
```powershell
python -m video2audio_sub.main
```

#### 8) Fill GUI settings
- Whisper.cpp Binary: `whisper.exe` or full path
- Whisper.cpp Model Path: full path to `ggml-small.bin`
- Cookies File (yt-dlp): optional path to cookies.txt if YouTube blocks downloads
- Impersonate (yt-dlp): set to `chrome` if downloads fail
- JS Runtime (yt-dlp): set to `node` if YouTube serves JS challenges

## Installation

### Quick Setup (Recommended)

1. Clone or download this repository:
```bash
git clone <repository-url>
cd video2audio-sub
```

2. Run the automated setup script:
```bash
chmod +x setup_local.sh
./setup_local.sh
```

This will:
- Check Python and FFmpeg
- Create a virtual environment
- Install all dependencies

3. Run the application:
```bash
./run_local.sh
```

### Manual Installation

1. Install FFmpeg:
```bash
sudo apt update
sudo apt install ffmpeg  # Ubuntu/Debian
```

2. Create virtual environment (recommended):
```bash
python3 -m venv venv
source venv/bin/activate
```

3. Install dependencies:
```bash
pip install --upgrade pip
pip install -e .
```

Or install dependencies directly:
```bash
pip install -r requirements.txt
pip install -e .
```

## Usage

### GUI Application

Run the GUI application:
```bash
python -m video2audio_sub.main
```

Or if installed as a package:
```bash
video2audio-sub
```

### GUI Workflow

1. Paste one or more YouTube URLs (one per line) in the URL field
2. Optionally select a subtitle language (defaults to first available)
3. Set segment length (default: 30 seconds)
4. Enable ASR or subtitles (or both)
5. Provide Whisper.cpp model path (ASR mode)
6. Click "Process" to start extraction
5. Monitor progress in the status log
6. Output files will be saved in the `output/` directory

### Output Structure

```
output/
├── audio/
│   ├── {video_id}_000.wav
│   ├── {video_id}_001.wav
│   └── ...
├── raw/
│   ├── {video_id}.wav
├── text/
│   ├── {video_id}_000.txt
│   ├── {video_id}_001.txt
│   └── ...
└── metadata.csv
```

The `metadata.csv` file contains:
- `video_id`: YouTube video ID
- `segment_index`: Segment index (000, 001, ...)
- `audio_file`: Audio filename
- `text_file`: Text filename
- `duration`: Segment duration in seconds

## Supported Formats

- **Video Sources**: YouTube videos and playlists
- **Audio Output**: WAV format, 16 kHz sample rate, mono
- **Subtitle Formats**: SRT and VTT (auto-detected)

## Limitations

- Requires FFmpeg to be installed separately
- Subtitle availability depends on YouTube video
- Processing is done sequentially (one video at a time)

## Legal Notice

This tool does not bypass DRM or redistribute content. Users are responsible for:
- Ensuring they have the right to download and process content
- Complying with YouTube's Terms of Service
- Respecting copyright and content licensing

## License

MIT License - See LICENSE file for details

## Contributing

Contributions are welcome! Please feel free to submit issues or pull requests.
