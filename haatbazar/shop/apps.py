from django.apps import AppConfig
from django.db.models.signals import post_migrate


def make_other(sender, **kwargs):
    sender.get_model("Category").objects.get_or_create(name="Onnono")


class ShopConfig(AppConfig):
    name = "shop"

    def ready(self):
        post_migrate.connect(make_other, sender=self)
