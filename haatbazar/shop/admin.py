import secrets
from django.contrib import admin, messages
from django.core.mail import send_mail
from .models import *


@admin.register(Product)
class ProductAdmin(admin.ModelAdmin):
    list_display = ("name", "category", "price", "discount_price", "active")
    list_editable = ("price", "discount_price", "active")
    list_filter = ("category",)
    search_fields = ("name",)


class ItemInline(admin.TabularInline):
    model = Item
    extra = 0


@admin.register(Order)
class OrderAdmin(admin.ModelAdmin):
    list_display = (
        "id",
        "name",
        "phone",
        "district",
        "thana",
        "courier",
        "payment",
        "trx_id",
        "total",
        "paid",
        "status",
        "created",
    )
    list_editable = ("status",)
    list_filter = ("status", "courier", "payment")
    search_fields = ("name", "phone", "email", "trx_id")
    inlines = [ItemInline]
    readonly_fields = ("code", "paid", "trx_id", "total")

    def save_model(self, request, obj, form, change):
        super().save_model(request, obj, form, change)
        if obj.status == "confirmed" and "status" in form.changed_data:
            try:
                send_mail(
                    "HaatBazar: order confirmed",
                    f"{obj.name}, apnar order #{obj.pk} confirm hoyeche. Mot: {obj.total} taka.",
                    None,
                    [obj.email],
                )
            except OSError as e:
                self.message_user(
                    request, f"Order #{obj.pk}: email jay ni ({e})", messages.ERROR
                )
        if obj.status == "delivered" and not obj.code:
            code = secrets.token_hex(3).upper()
            try:
                send_mail(
                    "HaatBazar: order delivered",
                    f"Apnar order #{obj.pk} delivery hoyeche. Code: {code}",
                    None,
                    [obj.email],
                )
            except OSError as e:
                self.message_user(
                    request, f"Order #{obj.pk}: email jay ni ({e})", messages.ERROR
                )
                return
            obj.code = code
            obj.save(update_fields=["code"])


admin.site.register([Category, Post, PaymentNumber])

import csv
from django.http import HttpResponse


@admin.action(description="Excel (CSV) download")
def export(modeladmin, request, queryset):
    res = HttpResponse(content_type="text/csv; charset=utf-8")
    res["Content-Disposition"] = 'attachment; filename="customers.csv"'
    res.write("\ufeff")
    w = csv.writer(res)
    safe = lambda v: "'" + v if v[:1] in ("=", "+", "-", "@") else v
    w.writerow(
        [
            "Name",
            "Mobile",
            "Gmail",
            "Date of birth",
            "Gender",
            "District",
            "Thana",
            "Address",
        ]
    )
    for p in queryset:
        w.writerow(
            [
                safe(str(x))
                for x in (
                    p.name,
                    p.phone,
                    p.user.email,
                    p.dob,
                    p.gender,
                    p.district,
                    p.thana,
                    p.address,
                )
            ]
        )
    return res


@admin.register(Profile)
class ProfileAdmin(admin.ModelAdmin):
    list_display = ("name", "phone", "dob", "gender", "district")
    search_fields = ("name", "phone")
    actions = [export]


admin.site.register([Review, Message, HelpLine])


@admin.register(SearchLog)
class SearchLogAdmin(admin.ModelAdmin):
    list_display = ("user", "query", "category", "created", "hidden")
    list_filter = ("category",)
    actions = ["export_searches"]

    @admin.action(description="Excel (CSV) download")
    def export_searches(self, request, queryset):
        res = HttpResponse(content_type="text/csv; charset=utf-8")
        res["Content-Disposition"] = 'attachment; filename="searches.csv"'
        res.write("\ufeff")
        w = csv.writer(res)
        safe = lambda v: "'" + v if v[:1] in ("=", "+", "-", "@") else v
        w.writerow(["User", "Search", "Category", "Time"])
        for r in queryset.select_related("user"):
            w.writerow(
                [
                    safe(str(x))
                    for x in (r.user or "Guest", r.query, r.category, r.created)
                ]
            )
        return res

    search_fields = ("query",)
