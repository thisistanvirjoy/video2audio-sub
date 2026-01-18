"""Audio and subtitle segmentation module."""

import os
from pathlib import Path
from typing import List, Tuple, Dict, Any

from ..processor.subtitle_validator import (
    SubtitleEntry,
    parse_subtitle,
    convert_to_entries_list
)
from ..processor.audio_processor import extract_segment, get_audio_duration
from ..utils.file_utils import save_text_segment
from ..utils.constants import DEFAULT_SEGMENT_LENGTH


def align_segments(subtitle_data: List[SubtitleEntry], segment_length: float) -> List[Dict[str, Any]]:
    """Align subtitle timestamps to fixed-length segments.
    
    Args:
        subtitle_data: List of SubtitleEntry objects
        segment_length: Length of each segment in seconds
        
    Returns:
        List of dictionaries with segment information:
            - segment_index: Index of segment (0, 1, 2, ...)
            - start_time: Start time of segment in seconds
            - end_time: End time of segment in seconds
            - text: Combined text from all subtitles in this segment
            - subtitle_entries: List of SubtitleEntry objects in this segment
    """
    if not subtitle_data:
        return []
    
    # Get total duration from last subtitle
    total_duration = subtitle_data[-1].end
    
    # Create segments
    segments = []
    segment_index = 0
    current_start = 0.0
    
    while current_start < total_duration:
        segment_end = current_start + segment_length
        
        # Collect all subtitles that overlap with this segment
        segment_subtitles = []
        segment_text_parts = []
        
        for entry in subtitle_data:
            # Check if subtitle overlaps with segment
            # Subtitle overlaps if: entry.start < segment_end AND entry.end > current_start
            if entry.start < segment_end and entry.end > current_start:
                segment_subtitles.append(entry)
                segment_text_parts.append(entry.text.strip())
        
        # Combine text (remove empty parts)
        combined_text = ' '.join([text for text in segment_text_parts if text])
        
        segments.append({
            'segment_index': segment_index,
            'start_time': current_start,
            'end_time': min(segment_end, total_duration),
            'text': combined_text,
            'subtitle_entries': segment_subtitles,
        })
        
        segment_index += 1
        current_start = segment_end
    
    return segments


def create_segments(
    audio_path: str,
    aligned_data: List[Dict[str, Any]],
    output_dir: str,
    video_id: str
) -> List[Dict[str, Any]]:
    """Generate audio files and text files for each segment.
    
    Args:
        audio_path: Path to source audio file
        aligned_data: List of segment dictionaries from align_segments()
        output_dir: Base output directory
        video_id: Video ID for filename generation
        
    Returns:
        List of dictionaries with segment metadata for CSV generation
    """
    audio_output_dir = Path(output_dir) / 'audio'
    text_output_dir = Path(output_dir) / 'text'
    
    audio_output_dir.mkdir(parents=True, exist_ok=True)
    text_output_dir.mkdir(parents=True, exist_ok=True)
    
    segments_metadata = []
    
    for segment in aligned_data:
        segment_index = segment['segment_index']
        start_time = segment['start_time']
        duration = segment['end_time'] - start_time
        text = segment['text']
        
        # Skip empty segments
        if not text.strip():
            continue
        
        # Generate filenames
        audio_filename = f"{video_id}_{segment_index:03d}.wav"
        text_filename = f"{video_id}_{segment_index:03d}.txt"
        
        audio_path_segment = str(audio_output_dir / audio_filename)
        text_path_segment = str(text_output_dir / text_filename)
        
        try:
            # Extract audio segment
            extract_segment(audio_path, start_time, duration, audio_path_segment)
            
            # Save text segment
            save_text_segment(text, text_path_segment)
            
            # Record metadata
            segments_metadata.append({
                'video_id': video_id,
                'segment_index': segment_index,
                'audio_path': audio_filename,
                'text_path': text_filename,
                'duration': duration,
                'start_time': start_time,
                'end_time': segment['end_time'],
            })
            
        except Exception as e:
            # Log error but continue processing other segments
            print(f"Warning: Failed to create segment {segment_index}: {str(e)}")
            continue
    
    return segments_metadata


def segment_audio_subtitle(
    audio_path: str,
    subtitle_path: str,
    segment_length: float,
    output_dir: str,
    video_id: str
) -> List[Dict[str, Any]]:
    """Main segmentation function that processes audio and subtitle files.
    
    Args:
        audio_path: Path to source audio file
        subtitle_path: Path to subtitle file (SRT or VTT)
        segment_length: Length of each segment in seconds
        output_dir: Base output directory for results
        video_id: Video ID for filename generation
        
    Returns:
        List of dictionaries with segment metadata for CSV generation
    """
    # Parse subtitle file
    subtitle_data = parse_subtitle(subtitle_path)
    
    if not subtitle_data:
        raise ValueError(f"No subtitle entries found in {subtitle_path}")
    
    # Align subtitles to fixed-length segments
    aligned_segments = align_segments(subtitle_data, segment_length)
    
    if not aligned_segments:
        raise ValueError("No segments generated from subtitle data")
    
    # Create audio and text files for each segment
    segments_metadata = create_segments(audio_path, aligned_segments, output_dir, video_id)
    
    return segments_metadata


def is_segment_valid(text: str, audio_path: str, min_text_length: int = 3) -> bool:
    """Check if a segment is valid (not empty or silent).
    
    Args:
        text: Segment text content
        audio_path: Path to segment audio file
        min_text_length: Minimum text length to consider valid
        
    Returns:
        True if segment is valid, False otherwise
    """
    # Check text
    if not text or len(text.strip()) < min_text_length:
        return False
    
    # Check audio file exists and is not too small
    if not os.path.exists(audio_path):
        return False
    
    file_size = os.path.getsize(audio_path)
    if file_size < 1000:  # Less than 1KB is suspicious
        return False
    
    # Optionally check duration matches expected length
    # This could be added later if needed
    
    return True
