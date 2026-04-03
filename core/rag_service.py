import json
import os
import chromadb
import httpx
import time
from chromadb.utils import embedding_functions

class CustomOllamaEmbeddingFunction(embedding_functions.EmbeddingFunction):
    """
    Custom embedding function that calls Ollama's embedding API with a high timeout.
    This replaces the built-in one to handle long loading times when models are first initialized.
    """
    def __init__(self, url: str, model_name: str):
        self.url = url
        self.model_name = model_name

    def __call__(self, input: list) -> list:
        # Chroma expects a list of embeddings
        embeddings = []
        # Use a long timeout (5 minutes) for initial model loading
        with httpx.Client(timeout=300.0) as client:
            for text in input:
                try:
                    response = client.post(
                        self.url,
                        json={"model": self.model_name, "prompt": text}
                    )
                    response.raise_for_status()
                    embeddings.append(response.json()["embedding"])
                except Exception as e:
                    print(f"Error generating embedding: {e}")
                    # Fallback to zero embedding if it fails (not ideal, but prevents crash)
                    embeddings.append([0.0] * 4096) 
        return embeddings

class RAGService:
    def __init__(self, data_path: str = "data/policies", ollama_base_url: str = "http://ollama:11434", model_name: str = "llama3:8b"):
        self.data_path = data_path
        self.ollama_base_url = ollama_base_url
        self.model_name = model_name
        self.client = chromadb.PersistentClient(path="./chroma_db")
        
        # Pull model if not exists
        self._ensure_model_exists()
        
        # Use our custom embedding function with higher timeout
        self.embedding_fn = CustomOllamaEmbeddingFunction(
            url=f"{ollama_base_url}/api/embeddings",
            model_name=model_name
        )
        
        self.collection = self.client.get_or_create_collection(
            name="climate_policies",
            embedding_function=self.embedding_fn
        )
        self._ingest_data()

    def _ensure_model_exists(self):
        """Pull the model from Ollama if it doesn't already exist."""
        print(f"Ensuring model '{self.model_name}' exists in Ollama...")
        try:
            # Check if model exists
            with httpx.Client(timeout=10.0) as client:
                response = client.get(f"{self.ollama_base_url}/api/tags")
                if response.status_code == 200:
                    models = [m["name"] for m in response.json().get("models", [])]
                    # Check for both model name and model with :latest
                    if any(name.startswith(self.model_name) for name in models):
                        print(f"Model '{self.model_name}' already exists.")
                        return

            # Pull model
            print(f"Model '{self.model_name}' not found. Pulling... (this may take a few minutes)")
            with httpx.Client(timeout=None) as client:
                response = client.post(
                    f"{self.ollama_base_url}/api/pull",
                    json={"name": self.model_name},
                    timeout=None
                )
                response.raise_for_status()
            print(f"Model '{self.model_name}' pull complete.")
        except Exception as e:
            print(f"Error checking/pulling model: {e}")

    def _ingest_data(self):
        # Check if collection is empty before ingesting
        if self.collection.count() > 0:
            print("Knowledge base already populated.")
            return

        print("Ingesting policy data into ChromaDB using Ollama embeddings...")
        for filename in os.listdir(self.data_path):
            if filename.endswith(".json"):
                with open(os.path.join(self.data_path, filename), "r") as f:
                    data = json.load(f)
                    country = data["country"]
                    
                    # Add key positions
                    for i, pos in enumerate(data.get("key_positions", [])):
                        self.collection.add(
                            documents=[pos],
                            metadatas=[{"country": country, "type": "position"}],
                            ids=[f"{country.lower()}_pos_{i}"]
                        )
                    
                    # Add red lines
                    for i, red in enumerate(data.get("red_lines", [])):
                        self.collection.add(
                            documents=[red],
                            metadatas=[{"country": country, "type": "red_line"}],
                            ids=[f"{country.lower()}_red_{i}"]
                        )
        print("Ingestion complete.")

    def get_relevant_context(self, country: str, query: str, n_results: int = 2) -> str:
        # Wrap the query in a list as expected by Chroma
        results = self.collection.query(
            query_texts=[query],
            n_results=n_results,
            where={"country": country}
        )
        
        context_parts = []
        if results["documents"]:
            for doc_list in results["documents"]:
                context_parts.extend(doc_list)
        
        return "\n".join(context_parts) if context_parts else "No specific policy data found."

    def get_policy_document(self, country_code: str):
        filepath = os.path.join(self.data_path, f"{country_code.lower()}_policy.json")
        if os.path.exists(filepath):
            with open(filepath, "r") as f:
                return json.load(f)
        return None