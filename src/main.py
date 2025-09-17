from agent import app
from langchain_core.messages import HumanMessage

# The first time you run this, it will open a browser window
# for you to authorize the app. A `token.json` file will be created.
inputs = {"messages": [HumanMessage(content="What are the last 3 emails I received from 'Google'?")]}

for event in app.stream(inputs):
    for value in event.values():
        print(value["messages"][-1].content)