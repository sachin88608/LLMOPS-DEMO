from fastmcp import FastMCP
from pathlib import Path
from sys import stderr
import sys

BASE_DIR = Path(__file__).resolve().parent.parent / "docs"

mcp = FastMCP("docs")

@mcp.tool()
def list_files() -> list[str]:
    """List files in docs folder."""
    print("MCP_DOCS list_files CALLED", file=sys.stderr,flush=True)
    return [p.name for p in BASE_DIR.iterdir() if p.is_file()]

# @mcp.tool()
# def read_file(filename: str) -> str:
#     """Read a file from docs folder."""
#     print("MCP_DOCS read_file CALLED with:", filename, flush=True)
#     path = BASE_DIR / filename
#     if not path.exists():
#         raise FileNotFoundError(f"{filename} not found")
#     return path.read_text(encoding="utf-8")

@mcp.tool()
def read_file(filename: str) -> str:
    """Read a file from docs folder."""
    from sys import stderr
    print("MCP_DOCS read_file CALLED with:", filename, file=sys.stderr, flush=True)
    path = BASE_DIR / filename
    if not path.exists():
        raise FileNotFoundError(f"{filename} not found")
    return path.read_text(encoding="utf-8")

if __name__ == "__main__":
    mcp.run()


