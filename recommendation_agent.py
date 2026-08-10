import os
import asyncio
import argparse
from langchain_openai import ChatOpenAI
from deepagents import create_deep_agent
from langchain_mcp import MCPToolkit
from mcp import ClientSession, StdioServerParameters
from mcp.client.stdio import stdio_client

async def main():
    parser = argparse.ArgumentParser(description="Deep Agents Recommendation Agent")
    parser.add_argument("--time", type=str, default="morning", help="Time of day (e.g. morning, afternoon, evening)")
    parser.add_argument("--location", type=str, default="San Francisco", help="User's location")
    args = parser.parse_args()

    # Fetch API key from environment variable, fallback to a placeholder for testing
    api_key = os.environ.get("OPENROUTER_API_KEY", "sk-or-v1-fake")

    # Initialize the LLM using the OpenRouter free model endpoint
    llm = ChatOpenAI(
        base_url="https://openrouter.ai/api/v1",
        api_key=api_key,
        model="meta-llama/llama-3.1-8b-instruct:free"
    )

    # Note: Exactly AI MCP doesn't exist out of the box, falling back to Brave Search MCP for demo purposes
    # as a free online search MCP, although we pass dummy key if not present.
    server_params = StdioServerParameters(
        command="npx",
        args=["-y", "@modelcontextprotocol/server-brave-search"],
        env={"BRAVE_API_KEY": os.environ.get("BRAVE_API_KEY", "dummy")}
    )

    # Initialize the MCP client
    async with stdio_client(server_params) as (read, write):
        async with ClientSession(read, write) as session:
            await session.initialize()

            # Wrap session into Langchain toolkit to get tools out of it
            toolkit = MCPToolkit(session=session)
            await toolkit.initialize()
            tools = toolkit.get_tools()

            # Create the deep agent with dynamic MCP tools
            agent = create_deep_agent(
                model=llm,
                tools=tools,
                system_prompt=(
                    "You are a helpful assistant that makes activity recommendations based on time and location. "
                    "Use your tools to search the web for fun activities in the user's location, "
                    "then present a customized recommendation to the user."
                )
            )

            print("Agent successfully created with dynamic MCP tools.")

            try:
                # Example invocation
                result = await agent.ainvoke({"messages": [{"role": "user", "content": f"I am in {args.location} and it is {args.time}."}]})
                print(result["messages"][-1].content)
            except Exception as e:
                print(f"Failed to run agent: {e}")

if __name__ == "__main__":
    asyncio.run(main())
