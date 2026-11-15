from langchain.chat_models import init_chat_model
from langchain.agents import create_agent
from langchain.messages import HumanMessage

SYSTEM = "You are helpful Ai Clause Agent"

llm = init_chat_model(
    model="qwen2.5:3b",
    model_provider="ollama",
    temperature=0.1
)

agent = create_agent(
    model = llm,
    tools =[],
    system_prompt=SYSTEM
)

query = input("Query: ")

messages = [
    {"role":"user", "content":query}
]

result = agent.invoke({"messages": [HumanMessage(query)]})
print(result["messages"][-1].text)
