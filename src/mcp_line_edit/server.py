"""MCP server for line-based code editing."""

import logging
import sys
from pathlib import Path
from typing import Dict, Any
from mcp.server.fastmcp import FastMCP, Context

# Add src directory to path for imports
sys.path.insert(0, str(Path(__file__).parent.parent))

from mcp_line_edit.operations import (
    read_lines_impl,
    insert_lines_impl,
    replace_lines_impl,
    delete_lines_impl,
    cut_lines_impl,
    copy_lines_impl,
    paste_buffer_impl,
    show_buffer_impl,
    move_lines_impl,
)

# Set up logging
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

# Create FastMCP app
app = FastMCP("line-edit")


@app.tool()
def read_lines(ctx: Context, file_path: str, start_line: int, end_line: int) -> Dict[str, Any]:
    """Read specified line range from a file."""
    logger.info(f"read_lines: {file_path}:{start_line}-{end_line}")
    return read_lines_impl(file_path, start_line, end_line)


@app.tool()
def insert_lines(ctx: Context, file_path: str, after_line: int, content: str, dry_run: bool = False) -> Dict[str, Any]:
    """Insert content at specified position in a file. Set dry_run=True to preview without modifying."""
    logger.info(f"insert_lines: {file_path}:{after_line} (dry_run={dry_run})")
    return insert_lines_impl(file_path, after_line, content, dry_run)


@app.tool()
def replace_lines(ctx: Context, file_path: str, start_line: int, end_line: int, new_content: str, dry_run: bool = False) -> Dict[str, Any]:
    """Replace specified line range with new content. Set dry_run=True to see diff without modifying."""
    logger.info(f"replace_lines: {file_path}:{start_line}-{end_line} (dry_run={dry_run})")
    return replace_lines_impl(file_path, start_line, end_line, new_content, dry_run)


@app.tool()
def delete_lines(ctx: Context, file_path: str, start_line: int, end_line: int, dry_run: bool = False) -> Dict[str, Any]:
    """Delete specified line range from a file. Set dry_run=True to preview what will be deleted."""
    logger.info(f"delete_lines: {file_path}:{start_line}-{end_line} (dry_run={dry_run})")
    return delete_lines_impl(file_path, start_line, end_line, dry_run)


@app.tool()
def cut_lines(ctx: Context, file_path: str, start_line: int, end_line: int) -> Dict[str, Any]:
    """Cut lines to buffer and delete from file.
    
    WARNING: This operation modifies the file. ALWAYS use copy_lines first to preview 
    the content before using cut_lines. Use show_buffer to verify what will be cut."""
    logger.info(f"cut_lines: {file_path}:{start_line}-{end_line}")
    return cut_lines_impl(file_path, start_line, end_line)


@app.tool()
def copy_lines(ctx: Context, file_path: str, start_line: int, end_line: int) -> Dict[str, Any]:
    """Copy lines to buffer (file unchanged)."""
    logger.info(f"copy_lines: {file_path}:{start_line}-{end_line}")
    return copy_lines_impl(file_path, start_line, end_line)


@app.tool()
def paste_buffer(ctx: Context, file_path: str, after_line: int) -> Dict[str, Any]:
    """Paste buffer content at specified position.
    
    WARNING: This operation modifies the file. ALWAYS use show_buffer first to verify 
    the buffer content before pasting."""
    logger.info(f"paste_buffer: {file_path}:{after_line}")
    return paste_buffer_impl(file_path, after_line)


@app.tool()
def show_buffer(ctx: Context) -> Dict[str, Any]:
    """Show current buffer content."""
    logger.info("show_buffer")
    return show_buffer_impl()


@app.tool()
def move_lines(ctx: Context, src_file: str, start_line: int, end_line: int, 
               dst_file: str, after_line: int, dry_run: bool = False) -> Dict[str, Any]:
    """Move lines from one file to another (cut + paste).
    
    WARNING: This operation modifies BOTH files. ALWAYS use dry_run=True first to preview 
    the changes before executing with dry_run=False."""
    logger.info(f"move_lines: {src_file}:{start_line}-{end_line} -> {dst_file}:{after_line} (dry_run={dry_run})")
    return move_lines_impl(src_file, start_line, end_line, dst_file, after_line, dry_run)


def main():
    """Main entry point."""
    logger.info("Starting mcp-line-edit server")
    app.run()


if __name__ == "__main__":
    main()
