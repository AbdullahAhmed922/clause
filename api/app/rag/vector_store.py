from langchain_qdrant import QdrantVectorStore , RetrievalMode, FastEmbedSparse
from app.core.config import Settings, get_qdrant_client, get_embeddings

def get_vector_store():
    client =  get_qdrant_client(self.settings)
    if not self.client.collection_exists(self.settings.collection):
        raise RuntimeError(f"Collection {self.settings.collection} not found.")

    return QdrantVectorStore(
            client=client,
            collection_name=settings.collection,
            embedding=get_embeddings(settings),
            sparse_embedding=FastEmbedSparse(model_name="Qdrant/bm25"),
            retrieval_mode=RetrievalMode.HYBRID,
            vector_name="dense",
            sparse_vector_name="sparse",
        )

