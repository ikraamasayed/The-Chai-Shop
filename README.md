# The Chai Shop

A small Django site built to practise the parts of Django that matter in real work: models with one-to-one, one-to-many and many-to-many relationships, migrations, views, templates, media uploads, forms and the admin.

You can browse chai varieties, open one, and search for stores that serve it.

## What it does

- `/chai/` lists every chai variety with its image, description and type.
- `/chai/<id>/` shows one variety.
- `/chai/chai_stores/` takes a chai variety and lists the stores that serve it.
- `/admin/` manages varieties, reviews, stores and certificates.
- `/`, `/about/`, `/contact/` are simple pages from the same project.

## Models

| Model | Relationship | Fields |
|---|---|---|
| `ChaiVariety` | the centre of the schema | name, image, date added, type (masala, ginger, kiwi, plain, elaichi), description |
| `ChaiReview` | many-to-one to `ChaiVariety`, many-to-one to Django's `User` | rating, comment, date added |
| `Store` | many-to-many to `ChaiVariety` | name, location |
| `ChaiCertificate` | one-to-one to `ChaiVariety` | certificate number, issued date, valid until |

## Stack

- Python, Django 5.2
- SQLite (a seeded `db.sqlite3` is committed, with three chai varieties)
- Django ORM, templates and admin
- Tailwind CSS through `django-tailwind`, plus `django-browser-reload` in development

## Layout

```
chaiaurdjango/
  manage.py
  chaiaurdjango/        # settings, root urls, home/about/contact views
  chai/                 # the app: models, views, forms, admin, migrations, templates
  theme/                # django-tailwind theme app
  templates/            # base layout and the three site pages
  media/chais/          # chai images used by the seeded rows
  db.sqlite3            # seeded database
```

## Setup

There is no `requirements.txt` in the repo yet, so install the four packages directly:

```bash
git clone https://github.com/ikraamasayed/The-Chai-Shop.git
cd The-Chai-Shop/chaiaurdjango
python -m venv .venv
source .venv/bin/activate
pip install django django-tailwind django-browser-reload pillow
python manage.py migrate
python manage.py runserver
```

Open http://127.0.0.1:8000/chai/. The committed database already has three varieties pointing at the images in `media/chais/`, so the page has content without any setup. Create a superuser with `python manage.py createsuperuser` if you want the admin.

`settings.py` sets `NPM_BIN_PATH` to a Windows path. It is only used by the `tailwind` management commands, so on macOS or Linux you can leave it alone unless you plan to rebuild the CSS; the compiled stylesheet is already in `theme/static/css/dist/`.

## Status

A learning project, written by following the Chai aur Django tutorial series and then extending it. It runs and the relationships work. Honest gaps:

- No `requirements.txt`, and `.gitignore` is empty, so `__pycache__/*.pyc` files are committed.
- `python manage.py migrate` reports a model change in the `chai` app that has no migration yet.
- Tailwind is wired for development (the `django-browser-reload` route is in `urls.py`); there is no production settings split, no tests, and no deployment config.
- Reviews and certificates are modelled and manageable in the admin, but there is no public page for them.

**Author:** [Ikrama Sayed](https://github.com/ikraamasayed)
