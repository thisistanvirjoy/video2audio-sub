"""Voice Activity Detection (VAD) utilities for speech segmentation."""

import wave
from dataclasses import dataclass
from typing import Iterable, List, Tuple

import webrtcvad


@dataclass
class VadSegment:
    """Represents a speech segment detected by VAD."""

    start: float
    end: float

    @property
    def duration(self) -> float:
        return self.end - self.start


def _read_wav(path: str) -> Tuple[bytes, int]:
    """Read a mono 16-bit PCM WAV file and return raw audio bytes and sample rate."""
    with wave.open(path, "rb") as wf:
        if wf.getnchannels() != 1:
            raise ValueError("VAD requires mono WAV audio")
        if wf.getsampwidth() != 2:
            raise ValueError("VAD requires 16-bit PCM WAV audio")
        sample_rate = wf.getframerate()
        if sample_rate not in (8000, 16000, 32000, 48000):
            raise ValueError(f"Unsupported sample rate for VAD: {sample_rate}")
        audio = wf.readframes(wf.getnframes())
    return audio, sample_rate


def _frame_generator(
    audio: bytes, sample_rate: int, frame_ms: int
) -> Iterable[Tuple[bytes, float, float]]:
    """Yield audio frames of fixed duration (ms) with timestamps."""
    bytes_per_sample = 2
    frame_size = int(sample_rate * (frame_ms / 1000.0) * bytes_per_sample)
    frame_duration = frame_ms / 1000.0

    offset = 0
    timestamp = 0.0
    while offset + frame_size <= len(audio):
        yield audio[offset : offset + frame_size], timestamp, timestamp + frame_duration
        timestamp += frame_duration
        offset += frame_size


def detect_speech_segments(
    wav_path: str,
    aggressiveness: int = 2,
    frame_ms: int = 30,
    padding_ms: int = 300,
    min_speech_s: float = 2.0,
    max_speech_s: float = 30.0,
    merge_silence_s: float = 0.2,
) -> List[VadSegment]:
    """Detect speech regions using WebRTC VAD and return normalized segments.

    Args:
        wav_path: Path to mono 16-bit PCM WAV audio (16kHz recommended).
        aggressiveness: VAD aggressiveness (0-3). Higher filters more noise.
        frame_ms: Frame size in milliseconds (10, 20, or 30).
        padding_ms: Amount of padding to apply around voiced regions.
        min_speech_s: Minimum duration of a segment in seconds.
        max_speech_s: Maximum duration of a segment in seconds.
        merge_silence_s: Merge segments separated by <= this silence.

    Returns:
        List of VadSegment objects with start/end times in seconds.
    """
    if frame_ms not in (10, 20, 30):
        raise ValueError("frame_ms must be 10, 20, or 30")

    audio, sample_rate = _read_wav(wav_path)
    vad = webrtcvad.Vad(aggressiveness)

    frames = list(_frame_generator(audio, sample_rate, frame_ms))
    if not frames:
        return []

    num_padding_frames = int(padding_ms / frame_ms)
    ring_buffer: List[Tuple[bytes, float, float, bool]] = []
    triggered = False

    segments: List[VadSegment] = []
    voiced_frames: List[Tuple[bytes, float, float]] = []

    for frame_bytes, start, end in frames:
        is_speech = vad.is_speech(frame_bytes, sample_rate)
        if not triggered:
            ring_buffer.append((frame_bytes, start, end, is_speech))
            if len(ring_buffer) > num_padding_frames:
                ring_buffer.pop(0)

            num_voiced = sum(1 for _, _, _, speech in ring_buffer if speech)
            if num_voiced > 0.9 * len(ring_buffer):
                triggered = True
                for fb, s, e, _ in ring_buffer:
                    voiced_frames.append((fb, s, e))
                ring_buffer.clear()
        else:
            voiced_frames.append((frame_bytes, start, end))
            ring_buffer.append((frame_bytes, start, end, is_speech))
            if len(ring_buffer) > num_padding_frames:
                ring_buffer.pop(0)

            num_unvoiced = sum(1 for _, _, _, speech in ring_buffer if not speech)
            if num_unvoiced > 0.9 * len(ring_buffer):
                triggered = False
                if voiced_frames:
                    seg_start = voiced_frames[0][1]
                    seg_end = voiced_frames[-1][2]
                    segments.append(VadSegment(seg_start, seg_end))
                voiced_frames = []
                ring_buffer.clear()

    if triggered and voiced_frames:
        seg_start = voiced_frames[0][1]
        seg_end = voiced_frames[-1][2]
        segments.append(VadSegment(seg_start, seg_end))

    return _normalize_segments(
        segments,
        min_speech_s=min_speech_s,
        max_speech_s=max_speech_s,
        merge_silence_s=merge_silence_s,
    )


def _normalize_segments(
    segments: List[VadSegment],
    min_speech_s: float,
    max_speech_s: float,
    merge_silence_s: float,
) -> List[VadSegment]:
    """Merge close segments and split long ones to fit length constraints."""
    if not segments:
        return []

    # Merge segments separated by short silence
    merged: List[VadSegment] = []
    current = segments[0]
    for seg in segments[1:]:
        if seg.start - current.end <= merge_silence_s:
            current = VadSegment(current.start, seg.end)
        else:
            merged.append(current)
            current = seg
    merged.append(current)

    # Split long segments and drop too-short segments
    normalized: List[VadSegment] = []
    for seg in merged:
        duration = seg.duration
        if duration < min_speech_s:
            continue
        if duration <= max_speech_s:
            normalized.append(seg)
            continue

        # Split into max_speech_s chunks
        start = seg.start
        while start < seg.end:
            end = min(start + max_speech_s, seg.end)
            chunk = VadSegment(start, end)
            if chunk.duration >= min_speech_s:
                normalized.append(chunk)
            start = end

    return normalized

