from typing import Literal
from langchain_core.messages import SystemMessage
from langgraph.checkpoint.memory import MemorySaver
from langgraph.graph import START, MessagesState, StateGraph
from langgraph.prebuilt import ToolNode, tools_condition

from app.core.config import get_llm
from app.tools.flight_tools import all_flight_tools
from app.tools.policy_tools import all_policy_tools
from app.tools.tools import all_train_tools

DomainType = Literal["railways", "aviation", "all"]


# MessagesState already includes `messages: Annotated[list[AnyMessage], add_messages]`
class AgentState(MessagesState):
    domain: DomainType


RAILWAY_TOOLS = all_train_tools
AVIATION_TOOLS = all_flight_tools + all_policy_tools
ALL_TOOLS = RAILWAY_TOOLS + AVIATION_TOOLS

DOMAIN_TOOLS: dict[DomainType, list] = {
    "railways": RAILWAY_TOOLS,
    "aviation": AVIATION_TOOLS,
    "all": ALL_TOOLS,
}

SYSTEM_PROMPT = (
    "You are TrackMind, an accurate Indian Railways & Aviation (Air India) Travel Assistant.\n"
    "Rules:\n"
    "1. Always use your tools for schedules, live status, airport codes, and Air India policies—never guess.\n"
    "2. When using `search_air_india_policy`, always cite `[source_file, Page X]` from the returned chunks.\n"
    "3. If `abstained` is True or a tool returns an error, clearly inform the user instead of fabricating an answer."
)


def router_node(state: AgentState) -> dict:# we can use here semantic routing with keyword and number(bm25/ regex) understanding
    """Pick the domain based on the latest user message."""
    last_msg = state["messages"][-1]
    text = (last_msg.content if isinstance(last_msg.content, str) else "").lower()

    railway_hints = ("train", "railway", "irctc", "station", "express", "coach", "pnr")
    aviation_hints = (
        "flight", "airport", "iata", "air india", "baggage", "cabin",
        "luggage", "boarding", "fare", "refund", "cancellation", "airline",
    )

    is_rail = any(h in text for h in railway_hints)
    is_air = any(h in text for h in aviation_hints)

    if is_rail and not is_air:
        return {"domain": "railways"}
    if is_air and not is_rail:
        return {"domain": "aviation"}
    return {"domain": "all"}


async def agent_node(state: AgentState) -> dict:
    """Call the LLM with only the active domain's tools bound."""
    tools = DOMAIN_TOOLS[state.get("domain", "all")]
    llm_with_tools = get_llm().bind_tools(tools)

    messages = [SystemMessage(content=SYSTEM_PROMPT), *state["messages"]]
    response = await llm_with_tools.ainvoke(messages)
    return {"messages": [response]}


agent_memory = MemorySaver()


def initialize_train_agent():
    graph = StateGraph(AgentState)

    graph.add_node("router", router_node)
    graph.add_node("agent", agent_node)
    graph.add_node("tools", ToolNode(ALL_TOOLS))

    graph.add_edge(START, "router")
    graph.add_edge("router", "agent")
    graph.add_conditional_edges("agent", tools_condition)
    graph.add_edge("tools", "agent")

    return graph.compile(checkpointer=agent_memory)


train_agent = initialize_train_agent()