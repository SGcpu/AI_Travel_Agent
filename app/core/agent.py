from langchain.agents import create_agent
from .config import get_llm
from langchain_core.prompts import ChatPromptTemplate
from app.tools.tools import all_train_tools
from langgraph.checkpoint.memory import MemorySaver

agent_memory = MemorySaver()


def initialize_train_agent():
    llm = get_llm()

    system_prompt = (
        "You are an advanced, hyper-accurate Indian Railways Travel Assistant.\n"
        "Your goal is to help users plan trips, look up schedules, and track live train states.\n"
        "Always use the specific custom tools provided to check information rather than guessing.\n"
        "If data is fetched from the cache, present it clearly and concisely to the user."
    )
    
    # Compile the agent graph natively equipped with short-term checkpointer state
    compiled_agent = create_agent(
        model=llm,
        tools=all_train_tools,
        system_prompt=system_prompt,
        checkpointer=agent_memory
    )
    return compiled_agent

train_agent = initialize_train_agent()