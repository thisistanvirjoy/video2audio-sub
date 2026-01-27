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
    # Rate limit protection - increased delays
    "sleep_interval": 3,
    "max_sleep_interval": 8,
    "retries": 3,
    "fragment_retries": 3,
    "concurrent_fragment_downloads": 1,

    # General stability
    "nocheckcertificate": True,
    "ignoreerrors": False,
    "quiet": False,
    "no_warnings": False,

    # YouTube extractor tweaks - use web client (more stable, less rate-limited)
    "extractor_args": {
        "youtube": {
            "player_client": ["web"],  # Use web client to avoid PO token issues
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
def extract_video_info(
    url: str,
    cookies_file: str = None,
    impersonate: str = None,
    js_runtime: str = None,
) -> Dict[str, Any]:
    """Extract video metadata and subtitle availability.
    
    Args:
        url: YouTube video URL
        
    Returns:
        Dictionary containing video info with subtitles
    """
    opts = BASE_YDL_OPTS.copy()
    opts["skip_download"] = True
    if cookies_file:
        opts["cookiefile"] = cookies_file
    if impersonate:
        opts["impersonate"] = impersonate
    if js_runtime:
        opts["js_runtime"] = js_runtime

    try:
        with yt_dlp.YoutubeDL(opts) as ydl:
            info = ydl.extract_info(url, download=False)
    except Exception as e:
        error_msg = str(e)
        if impersonate and "Impersonate target" in error_msg:
            # Retry without impersonation if target is unavailable
            opts.pop("impersonate", None)
            with yt_dlp.YoutubeDL(opts) as ydl:
                info = ydl.extract_info(url, download=False)
        else:
            raise ValueError(f"Failed to extract video info: {e}")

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
def download_audio(
    url: str,
    output_path: str,
    sample_rate: int = 16000,
    cookies_file: str = None,
    impersonate: str = None,
    js_runtime: str = None,
) -> str:
    """Download audio and convert to WAV format.
    
    Optimized for long videos with better memory management.
    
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

    # For long videos, use optimized settings
    opts = BASE_YDL_OPTS.copy()
    if cookies_file:
        opts["cookiefile"] = cookies_file
    if impersonate:
        opts["impersonate"] = impersonate
    if js_runtime:
        opts["js_runtime"] = js_runtime
    
    # Get video info to check duration
    try:
        video_info = extract_video_info(url)
        duration = video_info.get('duration', 0)
        is_long_video = duration > 3600  # Longer than 1 hour
        
        if is_long_video:
            # Optimize for long videos: use lower quality audio to reduce processing time
            opts.update({
                "format": "worstaudio/worst",  # Faster download for long videos
                "postprocessor_args": [
                    "-ar", str(sample_rate),
                    "-ac", "1",
                    "-threads", "2",  # Limit threads for stability
                ],
            })
        else:
            opts.update({
                "format": "bestaudio/best",
                "postprocessor_args": [
                    "-ar", str(sample_rate),
                    "-ac", "1",
                ],
            })
    except:
        # Fallback to default if we can't get video info
        opts.update({
            "format": "bestaudio/best",
            "postprocessor_args": [
                "-ar", str(sample_rate),
                "-ac", "1",
            ],
        })
    
    opts.update({
        "outtmpl": output_path.replace(".wav", ".%(ext)s"),
        "postprocessors": [{
            "key": "FFmpegExtractAudio",
            "preferredcodec": "wav",
        }],
        # Increase timeout for long videos
        "socket_timeout": 300,
        "fragment_retries": 15,
        "retries": 15,
    })

    try:
        with yt_dlp.YoutubeDL(opts) as ydl:
            ydl.download([url])
        
        # yt-dlp might not create exact filename, find the created file
        output_dir = Path(output_path).parent
        wav_files = list(output_dir.glob("*.wav"))
        
        if not wav_files:
            # Check for other audio formats that might have been created
            audio_files = list(output_dir.glob("*.m4a")) + list(output_dir.glob("*.webm"))
            if audio_files:
                # Convert the found file to WAV
                from ..processor.audio_processor import convert_to_wav
                temp_audio = str(audio_files[0])
                convert_to_wav(temp_audio, output_path, sample_rate)
                # Clean up temp file
                try:
                    os.remove(temp_audio)
                except:
                    pass
                return output_path
        
        # If WAV file found, rename if needed
        if wav_files:
            actual_file = wav_files[0]
            if str(actual_file) != output_path:
                actual_file.rename(output_path)
            return output_path
        
        # Verify the file was created at expected path
        if not os.path.exists(output_path):
            raise FileNotFoundError(f"Audio file not created: {output_path}")
        
        return output_path
        
    except Exception as e:
        error_msg = str(e)
        if impersonate and "Impersonate target" in error_msg:
            opts.pop("impersonate", None)
            with yt_dlp.YoutubeDL(opts) as ydl:
                ydl.download([url])
            # Continue to file detection below
            output_dir = Path(output_path).parent
            wav_files = list(output_dir.glob("*.wav"))
            if wav_files:
                actual_file = wav_files[0]
                if str(actual_file) != output_path:
                    actual_file.rename(output_path)
                return output_path
        raise RuntimeError(f"Failed to download audio: {e}")


# ======================================================
# SUBTITLE DOWNLOAD (IMPROVED FOR ALL LANGUAGES)
# ======================================================
def download_subtitle(
    url: str,
    lang: str,
    output_path: str,
    available_subtitles: Dict[str, Any] = None,
    cookies_file: str = None,
    impersonate: str = None,
    js_runtime: str = None,
) -> str:
    """Download subtitle for any language, including Bangla and code-switched content.
    
    Args:
        url: YouTube video URL
        lang: Language code (e.g., 'en', 'bn', 'bn-BD')
        output_path: Path to save subtitle file
        available_subtitles: Optional dict of available subtitles (to avoid re-extracting)
        
    Returns:
        Path to downloaded subtitle file
        
    Raises:
        ValueError: If no subtitles available or language not found
        RuntimeError: If download fails after retries
    """
    import time
    import random
    
    Path(output_path).parent.mkdir(parents=True, exist_ok=True)
    ext = Path(output_path).suffix.lstrip(".") or "srt"
    
    # Normalize language code (handle variants like 'bn-BD' -> 'bn')
    base_lang = lang.split('-')[0].lower()
    
    # Verify language is available (use provided dict or extract if needed)
    if available_subtitles is None:
        try:
            video_info = extract_video_info(
                url,
                cookies_file=cookies_file,
                impersonate=impersonate,
                js_runtime=js_runtime,
            )
            available_subtitles = video_info.get('subtitles', {})
        except Exception as e:
            raise ValueError(f"Could not verify subtitle availability: {e}")
    
    # Check if subtitles are available at all
    if not available_subtitles:
        raise ValueError("No subtitles available for this video")
    
    # Verify requested language exists
    if lang not in available_subtitles:
        # Try base language code
        if base_lang not in available_subtitles:
            # Try similar language codes (e.g., 'bn-BD' -> 'bn')
            possible_langs = [l for l in available_subtitles.keys() if l.startswith(base_lang)]
            if possible_langs:
                lang = possible_langs[0]
            else:
                raise ValueError(f"Requested language '{lang}' not available. Available: {list(available_subtitles.keys())}")
    
    # Try formats in order: SRT first (most common), then VTT
    formats_to_try = ['srt', 'vtt'] if ext not in ['srt', 'vtt'] else [ext]
    
    opts_base = BASE_YDL_OPTS.copy()
    if cookies_file:
        opts_base["cookiefile"] = cookies_file
    if impersonate:
        opts_base["impersonate"] = impersonate
    if js_runtime:
        opts_base["js_runtime"] = js_runtime
    # Increase delays to avoid rate limiting
    opts_base.update({
        "sleep_interval": 5,
        "max_sleep_interval": 15,
        "retries": 3,
        "fragment_retries": 3,
    })
    
    for format_ext in formats_to_try:
        output_path_with_ext = str(Path(output_path).with_suffix(f'.{format_ext}'))
        output_dir = Path(output_path_with_ext).parent
        base_name = Path(output_path_with_ext).stem
        
        opts = opts_base.copy()
        opts.update({
            "skip_download": True,
            "writesubtitles": True,
            "writeautomaticsub": True,  # Also get auto-generated
            "subtitleslangs": [lang],  # Only try the verified language
            "subtitlesformat": format_ext,
            "outtmpl": str(output_dir / base_name),
            "extractor_args": {
                "youtube": {
                    "player_client": ["web"],  # Use web client (more stable)
                }
            },
        })
        
        # Only 2 retries max to avoid excessive requests
        max_retries = 2
        for attempt in range(max_retries):
            try:
                if attempt > 0:
                    # Exponential backoff: longer wait for each retry
                    wait_time = 30 * (2 ** (attempt - 1))  # 30s, 60s
                    print(f"Retrying subtitle download after {wait_time}s (attempt {attempt+1}/{max_retries})...")
                    time.sleep(wait_time)
                
                try:
                    with yt_dlp.YoutubeDL(opts) as ydl:
                        ydl.download([url])
                except Exception as e:
                    error_msg = str(e)
                    if impersonate and "Impersonate target" in error_msg:
                        opts.pop("impersonate", None)
                        with yt_dlp.YoutubeDL(opts) as ydl:
                            ydl.download([url])
                    else:
                        raise
                
                # Find downloaded file - yt-dlp may add language suffix
                patterns = [
                    f"{base_name}.{lang}.{format_ext}",
                    f"{base_name}.{base_lang}.{format_ext}",
                    f"*.{lang}.{format_ext}",
                    f"*.{base_lang}.{format_ext}",
                    f"{base_name}.{format_ext}",
                    f"*.{format_ext}",
                ]
                
                downloaded_file = None
                for pattern in patterns:
                    matches = list(output_dir.glob(pattern))
                    if matches:
                        # Prefer files with our base name
                        for match in matches:
                            if base_name in match.stem or match.stem.startswith(base_name):
                                downloaded_file = match
                                break
                        if downloaded_file:
                            break
                        downloaded_file = matches[0]
                        break
                
                if downloaded_file and downloaded_file.exists():
                    # Rename to desired output path (with correct extension)
                    final_output = str(Path(output_path).with_suffix(f'.{format_ext}'))
                    if str(downloaded_file) != final_output:
                        downloaded_file.rename(final_output)
                    return final_output
                
                # If file not found, try next format
                break
                
            except Exception as e:
                error_msg = str(e).lower()
                # Check for rate limiting
                if "429" in error_msg or "too many requests" in error_msg:
                    if attempt < max_retries - 1:
                        # Wait longer for rate limits
                        wait_time = 60 * (attempt + 1)  # 60s, 120s
                        print(f"Rate limited. Waiting {wait_time}s before retry...")
                        time.sleep(wait_time)
                        continue
                    else:
                        # Last attempt failed with rate limit - skip this video
                        raise RuntimeError(f"Rate limited. Cannot download subtitle. Please try again later.")
                
                # Other errors: try next format or raise
                if attempt == max_retries - 1 and format_ext == formats_to_try[-1]:
                    raise RuntimeError(f"Failed to download subtitle: {e}")
                # Try next format
                break
    
    raise RuntimeError(f"Could not download subtitle in any format. Tried: {', '.join(formats_to_try)}")


# ======================================================
# PLAYLIST EXPANSION (RATE-LIMIT SAFE)
# ======================================================
def expand_playlist(
    url: str,
    cookies_file: str = None,
    impersonate: str = None,
    js_runtime: str = None,
) -> List[str]:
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
    if cookies_file:
        opts["cookiefile"] = cookies_file
    if impersonate:
        opts["impersonate"] = impersonate
    if js_runtime:
        opts["js_runtime"] = js_runtime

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