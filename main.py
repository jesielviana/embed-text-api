from fastapi import FastAPI, HTTPException
from pydantic import BaseModel
from sentence_transformers import SentenceTransformer
from typing import List
import torch

app = FastAPI(title="Text Embedding API", description="API for generating text embeddings using sentence-transformers")

MODEL_NAME = "sentence-transformers/paraphrase-multilingual-mpnet-base-v2"

class TextRequest(BaseModel):
    text: str

class EmbeddingResponse(BaseModel):
    embedding: List[float]
    dimension: int
    model: str

# Global variable for the model
model = None

@app.on_event("startup")
def load_model():
    global model
    print(f"Loading model: {MODEL_NAME}...")
    # Use GPU if available, otherwise CPU
    device = "cuda" if torch.cuda.is_available() else "cpu"
    model = SentenceTransformer(MODEL_NAME, device=device)
    print("Model loaded successfully.")

@app.get("/")
async def root():
    return {"message": "Text Embedding API", "model": MODEL_NAME, "dimension": model.get_sentence_embedding_dimension()}


@app.post("/embed", response_model=EmbeddingResponse)
async def get_embedding(request: TextRequest):
    if model is None:
        raise HTTPException(status_code=503, detail="Model not loaded yet")
    
    try:
        # Generate embedding Pre-normalized
        embedding = model.encode(request.text, normalize_embeddings=True)
        
        # Convert to list of floats
        embedding_list = embedding.tolist()
        
        return EmbeddingResponse(
            embedding=embedding_list,
            dimension=len(embedding_list),
            model=MODEL_NAME
        )
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Error generating embedding: {str(e)}")

@app.get("/health")
async def health_check():
    return {"status": "healthy", "model": MODEL_NAME}

if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="0.0.0.0", port=8000)
