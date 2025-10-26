"""Core file operations for line-based editing."""

import os
import tempfile
from typing import Dict, Any
from difflib import unified_diff
from .buffer import get_buffer


def _detect_newline(content: str) -> str:
    """Detect the newline character used in the content."""
    if '\r\n' in content:
        return '\r\n'
    elif '\n' in content:
        return '\n'
    else:
        return '\n'  # Default to LF


def _read_file(file_path: str) -> tuple[list[str], str]:
    """
    Read file and return lines and newline character.
    
    Returns:
        (lines, newline): List of lines (without newline chars) and newline character
    """
    try:
        with open(file_path, 'r', encoding='utf-8') as f:
            content = f.read()
        
        newline = _detect_newline(content)
        lines = content.split(newline) if content else []
        
        # Remove empty last line if file ends with newline
        if lines and lines[-1] == '':
            lines = lines[:-1]
        
        return lines, newline
    except FileNotFoundError:
        raise FileNotFoundError(f"File not found: {file_path}")
    except UnicodeDecodeError:
        raise UnicodeDecodeError('utf-8', b'', 0, 1, f"File is not UTF-8 encoded: {file_path}")


def _write_file(file_path: str, lines: list[str], newline: str) -> None:
    """
    Write lines to file atomically using a temporary file.
    
    Args:
        file_path: Target file path
        lines: Lines to write (without newline characters)
        newline: Newline character to use
    """
    # Create directory if it doesn't exist
    os.makedirs(os.path.dirname(os.path.abspath(file_path)), exist_ok=True)
    
    # Write to temporary file first
    temp_fd, temp_path = tempfile.mkstemp(
        dir=os.path.dirname(os.path.abspath(file_path)),
        prefix='.tmp_',
        suffix=os.path.basename(file_path)
    )
    
    try:
        with os.fdopen(temp_fd, 'w', encoding='utf-8', newline='') as f:
            content = newline.join(lines)
            if lines:  # Add final newline if there are lines
                content += newline
            f.write(content)
        
        # Atomic replace
        os.replace(temp_path, file_path)
    except Exception:
        # Clean up temp file on error
        if os.path.exists(temp_path):
            os.unlink(temp_path)
        raise


def read_lines_impl(file_path: str, start_line: int, end_line: int) -> Dict[str, Any]:
    """
    Read specified line range from file.
    
    Args:
        file_path: Path to file
        start_line: Start line (1-indexed, inclusive)
        end_line: End line (1-indexed, inclusive)
    
    Returns:
        {
            "ok": bool,
            "text": str (if ok),
            "line_count": int (if ok),
            "error": str (if not ok)
        }
    """
    try:
        lines, newline = _read_file(file_path)
        
        # Validate range
        if start_line < 1:
            return {"ok": False, "error": "invalid_range", "message": "start_line must be >= 1"}
        if end_line < start_line:
            return {"ok": False, "error": "invalid_range", "message": "end_line must be >= start_line"}
        if start_line > len(lines):
            return {"ok": False, "error": "out_of_range", "message": f"start_line {start_line} is beyond file end (line {len(lines)})"}
        if end_line > len(lines):
            return {"ok": False, "error": "out_of_range", "message": f"end_line {end_line} is beyond file end (line {len(lines)})"}
        
        # Extract lines (convert to 0-indexed)
        selected_lines = lines[start_line - 1:end_line]
        text = newline.join(selected_lines)
        
        return {
            "ok": True,
            "text": text,
            "line_count": len(selected_lines),
            "error": None
        }
    
    except FileNotFoundError as e:
        return {"ok": False, "error": "file_not_found", "message": str(e)}
    except UnicodeDecodeError as e:
        return {"ok": False, "error": "encoding_error", "message": str(e)}
    except Exception as e:
        return {"ok": False, "error": "io_error", "message": str(e)}


def insert_lines_impl(file_path: str, after_line: int, content: str, dry_run: bool = False) -> Dict[str, Any]:
    """
    Insert content after specified line.
    
    Args:
        file_path: Path to file
        after_line: Insert after this line (0 = beginning of file)
        content: Content to insert
        dry_run: If True, only return preview without modifying file
    
    Returns:
        {
            "ok": bool,
            "lines_inserted": int (if ok),
            "preview": str (if dry_run),
            "error": str (if not ok)
        }
    """
    try:
        lines, newline = _read_file(file_path)
        
        # Validate position
        if after_line < 0:
            return {"ok": False, "error": "invalid_range", "message": "after_line must be >= 0"}
        if after_line > len(lines):
            return {"ok": False, "error": "out_of_range", "message": f"after_line {after_line} is beyond file end (line {len(lines)})"}
        
        # Split content into lines
        new_lines = content.split('\n') if content else []
        
        # Insert lines
        result_lines = lines[:after_line] + new_lines + lines[after_line:]
        
        # If dry_run, return preview without writing
        if dry_run:
            # Generate preview showing context around insertion
            preview_start = max(0, after_line - 2)
            preview_end = min(len(result_lines), after_line + len(new_lines) + 2)
            preview_lines = result_lines[preview_start:preview_end]
            
            return {
                "ok": True,
                "lines_inserted": len(new_lines),
                "dry_run": True,
                "preview": newline.join(preview_lines),
                "preview_range": f"lines {preview_start + 1}-{preview_end}",
                "error": None
            }
        
        # Write back
        _write_file(file_path, result_lines, newline)
        
        return {
            "ok": True,
            "lines_inserted": len(new_lines),
            "error": None
        }
    
    except FileNotFoundError as e:
        return {"ok": False, "error": "file_not_found", "message": str(e)}
    except UnicodeDecodeError as e:
        return {"ok": False, "error": "encoding_error", "message": str(e)}
    except Exception as e:
        return {"ok": False, "error": "io_error", "message": str(e)}


def replace_lines_impl(file_path: str, start_line: int, end_line: int, new_content: str, dry_run: bool = False) -> Dict[str, Any]:
    """
    Replace specified line range with new content.
    
    Args:
        file_path: Path to file
        start_line: Start line (1-indexed, inclusive)
        end_line: End line (1-indexed, inclusive)
        new_content: New content to replace with
        dry_run: If True, only return diff without modifying file
    
    Returns:
        {
            "ok": bool,
            "lines_replaced": int (if ok),
            "diff": str (if ok),
            "error": str (if not ok)
        }
    """
    try:
        lines, newline = _read_file(file_path)
        
        # Validate range
        if start_line < 1:
            return {"ok": False, "error": "invalid_range", "message": "start_line must be >= 1"}
        if end_line < start_line:
            return {"ok": False, "error": "invalid_range", "message": "end_line must be >= start_line"}
        if start_line > len(lines):
            return {"ok": False, "error": "out_of_range", "message": f"start_line {start_line} is beyond file end (line {len(lines)})"}
        if end_line > len(lines):
            return {"ok": False, "error": "out_of_range", "message": f"end_line {end_line} is beyond file end (line {len(lines)})"}
        
        # Store original lines for diff
        original_lines = lines.copy()
        
        # Split new content into lines
        new_lines = new_content.split('\n') if new_content else []
        
        # Replace lines (convert to 0-indexed)
        result_lines = lines[:start_line - 1] + new_lines + lines[end_line:]
        
        # Generate diff
        diff = '\n'.join(unified_diff(
            original_lines,
            result_lines,
            fromfile=file_path,
            tofile=file_path,
            lineterm=''
        ))
        
        # If dry_run, return diff without writing
        if dry_run:
            return {
                "ok": True,
                "lines_replaced": end_line - start_line + 1,
                "dry_run": True,
                "diff": diff if diff else None,
                "error": None
            }
        
        # Write back
        _write_file(file_path, result_lines, newline)
        
        return {
            "ok": True,
            "lines_replaced": end_line - start_line + 1,
            "diff": diff if diff else None,
            "error": None
        }
    
    except FileNotFoundError as e:
        return {"ok": False, "error": "file_not_found", "message": str(e)}
    except UnicodeDecodeError as e:
        return {"ok": False, "error": "encoding_error", "message": str(e)}
    except Exception as e:
        return {"ok": False, "error": "io_error", "message": str(e)}


def delete_lines_impl(file_path: str, start_line: int, end_line: int, dry_run: bool = False) -> Dict[str, Any]:
    """
    Delete specified line range.
    
    Args:
        file_path: Path to file
        start_line: Start line (1-indexed, inclusive)
        end_line: End line (1-indexed, inclusive)
        dry_run: If True, only return preview without modifying file
    
    Returns:
        {
            "ok": bool,
            "lines_deleted": int (if ok),
            "preview": str (if dry_run - shows what will be deleted),
            "error": str (if not ok)
        }
    """
    try:
        lines, newline = _read_file(file_path)
        
        # Validate range
        if start_line < 1:
            return {"ok": False, "error": "invalid_range", "message": "start_line must be >= 1"}
        if end_line < start_line:
            return {"ok": False, "error": "invalid_range", "message": "end_line must be >= start_line"}
        if start_line > len(lines):
            return {"ok": False, "error": "out_of_range", "message": f"start_line {start_line} is beyond file end (line {len(lines)})"}
        if end_line > len(lines):
            return {"ok": False, "error": "out_of_range", "message": f"end_line {end_line} is beyond file end (line {len(lines)})"}
        
        # If dry_run, return preview of what will be deleted
        if dry_run:
            deleted_lines = lines[start_line - 1:end_line]
            return {
                "ok": True,
                "lines_deleted": end_line - start_line + 1,
                "dry_run": True,
                "preview": newline.join(deleted_lines),
                "error": None
            }
        
        # Delete lines (convert to 0-indexed)
        result_lines = lines[:start_line - 1] + lines[end_line:]
        
        # Write back
        _write_file(file_path, result_lines, newline)
        
        return {
            "ok": True,
            "lines_deleted": end_line - start_line + 1,
            "error": None
        }
    
    except FileNotFoundError as e:
        return {"ok": False, "error": "file_not_found", "message": str(e)}
    except UnicodeDecodeError as e:
        return {"ok": False, "error": "encoding_error", "message": str(e)}
    except Exception as e:
        return {"ok": False, "error": "io_error", "message": str(e)}


def cut_lines_impl(file_path: str, start_line: int, end_line: int) -> Dict[str, Any]:
    """
    Cut lines to buffer and delete from file.
    
    Args:
        file_path: Path to file
        start_line: Start line (1-indexed, inclusive)
        end_line: End line (1-indexed, inclusive)
    
    Returns:
        {
            "ok": bool,
            "preview": str (if ok),
            "line_count": int (if ok),
            "error": str (if not ok)
        }
    """
    # Read lines first
    read_result = read_lines_impl(file_path, start_line, end_line)
    if not read_result["ok"]:
        return read_result
    
    # Store in buffer
    buffer = get_buffer()
    buffer.set(read_result["text"])
    
    # Delete from file
    delete_result = delete_lines_impl(file_path, start_line, end_line)
    if not delete_result["ok"]:
        return delete_result
    
    return {
        "ok": True,
        "preview": buffer.preview(),
        "line_count": buffer.line_count(),
        "error": None
    }


def copy_lines_impl(file_path: str, start_line: int, end_line: int) -> Dict[str, Any]:
    """
    Copy lines to buffer (file unchanged).
    
    Args:
        file_path: Path to file
        start_line: Start line (1-indexed, inclusive)
        end_line: End line (1-indexed, inclusive)
    
    Returns:
        {
            "ok": bool,
            "preview": str (if ok),
            "line_count": int (if ok),
            "error": str (if not ok)
        }
    """
    # Read lines
    read_result = read_lines_impl(file_path, start_line, end_line)
    if not read_result["ok"]:
        return read_result
    
    # Store in buffer
    buffer = get_buffer()
    buffer.set(read_result["text"])
    
    return {
        "ok": True,
        "preview": buffer.preview(),
        "line_count": buffer.line_count(),
        "error": None
    }


def paste_buffer_impl(file_path: str, after_line: int) -> Dict[str, Any]:
    """
    Paste buffer content at specified position.
    
    Args:
        file_path: Path to file
        after_line: Insert after this line (0 = beginning of file)
    
    Returns:
        {
            "ok": bool,
            "lines_inserted": int (if ok),
            "diff": str (if ok),
            "error": str (if not ok)
        }
    """
    buffer = get_buffer()
    
    if buffer.is_empty():
        return {"ok": False, "error": "buffer_empty", "message": "Buffer is empty"}
    
    content = buffer.get()
    
    # Use insert_lines_impl
    insert_result = insert_lines_impl(file_path, after_line, content)
    
    if insert_result["ok"]:
        # Generate diff for visibility
        try:
            lines, _ = _read_file(file_path)
            from_lines = lines[:after_line] + lines[after_line:]
            to_lines = lines
            
            diff = '\n'.join(unified_diff(
                from_lines,
                to_lines,
                fromfile=file_path,
                tofile=file_path,
                lineterm=''
            ))
            
            insert_result["diff"] = diff if diff else None
        except Exception:
            insert_result["diff"] = None
    
    return insert_result


def show_buffer_impl() -> Dict[str, Any]:
    """
    Show current buffer content.
    
    Returns:
        {
            "ok": bool,
            "content": str | None,
            "line_count": int,
            "error": None
        }
    """
    buffer = get_buffer()
    
    return {
        "ok": True,
        "content": buffer.get(),
        "line_count": buffer.line_count(),
        "error": None
    }


def move_lines_impl(src_file: str, start_line: int, end_line: int, 
                    dst_file: str, after_line: int, dry_run: bool = False) -> Dict[str, Any]:
    """
    Move lines from one file to another (cut + paste).
    
    Args:
        src_file: Source file path
        start_line: Start line (1-indexed, inclusive)
        end_line: End line (1-indexed, inclusive)
        dst_file: Destination file path
        after_line: Insert after this line in destination (0 = beginning)
        dry_run: If True, only show preview without modifying files
    
    Returns:
        {
            "ok": bool,
            "lines_moved": int (if ok),
            "preview": str (if dry_run - shows what will be moved),
            "error": str (if not ok)
        }
    """
    # If dry_run, just read and show preview
    if dry_run:
        read_result = read_lines_impl(src_file, start_line, end_line)
        if not read_result["ok"]:
            return read_result
        
        return {
            "ok": True,
            "lines_moved": read_result["line_count"],
            "dry_run": True,
            "preview": read_result["text"],
            "source": f"{src_file}:{start_line}-{end_line}",
            "destination": f"{dst_file}:after line {after_line}",
            "error": None
        }
    
    # Cut from source
    cut_result = cut_lines_impl(src_file, start_line, end_line)
    if not cut_result["ok"]:
        return cut_result
    
    # Paste to destination
    paste_result = paste_buffer_impl(dst_file, after_line)
    if not paste_result["ok"]:
        return paste_result
    
    return {
        "ok": True,
        "lines_moved": cut_result["line_count"],
        "error": None
    }

