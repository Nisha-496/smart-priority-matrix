# Deployment

The `Dockerfile` builds the website and serves it together with the API. `render.yaml` describes the service for Render.

1. Create a PostgreSQL database and copy its connection string.
2. In Render, choose New, then Blueprint, and select this repository.
3. Set `DATABASE_URL` to the connection string. `SECRET_KEY` is generated.

Notes:

- Do not run `seed_demo.py` against a public database, because the demo password is public.
- Without `AI_BASE_URL` and `AI_MODEL` the site uses rule-based suggestions.
- Keep API keys in the host's environment settings, never in the repository.

## Local model

```powershell
docker run -d --name spm-ollama -p 127.0.0.1:11434:11434 -v spm-ollama:/root/.ollama ollama/ollama
docker exec spm-ollama ollama pull qwen2.5:3b
```

Then in `backend/.env`:

```
AI_BASE_URL=http://localhost:11434/v1
AI_MODEL=qwen2.5:3b
AI_TIMEOUT=240
```
