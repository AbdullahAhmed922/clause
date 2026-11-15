from datetime import date
import sqlite3
from langchain.agents import create_agent
from langchain.messages import HumanMessage
from langchain.tools import tool
from langgraph.checkpoint.sqlite import SqliteSaver

from app.services.chat import RAGService

SYSTEM = "You are helpful Ai Clause Agent"


conn =sqlite3.connect(database="memory.db",check_same_thread=False)
checkpointer = SqliteSaver(conn)

class ClauseAgent:
    def __init__(self) -> None:
        self.rag = RAGService

        @tool(response_format="content_and_artifact")
        def search_handbook(query:str):
            results = self.rag.store.similarity_search_with_score(
                query = query, k = self.rag.settings.top_k
            )
            if not results:
                return "Nothing Found", []

            texts = []
            sources = []

            for doc, score in results:
                texts.append(doc.page_content)
                sources.append({"source": doc.metadat.get("source"),
                                "page":doc.metadata.get*("page"),
                                "score": round(number=score,ndigits=4)}
                )

            text = "\n\n".join(texts)

            return text, sources
    def ask(self,question,thread_id:str) -> Any:
        config = {"configurable":{thread_id = thread_id}}
        self.agent = create_agent(
            model = self.rag.llm,
            tools =[],
            system_prompt=SYSTEM
        )

# query = input("Query: ")

# messages = [
#     {"role":"user", "content":query}
# ]

# result = agent.invoke({"messages": [HumanMessage(query)]})
# print(result["messages"][-1].text)
