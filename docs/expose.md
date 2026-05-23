# Exposing to the internet

This documents several strategies to make your Natter instance accessible from the public internet, ranked from simplest to most full-featured.

---

## ⚠️ Before you start

All strategies require:

1. The service running on the target machine via `docker compose up -d` (see [setup.md](setup.md))
2. A registered user and at least one model with an API key configured

---

## Option 1: Tailscale Funnel (easiest)

[Tailscale Funnel](https://tailscale.com/kb/1223/funnel) makes a local service publicly accessible through a Tailscale node. No DNS, no ports, no reverse proxy.

```bash
# Install Tailscale on the server:
curl -fsSL https://tailscale.com/install.sh | sh
sudo tailscale up

# Enable funnel on port 8000:
sudo tailscale serve --https=443 localhost:8000
sudo tailscale funnel 443 on
```

You get a URL like `https://your-machine.tailnet-name.ts.net/`.

**Pros**: Zero config, TLS automatic, no open firewall ports.
**Cons**: Requires Tailscale on the server and all admin users.

---

## Option 2: Cloudflare Tunnel (free, no open ports)

[Cloudflare Tunnel](https://developers.cloudflare.com/cloudflare-one/connections/connect-networks/) creates an outbound-only connection to Cloudflare's edge. No inbound firewall rules needed.

```bash
# Install cloudflared on the server:
sudo apt install cloudflared   # or download from Cloudflare

# Authenticate:
cloudflared tunnel login

# Create a tunnel:
cloudflared tunnel create natter

# Run alongside the app (or add to docker-compose.yml):
cloudflared tunnel run natter
```

Or add it to `docker-compose.yml`:

```yaml
services:
  natter:
    # ... existing config ...

  tunnel:
    image: cloudflare/cloudflared:latest
    command: tunnel run
    environment:
      - TUNNEL_TOKEN=${CLOUDFLARE_TUNNEL_TOKEN}
    restart: unless-stopped
```

**Pros**: Free tier, no open ports, DDoS protection, built-in TLS.
**Cons**: Requires a Cloudflare account and domain.

---

## Option 3: Nginx reverse proxy (traditional)

Useful when you already have a server with Nginx.

```nginx
# /etc/nginx/sites-available/natter
server {
    listen 80;
    server_name natter.example.com;

    location / {
        proxy_pass http://127.0.0.1:8000;
        proxy_http_version 1.1;
        proxy_set_header Upgrade $http_upgrade;
        proxy_set_header Connection "upgrade";
        proxy_set_header Host $host;
        proxy_set_header X-Real-IP $remote_addr;
        proxy_set_header X-Forwarded-For $proxy_add_x_forwarded_for;
        proxy_buffering off;          # required for SSE
        proxy_cache off;
    }
}
```

Then set up SSL with Certbot:

```bash
sudo apt install certbot python3-certbot-nginx
sudo certbot --nginx -d natter.example.com
```

**Pros**: Full control, familiar, works with any domain.
**Cons**: Requires open ports (80/443), manual SSL management.

---

## Option 4: ngrok (quick testing)

[ngrok](https://ngrok.com) creates a temporary public URL. Useful for testing or demos.

```bash
ngrok http 8000
```

**Pros**: Instant, no config.
**Cons**: Ephemeral URL, bandwidth limits on free tier, not for production.

---

## Security recommendations

| Measure | Why |
|---|---|
| **Use HTTPS** | All traffic including API keys and JWTs travels in plaintext without it |
| **Set a strong `SECRET_KEY`** | Compromise allows forging JWTs |
| **Set `ENCRYPTION_KEY`** | Without it, stored API keys are in plaintext in the DB |
| **Limit CORS origins** | In production, set `CORS_ORIGINS=[]` or to your specific domain |
| **Disable debug** | Set `DEBUG=false` in `.env` to avoid leaking stack traces |
| **Firewall SSH** | Only allow SSH from trusted IPs if the server is public |

---

## Port reference

| Port | Service | Notes |
|---|---|---|
| 8000 | Natter API + frontend | Main app port; change via `docker compose` port mapping |
| 22 | SSH | Server management — restrict access |
| 80/443 | Reverse proxy / TLS | Only needed with Nginx or similar |
