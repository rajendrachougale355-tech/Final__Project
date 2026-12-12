# GharKaDabba — Production-Style Containerized Full-Stack & Observability Lab

A multi-container home-cooked tiffin booking application built with **Python (Flask + Gunicorn)**, **PostgreSQL 16**, **Nginx**, **Prometheus**, and **Grafana**, backed by an automated **GitHub Actions CI & Trivy security pipeline**.

---

## Architecture

```text
Client (Browser / curl)
        │
        ▼  http://localhost:8081
┌───────────────────┐
│   Nginx (1.27)    │  Reverse proxy & request routing
└─────────┬─────────┘
          │ :5000
          ▼
┌───────────────────┐       ┌────────────────────────┐
│  Flask + Gunicorn │──────▶│    PostgreSQL 16       │
│  (Non-root UID    │       │  (Row-level locking:   │
│   1000, /metrics) │       │   SELECT FOR UPDATE)   │
└─────────┬─────────┘       └────────────────────────┘
          │ scrapes /metrics
          ▼
┌───────────────────┐       ┌────────────────────────┐
│    Prometheus     │──────▶│     Grafana 11.3       │
│  (alert_rules.yml)│       │  (Auto-provisioned     │
└───────────────────┘       │   dashboards & alerts) │
                            └────────────────────────┘

```

---

## Stack & Service Ports

| Service | Container | Image / Build | Host Port | Purpose |
| --- | --- | --- | --- | --- |
| **Reverse Proxy** | `gkd_nginx` | `nginx:1.27-alpine` | `8081` | Entrypoint proxy (remapped from `80` to avoid host Nginx conflict) |
| **Web App** | `gkd_web` | Multi-stage `python:3.12-slim` | Internal (`5000`) | Flask + Gunicorn app running as non-root `appuser` |
| **Database** | `gkd_db` | `postgres:16-alpine` | Internal (`5432`) | Persistent storage (`pg_data`) with transactional locking |
| **Monitoring** | `gkd_prometheus` | `prom/prometheus` | `9090` | Scrapes `/metrics` and evaluates `GharKaDabbaAppDown` alerts |
| **Dashboards** | `gkd_grafana` | `grafana/grafana:11.3.0` | `3000` | Auto-provisioned datasource & GharKaDabba dashboard |

---

## Quickstart (Local Setup)

### 1. Prerequisites

* Docker Engine & Docker Compose (`docker compose version`)
* Git

### 2. Clone & Start the Stack

```bash
git clone [https://github.com/rajendrachougale355-tech/Final__Project.git](https://github.com/rajendrachougale355-tech/Final__Project.git)
cd Final__Project
docker compose up -d --build

```

### 3. Verify Running Containers & Endpoints

```bash
docker compose ps
curl -I http://localhost:8081
curl -s http://localhost:8081/health

```

* **Customer & Chef Portal:** `http://localhost:8081` and `http://localhost:8081/chef`
* **Prometheus Targets & Alerts:** `http://localhost:9090/targets` and `http://localhost:9090/alerts`
* **Grafana Dashboard:** `http://localhost:3000`

---

## Operational Drills

### Database Backup & Restore

```bash
mkdir -p backups
docker exec gkd_db pg_dump -U gkd_user -d gharkadabba > backups/gkd_backup.sql

# Restore check
cat backups/gkd_backup.sql | docker exec -i gkd_db psql -U gkd_user -d gharkadabba

```

### Alert Firing & Recovery Validation

```bash
# 1. Stop web container to trigger GharKaDabbaAppDown in Prometheus
docker compose stop web

# 2. Verify target DOWN & alert state at http://localhost:9090/alerts
# 3. Recover service and verify alert resolves
docker compose start web

```

### Clean Shutdown (Preserve Volumes)

```bash
docker compose down

```

---

## CI/CD & Container Security (`.github/workflows/ci.yml`)

Every push and pull request to `main` runs an automated 4-stage pipeline:

1. **Integration Database:** Spins up a `postgres:16-alpine` service container with `pg_isready` health checks.
2. **Schema & Unit Tests:** Initializes database tables (`init_db()`) and executes `pytest -v` against `/metrics` and `/chef`.
3. **Hardened Multi-Stage Image Build:** Builds `app/Dockerfile` with OS-level security patching (`apt-get upgrade -y`) in both builder and final runtime stages, running under non-root `appuser` (`UID 1000`) with a `/health` check.
4. **Vulnerability Gating:** Scans the built image using **Trivy** (`exit-code: "1"`, `severity: CRITICAL,HIGH`, `ignore-unfixed: true`) to block unpatched OS or Python CVEs.

---

## Key Engineering & Troubleshooting Highlights

* **Host Port Collision Resolution:** Diagnosed conflict between Ubuntu host `nginx/1.24.0` on port `80` and containerized Nginx; remapped Compose ingress cleanly to `8081`.
* **CI Database Integration:** Resolved `psycopg2.OperationalError` during GitHub Actions test runs by provisioning a `postgres:16-alpine` service container and running schema initialization prior to `pytest`.
* **Multi-Stage CVE Remediation:** Fixed `HIGH` Debian 13 glibc/zstd vulnerabilities (`CVE-2026-136270`, `CVE-2026-124851`) flagged by Trivy by patching packages in the final runtime stage of `app/Dockerfile`, not only the builder stage.
EOF

git add README.md
git commit -m "docs: add portfolio-ready README with architecture, quickstart, and CI details"
git push origin main

```

Once pushed, refresh your GitHub repository home page (`[https://github.com/rajendrachougale355-tech/Final__Project](https://github.com/rajendrachougale355-tech/Final__Project)`) to verify that the diagram, tables, and quickstart commands render cleanly.

```
