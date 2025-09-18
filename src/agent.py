import os
from typing import TypedDict, Annotated, Sequence
import operator
from langchain_core.messages import BaseMessage, AIMessage
# Switch from the local Ollama to the fast Groq cloud API
from langchain_groq import ChatGroq
from langchain_core.prompts import ChatPromptTemplate
from langgraph.graph import StateGraph, END
from langgraph.prebuilt import ToolNode
from gmail_tools import search_emails, read_email_body, send_email, create_draft
from dotenv import load_dotenv

load_dotenv()

# Check if the API key is set
if not os.environ.get("GROQ_API_KEY"):
    raise ValueError("GROQ_API_KEY environment variable not set. Please get a key from https://console.groq.com/keys")

class AgentState(TypedDict):
    messages: Annotated[Sequence[BaseMessage], operator.add]

llm = ChatGroq(model="gemma2-9b-it", temperature=0)

tools = [search_emails, read_email_body, send_email, create_draft]
model = llm.bind_tools(tools)

prompt = ChatPromptTemplate.from_messages(
    [
        (
            "system",
            "You are a helpful assistant with access to tools. You must provide all required parameters for the tools you use.",
        ),
        ("placeholder", "{messages}"),
    ]
)

chain = prompt | model


def call_model(state: AgentState):
    """The primary node that calls the LLM."""
    response = chain.invoke({"messages": state["messages"]})
    return {"messages": [response]}


tool_node = ToolNode(tools)


def should_continue(state: AgentState):
    """
    Decides whether to continue or end the loop.
    This version correctly handles all message types to prevent crashes.
    """
    last_message = state["messages"][-1]

    # If the last message is not from the AI, we should always continue.
    if not isinstance(last_message, AIMessage):
        return "continue"

    # If the AI message has no tool calls, the conversation should end.
    if not last_message.tool_calls:
        return "end"

    # Otherwise, the agent has made a tool call, so we should continue to the action node.
    return "continue"


workflow = StateGraph(AgentState)

workflow.add_node("agent", call_model)
workflow.add_node("action", tool_node)

workflow.set_entry_point("agent")

workflow.add_conditional_edges(
    "agent",
    should_continue,
    {
        "continue": "action",
        "end": END,
    },
)

workflow.add_edge("action", "agent")

app = workflow.compile()
