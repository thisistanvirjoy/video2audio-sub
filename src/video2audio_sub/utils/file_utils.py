"""File operations and folder structure utilities."""

import os
import re
import csv
from pathlib import Path
from typing import List, Dict, Any

from .constants import OUTPUT_DIR_NAME, AUDIO_SUBDIR, TEXT_SUBDIR, RAW_SUBDIR, METADATA_FILENAME


def extract_video_id(url: str) -> str:
    """Extract video ID from YouTube URL.
    
    Args:
        url: YouTube URL (video or playlist)
        
    Returns:
        Video ID if found, otherwise empty string
    """
    patterns = [
        r'(?:v=|\/)([0-9A-Za-z_-]{11}).*',
        r'(?:embed\/)([0-9A-Za-z_-]{11})',
        r'(?:youtu\.be\/)([0-9A-Za-z_-]{11})',
    ]
    
    for pattern in patterns:
        match = re.search(pattern, url)
        if match:
            return match.group(1)
    return ""


def create_output_structure(base_path: str) -> Dict[str, str]:
    """Create output directory structure.
    
    Args:
        base_path: Base directory path for output
        
    Returns:
        Dictionary with paths for 'base', 'audio', 'text'
    """
    base = Path(base_path) / OUTPUT_DIR_NAME
    audio_dir = base / AUDIO_SUBDIR
    text_dir = base / TEXT_SUBDIR
    raw_dir = base / RAW_SUBDIR
    
    audio_dir.mkdir(parents=True, exist_ok=True)
    text_dir.mkdir(parents=True, exist_ok=True)
    raw_dir.mkdir(parents=True, exist_ok=True)
    
    return {
        'base': str(base),
        'audio': str(audio_dir),
        'text': str(text_dir),
        'raw': str(raw_dir),
    }


def save_text_segment(text: str, output_path: str) -> None:
    """Save transcript text to a file.
    
    Args:
        text: Transcript text content
        output_path: Path to save the text file
    """
    Path(output_path).parent.mkdir(parents=True, exist_ok=True)
    with open(output_path, 'w', encoding='utf-8') as f:
        f.write(text.strip())


def generate_metadata_csv(output_dir: str, segments_data: List[Dict[str, Any]]) -> str:
    """Generate metadata CSV file with segment information.
    
    Args:
        output_dir: Base output directory
        segments_data: List of dictionaries with segment metadata
            Each dict should have: video_id, segment_index, audio_path, text_path, duration
        
    Returns:
        Path to the generated metadata CSV file
    """
    csv_path = Path(output_dir) / METADATA_FILENAME
    
    # If file exists, append to it; otherwise create new
    file_exists = csv_path.exists()
    
    with open(csv_path, 'a', newline='', encoding='utf-8') as f:
        base_fields = ['video_id', 'segment_index', 'audio_file', 'text_file', 'duration']
        extra_fields = []
        if segments_data:
            keys = set()
            for segment in segments_data:
                keys.update(segment.keys())
            extra_fields = [k for k in keys if k not in base_fields]
            extra_fields.sort()
        fieldnames = base_fields + extra_fields
        writer = csv.DictWriter(f, fieldnames=fieldnames)
        
        if not file_exists:
            writer.writeheader()
        
        for segment in segments_data:
            row = {
                'video_id': segment.get('video_id', ''),
                'segment_index': segment.get('segment_index', 0),
                'audio_file': segment.get('audio_path', ''),
                'text_file': segment.get('text_path', ''),
                'duration': segment.get('duration', 0),
            }
            for key in extra_fields:
                row[key] = segment.get(key, '')
            writer.writerow(row)
    
    return str(csv_path)
