# 🧴 PerfumeHub

A full-stack perfume e-commerce site built with Django: browse and search fragrances, leave reviews, fill a cart and check out with Stripe.

🌐 **Live site: [scently.pythonanywhere.com](https://scently.pythonanywhere.com/)**

![Django](https://img.shields.io/badge/Django-092E20?logo=django&logoColor=white)
![Python](https://img.shields.io/badge/Python-3776AB?logo=python&logoColor=white)
![JavaScript](https://img.shields.io/badge/JavaScript-F7DF1E?logo=javascript&logoColor=black)
![Stripe](https://img.shields.io/badge/Stripe-635BFF?logo=stripe&logoColor=white)
![SQLite](https://img.shields.io/badge/SQLite-003B57?logo=sqlite&logoColor=white)
![Tests](https://img.shields.io/badge/tests-205%20passing-brightgreen)
![Status](https://img.shields.io/badge/status-complete-brightgreen)

> Built by a team of two, Sep – Dec 2026. Planned on a Jira Kanban board, with every feature on its own branch and merged through a pull request.

<!-- Add screenshots here: product list, product page, cart, checkout -->

---

## ✨ Features

- 🔐 **Accounts:** sign up, log in and out, view and edit your profile
- 🔎 **Browse and search:** product list, filter by category, search by keyword
- 🏷️ **Product pages:** brand, categories, size, launch year, price vs RRP, image
- ⭐ **Reviews:** logged-in users can rate a perfume, and edit or delete their review (one per user per perfume)
- ❤️ **Wishlist:** save perfumes to a personal wishlist and toggle them from any product
- 🛒 **Cart:** add, update and remove items, with the cart shown on every page and kept when you log in
- 🎟️ **Vouchers:** percentage discount codes with start and end dates, applied at checkout
- 🚚 **Delivery:** €4.99 delivery, free over €50, with a progress bar showing how close you are
- 💳 **Checkout:** billing and shipping details, Stripe payment (test mode), and success and failure handling
- 📦 **Orders:** each order gets a unique order number, payment status and confirmation page, plus an order history page
- 📧 **Emails:** an order confirmation email is sent after payment
- 👥 **Groups & permissions:** Customer and Manager roles, set up with `python manage.py setup_permissions`
- 🛠️ **Admin:** manage perfumes, brands, categories, orders and reviews

## 🗂️ How we worked

We ran the project like a small Agile team:

- **Jira Kanban board:** the project is split into **14 epics and 52 tasks**
- **Split ownership:** each epic has one owner. Hady owned **User Authentication & Profiles, Shopping Cart, Checkout & Stripe Payments and Perfume Reviews**. Ahmed owned **Project Setup, Perfume Catalogue, Search, Orders and Order History**
- **One branch per ticket:** every branch is named after its Jira ticket, e.g. `KAN-28-handle-successful-and-failed-payments`
- **Pull requests for everything:** each feature was merged into `main` through a PR, so every change was reviewed before it landed

<!-- Jira board screenshot goes here: edit this file on GitHub and drag the image onto this line -->

## 🏗️ How it's organised

| App | Handles |
|---|---|
| `perfumes` | Brands, categories, products, listing, search |
| `accounts` | Sign-up, login and profiles |
| `cart` | Session cart and the cart shown in the navbar |
| `orders` | Checkout, Stripe sessions, order records |
| `reviews` | Ratings and comments |
| `wishlist` | Saved perfumes per user |
| `vouchers` | Discount codes |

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

pip install -r requirements.txt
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

## 🧪 Tests

205 automated tests cover accounts, the cart, delivery fees, checkout, vouchers, wishlist and reviews. Run them with:

```bash
python manage.py test
```

## 🗺️ Next steps

- [x] Vouchers & discounts
- [x] Groups & permissions
- [x] Email notifications
- [x] Automated tests
- [x] Deployed on PythonAnywhere: https://scently.pythonanywhere.com/

## 👥 Team

- **Hady Yousef** · [@HYousef07](https://github.com/HYousef07)
- **Ahmed Hassan** · [@AhmedTMHassan](https://github.com/AhmedTMHassan)
