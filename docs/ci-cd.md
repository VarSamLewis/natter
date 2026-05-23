# CI / CD

## Strategy overview

This project is a single Docker image serving both the Python API and the built React frontend. This makes CI/CD straightforward — build once, deploy anywhere.

| Stage | What happens |
|---|---|
| **CI** (on push/PR) | Lint, type-check, build frontend, build Docker image |
| **CD** (on tag/main) | Build image, push to registry, deploy to target host |

---

## Option 1: GitHub Actions (recommended)

### Workflow: CI (`.github/workflows/ci.yml`)

```yaml
name: CI
on: [push, pull_request]

jobs:
  backend:
    runs-on: ubuntu-latest
    steps:
      - uses: actions/checkout@v4
      - uses: actions/setup-python@v5
        with:
          python-version: "3.14"
      - run: pip install -r backend/requirements.txt ruff
      - run: ruff check backend/   # lint

  frontend:
    runs-on: ubuntu-latest
    steps:
      - uses: actions/checkout@v4
      - uses: actions/setup-node@v4
        with:
          node-version: "22"
      - run: npm ci
        working-directory: frontend
      - run: npm run build
        working-directory: frontend

  docker:
    runs-on: ubuntu-latest
    steps:
      - uses: actions/checkout@v4
      - run: docker build -t natter .
```

### Workflow: CD (`.github/workflows/cd.yml`)

```yaml
name: CD
on:
  push:
    branches: [main]
    tags: ["v*"]

jobs:
  deploy:
    runs-on: ubuntu-latest
    steps:
      - uses: actions/checkout@v4

      - name: Log in to registry
        uses: docker/login-action@v3
        with:
          registry: ghcr.io
          username: ${{ github.actor }}
          password: ${{ secrets.GITHUB_TOKEN }}

      - name: Build & push
        run: |
          IMAGE=ghcr.io/${{ github.repository }}
          docker build -t $IMAGE:latest -t $IMAGE:${{ github.sha }} .
          docker push $IMAGE:latest
          docker push $IMAGE:${{ github.sha }}

      - name: Deploy via SSH
        uses: appleboy/ssh-action@v1
        with:
          host: ${{ secrets.HOST }}
          username: ${{ secrets.USER }}
          key: ${{ secrets.SSH_KEY }}
          script: |
            cd /opt/natter
            docker compose pull
            docker compose up -d
```

On the target host, `docker-compose.yml` uses the registry image instead of building locally:

```yaml
services:
  natter:
    image: ghcr.io/your-org/natter:latest
    ports:
      - "8000:8000"
    volumes:
      - ./data:/app/data
    env_file:
      - .env
```

---

## Option 2: Manual / minimal

```bash
# On the target machine
git pull
docker compose up -d --build
```

No CI server required — just pull the source and rebuild. Works for single-machine setups.

---

## Security notes

- Never commit `.env` or `data/` to git (both are in `.gitignore`).
- Use GitHub Secrets (or equivalent) for `SECRET_KEY`, `ENCRYPTION_KEY`, SSH keys.
- Rotate `SECRET_KEY` periodically — users will need to re-login.
- Rotating `ENCRYPTION_KEY` requires re-entering all stored API keys.
