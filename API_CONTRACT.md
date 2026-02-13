# API Contract

This document defines the API contract for the embeddings service.

## Base URL

`http://<host>:8000`

---

**OpenAI-Compatible Endpoint**
> [https://developers.openai.com/api/reference/resources/embeddings/methods/create](https://openrouter.ai/docs/api/api-reference/embeddings/create-embeddings)

### Create Embeddings

**Endpoint:** `POST /v1/embeddings`  
**Content-Type:** `application/json`

### Request Body

```/dev/null/request.json#L1-20
{
  "input": "hello world",
  "model": "text-embedding-3-large",
  "dimensions": 768,
  "encoding_format": "float",
  "user": "user_123"
}
```

#### Fields

- `input` **(required)**: `string | string[]`
  - A non-empty string, or a non-empty array of non-empty strings.
- `model` *(optional)*: `string`
  - Accepted for compatibility. The server uses its configured model internally.
- `encoding_format` *(optional)*: `string`
  - Only `"float"` is supported.
  - Default: `"float"`.
- `dimensions` *(optional)*: `integer`
  - Included for compatibility with OpenAI contract.
  - Currently **not supported** by this server (returns `400` if provided).
- `user` *(optional)*: `string`
  - End-user identifier, accepted for compatibility.

---

### Success Response (`200 OK`)

```/dev/null/response.json#L1-40
{
  "object": "list",
  "data": [
    {
      "object": "embedding",
      "embedding": [0.0123, -0.0456, 0.0789],
      "index": 0
    }
  ],
  "model": "sentence-transformers/paraphrase-multilingual-mpnet-base-v2",
  "usage": {
    "prompt_tokens": 2,
    "total_tokens": 2
  }
}
```

#### Response Fields

- `object`: `"list"`
- `data`: `EmbeddingItem[]`
  - `object`: `"embedding"`
  - `embedding`: `number[]`
  - `index`: `integer` (position of input in request)
- `model`: `string` (server model identifier)
- `usage`:
  - `prompt_tokens`: `integer`
  - `total_tokens`: `integer`

> Note: `usage` token counts are estimated by this service and may differ from OpenAI tokenizer counts.

---

### Error Responses

#### `400 Bad Request`

Returned when request contract is invalid.

Examples:
- Unsupported `encoding_format` (anything other than `"float"`).
- `dimensions` provided (currently unsupported).
- Invalid `input` (empty string, empty list, or non-string items).

Example:
```/dev/null/error-400.json#L1-8
{
  "detail": "Unsupported encoding_format. Only 'float' is supported."
}
```

#### `503 Service Unavailable`

Returned when model is not loaded yet.

```/dev/null/error-503.json#L1-8
{
  "detail": "Model not loaded yet"
}
```

#### `500 Internal Server Error`

Returned when embedding generation fails unexpectedly.

```/dev/null/error-500.json#L1-8
{
  "detail": "Error generating embedding: <reason>"
}
```

---

## Legacy Endpoint (Backward Compatibility)

### Create Embedding (Legacy)

**Endpoint:** `POST /embed`  
**Content-Type:** `application/json`

### Request Body

```/dev/null/legacy-request.json#L1-6
{
  "text": "hello world"
}
```

### Success Response (`200 OK`)

```/dev/null/legacy-response.json#L1-12
{
  "embedding": [0.0123, -0.0456, 0.0789],
  "dimension": 768,
  "model": "sentence-transformers/paraphrase-multilingual-mpnet-base-v2"
}
```

---

## Health and Info Endpoints

### `GET /health`

Returns service health status.

Example:
```/dev/null/health.json#L1-6
{
  "status": "healthy",
  "model": "sentence-transformers/paraphrase-multilingual-mpnet-base-v2"
}
```

### `GET /`

Returns basic API info including compatible endpoint.

Example:
```/dev/null/root.json#L1-10
{
  "message": "Embeddings API",
  "model": "sentence-transformers/paraphrase-multilingual-mpnet-base-v2",
  "dimension": 768,
  "compatible_endpoint": "/v1/embeddings"
}
```

---

## Notes

- Embeddings are generated normalized (`normalize_embeddings=true`).
- Server model is currently fixed to:
  - `sentence-transformers/paraphrase-multilingual-mpnet-base-v2`
- For OpenAI client compatibility, point your client to this server and use the `/v1/embeddings` route.
