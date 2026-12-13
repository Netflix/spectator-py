class LineBuffer:
    """Line buffer for Writers, sized in UTF-8 bytes including newline separators."""

    def __init__(self, max_size: int) -> None:
        # Each line adds its size plus one newline separator, but the first line in the
        # buffer has no separator, so an empty buffer starts at -1. This keeps a branch
        # out of append(), which runs on every meter update.
        self._size: int = -1
        self._max_size: int = max_size
        self._lines: list[str] = []

    def __len__(self) -> int:
        """Size in bytes of the UTF-8 payload that flush() would return."""
        return max(self._size, 0)

    def append(self, line: str) -> bool:
        """Add a line, and return True when the buffer has reached max_size bytes.

        The caller should then flush(). Raises UnicodeEncodeError, and leaves the buffer
        unchanged, if the line cannot be encoded as UTF-8, as with a lone surrogate.
        """
        line_size = len(line) if line.isascii() else len(line.encode("utf-8"))
        size = self._size + 1 + line_size
        self._lines.append(line)
        self._size = size
        return size >= self._max_size

    def flush(self) -> str:
        """Return the buffered lines joined by newlines, and empty the buffer.

        The payload has no trailing newline.
        """
        lines = "\n".join(self._lines)
        self._lines = []
        self._size = -1
        return lines
