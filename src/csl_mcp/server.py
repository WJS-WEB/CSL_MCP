from typing import Any

from mcp.server.fastmcp import FastMCP

from .config import get_db_path
from .service import PaperService

mcp = FastMCP("csl")
service = PaperService(get_db_path())


@mcp.tool()
def search_papers(
    query: str,
    limit: int = 10,
    category: str | None = None,
    discipline: str | None = None,
) -> dict[str, Any]:
    """Search CSL papers by title, abstract and keywords."""
    return service.search_papers(query, limit, category, discipline)


@mcp.tool()
def get_paper(paper_id: str) -> dict[str, Any]:
    """Get one CSL paper by id."""
    return service.get_paper(paper_id)


@mcp.tool()
def list_categories() -> dict[str, Any]:
    """List CSL categories with counts."""
    return service.list_categories()


@mcp.tool()
def list_disciplines(category: str | None = None) -> dict[str, Any]:
    """List CSL disciplines with counts. Optionally filter by category."""
    return service.list_disciplines(category)


@mcp.tool()
def get_dataset_statistics() -> dict[str, Any]:
    """Get CSL dataset statistics from the local SQLite database."""
    return service.dataset_statistics()


@mcp.resource("csl://dataset/info")
def dataset_info() -> str:
    """Read CSL dataset information."""
    return (
        "CSL is a Chinese Scientific Literature dataset containing paper metadata "
        "such as title, abstract, keywords, category and discipline. This MCP server "
        "uses a local SQLite database built from CSL json/jsonl/tsv files."
    )


def main() -> None:
    mcp.run()


if __name__ == "__main__":
    main()
