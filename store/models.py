# store/models.py
from django.db import models
from django.urls import reverse
from decimal import Decimal

class Category(models.Model):
    name = models.CharField(max_length=120)
    slug = models.SlugField(max_length=150, unique=True)
    description = models.TextField(blank=True)

    class Meta:
        verbose_name_plural = "Categories"
        ordering = ['name']

    def __str__(self):
        return self.name

    def get_absolute_url(self):
        # link tới trang list lọc theo category (ví dụ ?category=slug)
        return reverse('store:product_list') + f'?category={self.slug}'


class Product(models.Model):
    category = models.ForeignKey(Category, on_delete=models.CASCADE, related_name='products')
    name = models.CharField(max_length=250)
    slug = models.SlugField(max_length=255, unique=True)
    description = models.TextField(blank=True)
    price = models.DecimalField(max_digits=10, decimal_places=3, default=Decimal('0.000'))
    image = models.ImageField(upload_to='products/', blank=True, null=True)
    is_new = models.BooleanField(default=False)
    stock = models.PositiveIntegerField(default=100)  # số lượng tồn kho (optional)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ['-created_at']
        indexes = [
            models.Index(fields=['slug']),
        ]

    def __str__(self):
        return self.name

    def get_absolute_url(self):
        return reverse('store:product_detail', kwargs={'slug': self.slug})


class Order(models.Model):

    # --- NEW: Shipping method ---
    SHIPPING_METHOD_CHOICES = [
        ("store", "Nhận tại shop"),
        ("hanoi_ship", "Ship trong Hà Nội"),
    ]

    shipping_method = models.CharField(
        max_length=20,
        choices=SHIPPING_METHOD_CHOICES,
        default="store"
    )

    # --- NEW: Payment method ---
    PAYMENT_METHOD_CHOICES = [
        ("cod", "Thanh toán khi nhận hàng (COD)"),
        ("bank", "Chuyển khoản ngân hàng"),
    ]

    payment_method = models.CharField(
        max_length=20,
        choices=PAYMENT_METHOD_CHOICES,
        default="cod"
    )

    # --- ORIGINAL FIELDS ---
    full_name = models.CharField("Full name", max_length=200)
    phone = models.CharField("Phone", max_length=50)
    email = models.EmailField("Email", blank=True)
    address = models.TextField("Address", blank=True)
    note = models.TextField("Note", blank=True)

    total = models.DecimalField("Total", max_digits=12, decimal_places=3, default=Decimal('0.000'))
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ['-created_at']

    def __str__(self):
        return f"Order #{self.id} - {self.full_name}"



class OrderItem(models.Model):
    order = models.ForeignKey(Order, related_name='items', on_delete=models.CASCADE)
    product = models.ForeignKey(Product, on_delete=models.PROTECT)
    price = models.DecimalField(max_digits=10, decimal_places=3)  # lưu giá tại thời điểm đặt
    quantity = models.PositiveIntegerField(default=1)

    class Meta:
        verbose_name = "Order Item"
        verbose_name_plural = "Order Items"

    def __str__(self):
        return f"{self.quantity} x {self.product.name}"

    def subtotal(self):
        return self.price * self.quantity
