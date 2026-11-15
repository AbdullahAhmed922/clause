from app.services.ingestion import ingest
from app.services.chat import RAGService

def main() -> None:
    rag_service = RAGService()
    try:
        query = input("Enter your question (or 'exit' to quit): ").strip()
        if not query:
            continue
        if query.lower() in {"quit","exit","bye"}:
            break
        result = rag_service.ask(query)
        print(f"AI: {result.answer}")

        if result.sources:
            print("Sources: ")
            for s in result.sources:
                print(f"- {s.source}, page: {s.page}, score: {s.score}")
    except(KeyboardInterrupt, EOFError):
        print("Exiting...")

if __name__ == "__main__":
    # ingest()
    main()
