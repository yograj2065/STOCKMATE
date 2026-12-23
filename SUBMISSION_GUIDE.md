# StockMate submission guide

## Project

StockMate is a web-based Smart Inventory and Billing Management System for small and medium retail businesses. The implementation follows the proposal by Yograj Ganesh, Diploma in Computing and IT, 3rd semester, EECOHM College. Project supervisor Bisham Sinchiury.

## Architecture and source

The React interface uses Tailwind CSS utilities and shared styles. Recharts displays the revenue trend. Django REST Framework authenticates requests and validates permissions. PostgreSQL is the intended database. Local development can also use SQLite.

| Location | Responsibility |
| --- | --- |
| `frontend/src/main.jsx` | Sign-in, registration and workspace navigation |
| `frontend/src/records.jsx` | Catalogue, contacts, purchase receipt and billing |
| `frontend/src/admin.jsx` | Reports, team and business settings |
| `frontend/src/dashboard.jsx` and `revenue-chart.jsx` | Dashboard and chart |
| `backend/inventory/models.py` | Business records, inventory, payments and movements |
| `backend/inventory/services.py` | Atomic purchase, sale and adjustment operations |
| `backend/inventory/views.py` and `serializers.py` | API validation and permissions |
| `backend/inventory/invoices.py` | ReportLab PDF invoices |
| `backend/inventory/invoice_renderers.py` | PDF and printable HTML renderer selection |
| `backend/inventory/signals.py` | Stock-alert observer |
| `backend/inventory/activity.py` | Business activity records |
| `documentation/` | Final report in Word and PDF |
| `backend/inventory/reports.py` | Full-period CSV export |
| `backend/inventory/migrations/` | Database schema and data migrations |
| `backend/inventory/tests.py` | Automated workflow and permission tests |
| `smoke_stack.py` | Local HTTP integration check through the frontend proxy |

## Requirements mapping

| Proposal area | Implementation |
| --- | --- |
| FR-01–04, account and business | Registration, login, expiring token authentication, business profile, invoice settings, staff roles and account controls |
| FR-05–06, catalogue | Product codes unique per business, category maintenance, prices, units, minimum levels, active status and search |
| FR-07–09, inventory | Separate one-to-one inventory balances, signed movements, low-stock alerts and authorized adjustments |
| FR-10–12, contacts and purchases | Customer and supplier records, confirmed receipts, purchase items and stock increases |
| FR-13–15, billing | Server-calculated decimal totals, fixed or percentage discount, tax after discount, saved invoice details, print and PDF download |
| FR-16–17, sales and payments | Sale history, payment records for sales and purchases, payment status and settlement |
| FR-18–20, reporting | Dashboard, date-filtered sales, purchases, inventory movement summary, product sales and CSV exports |
| Integrity and security | Business-scoped queries, role permissions, row locks on PostgreSQL, atomic writes and retry identifiers |
| Recovery | Check a request identifier after a connection failure, then retry the unchanged request if no confirmation is found |

The final report maps the proposal's FR-01–FR-20 to the implemented workflows. Physical tables use Django’s user and membership relationship for business access. Inventory is a separate model. Payment records link to exactly one sale or purchase. The sale also keeps payment status and method for invoice retrieval.

## Demonstration

Follow the setup in `README.md`. For PostgreSQL use Docker Compose or configure a separate PostgreSQL database. Register a business or create an administrator with `setup_business`.

1. Sign in as administrator and create a category, product and supplier.
2. Receive 20 notebooks at a recorded unit cost.
3. Create a cashier account and sign in as that cashier.
4. Scan or type the product code, enter 4 units, review the bill and confirm.
5. Print or download the saved invoice. Verify that 16 units remain.
6. Sign in as administrator and reconcile the purchase, sale, movement history and reports.
7. Try a sale greater than the available stock and verify that the balance remains unchanged.

## Verification

Run `python manage.py test inventory` in `backend`, `npm.cmd run build` in `frontend`, and `python smoke_stack.py` in the project root. The smoke test creates and removes a temporary database and starts local servers on temporary ports. It checks HTTP requests through the frontend proxy, including a 20-unit receipt and a 4-unit sale.

The concurrency test requires a database with row locking. SQLite skips it. Run the suite against PostgreSQL to verify the last-unit race. The optional `python verify_postgres.py` script creates a temporary loopback-only cluster using installed PostgreSQL tools. It requires permission to run `initdb` and `pg_ctl`. Desktop and tablet usability, printer compatibility, backup restoration and performance measurements require a separate acceptance run on the intended environment.

## Scope and evidence

Payments record user-entered method and status. The system does not transfer money or integrate with a bank. One stock balance is maintained per product and business. Offline synchronization, forecasting and multiple warehouses remain outside the initial scope.

The proposal’s 12-week schedule is a plan. Record actual dates, feedback, defects, browser screenshots and acceptance results as they occur. The existing documentation should be updated with actual implementation evidence before signing. Do not treat automated tests as proof of unperformed user acceptance or PostgreSQL concurrency testing.
