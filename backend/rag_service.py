import faiss
import numpy as np
from sentence_transformers import SentenceTransformer

# Load lightweight embedding model
try:
    embedder = SentenceTransformer("all-MiniLM-L6-v2")
except Exception as e:
    print(f"Failed to load sentence transformer: {e}")
    embedder = None

# FAISS setup
# all-MiniLM-L6-v2 produces 384 dimensional embeddings
dimension = 384
index = faiss.IndexFlatL2(dimension)
metadata_store = [] # To keep track of what each vector corresponds to

def add_to_rag(insight_data: dict, text_representation: str):
    """Embed text representation and add to FAISS index."""
    if embedder is None:
        return
        
    embedding = embedder.encode([text_representation])
    faiss.normalize_L2(embedding)
    
    index.add(np.array(embedding, dtype=np.float32))
    metadata_store.append(insight_data)

def retrieve_similar_context(current_text: str, top_k: int = 3) -> list:
    """Retrieve similar past interactions for RAG augmentation."""
    if embedder is None or index.ntotal == 0:
        return []
        
    query_vector = embedder.encode([current_text])
    faiss.normalize_L2(query_vector)
    
    distances, indices = index.search(np.array(query_vector, dtype=np.float32), top_k)
    
    results = []
    for i, idx in enumerate(indices[0]):
        if idx != -1 and idx < len(metadata_store):
            results.append(metadata_store[idx])
            
    return results

def format_rag_context(similar_insights: list) -> str:
    """Format retrieved insights into a string for the LLM prompt."""
    if not similar_insights:
        return "No similar historical interactions found."
        
    context = "Past similar user behavior patterns:\n"
    for i, item in enumerate(similar_insights):
        context += f"{i+1}. Engagement: {item.get('engagement_level')} - Score: {item.get('attention_score')}\n"
        context += f"   Summary: {item.get('key_content_summary')}\n"
    return context
