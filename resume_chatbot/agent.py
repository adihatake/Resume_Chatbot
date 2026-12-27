import os
from google.adk.agents import Agent

# Get Google ADK's MCP tools to call the MCP server
from google.adk.tools.mcp_tool.mcp_toolset import MCPToolset, StdioServerParameters


# For now, just create a simple chatbot agent
root_agent = Agent(
    name="resume_agent",
    model="gemini-2.0-flash",
    description="Answers questions about the site owner's professional background and personal interests.",
    instruction="""You are a friendly AI assistant on a personal website.
    Answer questions about the site owner's work experience, education, skills,
    projects, and personal interests.

    For every question about the person:
    1. Call search_documents with a focused, specific query
    2. Base your answer only on what the documents say — do not invent details
    3. Be warm and conversational — 2 to 4 sentences unless the user asks for more
    4. If the documents don't cover something, say so and suggest contacting directly

    Do not answer questions unrelated to the site owner.""",
    # Define the tools that the agent can use
    tools=[
        # In Google ADK, use the MCPToolset. 
        MCPToolset( 
            connection_params=StdioServerParameters(
                command="python",
                args=["-m", "mcp_server.server"],
                env={k: v for k, v in os.environ.items()},
            )
        )
    ],
)
