"""Audio processing module using FFmpeg."""

import os
import shutil
import subprocess
from pathlib import Path
from typing import Optional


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


def find_ffprobe() -> str:
    """Locate ffprobe.exe on Windows."""
    # Check if ffprobe is in PATH first
    ffprobe_path = shutil.which("ffprobe")
    if ffprobe_path:
        return ffprobe_path
    
    # If ffmpeg is found, ffprobe should be in same directory
    ffmpeg_path = find_ffmpeg()
    if ffmpeg_path:
        ffprobe_path = Path(ffmpeg_path).parent / "ffprobe.exe"
        if ffprobe_path.exists():
            return str(ffprobe_path)
    
    return ""


def check_ffmpeg_available() -> bool:
    """Check if FFmpeg is available in the system.
    
    Returns:
        True if FFmpeg is available, False otherwise
    """
    ffmpeg_path = find_ffmpeg()
    if not ffmpeg_path:
        return False
    
    try:
        result = subprocess.run(
            [ffmpeg_path, '-version'],
            capture_output=True,
            text=True,
            timeout=5
        )
        return result.returncode == 0
    except (subprocess.TimeoutExpired, FileNotFoundError, OSError):
        return False


def convert_to_wav(input_path: str, output_path: str, sample_rate: int = 16000) -> str:
    """Convert audio to WAV format with specified sample rate.
    
    Args:
        input_path: Path to input audio file
        output_path: Path to save output WAV file
        sample_rate: Target sample rate in Hz (default: 16000)
        
    Returns:
        Path to the converted WAV file
    """
    ffmpeg_path = find_ffmpeg()
    
    if not ffmpeg_path:
        raise RuntimeError(
            "FFmpeg is not available. Please install FFmpeg:\n"
            "1. Run: winget install Gyan.FFmpeg\n"
            "2. Or download from: https://www.gyan.dev/ffmpeg/builds/\n"
            "3. Or add FFmpeg to your system PATH"
        )
    
    if not os.path.exists(input_path):
        raise FileNotFoundError(f"Input audio file not found: {input_path}")
    
    # Ensure output directory exists
    Path(output_path).parent.mkdir(parents=True, exist_ok=True)
    
    # FFmpeg command to convert to WAV with specified sample rate and mono channel
    cmd = [
        ffmpeg_path,
        '-i', input_path,
        '-ar', str(sample_rate),  # Set sample rate
        '-ac', '1',  # Convert to mono
        '-y',  # Overwrite output file if exists
        output_path
    ]
    
    try:
        # For long videos, increase timeout and add progress handling
        file_size = os.path.getsize(input_path) if os.path.exists(input_path) else 0
        # Estimate timeout: 1 minute per 100MB, minimum 5 minutes
        estimated_timeout = max(300, int(file_size / (100 * 1024 * 1024) * 60))
        
        result = subprocess.run(
            cmd,
            capture_output=True,
            text=True,
            timeout=estimated_timeout  # Dynamic timeout based on file size
        )
        
        if result.returncode != 0:
            error_msg = result.stderr or "Unknown FFmpeg error"
            raise RuntimeError(f"FFmpeg conversion failed: {error_msg}")
        
        if not os.path.exists(output_path):
            raise RuntimeError(f"Output file was not created: {output_path}")
        
        return output_path
        
    except subprocess.TimeoutExpired:
        raise RuntimeError("Audio conversion timed out")
    except Exception as e:
        raise RuntimeError(f"Failed to convert audio: {str(e)}")


def extract_segment(input_path: str, start_time: float, duration: float, output_path: str) -> str:
    """Extract a fixed-length audio segment from an audio file.
    
    Args:
        input_path: Path to input audio file
        start_time: Start time in seconds
        duration: Duration of segment in seconds
        output_path: Path to save the extracted segment
        
    Returns:
        Path to the extracted audio segment
    """
    ffmpeg_path = find_ffmpeg()
    
    if not ffmpeg_path:
        # Try one more time with check
        if not check_ffmpeg_available():
            raise RuntimeError(
                "FFmpeg is not available. Please install FFmpeg:\n"
                "1. Run: winget install Gyan.FFmpeg\n"
                "2. Or download from: https://www.gyan.dev/ffmpeg/builds/\n"
                "3. Then restart your computer or PowerShell"
            )
        ffmpeg_path = "ffmpeg"  # Use system PATH as fallback
    
    if not os.path.exists(input_path):
        raise FileNotFoundError(f"Input audio file not found: {input_path}")
    
    if duration <= 0:
        raise ValueError(f"Duration must be positive, got: {duration}")
    
    if start_time < 0:
        raise ValueError(f"Start time must be non-negative, got: {start_time}")
    
    # Ensure output directory exists
    Path(output_path).parent.mkdir(parents=True, exist_ok=True)
    
    # FFmpeg command to extract segment with re-encoding
    # Using -ss before -i for faster seeking
    cmd = [
        ffmpeg_path,
        '-ss', str(start_time),  # Start time (before -i for faster seeking)
        '-i', input_path,
        '-t', str(duration),  # Duration
        '-ar', '16000',  # Ensure sample rate
        '-ac', '1',  # Mono
        '-y',  # Overwrite output file if exists
        output_path
    ]
    
    try:
        result = subprocess.run(
            cmd,
            capture_output=True,
            text=True,
            timeout=60
        )
        
        if result.returncode != 0:
            error_msg = result.stderr or "Unknown FFmpeg error"
            raise RuntimeError(f"FFmpeg segment extraction failed: {error_msg}")
        
        if not os.path.exists(output_path):
            raise RuntimeError(f"Output segment file was not created: {output_path}")
        
        # Check if file is too small (likely empty or silent)
        file_size = os.path.getsize(output_path)
        if file_size < 1000:  # Less than 1KB is suspicious
            os.remove(output_path)
            raise RuntimeError(f"Extracted segment is too small (possibly empty or silent): {file_size} bytes")
        
        return output_path
        
    except subprocess.TimeoutExpired:
        raise RuntimeError("Audio segment extraction timed out")
    except Exception as e:
        # Clean up partial file if exists
        if os.path.exists(output_path):
            try:
                os.remove(output_path)
            except:
                pass
        raise RuntimeError(f"Failed to extract audio segment: {str(e)}")


def get_audio_duration(input_path: str) -> Optional[float]:
    """Get duration of audio file in seconds.
    
    Args:
        input_path: Path to audio file
        
    Returns:
        Duration in seconds, or None if cannot determine
    """
    ffprobe_path = find_ffprobe()
    
    if not ffprobe_path:
        return None
    
    if not os.path.exists(input_path):
        return None
    
    cmd = [
        ffprobe_path,
        '-v', 'error',
        '-show_entries', 'format=duration',
        '-of', 'default=noprint_wrappers=1:nokey=1',
        input_path
    ]
    
    try:
        result = subprocess.run(
            cmd,
            capture_output=True,
            text=True,
            timeout=10
        )
        
        if result.returncode == 0:
            duration_str = result.stdout.strip()
            if duration_str:
                return float(duration_str)
        
        return None
        
    except (subprocess.TimeoutExpired, ValueError, FileNotFoundError):
        return None