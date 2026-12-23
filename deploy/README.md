# Cloud deployment

The cloud configuration is a starting point for a single Linux server with Docker Engine and Docker Compose. It has not been verified on a public server. The local compose.yaml remains available for college demonstrations.

## Before starting

1. Provision a Linux server with a public IP and install Docker Engine and the Compose plugin using the official Docker instructions.
2. Configure SSH key access and a firewall. Allow TCP 80 and 443 for the website and restrict SSH to trusted addresses. The optional UDP 443 mapping supports HTTP/3.
3. Point the domain's DNS A record at the server IP. Caddy obtains a TLS certificate when the domain resolves and the required ports are reachable.
4. Transfer the StockMate folder securely. Do not upload local databases, demo credentials or private keys.
5. Copy .env.cloud.example to .env.cloud and replace every value. Generate separate random secrets, for example with openssl rand -hex 32 on the server. Restrict the file with chmod 600 .env.cloud.

## Start and check

Run these commands from the StockMate folder on the server.

    docker compose --env-file .env.cloud -f compose.cloud.yaml config --quiet
    docker compose --env-file .env.cloud -f compose.cloud.yaml up -d --build
    docker compose --env-file .env.cloud -f compose.cloud.yaml ps
    docker compose --env-file .env.cloud -f compose.cloud.yaml exec backend python manage.py check --deploy
    docker compose --env-file .env.cloud -f compose.cloud.yaml exec backend python manage.py setup_business

Open the configured HTTPS domain. Register the first business through the setup command or use the website registration screen. Do not seed demo accounts on a public deployment. If startup fails, inspect service logs without sharing secrets.

## Operations

Use the same Compose file and environment file for every cloud command. PostgreSQL data and Caddy certificates are stored in named volumes. Never expose the database or Django port publicly. Configure encrypted off-server backups, test restoration, monitor logs and keep the host and dependencies updated. Take a verified backup before upgrades. A new deployment starts with a fresh database unless a separate, verified migration is performed.

The following command produces a database backup on the server. Protect the file as it contains business data and password hashes.

    docker compose --env-file .env.cloud -f compose.cloud.yaml exec -T db pg_dump -U stockmate -d stockmate > stockmate-backup.sql

Do not run down -v on a database containing needed records. Check the deployment with two separate businesses and a purchase-to-sale workflow before opening it to users. See the Django deployment checklist and Docker production guide in the project report.
