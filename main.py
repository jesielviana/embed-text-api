from typing import Dict, List, Optional, Union

import torch
from fastapi import FastAPI, HTTPException
from pydantic import BaseModel, Field
from sentence_transformers import SentenceTransformer

app = FastAPI(
    title="Embeddings API (OpenAI-compatible contract)",
    description="API for generating text embeddings using an OpenAI-compatible request/response schema",
)

DEFAULT_MODEL_NAME = "sentence-transformers/paraphrase-multilingual-mpnet-base-v2"

# Lazy-loaded model cache
models_cache: Dict[str, SentenceTransformer] = {}


# -----------------------------
# OpenAI-compatible schemas
# -----------------------------
class EmbeddingsRequest(BaseModel):
    input: Union[str, List[str]] = Field(
        ...,
        description="Input text to embed. Can be a single string or an array of strings.",
    )
    model: Optional[str] = Field(
        default=None,
        description="Model identifier to use for embedding generation.",
    )
    encoding_format: Optional[str] = Field(
        default="float",
        description="Encoding format for embeddings. Only 'float' is supported.",
    )
    dimensions: Optional[int] = Field(
        default=None,
        description="Optional output dimensions (accepted for compatibility but not applied).",
    )
    user: Optional[str] = Field(
        default=None,
        description="A unique identifier representing your end-user (accepted for compatibility).",
    )


class EmbeddingItem(BaseModel):
    object: str = "embedding"
    embedding: List[float]
    index: int


class Usage(BaseModel):
    prompt_tokens: int
    total_tokens: int


class EmbeddingsResponse(BaseModel):
    object: str = "list"
    data: List[EmbeddingItem]
    model: str
    usage: Usage


# -----------------------------
# Legacy schemas
# -----------------------------
class LegacyTextRequest(BaseModel):
    text: str


class LegacyEmbeddingResponse(BaseModel):
    embedding: List[float]
    dimension: int
    model: str


def estimate_tokens(text: str) -> int:
    # Lightweight approximation for compatibility with usage fields.
    if not text:
        return 0
    return max(1, len(text.split()))


def get_or_load_model(model_name: str) -> SentenceTransformer:
    if model_name in models_cache:
        return models_cache[model_name]

    try:
        device = "cuda" if torch.cuda.is_available() else "cpu"
        loaded = SentenceTransformer(model_name, device=device)
        models_cache[model_name] = loaded
        return loaded
    except Exception as e:
        raise HTTPException(
            status_code=400,
            detail=f"Unable to load model '{model_name}': {str(e)}",
        )


@app.on_event("startup")
def load_default_model():
    # Warm up default model on startup
    get_or_load_model(DEFAULT_MODEL_NAME)


@app.get("/")
async def root():
    if DEFAULT_MODEL_NAME not in models_cache:
        raise HTTPException(status_code=503, detail="Default model not loaded yet")

    default_model = models_cache[DEFAULT_MODEL_NAME]
    return {
        "message": "Embeddings API",
        "model": DEFAULT_MODEL_NAME,
        "dimension": default_model.get_sentence_embedding_dimension(),
        "compatible_endpoint": "/v1/embeddings",
    }


@app.post("/v1/embeddings", response_model=EmbeddingsResponse)
async def create_embedding(request: EmbeddingsRequest):
    if request.encoding_format not in (None, "float"):
        raise HTTPException(
            status_code=400,
            detail="Unsupported encoding_format. Only 'float' is supported.",
        )

    if request.dimensions is not None:
        raise HTTPException(
            status_code=400,
            detail="The 'dimensions' parameter is not supported by this server.",
        )

    inputs = request.input if isinstance(request.input, list) else [request.input]
    if len(inputs) == 0 or any(
        (not isinstance(x, str) or x.strip() == "") for x in inputs
    ):
        raise HTTPException(
            status_code=400,
            detail="Invalid 'input': must be a non-empty string or array of non-empty strings.",
        )

    model_name = request.model or DEFAULT_MODEL_NAME
    model = get_or_load_model(model_name)

    try:
        embeddings = model.encode(inputs, normalize_embeddings=True)

        data = [
            EmbeddingItem(
                embedding=emb.tolist(),
                index=idx,
            )
            for idx, emb in enumerate(embeddings)
        ]

        prompt_tokens = sum(estimate_tokens(t) for t in inputs)
        usage = Usage(prompt_tokens=prompt_tokens, total_tokens=prompt_tokens)

        return EmbeddingsResponse(
            data=data,
            model=model_name,
            usage=usage,
        )
    except Exception as e:
        raise HTTPException(
            status_code=500, detail=f"Error generating embedding: {str(e)}"
        )


@app.get("/health")
async def health_check():
    return {
        "status": "healthy",
        "default_model": DEFAULT_MODEL_NAME,
        "loaded_models": list(models_cache.keys()),
    }


if __name__ == "__main__":
    import uvicorn

    uvicorn.run(app, host="0.0.0.0", port=8000)
