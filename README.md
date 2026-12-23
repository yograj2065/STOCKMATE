# StockMate

Web-based inventory and billing workspace built with Django REST Framework and React. PostgreSQL is supported for deployment and transactional testing. Local development defaults to SQLite.

The final report is in `documentation/` as an editable Word document and a PDF. See `VERIFICATION.md` for executed checks and outstanding acceptance work.

## Run the complete stack with Docker

Install Docker with Compose, open PowerShell in the StockMate folder and run:

```powershell
docker compose up --build -d
docker compose exec backend python manage.py setup_business
```

Enter the business name and administrator credentials when prompted. Open http://127.0.0.1:8080 and sign in. The web gateway serves the React application and forwards API requests to Django. PostgreSQL data persists in the `postgres_data` volume.

For sample data instead, run `docker compose exec backend python manage.py seed_demo`. The demo credentials are listed below. Stop the stack with `docker compose down`. This preserves the database volume.

The Compose configuration is intended for local use and binds the web port to localhost. Before public deployment, configure a strong database password and Django secret, disable debug, set allowed hosts, terminate HTTPS at a trusted proxy, and configure backups. When TLS terminates upstream of Nginx, configure the gateway to preserve the trusted HTTPS scheme. Keep the backend and database private. Review Django's deployment checks before exposing the service.

An optional single-server cloud configuration is provided in `compose.cloud.yaml`. Follow [the cloud deployment guide](deploy/README.md) to configure DNS, secrets and HTTPS. It has not been tested on a public server.

## Local setup

Install Python, Node.js and npm. From the StockMate directory, open a terminal in `backend` and run:

```powershell
python -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install -r requirements.txt
python manage.py migrate
python manage.py seed_demo
python manage.py runserver 127.0.0.1:8000
```

In a second terminal, open `frontend` and run:

```powershell
npm.cmd ci
npm.cmd run dev
```

Open http://127.0.0.1:5173. Enter your business code, username and password to sign in. The business code is left blank for each login. A fresh demo database normally uses code `101`. The development-only demo accounts are:

| Role | Username | Password |
| --- | --- | --- |
| Administrator | admin_demo | StockMateDemo!27 |
| Cashier | cashier_demo | CashierDemo!27 |

The seed command creates sample products, purchases and sales. It leaves existing demo accounts unchanged. Never use these credentials in a deployed environment.

## PostgreSQL

Create a database and a database user. Set `POSTGRES_DB`, `POSTGRES_USER`, `POSTGRES_PASSWORD`, `POSTGRES_HOST` and `POSTGRES_PORT` in the backend terminal before running migrations. Without `POSTGRES_DB`, the application uses the local SQLite database. Use PostgreSQL to verify row-locking and concurrent transactions.

For production, set `DJANGO_DEBUG=0`, a strong `DJANGO_SECRET_KEY` and appropriate `DJANGO_ALLOWED_HOSTS`. Configure HTTPS and a production web server. The Vite development server is not a production server.

## Verification

From `backend`, run `python manage.py test inventory` and `python manage.py check`. From `frontend`, run `npm.cmd run build`.

## Demonstration

Sign in as the administrator, review the catalogue and receive a purchase. Sign in as the cashier, create a bill and print the invoice. Return to the administrator account to review stock history and reports.

For a fresh local database without sample accounts, run `python manage.py setup_business` from the backend directory after migrations.
