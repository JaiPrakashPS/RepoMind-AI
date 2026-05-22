import os
import chromadb
from chromadb.config import Settings

class VectorStoreManager:
    def __init__(self, db_path="chroma_db"):
        self.db_path = os.path.abspath(db_path)
        # Initialize persistent client
        self.client = chromadb.PersistentClient(path=self.db_path)

    def _clean_collection_name(self, name: str) -> str:
        """
        ChromaDB collection name requirements:
        - 3-63 characters
        - starts and ends with alphanumeric character
        - contains only alphanumeric, underscores or hyphens
        - no consecutive dots
        """
        cleaned = "".join(c if c.isalnum() or c in {"_", "-"} else "_" for c in name)
        # Ensure it starts/ends with alphanumeric
        cleaned = cleaned.strip("_").strip("-")
        # Ensure correct length
        if len(cleaned) < 3:
            cleaned = f"col_{cleaned}"
        if len(cleaned) > 63:
            cleaned = cleaned[:63]
        return cleaned

    def index_repository(self, repo_name: str, chunks: list, embedder, progress_callback=None) -> str:
        """
        Indexes all repository code chunks into ChromaDB.
        Re-creates the collection if it already exists to guarantee fresh contents.
        """
        collection_name = self._clean_collection_name(repo_name)
        
        # Reset or delete existing collection
        try:
            self.client.delete_collection(name=collection_name)
        except Exception:
            # Collection didn't exist, which is fine
            pass
            
        collection = self.client.create_collection(name=collection_name)
        
        if not chunks:
            return collection_name
            
        total_chunks = len(chunks)
        batch_size = 100
        
        if progress_callback:
            progress_callback(f"Computing embeddings and indexing {total_chunks} code chunks...")
            
        for i in range(0, total_chunks, batch_size):
            batch = chunks[i : i + batch_size]
            
            ids = [f"chunk_{i + idx}" for idx in range(len(batch))]
            texts = [chunk["text"] for chunk in batch]
            metadatas = [chunk["metadata"] for chunk in batch]
            
            # Generate embeddings
            embeddings = embedder.embed_documents(texts)
            
            # Add to ChromaDB
            collection.add(
                ids=ids,
                embeddings=embeddings,
                metadatas=metadatas,
                documents=texts
            )
            
            if progress_callback:
                progress_callback(f"Indexed {min(i + batch_size, total_chunks)} / {total_chunks} chunks...")
                
        return collection_name

    def similarity_search(self, collection_name: str, query: str, embedder, n_results: int = 5) -> list:
        """
        Performs semantic search in a repository collection.
        Returns a list of dicts containing documents and metadata.
        """
        collection_name = self._clean_collection_name(collection_name)
        try:
            collection = self.client.get_collection(name=collection_name)
        except Exception:
            # Collection not found
            return []
            
        query_embedding = embedder.embed_query(query)
        
        results = collection.query(
            query_embeddings=[query_embedding],
            n_results=n_results
        )
        
        formatted_results = []
        if results and "documents" in results and results["documents"]:
            docs = results["documents"][0]
            metadatas = results["metadatas"][0]
            distances = results["distances"][0] if "distances" in results else [0.0] * len(docs)
            
            for doc, meta, dist in zip(docs, metadatas, distances):
                # Distance score converted to standard similarity indicator
                # (Lower distance in L2 space means higher similarity)
                similarity = round(1.0 / (1.0 + dist), 4)
                formatted_results.append({
                    "text": doc,
                    "metadata": meta,
                    "similarity": similarity
                })
                
        return formatted_results
