# YouTube Audio–Subtitle Extractor for ASR Dataset Creation

A desktop GUI application that extracts fixed-length audio segments and aligned subtitles from YouTube videos for Automatic Speech Recognition (ASR) dataset creation.

## Features

- Extract audio and subtitles from YouTube videos
- Support for single videos and playlists
- Automatic subtitle language detection (manual and auto-generated)
- Fixed-length audio-text segmentation (default: 30 seconds)
- Subtitle validation and quality checking
- Dataset-ready output format with metadata CSV
- Simple GUI for non-technical users

## Requirements

- Python 3.9 or higher
- FFmpeg (must be installed and available in PATH)

### Installing FFmpeg

**Linux (Ubuntu/Debian):**
```bash
sudo apt-get update
sudo apt-get install ffmpeg python3-tk
```
Note: `python3-tk` is required for the GUI interface.

**Windows:**
Download from [FFmpeg official website](https://ffmpeg.org/download.html) and add to PATH.

**macOS:**
```bash
brew install ffmpeg
```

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
4. Click "Process" to start extraction
5. Monitor progress in the status log
6. Output files will be saved in the `output/` directory

### Output Structure

```
output/
├── audio/
│   ├── {video_id}_000.wav
│   ├── {video_id}_001.wav
│   └── ...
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
