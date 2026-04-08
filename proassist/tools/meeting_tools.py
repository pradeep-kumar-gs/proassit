"""Tools used by the Meeting Mind sub-agent."""
from .parser import parse_txt, parse_vtt, parse_srt


def parse_transcript_file(content: str, file_format: str) -> dict:
    """Parse a meeting transcript file and return clean text ready for extraction.

    Strips timestamps, speaker numbering, and formatting from subtitle files
    (WebVTT, SRT) so the content can be analyzed as plain conversation.

    Args:
        content (str): Raw file content as a string.
        file_format (str): File format — one of 'txt', 'vtt', or 'srt'.

    Returns:
        dict: Contains 'status', 'cleaned_text', and 'format_detected'.
    """
    fmt = (file_format or "txt").lower().strip().lstrip(".")

    try:
        if fmt == "vtt":
            cleaned = parse_vtt(content)
        elif fmt == "srt":
            cleaned = parse_srt(content)
        else:
            cleaned = parse_txt(content)

        return {
            "status": "success",
            "cleaned_text": cleaned,
            "format_detected": fmt,
            "character_count": len(cleaned),
            "line_count": cleaned.count("\n") + 1,
        }
    except Exception as exc:
        return {
            "status": "error",
            "error": str(exc),
            "format_attempted": fmt,
        }
