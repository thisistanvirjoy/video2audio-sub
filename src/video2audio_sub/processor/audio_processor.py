"""Audio processing module using FFmpeg."""

import os
import subprocess
from pathlib import Path
from typing import Optional


def check_ffmpeg_available() -> bool:
    """Check if FFmpeg is available in the system.
    
    Returns:
        True if FFmpeg is available, False otherwise
    """
    try:
        result = subprocess.run(
            ['ffmpeg', '-version'],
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
    if not check_ffmpeg_available():
        raise RuntimeError("FFmpeg is not available. Please install FFmpeg to use this feature.")
    
    if not os.path.exists(input_path):
        raise FileNotFoundError(f"Input audio file not found: {input_path}")
    
    # Ensure output directory exists
    Path(output_path).parent.mkdir(parents=True, exist_ok=True)
    
    # FFmpeg command to convert to WAV with specified sample rate and mono channel
    cmd = [
        'ffmpeg',
        '-i', input_path,
        '-ar', str(sample_rate),  # Set sample rate
        '-ac', '1',  # Convert to mono
        '-y',  # Overwrite output file if exists
        output_path
    ]
    
    try:
        result = subprocess.run(
            cmd,
            capture_output=True,
            text=True,
            timeout=300  # 5 minute timeout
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
    if not check_ffmpeg_available():
        raise RuntimeError("FFmpeg is not available. Please install FFmpeg to use this feature.")
    
    if not os.path.exists(input_path):
        raise FileNotFoundError(f"Input audio file not found: {input_path}")
    
    if duration <= 0:
        raise ValueError(f"Duration must be positive, got: {duration}")
    
    if start_time < 0:
        raise ValueError(f"Start time must be non-negative, got: {start_time}")
    
    # Ensure output directory exists
    Path(output_path).parent.mkdir(parents=True, exist_ok=True)
    
    # FFmpeg command to extract segment
    cmd = [
        'ffmpeg',
        '-i', input_path,
        '-ss', str(start_time),  # Start time
        '-t', str(duration),  # Duration
        '-acodec', 'copy',  # Copy codec (faster, no re-encoding if possible)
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
            # If copy fails, try re-encoding
            cmd_reencode = [
                'ffmpeg',
                '-i', input_path,
                '-ss', str(start_time),
                '-t', str(duration),
                '-ar', '16000',  # Ensure sample rate
                '-ac', '1',  # Mono
                '-y',
                output_path
            ]
            
            result = subprocess.run(
                cmd_reencode,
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
    if not check_ffmpeg_available():
        return None
    
    if not os.path.exists(input_path):
        return None
    
    cmd = [
        'ffprobe',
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
