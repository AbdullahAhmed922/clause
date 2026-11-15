from app.services.agent import  ClauseAgent

def main() -> None:
    clause_agent = ClauseAgent()

    try:
        thread_id = input("Conversation Name: ")
        while True:
            query = input("You: ")
            if not query:
                continue
            if query.lower() in {"quit","exit","bye"}:
                break
            result = clause_agent.ask(question=query,thread_id=thread_id)
            print(f"AI: {result}")
    except:
        pass
    finally:
        clause_agent.close()

if __name__ == "__main__":
    pass
