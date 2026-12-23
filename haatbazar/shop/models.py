from django.core.validators import FileExtensionValidator, RegexValidator
from django.db import models

PAY = [
    ("cod", "Cash on Delivery"),
    ("bkash", "bKash"),
    ("nagad", "Nagad"),
    ("rocket", "Rocket"),
    ("online", "Online Payment (bKash/Nagad/Card)"),
]
COURIER = [(c, c) for c in ("Sundarban", "SA Paribahan", "Pathao", "Steadfast", "RedX")]
video = [FileExtensionValidator(["mp4", "webm"])]


class Category(models.Model):
    name = models.CharField(max_length=80, unique=True)

    class Meta:
        verbose_name_plural = "categories"

    def __str__(self):
        return self.name


class Product(models.Model):
    category = models.ForeignKey(Category, on_delete=models.PROTECT)
    name = models.CharField(max_length=150)
    description = models.TextField(blank=True)
    price = models.PositiveIntegerField()
    discount_price = models.PositiveIntegerField(null=True, blank=True)
    image = models.ImageField(upload_to="products", blank=True)
    video = models.FileField(upload_to="videos", blank=True, validators=video)
    active = models.BooleanField(default=True)

    @property
    def final_price(self):
        d = self.discount_price
        return d if d is not None and d < self.price else self.price

    @property
    def rating(self):
        r = [x.stars for x in self.reviews.all()]
        return (f"{sum(r)/len(r):.1f}", len(r)) if r else None

    def __str__(self):
        return self.name


class Post(models.Model):
    title = models.CharField(max_length=150)
    text = models.TextField(blank=True, help_text="Offer ba order korar niyom")
    image = models.ImageField(upload_to="posts", blank=True)
    video = models.FileField(upload_to="videos", blank=True, validators=video)
    active = models.BooleanField(default=True)

    def __str__(self):
        return self.title


class PaymentNumber(models.Model):
    method = models.CharField(max_length=10, choices=PAY[1:])
    number = models.CharField(max_length=20)

    def __str__(self):
        return f"{self.get_method_display()}: {self.number}"


class Order(models.Model):
    user = models.ForeignKey(
        "auth.User", null=True, blank=True, on_delete=models.SET_NULL
    )
    name = models.CharField("Nam", max_length=100)
    phone = models.CharField(
        "Mobile",
        max_length=11,
        validators=[RegexValidator(r"^01\d{9}$", "11 digit mobile number din")],
    )
    email = models.EmailField("Gmail")
    district = models.CharField("Jela", max_length=60)
    thana = models.CharField("Thana", max_length=60)
    address = models.TextField("Thikana")
    courier = models.CharField(max_length=30, choices=COURIER)
    payment = models.CharField(max_length=10, choices=PAY)
    trx_id = models.CharField("Transaction ID", max_length=30, blank=True)
    total = models.PositiveIntegerField(default=0)
    paid = models.BooleanField(default=False)
    status = models.CharField(
        max_length=12,
        default="new",
        choices=[
            (s, s) for s in ("new", "confirmed", "shipped", "delivered", "cancelled")
        ],
    )
    created = models.DateTimeField(auto_now_add=True)
    code = models.CharField(max_length=8, blank=True, editable=False)

    def __str__(self):
        return f"#{self.pk} {self.name}"


class Item(models.Model):
    order = models.ForeignKey(Order, on_delete=models.CASCADE)
    product = models.ForeignKey(Product, on_delete=models.PROTECT)
    qty = models.PositiveIntegerField()
    price = models.PositiveIntegerField()


from django.conf import settings

GENDER = [("male", "Male"), ("female", "Female")]


class Profile(models.Model):
    user = models.OneToOneField(settings.AUTH_USER_MODEL, on_delete=models.CASCADE)
    name = models.CharField(max_length=100)
    phone = models.CharField(max_length=11)
    dob = models.DateField("Date of birth")
    gender = models.CharField(max_length=6, choices=GENDER)
    district = models.CharField(max_length=60)
    thana = models.CharField(max_length=60)
    address = models.TextField()

    def __str__(self):
        return self.name


class Review(models.Model):
    product = models.ForeignKey(
        Product, on_delete=models.CASCADE, related_name="reviews"
    )
    user = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE)
    stars = models.PositiveSmallIntegerField(choices=[(i, i) for i in (5, 4, 3, 2, 1)])
    text = models.TextField("Review")


class Message(models.Model):
    name = models.CharField(max_length=100)
    phone = models.CharField(max_length=20)
    text = models.TextField("Your issue")
    created = models.DateTimeField(auto_now_add=True)

    def __str__(self):
        return self.name


class HelpLine(models.Model):
    phone = models.CharField(max_length=20)
    email = models.EmailField()

    def __str__(self):
        return self.phone


class SearchLog(models.Model):
    user = models.ForeignKey(
        settings.AUTH_USER_MODEL, null=True, blank=True, on_delete=models.CASCADE
    )
    session_key = models.CharField(max_length=40, blank=True)
    query = models.CharField(max_length=100)
    category = models.CharField(max_length=200, blank=True)
    hidden = models.BooleanField("Customer removed from list", default=False)
    created = models.DateTimeField(auto_now_add=True)

    def __str__(self):
        return self.query
