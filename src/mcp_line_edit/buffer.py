"""Buffer management for cut/copy/paste operations."""


class BufferManager:
    """Manages a single global buffer for line operations."""
    
    def __init__(self):
        self._buffer: str | None = None
        self._line_count: int = 0
    
    def set(self, content: str) -> None:
        """Store content in buffer."""
        self._buffer = content
        self._line_count = len(content.splitlines()) if content else 0
    
    def get(self) -> str | None:
        """Get buffer content."""
        return self._buffer
    
    def clear(self) -> None:
        """Clear buffer."""
        self._buffer = None
        self._line_count = 0
    
    def is_empty(self) -> bool:
        """Check if buffer is empty."""
        return self._buffer is None
    
    def line_count(self) -> int:
        """Get number of lines in buffer."""
        return self._line_count
    
    def preview(self, max_lines: int = 5) -> str:
        """Get preview of buffer content (first N lines)."""
        if self._buffer is None:
            return ""
        
        lines = self._buffer.splitlines()
        preview_lines = lines[:max_lines]
        result = '\n'.join(preview_lines)
        
        if len(lines) > max_lines:
            result += f"\n... ({len(lines) - max_lines} more lines)"
        
        return result


# Global buffer instance
_buffer = BufferManager()


def get_buffer() -> BufferManager:
    """Get the global buffer instance."""
    return _buffer
