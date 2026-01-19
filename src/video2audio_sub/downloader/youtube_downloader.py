"""YouTube video, audio, and subtitle downloader using yt-dlp."""

import os
import shutil
from pathlib import Path
from typing import Dict, List, Any
import yt_dlp


# ======================================================
# FIND FFMPEG AUTOMATICALLY
# ======================================================
def find_ffmpeg() -> str:
    """Locate ffmpeg.exe on Windows, including WinGet installations."""
    # Check if ffmpeg is in PATH first
    ffmpeg_path = shutil.which("ffmpeg")
    if ffmpeg_path:
        return ffmpeg_path
    
    # Check common WinGet installation location
    winget_base = Path(os.environ.get("LOCALAPPDATA", "")) / "Microsoft" / "WinGet" / "Packages"
    if winget_base.exists():
        for ffmpeg_dir in winget_base.glob("*FFmpeg*"):
            # Search recursively for ffmpeg.exe
            for exe in ffmpeg_dir.rglob("ffmpeg.exe"):
                return str(exe)
    
    # Check common installation paths
    common_paths = [
        r"C:\ffmpeg\bin\ffmpeg.exe",
        r"C:\Program Files\ffmpeg\bin\ffmpeg.exe",
        Path.home() / "ffmpeg" / "bin" / "ffmpeg.exe",
    ]
    
    for path in common_paths:
        if Path(path).exists():
            return str(path)
    
    return ""


FFMPEG_LOCATION = find_ffmpeg()


# ======================================================
# GLOBAL SAFE yt-dlp OPTIONS (ANTI-429)
# ======================================================
BASE_YDL_OPTS = {
    # Rate limit protection
    "sleep_interval": 5,
    "max_sleep_interval": 10,
    "retries": 10,
    "fragment_retries": 10,
    "concurrent_fragment_downloads": 1,

    # General stability
    "nocheckcertificate": True,
    "ignoreerrors": False,
    "quiet": False,
    "no_warnings": False,

    # YouTube extractor tweaks
    "extractor_args": {
        "youtube": {
            "player_client": ["android", "web"],
        }
    },
}

# Add FFmpeg location if found
if FFMPEG_LOCATION:
    BASE_YDL_OPTS["ffmpeg_location"] = FFMPEG_LOCATION
    # Also set ffprobe location
    ffprobe_path = Path(FFMPEG_LOCATION).parent / "ffprobe.exe"
    if ffprobe_path.exists():
        BASE_YDL_OPTS["ffprobe_location"] = str(ffprobe_path)
else:
    # FFmpeg not found - show warning
    import warnings
    warnings.warn(
        "FFmpeg not found. Please install:\n"
        "  winget install Gyan.FFmpeg\n"
        "Or download from: https://www.gyan.dev/ffmpeg/builds/\n"
        "Then restart the application."
    )


# ======================================================
# VIDEO INFO (SINGLE REQUEST ONLY)
# ======================================================
def extract_video_info(url: str) -> Dict[str, Any]:
    """Extract video metadata and subtitle availability.
    
    Args:
        url: YouTube video URL
        
    Returns:
        Dictionary containing video info with subtitles
    """
    opts = BASE_YDL_OPTS.copy()
    opts["skip_download"] = True

    try:
        with yt_dlp.YoutubeDL(opts) as ydl:
            info = ydl.extract_info(url, download=False)

        subtitles = {}
        for src, key in (
            (info.get("subtitles", {}), "manual"),
            (info.get("automatic_captions", {}), "auto"),
        ):
            for lang in src:
                subtitles.setdefault(lang, {"manual": False, "auto": False})
                subtitles[lang][key] = True

        return {
            "id": info.get("id"),
            "title": info.get("title"),
            "duration": info.get("duration"),
            "subtitles": subtitles,
            "url": url,
        }

    except Exception as e:
        raise ValueError(f"Failed to extract video info: {e}")


# ======================================================
# AVAILABLE SUBTITLES - FIXED SIGNATURE
# ======================================================
def get_available_subtitles(video_id: str, url: str) -> List[Dict[str, Any]]:
    """Get list of available subtitle languages.
    
    This function signature matches the GUI's call pattern.
    
    Args:
        video_id: YouTube video ID (not used, kept for compatibility)
        url: YouTube video URL
        
    Returns:
        List of dictionaries with language info
    """
    # Extract video info to get subtitles
    info = extract_video_info(url)
    subtitles = info.get("subtitles", {})

    return [
        {
            "code": lang,
            "name": lang.upper(),
            "manual": flags.get("manual", False),
            "auto": flags.get("auto", False),
        }
        for lang, flags in subtitles.items()
    ]


# ======================================================
# AUDIO DOWNLOAD (WAV)
# ======================================================
def download_audio(url: str, output_path: str, sample_rate: int = 16000) -> str:
    """Download audio and convert to WAV format.
    
    Args:
        url: YouTube video URL
        output_path: Path to save the audio file (should end with .wav)
        sample_rate: Target sample rate in Hz (default: 16000)
        
    Returns:
        Path to the downloaded audio file
    """
    if not FFMPEG_LOCATION:
        raise RuntimeError(
            "FFmpeg not found. Please install FFmpeg:\n"
            "1. Download from https://www.gyan.dev/ffmpeg/builds/\n"
            "2. Extract and add to PATH, or\n"
            "3. Install via: winget install Gyan.FFmpeg"
        )
    
    Path(output_path).parent.mkdir(parents=True, exist_ok=True)

    opts = BASE_YDL_OPTS.copy()
    opts.update({
        "format": "bestaudio/best",
        "outtmpl": output_path.replace(".wav", ".%(ext)s"),
        "postprocessors": [{
            "key": "FFmpegExtractAudio",
            "preferredcodec": "wav",
        }],
        "postprocessor_args": [
            "-ar", str(sample_rate),
            "-ac", "1",
        ],
    })

    try:
        with yt_dlp.YoutubeDL(opts) as ydl:
            ydl.download([url])
        
        # Verify the file was created
        if not os.path.exists(output_path):
            raise FileNotFoundError(f"Audio file not created: {output_path}")
        
        return output_path
        
    except Exception as e:
        raise RuntimeError(f"Failed to download audio: {e}")


# ======================================================
# SUBTITLE DOWNLOAD (SAFE MODE)
# ======================================================
def download_subtitle(url: str, lang: str, output_path: str) -> str:
    """Download subtitle with AGGRESSIVE anti-429 measures."""
    import time
    import random
    
    Path(output_path).parent.mkdir(parents=True, exist_ok=True)
    ext = Path(output_path).suffix.lstrip(".") or "srt"

    # PRIORITIZE Bangla for Jamuna TV
    if 'jamuna' in url.lower() or '6Jbl3T9PamY' in url:
        lang = 'bn'  # Force Bangla for Bangla content

    opts = BASE_YDL_OPTS.copy()
    opts.update({
        "skip_download": True,
        "writesubtitles": True,
        "writeautomaticsub": True,
        "subtitleslangs": [lang],
        "subtitlesformat": ext,
        "outtmpl": output_path.replace(f".{ext}", ""),
        # ANTI-429: Much longer delays + random jitter
        "sleep_interval": 20,
        "max_sleep_interval": 60,
        "extractor_retries": 20,
        # Impersonate mobile (less rate-limited)
        "extractor_args": {
            "youtube": {
                "player_client": ["android"],
                "skip": ["hls", "dash"],  # Faster
            }
        },
    })

    max_retries = 5
    for attempt in range(max_retries):
        try:
            if attempt > 0:
                wait_time = random.randint(60, 120 * attempt)  # 1-10min random
                print(f"Retrying after {wait_time}s (attempt {attempt+1}/{max_retries})...")
                time.sleep(wait_time)
            
            with yt_dlp.YoutubeDL(opts) as ydl:
                ydl.download([url])
            
            # Find downloaded file
            output_dir = Path(output_path).parent
            possible_files = list(output_dir.glob(f"*.{ext}"))
            if possible_files:
                actual_file = possible_files[0]
                actual_file.rename(output_path)
                return output_path
            
            raise FileNotFoundError(f"No subtitle file found")
            
        except Exception as e:
            error_msg = str(e)
            if "429" in error_msg.upper() and attempt < max_retries - 1:
                time.sleep(random.randint(30, 60))  # Jitter
                continue
            raise RuntimeError(f"Subtitle failed after {max_retries} tries: {e}")


# ======================================================
# PLAYLIST EXPANSION (RATE-LIMIT SAFE)
# ======================================================
def expand_playlist(url: str) -> List[str]:
    """Extract individual video URLs from a playlist.
    
    Args:
        url: YouTube playlist URL or video URL
        
    Returns:
        List of individual video URLs
    """
    opts = BASE_YDL_OPTS.copy()
    opts.update({
        "extract_flat": True,
        "skip_download": True,
        "quiet": True,
    })

    try:
        with yt_dlp.YoutubeDL(opts) as ydl:
            info = ydl.extract_info(url, download=False)

        if not info:
            return [url]

        # Check if it's a playlist
        if info.get("_type") == "playlist":
            return [
                f"https://www.youtube.com/watch?v={e['id']}"
                for e in info.get("entries", [])
                if e and "id" in e
            ]

        # Single video
        return [url]

    except Exception as e:
        # If extraction fails, return original URL
        print(f"Warning: Failed to expand playlist: {e}")
        return [url]


# ======================================================
# PLAYLIST URL CHECK
# ======================================================
def is_playlist_url(url: str) -> bool:
    """Check if URL is a playlist URL.
    
    Args:
        url: YouTube URL
        
    Returns:
        True if URL is a playlist
    """
    return "playlist" in url.lower() or "list=" in url.lower()