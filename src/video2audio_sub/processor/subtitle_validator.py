"""Subtitle validation and parsing module."""

import os
from pathlib import Path
from typing import List, Tuple, Dict, Any, Optional

import pysrt
import webvtt


class SubtitleEntry:
    """Represents a single subtitle entry with timing and text."""
    def __init__(self, start: float, end: float, text: str):
        self.start = start
        self.end = end
        self.text = text
    
    def __repr__(self):
        return f"SubtitleEntry({self.start:.2f}s - {self.end:.2f}s: {self.text[:30]}...)"


def parse_subtitle(file_path: str) -> List[SubtitleEntry]:
    """Parse subtitle file (SRT or VTT) into structured format.
    
    Args:
        file_path: Path to subtitle file
        
    Returns:
        List of SubtitleEntry objects with start/end times in seconds
    """
    file_path = Path(file_path)
    
    if not file_path.exists():
        raise FileNotFoundError(f"Subtitle file not found: {file_path}")
    
    ext = file_path.suffix.lower()
    
    if ext == '.srt':
        return _parse_srt(file_path)
    elif ext == '.vtt':
        return _parse_vtt(file_path)
    else:
        raise ValueError(f"Unsupported subtitle format: {ext}. Only SRT and VTT are supported.")


def _parse_srt(file_path: Path) -> List[SubtitleEntry]:
    """Parse SRT file using pysrt."""
    try:
        subs = pysrt.open(str(file_path))
        entries = []
        
        for sub in subs:
            start_seconds = _time_to_seconds(sub.start)
            end_seconds = _time_to_seconds(sub.end)
            text = sub.text.replace('\n', ' ').strip()
            
            entries.append(SubtitleEntry(start_seconds, end_seconds, text))
        
        return entries
    except Exception as e:
        raise ValueError(f"Failed to parse SRT file: {str(e)}")


def _parse_vtt(file_path: Path) -> List[SubtitleEntry]:
    """Parse VTT file using webvtt-py."""
    try:
        vtt = webvtt.read(str(file_path))
        entries = []
        
        for caption in vtt:
            start_seconds = _time_to_seconds_from_str(caption.start)
            end_seconds = _time_to_seconds_from_str(caption.end)
            text = caption.text.replace('\n', ' ').strip()
            
            entries.append(SubtitleEntry(start_seconds, end_seconds, text))
        
        return entries
    except Exception as e:
        raise ValueError(f"Failed to parse VTT file: {str(e)}")


def _time_to_seconds(time_obj) -> float:
    """Convert pysrt time object to seconds."""
    hours = time_obj.hours
    minutes = time_obj.minutes
    seconds = time_obj.seconds
    milliseconds = time_obj.milliseconds
    
    return hours * 3600 + minutes * 60 + seconds + milliseconds / 1000.0


def _time_to_seconds_from_str(time_str: str) -> float:
    """Convert VTT time string (HH:MM:SS.mmm) to seconds."""
    parts = time_str.split(':')
    if len(parts) == 3:
        hours = float(parts[0])
        minutes = float(parts[1])
        sec_parts = parts[2].split('.')
        seconds = float(sec_parts[0])
        milliseconds = float(sec_parts[1]) / 1000.0 if len(sec_parts) > 1 else 0.0
        return hours * 3600 + minutes * 60 + seconds + milliseconds
    return 0.0


def validate_subtitle_file(file_path: str) -> Dict[str, Any]:
    """Validate subtitle file format and basic structure.
    
    Args:
        file_path: Path to subtitle file
        
    Returns:
        Dictionary with validation results:
            - valid: Whether file is valid
            - has_timestamps: Whether timestamps are present
            - entry_count: Number of subtitle entries
            - errors: List of error messages
    """
    result = {
        'valid': False,
        'has_timestamps': False,
        'entry_count': 0,
        'errors': [],
    }
    
    if not os.path.exists(file_path):
        result['errors'].append(f"File not found: {file_path}")
        return result
    
    try:
        entries = parse_subtitle(file_path)
        
        if len(entries) == 0:
            result['errors'].append("Subtitle file is empty")
            return result
        
        result['entry_count'] = len(entries)
        result['has_timestamps'] = True
        result['valid'] = True
        
        return result
        
    except Exception as e:
        result['errors'].append(str(e))
        return result


def check_sync_quality(subtitle_data: List[SubtitleEntry]) -> Dict[str, Any]:
    """Check subtitle synchronization quality.
    
    Args:
        subtitle_data: List of SubtitleEntry objects
        
    Returns:
        Dictionary with quality metrics:
            - has_gaps: Whether there are abnormal gaps
            - max_gap: Maximum gap between consecutive entries (seconds)
            - has_overlaps: Whether there are overlapping entries
            - average_duration: Average subtitle duration (seconds)
            - issues: List of detected issues
    """
    result = {
        'has_gaps': False,
        'max_gap': 0.0,
        'has_overlaps': False,
        'average_duration': 0.0,
        'issues': [],
    }
    
    if len(subtitle_data) < 2:
        return result
    
    # Check gaps and overlaps
    gaps = []
    overlaps = []
    durations = []
    
    for i in range(len(subtitle_data) - 1):
        current = subtitle_data[i]
        next_entry = subtitle_data[i + 1]
        
        # Calculate gap (or overlap if negative)
        gap = next_entry.start - current.end
        
        if gap > 0:
            gaps.append(gap)
        elif gap < 0:
            overlaps.append(abs(gap))
        
        # Calculate duration
        duration = current.end - current.start
        if duration > 0:
            durations.append(duration)
    
    # Add duration of last entry
    if subtitle_data:
        last_duration = subtitle_data[-1].end - subtitle_data[-1].start
        if last_duration > 0:
            durations.append(last_duration)
    
    if gaps:
        result['max_gap'] = max(gaps)
        # Flag if gap is longer than 5 seconds
        if result['max_gap'] > 5.0:
            result['has_gaps'] = True
            result['issues'].append(f"Large gap detected: {result['max_gap']:.2f} seconds")
    
    if overlaps:
        result['has_overlaps'] = True
        result['issues'].append(f"Overlapping subtitles detected")
    
    if durations:
        result['average_duration'] = sum(durations) / len(durations)
    
    return result


def flag_low_quality(subtitle_data: List[SubtitleEntry]) -> List[str]:
    """Flag potential low-quality subtitle issues.
    
    Args:
        subtitle_data: List of SubtitleEntry objects
        
    Returns:
        List of warning messages for quality issues
    """
    warnings = []
    
    if not subtitle_data:
        warnings.append("No subtitle entries found")
        return warnings
    
    # Check for empty or very short text entries
    empty_count = 0
    short_count = 0
    
    for entry in subtitle_data:
        text = entry.text.strip()
        if not text:
            empty_count += 1
        elif len(text) < 3:
            short_count += 1
    
    if empty_count > 0:
        warnings.append(f"{empty_count} empty subtitle entries found")
    
    if short_count > len(subtitle_data) * 0.1:  # More than 10% are very short
        warnings.append(f"{short_count} very short subtitle entries (may indicate low quality)")
    
    # Check sync quality
    sync_check = check_sync_quality(subtitle_data)
    if sync_check['has_gaps']:
        warnings.extend(sync_check['issues'])
    if sync_check['has_overlaps']:
        warnings.extend(sync_check['issues'])
    
    # Check for very short total duration
    if subtitle_data:
        total_duration = subtitle_data[-1].end - subtitle_data[0].start
        if total_duration < 10:  # Less than 10 seconds of subtitles
            warnings.append(f"Very short subtitle duration: {total_duration:.2f} seconds")
    
    return warnings


def convert_to_entries_list(subtitle_data: List[SubtitleEntry]) -> List[Tuple[float, float, str]]:
    """Convert SubtitleEntry list to simple tuple list format.
    
    Args:
        subtitle_data: List of SubtitleEntry objects
        
    Returns:
        List of tuples: [(start_seconds, end_seconds, text), ...]
    """
    return [(entry.start, entry.end, entry.text) for entry in subtitle_data]
