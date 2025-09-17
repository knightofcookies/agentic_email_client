# app.py
import streamlit as st
from langchain_core.messages import HumanMessage, AIMessage
from agent import app # Import our compiled LangGraph agent

st.set_page_config(page_title="Email Agent", page_icon="📧")
st.title("📧 Agentic Email Assistant")

# Initialize chat history in session state
if "messages" not in st.session_state:
    st.session_state.messages = [
        AIMessage(content="Hello! How can I help you with your Gmail today?")
    ]

# Display past messages
for msg in st.session_state.messages:
    if isinstance(msg, AIMessage):
        st.chat_message("ai").write(msg.content)
    else:
        st.chat_message("user").write(msg.content)

# Get user input
if prompt := st.chat_input("What would you like to do?"):
    st.session_state.messages.append(HumanMessage(content=prompt))
    st.chat_message("user").write(prompt)

    # The agent needs the entire conversation history to have memory
    inputs = {"messages": st.session_state.messages}

    # Use st.chat_message as a context manager to draw the AI chat bubble
    with st.chat_message("ai"):
        # Create a placeholder for the streaming response
        placeholder = st.empty()
        
        full_response = ""
        
        # Stream the events from the LangGraph agent
        for event in app.stream(inputs):
            # The 'agent' key corresponds to the 'call_model' node in our graph
            if "agent" in event:
                # The message is the full AIMessage from the agent's last step
                message = event["agent"]["messages"][-1]
                
                # Check if the message has content to display
                if message.content:
                    # Update the full response with the latest content
                    full_response = message.content
                    # Display the streamed content with a blinking cursor
                    placeholder.markdown(full_response + "▌")

        # After the loop, display the final, complete response without the cursor
        placeholder.markdown(full_response)
        
        # Add the final AI response to the session history
        if full_response:
            st.session_state.messages.append(AIMessage(content=full_response))