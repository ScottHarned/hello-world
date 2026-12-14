import asyncio
import os
from typing import TypedDict
from langchain_ollama import ChatOllama
from langchain_mcp_adapters.client import MultiServerMCPClient
from langgraph.graph import StateGraph, START, END
from langgraph.agents import create_agent

OLLAMA_URL = os.getenv("OLLAMA_BASE_URL", "http://ollama:11434")
MCP_URL = os.getenv("MCP_BASE_SERVER_URL", "http://mcp-server:8001/mcp")

class PipelineState(TypedDict):
    """TypedDict for the state of the pipeline."""
    task: str
    research_data: str
    outputs: dict

async def main():
    # Connect to the containerized MCP server
    mcp_client = MultiServerMCPClient({
        "pipeline_tools": {"url": MCP_URL, "transport": "http"}
    })
    tools = await mcp_client.get_tools()

    # Initialize local Ollama models
    research_llm = ChatOllama(model="gemma4:e2b", base_url=OLLAMA_URL, temperature=0.1)
    writer_llm = ChatOllama(model="gemma4:e2b", base_url=OLLAMA_URL, temperature=0.3)

    # Agent 1: Tool-calling agent
    research_agent = create_agent(research_llm, tools)

    async def researcher_node(state: PipelineState) -> dict:
        result = await research_agent.ainvoke({
            "messages": [("user", f"Use your tools to investigate: {state['task']}")]
        })
        return {"research_data": result["messages"][-1].content}

    # Agent 2: Synthesizer
    async def writer_node(state: PipelineState) -> dict:
        prompt = (
            f"Based on this diagnostiic data:\n{state['research_data']}\n\n"
            "Write a concise incident summary with recommended next steps."
        )
        response = await writer_llm.ainvoke(prompt)
        return {"outputs": response.content}

    # Assemble a 2-part graph
    builder = StateGraph(PipelineState)
    builder.add_node("researcher", researcher_node)
    builder.add_node("writer", writer_node)
    builder.add_edge(START, "researcher")
    builder.add_edge("researcher", "writer")
    builder.add_edge("writer", END)

    pipeline = builder.compile()
    output = await pipeline.ainvoke({"task": "Check the status of billing-db"})
    print("\n--- FINAL OUTPUT ---\n", output["outputs"])

    if __name__ == "__main__":
        asyncio.run(main())