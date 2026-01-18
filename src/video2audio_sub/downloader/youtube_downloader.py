"""YouTube video, audio, and subtitle downloader using yt-dlp."""

import os
import json
import subprocess
from pathlib import Path
from typing import Dict, List, Optional, Any
from urllib.parse import urlparse, parse_qs

import yt_dlp


def extract_video_info(url: str) -> Dict[str, Any]:
    """Extract video metadata and subtitle availability.
    
    Args:
        url: YouTube video URL
        
    Returns:
        Dictionary containing video info:
            - id: Video ID
            - title: Video title
            - duration: Duration in seconds
            - subtitles: Available subtitle languages
    """
    ydl_opts = {
        'quiet': True,
        'no_warnings': True,
        'extract_flat': False,
        'skip_download': True,
    }
    
    try:
        with yt_dlp.YoutubeDL(ydl_opts) as ydl:
            info = ydl.extract_info(url, download=False)
            
            video_id = info.get('id', '')
            title = info.get('title', 'Unknown')
            duration = info.get('duration', 0)
            
            # Get available subtitles
            subtitles = info.get('subtitles', {})
            auto_captions = info.get('automatic_captions', {})
            
            # Combine manual and auto-generated subtitles
            all_subtitles = {}
            
            # Add manual subtitles
            for lang, formats in subtitles.items():
                if lang not in all_subtitles:
                    all_subtitles[lang] = {'manual': True, 'auto': False}
                else:
                    all_subtitles[lang]['manual'] = True
            
            # Add auto-generated subtitles
            for lang, formats in auto_captions.items():
                if lang not in all_subtitles:
                    all_subtitles[lang] = {'manual': False, 'auto': True}
                else:
                    all_subtitles[lang]['auto'] = True
            
            return {
                'id': video_id,
                'title': title,
                'duration': duration,
                'subtitles': all_subtitles,
                'url': url,
            }
    except Exception as e:
        raise ValueError(f"Failed to extract video info: {str(e)}")


def get_available_subtitles(video_id: str, url: str) -> List[Dict[str, Any]]:
    """Get list of available subtitle languages.
    
    Args:
        video_id: YouTube video ID
        url: YouTube video URL
        
    Returns:
        List of dictionaries with language info:
            - code: Language code (e.g., 'en')
            - name: Language name
            - manual: Whether it's a manual subtitle
            - auto: Whether it's auto-generated
    """
    info = extract_video_info(url)
    subtitles = info.get('subtitles', {})
    
    result = []
    for lang_code, flags in subtitles.items():
        # Try to get language name (yt-dlp might have this in a different format)
        lang_name = lang_code.upper()
        
        result.append({
            'code': lang_code,
            'name': lang_name,
            'manual': flags.get('manual', False),
            'auto': flags.get('auto', False),
        })
    
    return result


def download_audio(url: str, output_path: str, sample_rate: int = 16000) -> str:
    """Download audio and convert to WAV format.
    
    Args:
        url: YouTube video URL
        output_path: Path to save the audio file (should end with .wav)
        sample_rate: Target sample rate in Hz (default: 16000)
        
    Returns:
        Path to the downloaded audio file
    """
    # Ensure output directory exists
    Path(output_path).parent.mkdir(parents=True, exist_ok=True)
    
    # Use yt-dlp to download best audio and convert to WAV
    ydl_opts = {
        'format': 'bestaudio/best',
        'outtmpl': output_path.replace('.wav', '.%(ext)s'),
        'postprocessors': [{
            'key': 'FFmpegExtractAudio',
            'preferredcodec': 'wav',
            'preferredquality': '192',
        }],
        'postprocessor_args': [
            '-ar', str(sample_rate),  # Set sample rate
            '-ac', '1',  # Convert to mono
        ],
        'quiet': False,
        'no_warnings': False,
    }
    
    try:
        # yt-dlp with postprocessor will save as .wav
        # Use a temporary filename pattern, then rename to final output
        output_dir = Path(output_path).parent
        base_name = Path(output_path).stem
        temp_output = str(output_dir / f"{base_name}.%(ext)s")
        
        ydl_opts['outtmpl'] = temp_output
        
        with yt_dlp.YoutubeDL(ydl_opts) as ydl:
            # Download and extract audio
            ydl.download([url])
            
            # The postprocessor should have created a .wav file
            # Find it in the output directory
            wav_files = list(output_dir.glob(f"{base_name}.wav"))
            
            if wav_files:
                downloaded_file = str(wav_files[0])
                # Rename to exact output_path if needed
                if downloaded_file != output_path:
                    os.rename(downloaded_file, output_path)
                return output_path
            
            # Fallback: look for any .wav file created recently
            all_wav_files = list(output_dir.glob("*.wav"))
            if all_wav_files:
                # Get the most recently created file
                latest_file = max(all_wav_files, key=lambda p: p.stat().st_mtime)
                os.rename(str(latest_file), output_path)
                return output_path
            
            raise FileNotFoundError(f"Audio file not found after download: {output_path}")
            
    except Exception as e:
        raise RuntimeError(f"Failed to download audio: {str(e)}")


def download_subtitle(url: str, lang: str, output_path: str) -> str:
    """Download subtitle in specified language.
    
    Args:
        url: YouTube video URL
        lang: Language code (e.g., 'en', 'en-US')
        output_path: Path to save the subtitle file
        
    Returns:
        Path to the downloaded subtitle file
    """
    Path(output_path).parent.mkdir(parents=True, exist_ok=True)
    
    # Determine format based on output_path extension
    ext = Path(output_path).suffix[1:] if Path(output_path).suffix else 'srt'
    
    ydl_opts = {
        'writesubtitles': True,
        'writeautomaticsub': True,
        'subtitleslangs': [lang],
        'subtitlesformat': ext,
        'skip_download': True,
        'outtmpl': output_path.replace(f'.{ext}', ''),
        'quiet': False,
        'no_warnings': False,
    }
    
    try:
        with yt_dlp.YoutubeDL(ydl_opts) as ydl:
            ydl.download([url])
            
            # yt-dlp saves with pattern: {outtmpl}.{lang}.{ext}
            # Try to find the downloaded file
            output_dir = Path(output_path).parent
            base_name = Path(output_path).stem
            
            # Look for files with the language code
            pattern = f"{base_name}*.{ext}"
            subtitle_files = list(output_dir.glob(pattern))
            
            if not subtitle_files:
                # Try alternative pattern
                pattern = f"*.{lang}.{ext}"
                subtitle_files = list(output_dir.glob(pattern))
            
            if subtitle_files:
                downloaded_file = str(subtitle_files[0])
                # Rename to expected output_path if needed
                if downloaded_file != output_path:
                    os.rename(downloaded_file, output_path)
                return output_path
            else:
                raise FileNotFoundError(f"Subtitle file not found: {output_path}")
                
    except Exception as e:
        raise RuntimeError(f"Failed to download subtitle: {str(e)}")


def expand_playlist(url: str) -> List[str]:
    """Extract individual video URLs from a playlist.
    
    Args:
        url: YouTube playlist URL
        
    Returns:
        List of individual video URLs
    """
    ydl_opts = {
        'quiet': True,
        'no_warnings': True,
        'extract_flat': True,
        'skip_download': True,
        'list_entries': False,
    }
    
    try:
        with yt_dlp.YoutubeDL(ydl_opts) as ydl:
            info = ydl.extract_info(url, download=False)
            
            video_urls = []
            entries = info.get('entries', [])
            
            for entry in entries:
                if entry:
                    video_id = entry.get('id', '')
                    if video_id:
                        video_urls.append(f"https://www.youtube.com/watch?v={video_id}")
            
            return video_urls
            
    except Exception as e:
        # If it's not a playlist, return the URL itself
        if 'playlist' not in str(e).lower():
            return [url]
        raise ValueError(f"Failed to expand playlist: {str(e)}")


def is_playlist_url(url: str) -> bool:
    """Check if URL is a playlist URL.
    
    Args:
        url: YouTube URL
        
    Returns:
        True if URL is a playlist
    """
    return 'playlist' in url.lower() or 'list=' in url.lower()
