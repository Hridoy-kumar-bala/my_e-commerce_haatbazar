import json
from urllib.parse import urlencode
from urllib.request import urlopen
from django.conf import settings


def _base():
    return (
        "https://securepay.sslcommerz.com"
        if settings.SSLC_LIVE
        else "https://sandbox.sslcommerz.com"
    )


def _auth():
    return {
        "store_id": settings.SSLC_STORE_ID,
        "store_passwd": settings.SSLC_STORE_PASS,
    }


def start(data):
    with urlopen(
        _base() + "/gwprocess/v4/api.php",
        urlencode({**_auth(), **data}).encode(),
        timeout=30,
    ) as r:
        return json.load(r)


def validate(val_id):
    q = urlencode({**_auth(), "val_id": val_id, "format": "json"})
    with urlopen(
        f"{_base()}/validator/api/validationserverAPI.php?{q}", timeout=30
    ) as r:
        return json.load(r)
