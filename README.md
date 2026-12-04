# 🧴 PerfumeHub

A full-stack perfume e-commerce site built with Django: browse and search fragrances, leave reviews, fill a cart and check out with Stripe.

![Django](https://img.shields.io/badge/Django-092E20?logo=django&logoColor=white)
![Python](https://img.shields.io/badge/Python-3776AB?logo=python&logoColor=white)
![JavaScript](https://img.shields.io/badge/JavaScript-F7DF1E?logo=javascript&logoColor=black)
![Stripe](https://img.shields.io/badge/Stripe-635BFF?logo=stripe&logoColor=white)
![SQLite](https://img.shields.io/badge/SQLite-003B57?logo=sqlite&logoColor=white)
![Status](https://img.shields.io/badge/status-in%20progress-yellow)

> Built by a team of two, Sep 2026 – present. Planned in sprints on Jira using Agile, with every feature on its own branch and merged through pull requests.

<!-- Add screenshots here: product list, product page, cart, checkout -->

---

## ✨ Features

- 🔐 **Accounts:** sign up, log in and out, view and edit your profile
- 🔎 **Browse and search:** product list, filter by category, search by keyword
- 🏷️ **Product pages:** brand, categories, size, launch year, price vs RRP, image
- ⭐ **Reviews:** logged-in users can rate a perfume, and edit or delete their review (one per user per perfume)
- 🛒 **Cart:** add, update and remove items, with the cart shown on every page
- 💳 **Checkout:** billing and shipping details, Stripe payment (test mode), and success and failure handling
- 📦 **Orders:** each order gets a unique order number, payment status and confirmation page
- 🛠️ **Admin:** manage perfumes, brands, categories, orders and reviews

## 🏗️ How it's organised

| App | Handles |
|---|---|
| `perfumes` | Brands, categories, products, listing, search |
| `accounts` | Sign-up, login and profiles |
| `cart` | Session cart and the cart shown in the navbar |
| `orders` | Checkout, Stripe sessions, order records |
| `reviews` | Ratings and comments |

## ▶️ Run it locally

```bash
git clone https://github.com/HYousef07/perfumehub.git
cd perfumehub
python -m venv env
```

Activate the virtual environment, then install the packages:

```bash
# Windows
env\Scripts\activate
# macOS / Linux
source env/bin/activate

pip install django pillow django-imagekit stripe
```

Set your environment variables. Use Stripe **test** keys from your Stripe dashboard:

```bash
# Windows (PowerShell)
$env:DJANGO_SECRET_KEY="any-long-random-string"
$env:STRIPE_SECRET_KEY="sk_test_..."
$env:STRIPE_PUBLISHABLE_KEY="pk_test_..."
```

Then set up the database and start the server:

```bash
python manage.py migrate
python manage.py createsuperuser
python manage.py runserver
```

Open http://127.0.0.1:8000. Add some perfumes through `/admin`, then pay with Stripe's test card `4242 4242 4242 4242`.

## 🗺️ Roadmap

- [ ] Deploy it online
- [ ] Order history page
- [ ] Wishlist
- [ ] More tests

## 👥 Team

Hady Yousef + Ahmed Hassan. *https://github.com/AhmedTMHassan*
