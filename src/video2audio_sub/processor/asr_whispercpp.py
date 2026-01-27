"""Whisper.cpp integration for ASR transcription."""

import json
import subprocess
from dataclasses import dataclass
from pathlib import Path
from typing import Dict, Optional


@dataclass
class WhisperResult:
    """Transcription result from whisper.cpp."""

    text: str
    language: str
    avg_logprob: Optional[float]
    no_speech_prob: Optional[float]
    duration: Optional[float]


def transcribe_audio(
    audio_path: str,
    model_path: str,
    whisper_bin: str = "whisper",
    language: str = "auto",
    threads: int = 4,
    output_dir: Optional[str] = None,
) -> WhisperResult:
    """Transcribe a single WAV file using whisper.cpp CLI.

    Args:
        audio_path: Path to WAV audio file (16kHz mono recommended).
        model_path: Path to whisper.cpp model file (e.g., ggml-base.bin).
        whisper_bin: Path to whisper.cpp binary (default: "whisper" in PATH).
        language: Language code or "auto".
        threads: Number of threads to use.
        output_dir: Optional directory for JSON output.

    Returns:
        WhisperResult with text and metadata.
    """
    audio_path = str(audio_path)
    model_path = str(model_path)

    audio_file = Path(audio_path)
    if not audio_file.exists():
        raise FileNotFoundError(f"Audio file not found: {audio_path}")

    if output_dir:
        output_base = Path(output_dir) / audio_file.stem
    else:
        output_base = audio_file.with_suffix("")

    json_path = str(output_base) + ".json"

    cmd = [
        whisper_bin,
        "-m",
        model_path,
        "-f",
        audio_path,
        "-oj",
        "-of",
        str(output_base),
        "-t",
        str(threads),
    ]

    if language:
        cmd.extend(["-l", language])

    try:
        subprocess.run(cmd, check=True, capture_output=True, text=True)
    except subprocess.CalledProcessError as e:
        raise RuntimeError(f"whisper.cpp failed: {e.stderr or e.stdout or str(e)}")

    if not Path(json_path).exists():
        raise RuntimeError(f"whisper.cpp did not produce JSON output: {json_path}")

    return _parse_whisper_json(json_path)


def _parse_whisper_json(json_path: str) -> WhisperResult:
    """Parse whisper.cpp JSON output."""
    with open(json_path, "r", encoding="utf-8") as f:
        data = json.load(f)

    text = (data.get("text") or "").strip()
    language = data.get("language") or "unknown"

    segments = data.get("segments", [])
    avg_logprob = None
    no_speech_prob = None
    duration = None

    if segments:
        logprobs = [seg.get("avg_logprob") for seg in segments if seg.get("avg_logprob") is not None]
        no_speech_probs = [
            seg.get("no_speech_prob") for seg in segments if seg.get("no_speech_prob") is not None
        ]
        durations = [seg.get("end", 0) - seg.get("start", 0) for seg in segments]

        if logprobs:
            avg_logprob = sum(logprobs) / len(logprobs)
        if no_speech_probs:
            no_speech_prob = sum(no_speech_probs) / len(no_speech_probs)
        if durations:
            duration = sum(durations)

    return WhisperResult(
        text=text,
        language=language,
        avg_logprob=avg_logprob,
        no_speech_prob=no_speech_prob,
        duration=duration,
    )

