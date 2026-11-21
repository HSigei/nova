---
name: django-app
description: Build or extend a Django web app (models, views, templates, forms, admin, tests) the standard way, in Python. Use for any new web app, site with a database, CRUD tool, dashboard or portal, unless the user named another framework.
roles: [researcher, builder, critic]
checks:
  - "`python manage.py check` reports no issues."
  - "`python manage.py makemigrations --check --dry-run` reports no missing migrations."
  - "`python manage.py test` runs real tests for every model and every page, and they pass."
  - Every page loads without errors (status 200 in tests, and check_page on the running server if there is a UI).
---

# Django app

## Setup
- Check Django is installed (`python -m django --version`); install with `python -m pip install django` only if missing.
- `django-admin startproject <project> <folder>` then `cd <folder>` and `python manage.py startapp <app>`. Add the app to `INSTALLED_APPS`.
- Keep the project folder (`manage.py`) exactly where the user asked.

## Build in this order
1. **Models** with `__str__`, sensible `ordering`, `auto_now_add` for created dates. `python manage.py makemigrations && python manage.py migrate`.
2. **Forms**: `ModelForm` for create/edit pages; validation in the form, not the view.
3. **Views**: class-based (`ListView`, `CreateView`, `DetailView`, `UpdateView`, `DeleteView`) unless logic is unusual. `success_url = reverse_lazy(...)`.
4. **URLs**: app `urls.py` with `app_name` and named routes, included from the project `urls.py`.
5. **Templates** in `<app>/templates/<app>/`, one `base.html` with `{% block content %}`; always `{% csrf_token %}` in forms. Use real styling (a small CSS file in `static/`), not unstyled HTML.
6. **Admin**: register models with `list_display` and `search_fields`.
7. **Tests** in `<app>/tests.py` using `TestCase` and `self.client`: model creation and `__str__`, list page shows items (200 + content), create page GET 200, POST creates and redirects, invalid POST shows errors.

## Rules
- Never hardcode secrets for production; `DEBUG=True` is fine for local only, say so.
- Run all checks above before reporting; paste the test summary line.
- On Windows use `python manage.py ...` (not `./manage.py`).
