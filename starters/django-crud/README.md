# Django CRUD

Commands from this starter directory:

On the prepared laptop, .env and database migrations already exist. Skip the environment initializer when .env exists; it intentionally refuses to overwrite it. The full sequence below is for a fresh copy.

```powershell
python -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.lock
python ../../scripts/init_django_env.py
.\.venv\Scripts\python.exe manage.py migrate
.\.venv\Scripts\python.exe manage.py createsuperuser
.\.venv\Scripts\python.exe manage.py test
.\.venv\Scripts\python.exe manage.py runserver 127.0.0.1:8001 --insecure
```

When copied by `new_project.py`, use `python init_env.py` instead of the relative toolkit script. The environment initializer refuses to overwrite an existing .env. It generates a random local secret without printing it; createsuperuser requests your chosen credentials interactively. No default admin is created. The toolkit verification script uses temporary settings and databases, so it does not require a persistent .env.

Python 3.11 is supported by the selected Django 5.2 LTS family. This starter deliberately uses Django's own auth, ORM, admin, middleware and test runner; python-dotenv is the only added runtime utility.

Open `/admin/` for CRUD and user/group management. Grant ordinary staff only the records add/view/change/delete permissions they need. They see and change their own records; superusers administer all records. `/api/v1/items` is a read-only, authenticated, permission-checked JSON view, always owner-filtered. Its contract is separate from the FastAPI CRUD contract. `/health` checks database access.

CSRF middleware protects session-authenticated writes. DEBUG remains false. `--insecure` serves local admin static assets only during the development demo; it does not make this server production-ready. Production requires HTTPS, secure cookies, deployment settings, static-file hosting, allowed-host review and deployment checks. No public deployment is configured.

Migration changes: `manage.py makemigrations`, review the resulting migration, then `manage.py migrate` against a backed-up database. Tests create and destroy their own test database.
