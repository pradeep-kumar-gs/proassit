"""File parsers for meeting notes and transcripts."""

import re


def parse_txt(content: str) -> str:
    """Parse plain text meeting notes. Returns cleaned text."""
    # Remove excessive blank lines
    cleaned = re.sub(r"\n{3,}", "\n\n", content.strip())
    return cleaned


def parse_vtt(content: str) -> str:
    """Parse WebVTT subtitle files (Google Meet, Zoom exports).

    Strips WEBVTT header, timestamps, and merges speaker lines.
    """
    lines = content.strip().split("\n")
    transcript_lines = []
    # Pattern for VTT timestamps: 00:00:00.000 --> 00:00:05.500
    timestamp_pattern = re.compile(r"\d{2}:\d{2}:\d{2}\.\d{3}\s*-->\s*\d{2}:\d{2}:\d{2}\.\d{3}")

    for line in lines:
        line = line.strip()
        # Skip WEBVTT header, blank lines, timestamp lines, and cue identifiers
        if not line:
            continue
        if line == "WEBVTT":
            continue
        if timestamp_pattern.match(line):
            continue
        if line.isdigit():
            continue
        transcript_lines.append(line)

    # Merge consecutive lines from the same speaker
    merged = []
    for line in transcript_lines:
        if merged and not re.match(r"^[A-Za-z\s]+:", line):
            # Continuation of previous speaker
            merged[-1] += " " + line
        else:
            merged.append(line)

    return "\n".join(merged)


def parse_srt(content: str) -> str:
    """Parse SRT subtitle files (common export format).

    Strips sequence numbers, timestamps, and merges speaker lines.
    """
    lines = content.strip().split("\n")
    transcript_lines = []
    # Pattern for SRT timestamps: 00:00:00,000 --> 00:00:05,500
    timestamp_pattern = re.compile(r"\d{2}:\d{2}:\d{2},\d{3}\s*-->\s*\d{2}:\d{2}:\d{2},\d{3}")

    for line in lines:
        line = line.strip()
        if not line:
            continue
        if line.isdigit():
            continue
        if timestamp_pattern.match(line):
            continue
        transcript_lines.append(line)

    # Merge consecutive lines from the same speaker
    merged = []
    for line in transcript_lines:
        if merged and not re.match(r"^[A-Za-z\s]+:", line):
            merged[-1] += " " + line
        else:
            merged.append(line)

    return "\n".join(merged)


def parse_file(content: str, filename: str) -> str:
    """Route to the appropriate parser based on file extension."""
    ext = filename.rsplit(".", 1)[-1].lower() if "." in filename else ""

    parsers = {
        "txt": parse_txt,
        "vtt": parse_vtt,
        "srt": parse_srt,
    }

    parser = parsers.get(ext)
    if parser is None:
        raise ValueError(f"Unsupported file format: .{ext}. Supported: {', '.join(parsers.keys())}")

    return parser(content)
