# The Chai Shop

A small Django site built to practise the parts of Django that matter in real work: models with one-to-one, one-to-many and many-to-many relationships, migrations, views, templates, media uploads, forms and the admin. The same models are also served over a Django REST Framework API with JWT authentication.

You can browse chai varieties, open one, search for stores that serve it, and read or write the same data through the API.

## What it does

- `/chai/` lists every chai variety with its image, description and type.
- `/chai/<id>/` shows one variety.
- `/chai/chai_stores/` takes a chai variety and lists the stores that serve it.
- `/api/` is the browsable API root, with endpoints for chais, stores, reviews and certificates.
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
- Django REST Framework for the API, `djangorestframework-simplejwt` for the tokens
- SQLite (a seeded `db.sqlite3` is committed, with three chai varieties and two stores)
- Django ORM, templates and admin
- Tailwind CSS through `django-tailwind`, plus `django-browser-reload` in development

## Layout

```
chaiaurdjango/
  manage.py
  chaiaurdjango/        # settings, root urls, home/about/contact views
  chai/                 # the app: models, views, forms, admin, migrations, templates
    serializers.py      # what the API sends out and accepts
    api.py              # the viewsets and their permissions
    api_urls.py         # router and the two token routes
    tests.py            # site tests, API tests and auth tests
  theme/                # django-tailwind theme app
  templates/            # base layout and the three site pages
  media/chais/          # chai images used by the seeded rows
  db.sqlite3            # seeded database
requirements.txt        # pinned packages
```

## Setup

```bash
git clone https://github.com/ikraamasayed/The-Chai-Shop.git
cd The-Chai-Shop/chaiaurdjango
python -m venv .venv
source .venv/bin/activate
pip install -r ../requirements.txt
python manage.py migrate
python manage.py runserver
```

Open http://127.0.0.1:8000/chai/. The committed database already has three varieties pointing at the images in `media/chais/`, so the page has content without any setup. Create a superuser with `python manage.py createsuperuser` if you want the admin.

`settings.py` sets `NPM_BIN_PATH` to a Windows path. It is only used by the `tailwind` management commands, so on macOS or Linux you can leave it alone unless you plan to rebuild the CSS; the compiled stylesheet is already in `theme/static/css/dist/`.

## The API

Base URL is `/api/`. Reads are open. Writes need a token in the `Authorization: Bearer <access>` header.

| Method | URL | What it does |
|---|---|---|
| POST | `/api/token/` | username + password in, access and refresh tokens out |
| POST | `/api/token/refresh/` | refresh token in, a fresh access token out |
| GET, POST | `/api/chais/` | list chais, or create one |
| GET, PUT, PATCH, DELETE | `/api/chais/<id>/` | one chai |
| GET, POST | `/api/stores/` | list stores, or create one |
| GET, PUT, PATCH, DELETE | `/api/stores/<id>/` | one store |
| GET, POST | `/api/reviews/` | list reviews, or write one as the token's user |
| GET, PUT, PATCH, DELETE | `/api/reviews/<id>/` | one review, only its author can change it |
| GET, POST | `/api/certificates/` | list certificates, or create one |
| GET, PUT, PATCH, DELETE | `/api/certificates/<id>/` | one certificate |

Query parameters:

- `/api/chais/?type=ML` filters by chai type, `?search=masala` searches name and description, `?ordering=name` or `?ordering=-date_added` sorts.
- `/api/stores/?chai=1` lists the stores that serve that chai, the same lookup the `chai_stores` page does. `?search=Jaipur` searches name and location.
- `/api/reviews/?chai=1&ordering=-rating` lists one chai's reviews, best first.
- `/api/certificates/?chai=1` gets the certificate for one chai.
- `?page=2` pages any list. Five rows per page.

Example calls:

```bash
# get a token pair
curl -X POST http://127.0.0.1:8000/api/token/ \
  -d "username=yourname&password=yourpassword"

# read, no token needed
curl http://127.0.0.1:8000/api/chais/
curl "http://127.0.0.1:8000/api/chais/?type=ML"
curl "http://127.0.0.1:8000/api/stores/?chai=1"

# write, token needed
curl -X POST http://127.0.0.1:8000/api/reviews/ \
  -H "Authorization: Bearer $ACCESS" \
  -H "Content-Type: application/json" \
  -d '{"chai": 1, "rating": 5, "comment": "strong ginger, worth it"}'

# a fresh access token when the old one expires
curl -X POST http://127.0.0.1:8000/api/token/refresh/ \
  -d "refresh=$REFRESH"
```

The access token lasts 30 minutes and the refresh token lasts a day. Both lifetimes are in `SIMPLE_JWT` in `settings.py`.

## Tests

```bash
cd chaiaurdjango
python manage.py test chai
```

45 tests. They cover the three site pages, the token flow (right password, wrong password, refresh, garbage token), reads without a token, writes refused without one and accepted with one, pagination, filtering, search, ordering, the validation rules (blank name, bad chai type, missing image, rating outside 1 to 5, blank comment, a certificate expiring before it was issued, a second certificate on the same chai), and that only the author can delete a review.

## Status

A learning project, written by following the Chai aur Django tutorial series and then extended.

- `requirements.txt` is pinned and `.gitignore` keeps `__pycache__` out.
- The model changes that had no migration are in `0004_rename_chaireviews_chaireview_and_more.py`, so `makemigrations --check` reports nothing pending.
- Tailwind is wired for development (the `django-browser-reload` route is in `urls.py`). There is no production settings split and no deployment config.
- Reviews and certificates have API endpoints but still no public HTML page.

**Author:** [Ikrama Sayed](https://github.com/ikraamasayed)
