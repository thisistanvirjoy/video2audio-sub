"""Audio and subtitle segmentation module."""

import os
from pathlib import Path
from typing import List, Dict, Any

from ..processor.subtitle_validator import (
    SubtitleEntry,
    parse_subtitle,
)
from ..processor.audio_processor import extract_segment, get_audio_duration
from ..processor.asr_whispercpp import transcribe_audio
from ..processor.confidence_scorer import compute_confidence
from ..processor.text_normalizer import normalize_text
from ..processor.vad_processor import detect_speech_segments, VadSegment
from ..utils.language_detector import detect_subtitle_language
from ..utils.file_utils import save_text_segment
from ..utils.constants import DEFAULT_SEGMENT_LENGTH


def align_segments(subtitle_data: List[SubtitleEntry], segment_length: float) -> List[Dict[str, Any]]:
    """Align subtitle timestamps to fixed-length segments.
    
    Args:
        subtitle_data: List of SubtitleEntry objects
        segment_length: Length of each segment in seconds
        
    Returns:
        List of dictionaries with segment information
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
                if entry.text.strip():  # Only add non-empty text
                    segment_text_parts.append(entry.text.strip())
        
        # Combine text (remove empty parts and duplicates)
        combined_text = ' '.join(segment_text_parts)
        
        # Only add segment if it has text
        if combined_text.strip():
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
    
    print(f"Creating {len(aligned_data)} segments...")
    
    for segment in aligned_data:
        segment_index = segment['segment_index']
        start_time = segment['start_time']
        duration = segment['end_time'] - start_time
        text = segment['text']
        
        # Validate segment has text (already filtered in align_segments, but double-check)
        if not text or len(text.strip()) < 3:
            print(f"  Skipping segment {segment_index}: text too short ({len(text)} chars)")
            continue
        
        # Generate filenames
        audio_filename = f"{video_id}_{segment_index:03d}.wav"
        text_filename = f"{video_id}_{segment_index:03d}.txt"
        
        audio_path_segment = str(audio_output_dir / audio_filename)
        text_path_segment = str(text_output_dir / text_filename)
        
        try:
            # Extract audio segment
            print(f"  Creating segment {segment_index}: {start_time:.1f}s - {segment['end_time']:.1f}s ({len(text)} chars)")
            extract_segment(audio_path, start_time, duration, audio_path_segment)
            
            # Save text segment
            save_text_segment(text, text_path_segment)
            
            # Record metadata
            lang_info = detect_subtitle_language(text)
            language_mix = "mixed" if lang_info.get("is_mixed") else lang_info.get("primary_language")

            segments_metadata.append({
                'video_id': video_id,
                'segment_id': f"{video_id}_{segment_index:03d}",
                'segment_index': segment_index,
                'audio_path': audio_filename,
                'text_path': text_filename,
                'duration': duration,
                'start_time': start_time,
                'end_time': segment['end_time'],
                'text_length': len(text),
                'transcription_source': 'subtitle',
                'language_mix': language_mix,
                'language_confidence': lang_info.get("confidence"),
            })
            
        except Exception as e:
            # Log error but continue processing other segments
            print(f"  Warning: Failed to create segment {segment_index}: {str(e)}")
            continue
    
    print(f"Successfully created {len(segments_metadata)} segments")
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
    # These prints will show in console but not GUI
    print(f"\n=== SEGMENTATION DEBUG ===")
    print(f"  Audio: {audio_path}")
    print(f"  Audio exists: {os.path.exists(audio_path)}")
    print(f"  Subtitle: {subtitle_path}")
    print(f"  Subtitle exists: {os.path.exists(subtitle_path)}")
    print(f"  Segment length: {segment_length}s")
    
    # Verify files exist
    if not os.path.exists(audio_path):
        raise FileNotFoundError(f"Audio file not found: {audio_path}")
    
    if not os.path.exists(subtitle_path):
        raise FileNotFoundError(f"Subtitle file not found: {subtitle_path}")
    
    # Parse subtitle file
    subtitle_data = parse_subtitle(subtitle_path)
    print(f"  Parsed {len(subtitle_data)} subtitle entries")
    
    if not subtitle_data:
        raise ValueError(f"No subtitle entries found in {subtitle_path}")
    
    # Show subtitle range
    print(f"  Subtitle range: {subtitle_data[0].start:.1f}s - {subtitle_data[-1].end:.1f}s")
    
    # Align subtitles to fixed-length segments
    aligned_segments = align_segments(subtitle_data, segment_length)
    print(f"  Aligned into {len(aligned_segments)} segments")
    
    if not aligned_segments:
        raise ValueError("No segments generated from subtitle data")
    
    # Create audio and text files for each segment
    segments_metadata = create_segments(audio_path, aligned_segments, output_dir, video_id)
    
    return segments_metadata


def segment_audio_vad_asr(
    audio_path: str,
    output_dir: str,
    video_id: str,
    whisper_model_path: str,
    whisper_bin: str = "whisper",
    language: str = "auto",
    threads: int = 4,
    vad_aggressiveness: int = 2,
    min_speech_s: float = 2.0,
    max_speech_s: float = 30.0,
    remove_fillers: bool = False,
    script_mode: str = "mixed",
    filter_low_confidence: bool = False,
) -> List[Dict[str, Any]]:
    """Segment audio with VAD and transcribe with whisper.cpp."""
    if not os.path.exists(audio_path):
        raise FileNotFoundError(f"Audio file not found: {audio_path}")

    vad_segments = detect_speech_segments(
        audio_path,
        aggressiveness=vad_aggressiveness,
        min_speech_s=min_speech_s,
        max_speech_s=max_speech_s,
    )

    if not vad_segments:
        return []

    audio_output_dir = Path(output_dir) / "audio"
    text_output_dir = Path(output_dir) / "text"
    audio_output_dir.mkdir(parents=True, exist_ok=True)
    text_output_dir.mkdir(parents=True, exist_ok=True)

    segments_metadata: List[Dict[str, Any]] = []
    segment_index = 0

    for seg in vad_segments:
        start_time = seg.start
        end_time = seg.end
        duration = end_time - start_time

        audio_filename = f"{video_id}_{segment_index:03d}.wav"
        text_filename = f"{video_id}_{segment_index:03d}.txt"
        audio_path_segment = str(audio_output_dir / audio_filename)
        text_path_segment = str(text_output_dir / text_filename)

        try:
            extract_segment(audio_path, start_time, duration, audio_path_segment)

            whisper_result = transcribe_audio(
                audio_path_segment,
                model_path=whisper_model_path,
                whisper_bin=whisper_bin,
                language=language,
                threads=threads,
                output_dir=str(audio_output_dir),
            )

            normalized_text = normalize_text(
                whisper_result.text,
                script_mode=script_mode,
                remove_fillers=remove_fillers,
            )

            if not normalized_text or len(normalized_text.strip()) < 3:
                continue

            lang_info = detect_subtitle_language(normalized_text)
            language_mix = "mixed" if lang_info.get("is_mixed") else lang_info.get("primary_language")
            language_confidence = lang_info.get("confidence")

            confidence = compute_confidence(
                avg_logprob=whisper_result.avg_logprob,
                no_speech_prob=whisper_result.no_speech_prob,
                speech_ratio=1.0,
                duration=duration,
                text=normalized_text,
            )

            if filter_low_confidence and confidence.bucket == "low":
                continue

            save_text_segment(normalized_text, text_path_segment)

            segments_metadata.append(
                {
                    "video_id": video_id,
                    "segment_id": f"{video_id}_{segment_index:03d}",
                    "segment_index": segment_index,
                    "audio_path": audio_filename,
                    "text_path": text_filename,
                    "duration": duration,
                    "start_time": start_time,
                    "end_time": end_time,
                    "text_length": len(normalized_text),
                    "confidence_score": confidence.score,
                    "confidence_bucket": confidence.bucket,
                    "transcription_source": "asr",
                    "asr_language": whisper_result.language,
                    "language_mix": language_mix,
                    "language_confidence": language_confidence,
                    "avg_logprob": whisper_result.avg_logprob,
                    "no_speech_prob": whisper_result.no_speech_prob,
                }
            )

            segment_index += 1

        except Exception as e:
            print(f"  Warning: Failed to process VAD segment: {str(e)}")
            continue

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
    
    return True