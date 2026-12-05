# from contextlib import asynccontextmanager
# from typing import Annotated, AsyncIterator
# from fastapi import FastAPI, Request
# from pydantic import BaseModel, StringConstraints

# from app.services.chat import RAGService, Answer, Source

# @asynccontextmanager
# async def lifespan(app: FastAPI) -> Generator[None,Any,None]:
#     app.state.rag_service = RAGService()
#     yield
#     app.state.rag.close()

# app = FastAPI(title="Clause API",lifespan=lifespan)

# class AskQuestion(BaseModel):
#     question:Annotated[
#         str,
#         StringConstraints(strip_whitespace=True, min_length=1, max_length=2000)
#     ]
# @app.get("/")
# def health() -> dict[str:str]:
#    return {"status": "ok"}

# @app.post("/ask", response_model=Answer)
# def ask_query(body: AskQuestion,req: Request) -> None:
#     return req.app.state.rag.ask(body.question)
# from fastapi import FastAPI, Request
# from pydantic import BaseModel, StringConstraints
# from typing import Annotated, AsyncIterator
# from contextlib import asynccontextmanager
# from app.services.chat import RAGService, Answer, Source

# @asynccontextmanager
# async def lifespan(app: FastAPI) -> AsyncIterator[None]:
#     app.state.rag = RAGService()
#     yield
#     app.state.rag.close()

# app = FastAPI(title = "Clause APIs", lifespan=lifespan)


# class AskQuestion(BaseModel):
#     question: Annotated[
#         str, StringConstraints(strip_whitespace=True, min_length=1, max_length=2000)
#     ]

# @app.get(path="/")
# def health() -> dict[str, str]:
#     return {"status": "ok"}

# @app.post(path="/ask", response_model=Answer)
# def ask_query(body: AskQuestion, req: Request) -> None:
#     return req.app.state.rag.ask(body.question)

from contextlib import asynccontextmanager
from typing import Annotated

from fastapi import FastAPI, Request
from pydantic import BaseModel, StringConstraints

from app.services.chat import Answer, RAGService


@asynccontextmanager
async def lifespan(app: FastAPI):
    app.state.rag = await ClauseAgent.create()
    yield
    await app.state.close()


app = FastAPI(title="Clause APIs", lifespan=lifespan)

# origins = [
#     "http://localhost",
#     "http://localhost:8080",
#     "http://localhost:3000",
# ]


# class AskQuestion(BaseModel):
#     question: Annotated[
#         str, StringConstraints(strip_whitespace=True, min_length=1, max_length=2000)
#     ]


@app.get(path="/")
async def health() -> dict[str, str]:
    return {"status": "ok"}


@app.post(path="/ask", response_model=Answer)
async def ask_query(body: AskQuestion, req: Request) -> Answer:
    return req.app.state.agent.ask(body.question, body.thread_id)
