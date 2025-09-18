import streamlit as st
from langchain_core.messages import HumanMessage, AIMessage
from agent import app

st.set_page_config(page_title="Email Agent", page_icon="📧")
st.title("📧 Agentic Email Assistant")
st.caption("Your AI-powered assistant for managing your Gmail inbox.")

if "messages" not in st.session_state:
    st.session_state.messages = [
        AIMessage(content="Hello! How can I help you with your Gmail today? You can ask me to search emails, read specific messages, or send new emails.")
    ]

# Button to clear chat history
if st.sidebar.button("Clear Chat History"):
    st.session_state.messages = [
        AIMessage(content="Chat history cleared. How can I help you?")
    ]
    st.rerun()

# Display existing messages
for msg in st.session_state.messages:
    if isinstance(msg, AIMessage):
        st.chat_message("ai").write(msg.content)
    else:
        st.chat_message("user").write(msg.content)

# Handle new user input
if prompt := st.chat_input("What would you like to do?"):
    st.session_state.messages.append(HumanMessage(content=prompt))
    st.chat_message("user").write(prompt)

    inputs = {"messages": st.session_state.messages}

    with st.chat_message("ai"):
        # Use a spinner and a placeholder for a better UX
        with st.spinner("Thinking..."):
            placeholder = st.empty()
            full_response = ""

            for event in app.stream(inputs):
                if "agent" in event:
                    message = event["agent"]["messages"][-1]

                    # Display tool calls for transparency
                    if message.tool_calls:
                        tool_name = message.tool_calls[0]['name']
                        # Construct the markdown string safely to avoid breaking the file
                        ticks = "```"
                        tool_call_md = f"{ticks}python\n# Calling tool: {tool_name}\n...{ticks}"
                        placeholder.markdown(tool_call_md)

                    if message.content:
                        full_response = message.content
                        placeholder.markdown(full_response + "▌")

            placeholder.markdown(full_response)

        if full_response:
            st.session_state.messages.append(AIMessage(content=full_response))
