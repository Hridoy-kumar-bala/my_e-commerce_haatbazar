import secrets
from decimal import Decimal
from django import forms
from django.core import signing
from django.http import Http404, HttpResponse
from django.urls import reverse
from django.views.decorators.csrf import csrf_exempt
from . import payment, search
from django.conf import settings
from django.core.mail import send_mail
from django.db import transaction
from django.shortcuts import get_object_or_404, redirect, render
from django.views.decorators.http import require_POST
from .models import *


class OrderForm(forms.ModelForm):
    class Meta:
        model = Order
        exclude = ("total", "status", "trx_id", "paid", "user")

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.fields["payment"].choices = [c for c in PAY if c[0] in ("cod", "online")]


def notify(order):
    send_mail(
        f"HaatBazar: order #{order.pk}",
        f"{order.name}, apnar order amra peyechi. Mot: {order.total} taka.",
        None,
        [order.email],
        fail_silently=True,
    )
    if not settings.ADMIN_EMAIL:
        return
    items = ", ".join(f"{i.product.name} x {i.qty}" for i in order.item_set.all())
    send_mail(
        f"Notun order #{order.pk}",
        f"{order.name}, {order.phone}, {order.email}\n{order.address}, {order.thana}, {order.district}\n"
        f"{items}\nMot: {order.total} taka, {order.courier}, {order.payment}, paid: {order.paid}",
        None,
        [settings.ADMIN_EMAIL],
        fail_silently=True,
    )


def home(request):
    products = Product.objects.filter(active=True).order_by("-id")
    q, cat = request.GET.get("q", ""), request.GET.get("cat", "")
    products = products.select_related("category")
    if cat.isdigit():
        products = products.filter(category_id=cat)
    q = q.strip()
    not_found = False
    if q:
        search.remember(request, q, products)
        matches = search.rank(products, q)
        not_found = not any(search.score(p, q) for p in matches)
        # kichu na mille poshonder onujayi sob product (category filter charai)
        products = (
            matches
            if not not_found
            else search.personalise(
                request,
                Product.objects.filter(active=True)
                .select_related("category")
                .order_by("-id"),
            )
        )
    else:
        products = search.personalise(request, products)
    return render(
        request,
        "home.html",
        {
            "products": products,
            "not_found": not_found,
            "history": search.history(request),
            "q": q,
            "categories": sorted(
                Category.objects.all(),
                key=lambda c: (c.name.lower() in ("onnono", "অন্যান্য"), c.name),
            ),
            "cat": cat,
            "posts": Post.objects.filter(active=True).order_by("-id"),
        },
    )


@require_POST
def add(request, pk):
    get_object_or_404(Product, pk=pk, active=True)
    cart = request.session.get("cart", {})
    cart[str(pk)] = cart.get(str(pk), 0) + 1
    request.session["cart"] = cart
    return redirect("checkout")


@require_POST
def remove(request, pk):
    cart = request.session.get("cart", {})
    cart.pop(str(pk), None)
    request.session["cart"] = cart
    return redirect("checkout")


def checkout(request):
    cart = request.session.get("cart", {})
    rows = [
        (p, cart[str(p.pk)], p.final_price * cart[str(p.pk)])
        for p in Product.objects.filter(pk__in=cart, active=True)
    ]
    total = sum(r[2] for r in rows)
    if request.method == "POST" and not request.user.is_authenticated:
        return redirect("login")
    initial = {}
    profile = Profile.objects.filter(user_id=request.user.pk).first()
    if profile:
        initial = {
            k: getattr(profile, k)
            for k in ("name", "phone", "district", "thana", "address")
        }
        initial["email"] = request.user.email
    form = OrderForm(request.POST or None, initial=initial)
    if rows and request.method == "POST" and form.is_valid():
        with transaction.atomic():
            order = form.save(commit=False)
            order.total = total
            order.user = request.user
            order.save()
            for p, qty, _ in rows:
                Item.objects.create(
                    order=order, product=p, qty=qty, price=p.final_price
                )
        if order.payment == "online":
            return pay(request, order)
        request.session["cart"] = {}
        notify(order)
        return render(request, "done.html", {"order": order})
    return render(
        request, "checkout.html", {"rows": rows, "total": total, "form": form}
    )


def pay(request, order):
    url = lambda name: request.build_absolute_uri(reverse(name))
    order.trx_id = f"HB{order.pk}-{secrets.token_hex(4)}"
    order.save(update_fields=["trx_id"])
    try:
        res = payment.start(
            {
                "total_amount": order.total,
                "currency": "BDT",
                "tran_id": order.trx_id,
                "success_url": url("pay_success"),
                "fail_url": url("pay_fail"),
                "cancel_url": url("pay_fail"),
                "ipn_url": url("pay_ipn"),
                "cus_name": order.name,
                "cus_email": order.email,
                "cus_phone": order.phone,
                "cus_add1": order.address,
                "cus_city": order.district,
                "cus_country": "Bangladesh",
                "shipping_method": "NO",
                "product_name": f"Order {order.pk}",
                "product_category": "general",
                "product_profile": "general",
            }
        )
    except (OSError, ValueError):
        res = {}
    if res.get("status") == "SUCCESS" and res.get("GatewayPageURL"):
        return redirect(res["GatewayPageURL"])
    return render(request, "failed.html")


def confirm_payment(data):
    """Gateway theke jachai kore tobei paid kora hoy."""
    val_id = data.get("val_id")
    if not val_id:
        return None
    try:
        res = payment.validate(val_id)
        amount = Decimal(res.get("currency_amount") or res.get("amount") or "0")
    except (OSError, ValueError, ArithmeticError):
        return None
    if res.get("status") not in ("VALID", "VALIDATED") or not res.get("tran_id"):
        return None
    order = Order.objects.filter(trx_id=res["tran_id"], payment="online").first()
    if not order or amount != order.total:
        return None
    if Order.objects.filter(pk=order.pk, paid=False).update(paid=True):
        order.paid = True
        notify(order)
    return order


@csrf_exempt
@require_POST
def pay_success(request):
    order = confirm_payment(request.POST)
    if not order:
        return render(request, "failed.html")
    return redirect("paid", token=signing.dumps(order.pk))


@csrf_exempt
def pay_fail(request):
    return render(request, "failed.html")


@csrf_exempt
@require_POST
def pay_ipn(request):
    return HttpResponse("OK" if confirm_payment(request.POST) else "INVALID")


def paid(request, token):
    try:
        pk = signing.loads(token, max_age=3600)
    except signing.BadSignature:
        raise Http404
    request.session["cart"] = {}
    return render(
        request, "done.html", {"order": get_object_or_404(Order, pk=pk, paid=True)}
    )


@require_POST
def hide_search(request):
    search.hide(request, request.POST.get("q", ""))
    return redirect("home")
