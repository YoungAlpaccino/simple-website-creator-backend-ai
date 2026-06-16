<div align="center">

# ◆ SiteCreator — Backend

### FastAPI service powering auth, projects, AI generation, and publishing.

[![Python](https://img.shields.io/badge/Python-3.11+-3776AB?logo=python&logoColor=white)](https://www.python.org/)
[![FastAPI](https://img.shields.io/badge/FastAPI-009688?logo=fastapi&logoColor=white)](https://fastapi.tiangolo.com/)
[![SQLModel](https://img.shields.io/badge/SQLModel-7E56C2?logo=databricks&logoColor=white)](https://sqlmodel.tiangolo.com/)
[![License: MIT](https://img.shields.io/badge/License-MIT-blue.svg)](LICENSE)

</div>

> Part of **[SiteCreator](../README.md)**. This is the API only — the UI lives in
> [`../frontend`](../frontend).

---

## ✨ What it does

- 🔐 **Auth** — email + password, hashed with bcrypt, JWT access tokens.
- 🗂️ **Projects** — per-user CRUD for sites (name, prompt, generated HTML).
- 🪄 **AI generation** — streams a complete landing page from a pluggable LLM
  provider as Server-Sent Events.
- 🌍 **Publishing** — gives each site a unique public slug at `/p/{slug}`.

---

## 🚀 Setup

```bash
cd backend
python -m venv .venv
# Windows:  .venv\Scripts\activate   |   macOS/Linux:  source .venv/bin/activate
pip install -r requirements.txt

cp .env.example .env          # then edit (see Configuration below)
uvicorn app.main:app --reload --port 8000
```

- API: **http://localhost:8000**
- Interactive docs (Swagger UI): **http://localhost:8000/docs**

Generate a strong `SECRET_KEY`:

```bash
python -c "import secrets; print(secrets.token_urlsafe(48))"
```

---

## ⚙️ Configuration

All settings come from environment variables (`.env`). See
[`.env.example`](.env.example) for the full, commented list.

| Variable | Default | Purpose |
| -------- | ------- | ------- |
| `SECRET_KEY` | _(insecure dev value)_ | Signs JWT tokens — **set this** |
| `CORS_ORIGINS` | `http://localhost:5173` | Allowed frontend origins |
| `DATABASE_URL` | `sqlite:///./sitecreator.db` | Database connection |
| `ACCESS_TOKEN_EXPIRE_MINUTES` | `10080` | Token lifetime (7 days) |
| `LLM_PROVIDER` | `ollama` | `ollama` · `gemini` · `groq` · `claude` |

### AI providers

| Provider | Cost | Key var | Model var |
| -------- | ---- | ------- | --------- |
| `ollama` | Free, local, no key | – | `OLLAMA_MODEL` (`llama3.1`) |
| `gemini` | Free tier | `GEMINI_API_KEY` | `GEMINI_MODEL` |
| `groq`   | Free tier | `GROQ_API_KEY` | `GROQ_MODEL` |
| `claude` | Paid | `ANTHROPIC_API_KEY` | `CLAUDE_MODEL` |

Verify the active provider any time:

```bash
curl http://localhost:8000/api/health
# { "status": "ok", "provider": "ollama", "ai_configured": true, ... }
```

---

## 📡 Endpoints

| Method | Endpoint | Auth | Description |
| ------ | -------- | :--: | ----------- |
| `POST` | `/api/auth/register` | – | Create account → JWT |
| `POST` | `/api/auth/login` | – | Log in (OAuth2 form) → JWT |
| `GET`  | `/api/auth/me` | ✅ | Current user |
| `GET`  | `/api/sites` | ✅ | List your sites |
| `POST` | `/api/sites` | ✅ | Create a project |
| `GET`  | `/api/sites/{id}` | ✅ | Get one site |
| `PUT`  | `/api/sites/{id}` | ✅ | Update site |
| `DELETE` | `/api/sites/{id}` | ✅ | Delete site |
| `POST` | `/api/sites/{id}/publish` | ✅ | Publish → slug |
| `POST` | `/api/sites/{id}/unpublish` | ✅ | Unpublish |
| `POST` | `/api/generate` | ✅ | Stream generated HTML (SSE) |
| `GET`  | `/p/{slug}` | – | Serve a published site |
| `GET`  | `/api/health` | – | Status + provider |

---

## 📁 Layout

```
backend/
├─ app/
│  ├─ main.py        FastAPI app, CORS, router wiring, /api/health
│  ├─ config.py      Settings (.env via pydantic-settings)
│  ├─ database.py    SQLite engine + session
│  ├─ models.py      User, Site (SQLModel tables)
│  ├─ schemas.py     Request/response models
│  ├─ auth.py        Password hashing + JWT
│  ├─ deps.py        get_current_user dependency
│  ├─ ai.py          Pluggable LLM providers + streaming + SYSTEM_PROMPT
│  └─ routers/       auth · sites · generate · public
├─ requirements.txt
└─ .env.example
```

---

## 🧱 Notes

- **Database** auto-creates on startup (SQLModel `create_all`). SQLite by default;
  point `DATABASE_URL` at Postgres for production and add Alembic migrations.
- **`bcrypt`** is pinned to `4.0.1` for compatibility with `passlib` 1.7.4.
- The **system prompt** that shapes generated pages is `SYSTEM_PROMPT` in
  [`app/ai.py`](app/ai.py) — tweak it to change the design style.

---

## 📄 License

[MIT](LICENSE) © 2026 YoungAlpaccino.
