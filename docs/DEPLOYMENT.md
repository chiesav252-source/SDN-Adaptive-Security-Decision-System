# Deployment Guide

This project ships with production container definitions (`backend/Dockerfile`, `frontend/Dockerfile`, `docker-compose.yml`) and a Render blueprint (`render.yaml`).

---

## Option A: Deploy Anywhere with Docker Compose (Recommended for Single VM / Lab Server)

1. Build and start both containers:
   ```bash
   docker compose up -d --build
   ```
2. If deploying behind a public domain (e.g. `https://api.example.com` and `https://sdn.example.com`):
   - Set `NEXT_PUBLIC_API_URL=https://api.example.com` when building `frontend` (`docker compose build --build-arg NEXT_PUBLIC_API_URL=https://api.example.com frontend`).
   - Set `ALLOWED_ORIGINS=https://sdn.example.com` in `docker-compose.yml` for `backend`.
   - Ensure your reverse proxy (Nginx, Caddy, or Traefik) forwards WebSocket upgrades (`Upgrade` / `Connection`) on `/ws/telemetry` so `wss://` streams at 1 Hz.

---

## Option B: Split Cloud Deployment (Vercel Frontend + Render/Railway Backend)

### 1. Deploy Backend (`backend/`) to Render or Railway
- **Render**: Connect your repository and use [render.yaml](../render.yaml) (or create a Docker Web Service pointing at `backend/Dockerfile`).
  - Use a plan with **at least 1 GB RAM** (PyTorch + FastAPI).
  - Keep `--workers 1` (already configured in `backend/Dockerfile`) because simulation state and WebSocket clients live in process memory.
  - Set `ALLOWED_ORIGINS` to your Vercel URL (e.g., `https://sdn-dss.vercel.app`).
- Verify health check: `https://<your-backend-url>/api/health`.

### 2. Deploy Frontend (`frontend/`) to Vercel
- Import the repo in Vercel and set **Root Directory** to `frontend`.
- Add Environment Variable:
  - `NEXT_PUBLIC_API_URL` = `https://<your-backend-url>` (no trailing slash).
- Vercel builds `frontend` automatically; the dashboard will connect over HTTPS REST and `wss://<your-backend-url>/ws/telemetry`.
