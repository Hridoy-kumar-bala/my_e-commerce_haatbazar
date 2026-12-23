# HaatBazar
## Chalano
    python -m venv venv
    venv\Scripts\activate        (Linux/Mac: source venv/bin/activate)
    pip install -r requirements.txt
    python manage.py makemigrations shop
    python manage.py migrate
    python manage.py createsuperuser
    python manage.py runserver

Dokan: http://127.0.0.1:8000/   Admin panel: http://127.0.0.1:8000/admin/

## Admin e prothome
1. Category, tarpor Product add korun (discount_price dile discount dekhabe).
2. Payment number e apnar bKash/Nagad/Rocket number din.
3. Post e offer, "kivabe order diben", image ba video din.

## Online e deyar age
DEBUG=0, notun SECRET_KEY, ALLOWED_HOSTS set korun; HTTPS din; static ar media file server korar bebostha korun (collectstatic).
Transaction ID nijer bKash/Nagad app e miliye tarpor order confirm korun.

## Delivery message
Google e 2-Step Verification on kore App Password banan. runserver er age (PowerShell):

    $env:EMAIL_USER="apnar@gmail.com"
    $env:EMAIL_PASS="apnar-app-password"

Code update neowar por: python manage.py makemigrations shop && python manage.py migrate

Notun order er mail ADMIN_EMAIL e jay (na dile EMAIL_USER e). Status "confirmed" korle customer mail pay.

## Online payment (SSLCommerz)
Test account: https://sandbox-gw.sslcommerz.com/register
runserver er age (PowerShell):

    $env:SSLC_STORE_ID="apnar-store-id"
    $env:SSLC_STORE_PASS="apnar-store-password"

Asol taka nite merchant account lage: https://signup.sslcommerz.com/register , tarpor SSLC_LIVE=1.
