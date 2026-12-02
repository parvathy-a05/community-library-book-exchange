# Community Library & Book Exchange Hub

A peer-to-peer academic book exchange for a postgraduate housing complex, built with **Django**.
Residents list textbooks, reference manuals and exam guides, browse what others have shared,
and send borrowing / swap / inquiry requests that owners approve or reject.

> **Live URL:** `https://YOUR-USERNAME.pythonanywhere.com` *(fill in after you deploy and test it)*
> **GitHub:** `https://github.com/YOUR-USERNAME/book_exchange` *(fill in after you push)*

## Features

| Area | What is included |
|---|---|
| Accounts | Signup (full name, username, email, password + confirm, avatar), login by **username or email**, secure POST logout, view/edit profile, avatar upload and replacement (old file is deleted) |
| Avatar / image validation | JPG, JPEG, PNG, WEBP only · real image content checked with Pillow · max **2 MB** · clear error messages |
| Book CRUD | Create, read, update, delete through the Django ORM · delete confirmation page · cover image optional (a cover is generated if none) |
| Ownership | Only the owner can edit/delete (**403** otherwise, even with a hand-typed URL or forged POST) |
| Validation | Client-side (HTML5 + JS) **and** server-side: title/author required, ISBN-10 / ISBN-13 with check digits, edition 1–50, copies 1–100, status Available / Reserved / Borrowed, one ISBN per owner. Database `CHECK` constraints back it up |
| Availability | Coloured, animated badges: Available (green), Reserved (orange), Borrowed (red) — always read from the database |
| Requests | Borrow / Swap / Inquiry with message, date and status (Pending, Approved, Rejected, Cancelled). Requests are a **separate model**; submitting one never marks a book borrowed. Owners review incoming requests; requesters can cancel. Request history survives deleting a book (`SET_NULL` + title snapshot) |
| Catalog | Search by title / author / ISBN, filter by availability and category, clear button, Django `Paginator` (9 per page) with Previous / Next / numbered pages, safe handling of invalid or out-of-range pages, empty states. Filters are kept while paging |
| Dashboard | Totals and status counts, incoming inquiries, my listings, my requests, recent activity, profile card — all computed from real records |
| Pages | Home, About, Catalog, Detail, Add, Edit, Delete confirm, Request form, My requests, Received requests, Signup, Login, Logout, Profile, Edit profile, Dashboard, My books, custom 404 (and 403) |
| UI | Navy / blue / violet design, animated hero with floating books, scroll reveals, animated counters, hover effects, loading screen, form-validation animations, `prefers-reduced-motion` respected |

## Technology stack

Python 3.10+ · Django 5.2 · Django ORM · SQLite · Pillow · python-dotenv · HTML5 / CSS3 / JavaScript · Bootstrap 5 and Bootstrap Icons (CDN)

> The requests app is called **`borrowing`** (not `requests`) so it cannot shadow the popular `requests` Python package.

## Project structure

```
book_exchange/        project settings, urls, wsgi
core/                 home, about, dashboard, shared validators and form helpers
accounts/             Profile model, signup/login/profile views, email-or-username backend
books/                Category and Book models, ISBN validation, CRUD, catalog, seed command
borrowing/            BookRequest model, request forms and views
templates/            base.html, partials/, one folder per app
static/               css/styles.css, js/main.js
scripts/              make_commits.ps1 (creates the Git history)
```

## Run it on Windows (PowerShell)

```powershell
cd book_exchange
py -m venv venv
.\venv\Scripts\Activate.ps1          # if blocked: Set-ExecutionPolicy -Scope Process Bypass
pip install -r requirements.txt

copy .env.example .env               # skip if a .env file already exists
# put a real secret in .env:
python -c "import secrets; print(secrets.token_urlsafe(50))"   # paste into DJANGO_SECRET_KEY

python manage.py migrate
python manage.py seed_books          # optional demo data (users asha/rahul/meera/kiran, password Demo@12345)
python manage.py createsuperuser     # optional, for /admin/
python manage.py runserver
```

Open <http://127.0.0.1:8000/>.

## Run the tests

```powershell
python manage.py test
```

59 automated tests cover models, forms, views and permissions: signup, login by username/email, logout, avatar
type/size/content validation and replacement, ISBN-10/13 checks, edition and copy bounds, status validation,
book CRUD, ownership rules (403), request creation / approval / cancellation, privacy of request lists, history
kept after deleting a book, search, filters, pagination edge cases, dashboard figures and the custom 404.

## Limits (documented)

| Field | Allowed |
|---|---|
| Edition | whole number 1 – 50 |
| Copy count | whole number 1 – 100 |
| ISBN | valid ISBN-10 or ISBN-13 (hyphens/spaces ignored), unique per owner |
| Avatar / cover | JPG, JPEG, PNG, WEBP, ≤ 2 MB, real image content |
| Request message | 10 – 1000 characters |

## Push to GitHub

1. Create an empty repository named `book_exchange` on github.com (no README, no .gitignore).
2. In PowerShell inside the project folder:

```powershell
git init
git branch -M main
.\scripts\make_commits.ps1           # creates a meaningful commit history
git remote add origin https://github.com/YOUR-USERNAME/book_exchange.git
git push -u origin main
```

`.env`, `db.sqlite3`, `media/` and `staticfiles/` are in `.gitignore`, so no secrets are committed.
If Git asks who you are: `git config --global user.name "Your Name"` and `git config --global user.email "you@example.com"`.

## Deploy to PythonAnywhere

1. **Account** – sign up at pythonanywhere.com (free "Beginner" plan is enough). Your site will be `https://YOUR-USERNAME.pythonanywhere.com`.
2. **Clone** – open **Consoles → Bash** and run:
   ```bash
   git clone https://github.com/YOUR-USERNAME/book_exchange.git
   cd book_exchange
   ```
3. **Virtualenv + packages**:
   ```bash
   mkvirtualenv --python=/usr/bin/python3.12 bookenv     # use a 3.10+ version PythonAnywhere offers
   pip install -r requirements.txt
   ```
4. **Secrets** – create the `.env` file on the server (it is not in Git):
   ```bash
   cp .env.example .env
   python -c "import secrets; print(secrets.token_urlsafe(50))"
   nano .env
   ```
   Set these values:
   ```
   DJANGO_SECRET_KEY=<the long random string>
   DJANGO_DEBUG=False
   DJANGO_ALLOWED_HOSTS=YOUR-USERNAME.pythonanywhere.com
   DJANGO_HTTPS=True
   DJANGO_CSRF_TRUSTED_ORIGINS=https://YOUR-USERNAME.pythonanywhere.com
   ```
5. **Database, static files, demo data**:
   ```bash
   python manage.py migrate
   python manage.py collectstatic --noinput
   python manage.py seed_books            # optional
   python manage.py createsuperuser       # optional
   ```
6. **Web app** – **Web** tab → *Add a new web app* → *Manual configuration* → the same Python version as your virtualenv.
   - **Source code**: `/home/YOUR-USERNAME/book_exchange`
   - **Virtualenv**: `/home/YOUR-USERNAME/.virtualenvs/bookenv`
   - **Static files** (add two rows):
     | URL | Directory |
     |---|---|
     | `/static/` | `/home/YOUR-USERNAME/book_exchange/staticfiles` |
     | `/media/` | `/home/YOUR-USERNAME/book_exchange/media` |
7. **WSGI file** – click the WSGI configuration link, delete everything and paste:
   ```python
   import os
   import sys

   path = "/home/YOUR-USERNAME/book_exchange"
   if path not in sys.path:
       sys.path.insert(0, path)

   os.environ["DJANGO_SETTINGS_MODULE"] = "book_exchange.settings"

   from django.core.wsgi import get_wsgi_application
   application = get_wsgi_application()
   ```
8. Click the green **Reload** button, then open your public URL.
9. **Test on the live site** before you claim it works: sign up with an avatar, list a book, edit it, send and approve a request, search, page through the catalog, try opening another user's edit URL (expect 403), and visit a bad URL (expect the custom 404).

To update later: `git pull` in the Bash console, run `python manage.py migrate` and `collectstatic --noinput` if needed, then press **Reload**.

### Troubleshooting

| Problem | Fix |
|---|---|
| `ImproperlyConfigured: DJANGO_SECRET_KEY is not set` | The `.env` file is missing or empty in the project folder |
| `DisallowedHost` | Put your exact `username.pythonanywhere.com` in `DJANGO_ALLOWED_HOSTS` |
| Forms say *CSRF verification failed* | Set `DJANGO_CSRF_TRUSTED_ORIGINS=https://username.pythonanywhere.com` |
| Page shows no CSS / images | Check the two Static files rows, re-run `collectstatic`, reload |
| Uploaded avatars don't show | The `/media/` Static files row is missing or wrong |
| 500 error | Web tab → **Error log** shows the traceback |

## Screenshots

Take screenshots of your running site and save them in `docs/screenshots/`, then reference them here, for example:

```markdown
![Home page](docs/screenshots/home.png)
![Catalog](docs/screenshots/catalog.png)
![Dashboard](docs/screenshots/dashboard.png)
```

## Marking scheme coverage (17 marks)

| Criterion | Marks | Where |
|---|---|---|
| HTML, CSS and form validation | 2 | `templates/`, `static/css/styles.css`, `static/js/main.js`, `books/forms.py`, `books/validators.py` |
| Django templates and dynamic rendering | 2 | `templates/base.html`, `partials/`, every page |
| CRUD via Django ORM | 4 | `books/models.py`, `books/views.py`, `borrowing/` |
| Authentication and profile image validation | 3 | `accounts/`, `core/validators.py` |
| Pagination | 2 | `books/views.py` (`Paginator`), `templates/partials/_pagination.html` |
| Git version control and live hosting | 4 | `scripts/make_commits.ps1`, deployment section above |
