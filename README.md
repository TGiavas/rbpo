## RPBO (dev)

### Prereqs
- Docker + Docker Compose v2

### Run (dev)
From the repo root:

1) Build + start containers:
- `docker compose up --build`

2) In a second terminal, run migrations:
- `docker compose exec api python manage.py migrate`

3) (Optional) Create a superuser:
- `docker compose exec api python manage.py createsuperuser`

### What you should see
- Django dev server at `http://localhost:8000/`
- Admin at `http://localhost:8000/admin/`
- RabbitMQ management UI at `http://localhost:15672/` (guest/guest)

### Layout note
All backend Python code lives under `backend/` (including `backend/manage.py` and `backend/config/`).

### Editor typing (recommended)
If you use Pyright/Pylance (Cursor/VSCode) and want fewer false-positive type errors with Django/DRF,
install the dev typing deps into your local `.venv`:
- `pip install -r requirements-dev.txt`


