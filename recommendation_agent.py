import os
from langchain_core.tools import tool
from langchain_openai import ChatOpenAI
from deepagents import create_deep_agent

@tool
def recommend_activity(time: str, location: str) -> str:
    """Provides an activity recommendation based on the specified time and location.

    Args:
        time: The time of day, e.g. "morning", "afternoon", "evening", "night".
        location: The location or setting, e.g. "beach", "city", "mountains", "home".
    """
    time = time.lower()
    location = location.lower()

    if "morning" in time:
        if "beach" in location:
            return "Go for a refreshing swim and walk along the shore."
        elif "mountain" in location:
            return "Take a sunrise hike."
        elif "city" in location:
            return "Grab a coffee at a local cafe and enjoy the morning bustle."
        else:
            return "Read a book and have a healthy breakfast."
    elif "afternoon" in time:
        if "beach" in location:
            return "Relax under an umbrella and read a book."
        elif "mountain" in location:
            return "Have a picnic with a great view."
        elif "city" in location:
            return "Visit a museum or art gallery."
        else:
            return "Take a quick nap or do some light exercise."
    else: # evening/night
        if "beach" in location:
            return "Have a bonfire and watch the sunset."
        elif "mountain" in location:
            return "Stargaze and enjoy a warm fire."
        elif "city" in location:
            return "Go out for a nice dinner and enjoy the nightlife."
        else:
            return "Watch a movie and relax."

def main():
    # Fetch API key from environment variable, fallback to a placeholder for testing
    api_key = os.environ.get("OPENROUTER_API_KEY", "sk-or-v1-fake")

    # Initialize the LLM using the OpenRouter free model endpoint
    llm = ChatOpenAI(
        base_url="https://openrouter.ai/api/v1",
        api_key=api_key,
        model="meta-llama/llama-3.1-8b-instruct:free"
    )

    # Create the deep agent with the recommendation tool
    agent = create_deep_agent(
        model=llm,
        tools=[recommend_activity],
        system_prompt=(
            "You are a helpful assistant that makes activity recommendations based on time and location. "
            "Use the provided tool to get a recommendation and then present it nicely to the user."
        )
    )

    return agent

if __name__ == "__main__":
    try:
        agent = main()
        print("Agent successfully created:", agent)

        # Example invocation
        result = agent.invoke({"messages": [{"role": "user", "content": "I am at the beach and it is morning."}]})
        print(result["messages"][-1].content)

    except Exception as e:
        print(f"Failed to create agent: {e}")
