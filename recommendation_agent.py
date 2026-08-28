import os
import asyncio
import argparse
from langchain_openai import ChatOpenAI
from deepagents import create_deep_agent
from langchain_mcp import MCPToolkit
from mcp import ClientSession, StdioServerParameters
from mcp.client.stdio import stdio_client

async def main():
    parser = argparse.ArgumentParser(description="Deep Agents Predictive Agent")
    parser.add_argument("--location", type=str, default="Phoenix, Arizona", help="User's location")
    args = parser.parse_args()

    # Fetch API key from environment variable, fallback to a placeholder for testing
    api_key = os.environ.get("OPENROUTER_API_KEY", "sk-or-v1-fake")

    # Initialize the LLM using the OpenRouter free model endpoint
    llm = ChatOpenAI(
        base_url="https://openrouter.ai/api/v1",
        api_key=api_key,
        model="meta-llama/llama-3.1-8b-instruct:free"
    )

    # We use the Brave Search MCP server for online data retrieval (e.g., weather forecasts, gas prices)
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
                    "You are a helpful predictive assistant that analyzes physical phenomena or market trends. "
                    "Use your search tools to find weather forecasts, gas prices, or other relevant data for the user's location. "
                    "Make a prediction (e.g., peak temperature for AC precooling, or gas price trends) and provide a recommendation. "
                    "Then, when asked, use your tools again to observe the current actual conditions and evaluate the accuracy of your prediction."
                )
            )

            print("Agent successfully created with dynamic MCP tools.")

            try:
                # Phase 1: Prediction
                print("\n--- Phase 1: Prediction ---")
                prediction_prompt = f"I am in {args.location}. Based on today's weather forecast, should I precool my house right now? Predict the peak temperature."
                print(f"User: {prediction_prompt}")

                result = await agent.ainvoke({"messages": [{"role": "user", "content": prediction_prompt}]})
                prediction_response = result["messages"][-1].content
                print(f"\nAgent: {prediction_response}")

                # Phase 2: Observation
                print("\n--- Phase 2: Observation ---")
                observation_prompt = "Now, observe the current actual temperature and compare it against your earlier forecast. Is your prediction on track?"
                print(f"User: {observation_prompt}")

                # Pass the previous messages to maintain context
                messages = result["messages"]
                messages.append({"role": "user", "content": observation_prompt})

                result2 = await agent.ainvoke({"messages": messages})
                observation_response = result2["messages"][-1].content
                print(f"\nAgent: {observation_response}")

            except Exception as e:
                print(f"Failed to run agent: {e}")

if __name__ == "__main__":
    asyncio.run(main())
