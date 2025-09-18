import sys
from agent import app
from langchain_core.messages import HumanMessage, AIMessage

print("Email Agent CLI. Type 'exit' to quit.")

while True:
    try:
        query = input("You: ")
        if query.lower() == 'exit':
            sys.exit("Exiting.")

        inputs = {"messages": [HumanMessage(content=query)]}

        print("Agent: ", end="", flush=True)
        full_response = ""
        # The streaming loop now correctly handles different event types
        for event in app.stream(inputs):
            # We only want to display outputs from the 'agent' node
            if "agent" in event:
                message = event["agent"]["messages"][-1]

                # Check if it's an AIMessage before accessing attributes
                if isinstance(message, AIMessage):
                    if message.tool_calls:
                        # Print tool calls for transparency
                        tool_name = message.tool_calls[0]['name']
                        print(f"\n[Calling tool: {tool_name}]", end="\n", flush=True)
                    elif message.content:
                        # Stream the final response
                        new_content = message.content.replace(full_response, "", 1)
                        print(new_content, end="", flush=True)
                        full_response = message.content
        print("\n")

    except KeyboardInterrupt:
        sys.exit("\nExiting.")
    except Exception as e:
        print(f"\nAn error occurred: {e}")
