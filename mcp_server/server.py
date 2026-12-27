"""
Firestore MCP server — exposes personal knowledge base as MCP tools.

Runs with stdio transport (ADK spawns it as a subprocess):
    python -m mcp_server.server

Or standalone for testing:
    mcp dev mcp_server/server.py
"""

import os
from dotenv import load_dotenv

load_dotenv()

from mcp.server.fastmcp import FastMCP
from mcp_server.embeddings import embed
from mcp_server.firestore_client import search_knowledge_base


# Could use regular MCP, but using FastMCP here does help 
# reduce the amount of boilerplate/repetitive code
mcp = FastMCP("resume-firestore-mcp")


# Create an MCP tool using the decorator
@mcp.tool()
def search_documents(query: str) -> str:
    """Search the personal knowledge base — resume, bio, projects, and interests.

    Call this for ANY question about the site owner's professional background,
    experience, skills, education, projects, or personal interests.
    Always search before answering. Use a focused query matching what was asked.

    Args:
        query: A specific search query, e.g. "software engineering experience"
               or "machine learning projects" or "education background".

    Returns:
        Relevant text excerpts from the personal documents stored in Firestore.
    """
    query_embedding = embed(query)
    results = search_knowledge_base(query_embedding)

    if not results:
        return "No relevant information found in the knowledge base."

    return "\n\n".join(f"[{r['source']}]\n{r['text']}" for r in results)


if __name__ == "__main__":
    # run the MCP server locally, so it listens via the standard input/output (stdio)
    mcp.run(transport="sse") 
