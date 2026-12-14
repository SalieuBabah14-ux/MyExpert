# My Expert — Complete Web Application (Sierra Leone Service Marketplace)

**Tagline:** Find an Expert. Solve It with Ease.  
**Currency:** NLe (Sierra Leone)  
**Stack:** Python Django, PostgreSQL, HTML5, CSS3, JavaScript, Bootstrap 5

## Quick Setup & Run

1. Create and activate a virtual environment:
   ```bash
   python -m venv venv
   # Windows:
   venv\Scripts\activate
   # Linux/macOS:
   source venv/bin/activate
   ```
2. Install dependencies:
   ```bash
   pip install -r requirements.txt
   ```
3. Configure `.env` from `.env.example` for PostgreSQL (or leave `DB_NAME` empty to run immediately on SQLite for local testing).
4. Run database migrations and seed initial Sierra Leone locations, categories, problem keywords, and demo accounts:
   ```bash
   python manage.py makemigrations
   python manage.py migrate
   python manage.py seed_myexpert
   ```
5. Start the server:
   ```bash
   python manage.py runserver
   ```

## Default Demo Accounts (created by `seed_myexpert`)
- **Admin:** `admin@myexpert.sl` / `Admin12345!`
- **Expert:** `electrician@myexpert.sl` / `Expert12345!`
- **Customer:** `customer@myexpert.sl` / `Customer12345!`

See `docs/DEPLOYMENT.md` and `docs/USER_MANUAL.md` for VPS deployment (Nginx + Gunicorn + PostgreSQL) and full platform workflows.
