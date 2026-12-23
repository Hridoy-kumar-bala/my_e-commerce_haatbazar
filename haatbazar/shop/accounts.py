from django import forms
from django.contrib.auth import get_user_model, login
from django.contrib.auth.password_validation import validate_password
from django.contrib import messages
from django.db import transaction
from django.shortcuts import get_object_or_404, redirect, render
from .models import *


class RegisterForm(forms.ModelForm):
    email = forms.EmailField(label="Gmail")
    password = forms.CharField(
        widget=forms.PasswordInput, validators=[validate_password]
    )

    class Meta:
        model = Profile
        exclude = ("user",)
        widgets = {"dob": forms.DateInput(attrs={"type": "date"})}

    def clean_email(self):
        email = self.cleaned_data["email"].lower()
        if get_user_model().objects.filter(username=email).exists():
            raise forms.ValidationError("Ei Gmail e account ache")
        return email


def register(request):
    form = RegisterForm(request.POST or None)
    if request.method == "POST" and form.is_valid():
        d = form.cleaned_data
        with transaction.atomic():
            user = get_user_model().objects.create_user(
                d["email"], d["email"], d["password"]
            )
            profile = form.save(commit=False)
            profile.user = user
            profile.save()
        login(request, user)
        return redirect("checkout")
    return render(request, "form.html", {"title": "Registration", "form": form})


class ReviewForm(forms.ModelForm):
    class Meta:
        model = Review
        fields = ("stars", "text")


def product(request, pk):
    p = get_object_or_404(Product, pk=pk, active=True)
    form = ReviewForm(request.POST or None)
    if request.method == "POST" and request.user.is_authenticated and form.is_valid():
        r = form.save(commit=False)
        r.product, r.user = p, request.user
        r.save()
        return redirect("product", pk=pk)
    return render(request, "product.html", {"p": p, "form": form})


class MessageForm(forms.ModelForm):
    class Meta:
        model = Message
        fields = ("name", "phone", "text")


def help_page(request):
    form = MessageForm(request.POST or None)
    if request.method == "POST" and form.is_valid():
        form.save()
        messages.success(request, "Message pathano hoyeche")
        return redirect("help")
    return render(
        request,
        "form.html",
        {"title": "Help line", "form": form, "help": HelpLine.objects.last()},
    )
