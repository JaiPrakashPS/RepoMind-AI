from sentence_transformers import SentenceTransformer
import numpy as np

class LocalEmbedder:
    def __init__(self, model_name="all-MiniLM-L6-v2"):
        self.model_name = model_name
        self._model = None

    @property
    def model(self):
        """Lazy load the sentence-transformer model."""
        if self._model is None:
            print(f"Loading sentence-transformer model: {self.model_name}...")
            # This will download the model (~90MB) on first run and cache it locally
            self._model = SentenceTransformer(self.model_name)
        return self._model

    def embed_documents(self, texts: list[str]) -> list[list[float]]:
        """Embed a list of documents/code snippets."""
        if not texts:
            return []
        embeddings = self.model.encode(texts, show_progress_bar=False)
        return [emb.tolist() for emb in embeddings]

    def embed_query(self, text: str) -> list[float]:
        """Embed a single query string."""
        embedding = self.model.encode(text, show_progress_bar=False)
        return embedding.tolist()
        
    def __call__(self, input_texts):
        """Allows embedding function to be passed directly to ChromaDB if desired."""
        return self.embed_documents(input_texts)
