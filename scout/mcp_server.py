"""MCP server, so Claude or Cursor can work with the watchlist directly. Run: python -m scout.mcp_server"""
import csv

from mcp.server.fastmcp import FastMCP

from . import diligence
from .history import DATA
from .timezone import ist_share

mcp = FastMCP("scout")


@mcp.tool()
def watchlist(min_ist_share: float = 0.25, language: str = "", limit: int = 20) -> list[dict]:
    """Young, fast-rising projects that look India-linked, ordered by stars per month."""
    rows = [r for r in csv.DictReader(open(DATA / "watchlist.csv"))
            if float(r["ist_share"]) >= min_ist_share and (not language or r["language"].lower() == language.lower())]
    return rows[:limit]


@mcp.tool()
def india_link(repo: str) -> dict:
    """Share of a project's human commits made in the +05:30 time zone."""
    return ist_share(repo) or {"error": "repository could not be read"}


@mcp.tool()
def evidence(repo: str, pypi_package: str = "", docker_image: str = "") -> dict:
    """Attention next to use: stars and Hacker News points, downloads, issues, and how concentrated the work is."""
    return diligence.pack(repo, pypi_package or None, docker_image or None)


if __name__ == "__main__":
    mcp.run()
