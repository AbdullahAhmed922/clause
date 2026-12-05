# from app.services.ingestion import ingest
# from app.services.chat import RAGService

# def main() -> None:
#     rag_service = RAGService()
#     try:
#         query = input("Enter your question (or 'exit' to quit): ").strip()
#         if not query:
#             continue
#         if query.lower() in {"quit","exit","bye"}:
#             break
#         result = rag_service.ask(query)
#         print(f"AI: {result.answer}")

#         if result.sources:
#             print("Sources: ")
#             for s in result.sources:
#                 print(f"- {s.source}, page: {s.page}, score: {s.score}")
#     except(KeyboardInterrupt, EOFError):
#         print("Exiting...")

# if __name__ == "__main__":
#     # ingest()
#     main()

import asyncio
from app.services.agent import ClauseAgent


async def main():
    clause_agent = await ClauseAgent.create()
    try:
        thread_id = None
        while True:
            question = input("You: ").strip()
            if not question:
                continue

            reply = await clause_agent.ask(question, thread_id)
            thread_id = reply.thread_id

            print(f"AI: {reply.answer}")
            print(f"--- searched: {reply.searches}")
            print(f"--- pages:    {[s.page for s in reply.sources]}")

            # state = clause_agent.agent.get_state({"configurable": {"thread_id": thread_id}})
            # print(f"--- memory:     {len(state.values["messages"])} messages")
    except (KeyboardInterrupt, EOFError):
        print()
    finally:
        await clause_agent.close()


if __name__ == "__main__":
    asyncio.run(main=main())

# cd api
# uv run python -m app.cli
