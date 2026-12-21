"""Local synthetic MCP server with no filesystem, network or model dependency."""

import anyio
from mcp.server.fastmcp import FastMCP

mcp = FastMCP("balaji-example")


@mcp.tool()
def echo(value: str) -> str:
    return f"Received: {value}"


@mcp.tool()
async def wait(seconds: float) -> str:
    """Bounded synthetic delay used to demonstrate cancellation."""
    if not 0 <= seconds <= 30:
        raise ValueError("Choose a delay between 0 and 30 seconds")
    await anyio.sleep(seconds)
    return "Finished waiting."


@mcp.resource("example://greeting")
def greeting() -> str:
    return "Hello from the local MCP example."


@mcp.prompt()
def greet(name: str) -> str:
    return f"Say hello to {name}."


if __name__ == "__main__":
    mcp.run(transport="stdio")
