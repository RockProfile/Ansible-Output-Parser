"""Helpers for Ansible terminal output."""
import re

_SGR = re.compile(r"\x1b\[[0-9;:]*m")


def normalise_output(text: str) -> str:
    """Remove ANSI colour and styling codes and normalise terminal line endings."""
    if "\x1b" in text:
        text = _SGR.sub("", text)
    return text.replace("\r\n", "\n")
