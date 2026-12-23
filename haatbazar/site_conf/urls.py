from django.conf import settings
from django.conf.urls.static import static
from django.contrib import admin
from django.urls import path
from django.contrib.auth import views as auth
from shop import accounts, views

urlpatterns = [
    path("admin/", admin.site.urls),
    path("", views.home, name="home"),
    path("search/remove/", views.hide_search, name="hide_search"),
    path("register/", accounts.register, name="register"),
    path(
        "login/",
        auth.LoginView.as_view(
            template_name="form.html", extra_context={"title": "Login"}
        ),
        name="login",
    ),
    path("logout/", auth.LogoutView.as_view(next_page="/"), name="logout"),
    path("product/<int:pk>/", accounts.product, name="product"),
    path("help/", accounts.help_page, name="help"),
    path("add/<int:pk>/", views.add, name="add"),
    path("remove/<int:pk>/", views.remove, name="remove"),
    path("checkout/", views.checkout, name="checkout"),
    path("pay/success/", views.pay_success, name="pay_success"),
    path("pay/fail/", views.pay_fail, name="pay_fail"),
    path("pay/ipn/", views.pay_ipn, name="pay_ipn"),
    path("paid/<str:token>/", views.paid, name="paid"),
] + static(settings.MEDIA_URL, document_root=settings.MEDIA_ROOT)
