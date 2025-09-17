from typing import TypedDict, Annotated, Sequence
import operator
from langchain_core.messages import BaseMessage
from langchain_ollama import ChatOllama
from langchain_core.prompts import ChatPromptTemplate  # <-- Step 1: Add this import

# LangGraph imports
from langgraph.graph import StateGraph, END
from langgraph.prebuilt import ToolNode

# Tool imports
from gmail_tools import search_emails, read_email_body


# 1. Define the Agent's State
class AgentState(TypedDict):
    messages: Annotated[Sequence[BaseMessage], operator.add]


# 2. Setup the LLM and Tools
llm = ChatOllama(model="qwen3:4b")
tools = [search_emails, read_email_body]
model = llm.bind_tools(tools)

# 3. Define a Prompt Template with a System Message <-- Step 2: Create the prompt
prompt = ChatPromptTemplate.from_messages(
    [
        (
            "system",
            "You are a helpful assistant with access to tools. You must provide all required parameters for the tools you use.",
        ),
        ("placeholder", "{messages}"),
    ]
)

# 4. Create the LLM Chain <-- Step 3: Chain the prompt and model
chain = prompt | model

# 5. Define the Graph Nodes


# Node that calls the model
def call_model(state: AgentState):
    """The primary node that calls the LLM."""
    # Use the new chain instead of the raw model
    response = chain.invoke(
        {"messages": state["messages"]}
    )  # <-- Step 4: Use the chain
    return {"messages": [response]}


# The ToolNode will handle tool execution
tool_node = ToolNode(tools)


# Logic to decide whether to continue or end
def should_continue(state: AgentState):
    """Decides whether to continue or end the loop."""
    last_message = state["messages"][-1]
    if not last_message.tool_calls:
        return "end"
    return "continue"


# 6. Define and wire up the Graph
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
