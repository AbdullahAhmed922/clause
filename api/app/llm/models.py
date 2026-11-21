from langchain.chat_models import init_chat_model
from app.core.config import Settings

def get_chat_model(settings: Settings):
    return init_chat_model(
        model=settings.chat_model,
        api_key=settings.chat_api_key,
        model_provider=settings.chat_provider,
        # temperature=self.settings.chat_temperature #when using gemini dont use temp and comment this and uncomment api_key and reasoning effort bcz google models auto sets the temp
        # reasoning_effort="low"
    )

def get_fallback_model(settings: Settings) -> None:
    pass



import sqlite3

from langchain.agents import create_agent
from langchain.messages import HumanMessage
from langchain.tools import tool
from langgraph.checkpoint.sqlite import SqliteSaver

from app.core.config import get_settings
from app.prompts.loaders import get_prompt
from app.llm.models import get_chat_model
from app.rag.vector_store import get_vector_store


conn = sqlite3.connect("memory.db", check_same_thread=False)
checkpointer = SqliteSaver(conn)

class ClauseAgent:
    def __init__(self) -> None:
        self.settings = get_settings()
        self.store = get_vector_store(settings=self.settings)

        @tool(response_format="content_and_artifact")
        def search_handbook(query: str):
            """Search the Clause Shop handbook for policies on orders, shipping,
            returns, refunds, payments and warranties.

            Args:
                query: Short keyword query, e.g. "return window electronics".
            """
            results = self.store.similarity_search_with_score(
                query=query, k=self.settings.top_k
            )
            if not results:
                return "Nothing found", []

            texts = []
            sources = []

            for doc, score in results:
                texts.append(doc.page_content)
                sources.append({"source": doc.metadata.get("source"),
                                "page": doc.metadata.get("page"),
                                "score": round(score, 4)})

            text = "\n\n".join(texts)

            return text, sources

        # Agentic loop
        self.agent = create_agent(
            model=get_chat_model(self.settings),
            tools=[search_handbook],
            system_prompt=get_prompt(
                name="support/system",
                version=self.settings.system_prompt_version
            ),
            checkpointer=checkpointer
        )

    def ask(self, question, thread_id: str):

        # Conversation thread
        config = {"configurable": {"thread_id": thread_id}}

        result = self.agent.invoke(
            {"messages": [HumanMessage(question)]},
            config=config
        )
        messages = result["messages"]

        # for message in messages:
        #     pass

        answer = messages[-1].text
        return answer

    def close(self):
        self.store.client.close()
