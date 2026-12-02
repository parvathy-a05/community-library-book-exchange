# Creates a meaningful commit history for the project.
# Run from the project root AFTER "git init" and "git branch -M main".
$ErrorActionPreference = "Stop"

git add manage.py book_exchange requirements.txt .gitignore .env.example
git commit -m "Initial Django project setup"

git add accounts/__init__.py accounts/apps.py accounts/models.py accounts/migrations books/__init__.py books/apps.py books/models.py books/migrations borrowing/__init__.py borrowing/apps.py borrowing/models.py borrowing/migrations core/__init__.py core/apps.py core/admin.py
git commit -m "Create accounts, books, borrowing and core apps with database models and migrations"

git add accounts/backends.py accounts/forms.py accounts/views.py accounts/urls.py accounts/admin.py core/validators.py core/forms.py templates/accounts
git commit -m "Add authentication, avatar upload validation and profile management"

git add books/validators.py books/forms.py books/views.py books/urls.py books/admin.py templates/books templates/partials/_pagination.html templates/partials/_field.html
git commit -m "Implement book CRUD, ISBN validation, availability, search, filtering and pagination"

git add borrowing/forms.py borrowing/views.py borrowing/urls.py borrowing/admin.py templates/borrowing core/context_processors.py
git commit -m "Add borrowing and inquiry requests with owner review"

git add core/views.py core/urls.py templates/core
git commit -m "Add home page, about page and user dashboard"

git add templates/base.html templates/partials templates/404.html templates/403.html templates/500.html
git commit -m "Add base layout, reusable components and custom error pages"

git add static
git commit -m "Add responsive styles, animations and interactions"

git add books/management
git commit -m "Add sample data management command"

git add core/testing.py core/tests.py accounts/tests.py books/tests.py borrowing/tests.py
git commit -m "Implement automated tests"

git add README.md scripts
git commit -m "Prepare PythonAnywhere deployment and documentation"

git add -A
git diff --cached --quiet; if ($LASTEXITCODE -ne 0) { git commit -m "Add remaining project files" }
git log --oneline
