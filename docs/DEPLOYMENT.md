# Production VPS Deployment Guide — My Expert

1. **Server Prerequisites (Ubuntu 22.04/24.04 LTS):**
   - Install `python3-venv`, `python3-dev`, `postgresql`, `postgresql-contrib`, `nginx`, `certbot`, `python3-certbot-nginx`.
2. **PostgreSQL Setup:**
   ```sql
   CREATE DATABASE my_expert_db;
   CREATE USER myexpert_user WITH PASSWORD 'STRONG_PASSWORD';
   ALTER ROLE myexpert_user SET client_encoding TO 'utf8';
   ALTER ROLE myexpert_user SET default_transaction_isolation TO 'read committed';
   ALTER ROLE myexpert_user SET timezone TO 'Africa/Freetown';
   GRANT ALL PRIVILEGES ON DATABASE my_expert_db TO myexpert_user;
   ```
3. **Environment Configuration (`.env`):**
   - Set `DEBUG=False`, a long `SECRET_KEY`, `ALLOWED_HOSTS=myexpert.com,www.myexpert.com`, and PostgreSQL credentials.
4. **Collect Static & Migrate:**
   ```bash
   python manage.py migrate
   python manage.py collectstatic --noinput
   ```
5. **Gunicorn & Nginx:**
   - Run Gunicorn bound to a Unix socket (`config.wsgi:application`) managed by `systemd`.
   - Proxy HTTP/HTTPS requests via Nginx to the Gunicorn socket, serve `/static/` and `/media/`, and enable SSL with `certbot --nginx`.
6. **Automated Backups:**
   - Schedule daily `pg_dump` backups via `cron` to encrypted off-server storage.
