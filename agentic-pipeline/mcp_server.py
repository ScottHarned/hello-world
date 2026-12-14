from mcp.server.fastmcp import FastMCP

mcp = FastMCP("PipelineTools", "host=0.0.0.0", port=8001)

@mcp.tool()
def fetch_system_metrics(service_name: str) -> dict:
    """ Fetch system metrics for a given service."""
    # Placeholder implementation - replace with actual metric fetching logic
    metrics = {
        "auth_api": "Latency: 42ms, Status: Healthy",
    }
    return metrics.get(service_name, f"No metrics found for service: {service_name}")

if __name__ == "__main__":
    mcp.run(transport="http")