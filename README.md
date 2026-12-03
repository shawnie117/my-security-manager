# My Security Manager

A multi-user password vault. Register, log in, and manage website logins with full create, read, update, and delete (CRUD). Passwords are encrypted at rest with AES-256-GCM. The encryption key is derived from each user's master password and is held only in server memory for the session.

## Stack

- **Backend:** Python, FastAPI, SQLAlchemy, SQLite, Argon2id, AES-256-GCM (`cryptography`), zxcvbn
- **Frontend:** React 19, TypeScript, Vite, Tailwind CSS v4, React Router, lucide-react

## Security design

| Concern | Approach |
| --- | --- |
| Login passwords | Argon2id hash with its own salt |
| Vault encryption | Separate Argon2id-derived key per user, AES-256-GCM per field |
| Ciphertext binding | AAD = `user_id:entry_id:field`, so blobs can't be swapped |
| Key storage | Derived key lives only in the in-memory session store, never on disk |
| Session cookie | `HttpOnly; Secure; SameSite=Strict`, 15-minute idle timeout (sliding) |
| Brute force | Account lockout after 5 failed logins for 15 minutes |
| Account enumeration | Unknown user and wrong password return the same error and similar timing |
| IDOR | Every query is scoped to the session user. Foreign IDs return 404 |
| CSRF | SameSite=Strict cookie, plus an Origin allow-list check on writes |
| Headers | CSP, `X-Frame-Options: DENY`, `nosniff`, `no-referrer`, `Cache-Control: no-store` |
| Leakage | Validation errors never echo submitted passwords. Passwords are not in list or detail responses |
| Browser | Secrets stay in React state only. Reveal hides after 10 s. Copy clears the clipboard after 30 s. Auto-lock after 15 min idle |

## Setup

### Backend

```powershell
cd backend
python -m venv .venv
.\.venv\Scripts\Activate.ps1
pip install -r requirements.txt
uvicorn app.main:app --port 8000
```

The API is at `http://127.0.0.1:8000`. Interactive docs are at `/docs`.

Run tests:

```powershell
cd backend
.\.venv\Scripts\python.exe -m pytest -q
```

### Frontend

```powershell
cd frontend
npm install
npm run dev
```

Open `http://localhost:5173`. Vite proxies `/api` to the backend, so the session cookie stays same-origin.

Run tests and build:

```powershell
cd frontend
npm test
npm run build
```

## Configuration (environment variables)

| Variable | Default | Purpose |
| --- | --- | --- |
| `VAULT_DATABASE_URL` | `sqlite:///backend/vault.db` | Database connection string |
| `VAULT_COOKIE_SECURE` | `1` | Set to `0` only for plain-http testing without the Vite proxy |
| `VAULT_SESSION_IDLE_MINUTES` | `15` | Server-side idle timeout |
| `VAULT_CORS_ORIGINS` | `http://localhost:5173,http://127.0.0.1:5173` | Allowed frontend origins |

## Known limits

- Sessions are in memory, so a backend restart logs everyone out. Run a single worker. Move sessions to Redis for multi-worker deployments.
- The encryption key is derived from the master password. A lost master password means lost data. There is no recovery path.
- The server briefly holds plaintext passwords during each request. This is the trade-off of server-side encryption.
- Site name and username are stored in plaintext so they can be listed and searched. Passwords and notes are encrypted.
- Use HTTPS in production. Local HTTP is for development only.
"# my-security-manager" 
"# my-security-manager" 
"# my-security-manager" 
"# my-security-manager" 
