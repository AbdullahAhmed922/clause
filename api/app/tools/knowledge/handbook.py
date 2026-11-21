from langchain.tools import tools
from langchain_qdrant import QdrantVectorStore
from app.schemas.retrieval import Source
def file_search(store: QdrantVectorStore, tok_k: int):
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

        # texts = []
        # sources = []

        # for doc, score in results:
        #     texts.append(doc.page_content)
        #     sources.append({"source": doc.metadata.get("source"),
        #                     "page": doc.metadata.get("page"),
        #                     "score": round(score, 4)})

        # text = "\n\n".join(texts)


        context = "\n\n".join(doc.page_content for doc, _ in results)  # strin
        sources=[
            Source(
                source=doc.metadata.get("source", "unknown"),
                page=doc.metadata.get("page"),
                score=round(score, 4)
            )
            for doc, score in results
        ]
        return text, sources
    return search_handbook
