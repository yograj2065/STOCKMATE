# StockMate verification record

## Observed results

| Check | Result |
| --- | --- |
| Django system check | Passed |
| Migration consistency | No pending migrations |
| SQLite backend suite | 25 discovered, 24 passed, 1 skipped |
| React production build | Passed |
| HTTP smoke test | Passed through the Vite proxy |
| Running local login and activity endpoint | Passed |
| PostgreSQL concurrent sale | Skipped on SQLite |
| Docker container startup | Timed out in this environment |

The smoke test registered a business, created a product and supplier, received 20 units, sold 4, checked the balance of 16, checked product sales and downloaded a PDF invoice. It used a temporary SQLite database. Windows process-tree cleanup was corrected after an initial successful assertion run failed during log cleanup. The rerun exited successfully.

The suite covers business-code login, same-name users in different businesses, staff assignment, role restrictions, business isolation, duplicate requests, stock validation, rollback, discount and tax calculations, payment recording, invoice snapshots, PDF and print output, report exports, token expiry, stock alerts and activity scoping.

## Reproduce

From the backend folder run `python manage.py check`, `python manage.py makemigrations --check --dry-run` and `python manage.py test inventory --noinput`.

From the frontend folder run `npm.cmd run build`. From the project root run `python smoke_stack.py` using the backend virtual environment.

## Outstanding verification

Run the last-unit concurrent sale test on PostgreSQL. The local Docker engine timed out when starting an isolated test container, so the Compose deployment and PostgreSQL locking were not verified in this session. The Compose configuration remains included.

Physical printer and scanner compatibility, tablet usability, performance under load, backup restoration and user acceptance require testing on the intended equipment. Record the environment, date, results and reviewer before final sign-off. The proposal's twelve-week schedule remains a plan.
