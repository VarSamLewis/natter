# Setup Guide

## Prerequisites

- [Docker](https://docs.docker.com/engine/install/) + [Docker Compose](https://docs.docker.com/compose/install/) (v2)
- A Gemini API key from [Google AI Studio](https://aistudio.google.com/apikey)

## Quick start

```bash
# 1. Clone the repo
git clone <repo-url> natter
cd natter

# 2. Configure environment
cp backend/.env.example backend/.env

# 3. Generate secrets (run both commands)
python3 -c "
import secrets; print(f'SECRET_KEY=\"{secrets.token_hex(32)}\"')
"
python3 -c "
from cryptography.fernet import Fernet; print(f'ENCRYPTION_KEY=\"{Fernet.generate_key().decode()}\"')
"

# Paste the output into backend/.env, replacing the existing SECRET_KEY and ENCRYPTION_KEY values.

# 4. Start
docker compose up -d

# 5. Open http://localhost:8000 and register a user

# 6. Go to Settings (gear icon), add a model with your Gemini API key
```

## Configuration

| Variable | Required | Description |
|---|---|---|
| `SECRET_KEY` | Yes | JWT signing key — generate with `secrets.token_hex(32)` |
| `ENCRYPTION_KEY` | No* | Fernet key for encrypting stored API keys — generate with `Fernet.generate_key()`. If empty, keys are stored in plaintext (a warning is logged). |
| `GEMINI_BASE_URL` | No | Default: `https://generativelanguage.googleapis.com/v1beta/openai/` |

\* Strongly recommended to set `ENCRYPTION_KEY`.

## Managing the database

```bash
# Inspect the DB from the host
docker compose exec natter python3 -c "
import sqlite3
conn = sqlite3.connect('data/natter.db')
# ... queries ...
"

# Reset everything (deletes all data)
docker compose down
rm -rf data/
docker compose up -d
```

## Adding a user manually

```bash
docker compose exec natter python3 -c "
import bcrypt, sqlite3
salt = bcrypt.gensalt()
hashed = bcrypt.hashpw(b'your_password', salt)
conn = sqlite3.connect('data/natter.db')
conn.execute('INSERT INTO users (username, password_hash, salt, created_at, updated_at) VALUES (?, ?, ?, datetime(\"now\"), datetime(\"now\"))', ('username', hashed.decode(), salt.decode()))
conn.commit()
conn.close()
print('User created')
"
```

## Moving to another machine

```bash
# Old machine
docker compose down
cp backend/.env /backup/
cp -r data/ /backup/

# New machine
git clone <repo-url> natter
cd natter
cp /backup/.env backend/
cp -r /backup/data/ ./
docker compose up -d
```

Both `SECRET_KEY` and `ENCRYPTION_KEY` must remain the same — otherwise stored API keys become undecryptable and existing JWTs are invalidated.
