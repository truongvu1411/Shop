from django.shortcuts import render, get_object_or_404, redirect
from django.http import JsonResponse
from django.views.decorators.http import require_POST
from django import forms
from decimal import Decimal
from django.core.mail import send_mail
from django.conf import settings
from .models import Category, Product, Order, OrderItem


# ===========================
#   CHECKOUT FORM
# ===========================
class CheckoutForm(forms.ModelForm):
    class Meta:
        model = Order
        fields = ['full_name', 'phone', 'email', 'address', 'note']
        widgets = {
            'full_name': forms.TextInput(attrs={'class': 'form-control'}),
            'phone': forms.TextInput(attrs={'class': 'form-control'}),
            'email': forms.EmailInput(attrs={'class': 'form-control'}),
            'address': forms.Textarea(attrs={'class': 'form-control', 'rows': 3}),
            'note': forms.Textarea(attrs={'class': 'form-control', 'rows': 2}),
        }
    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.fields['address'].required = False



# ===========================
#   HOME + SHOP PAGE
# ===========================
def product_list(request):
    category_slug = request.GET.get('category')
    search_query = request.GET.get('search')

    categories = Category.objects.all().order_by('name')

    products = Product.objects.all().order_by('-created_at')

    # Lọc theo category
    if category_slug:
        products = products.filter(category__slug=category_slug)

    # Lọc theo tìm kiếm
    if search_query:
        products = products.filter(name__icontains=search_query)

    context = {
        'categories': categories,
        'products': products[:30],
        'active_category': category_slug,
    }

    return render(request, 'store/product_list.html', context)


# ===========================
#   PRODUCT DETAIL PAGE
# ===========================
def product_detail(request, slug):
    product = get_object_or_404(Product, slug=slug)

    related = Product.objects.filter(category=product.category).exclude(id=product.id)[:4]

    return render(request, 'store/product_detail.html', {
        'product': product,
        'related': related,
    })


# ===========================
#   CART LOGIC (session-based)
# ===========================
def _get_cart(request):
    cart = request.session.get('cart', {})
    return cart


def cart_detail(request):
    cart = _get_cart(request)
    product_ids = [int(pid) for pid in cart.keys()]

    products = Product.objects.filter(id__in=product_ids)

    cart_items = []
    total = Decimal('0.00')

    for product in products:
        pid = str(product.id)
        quantity = cart[pid]['quantity']
        subtotal = product.price * quantity
        total += subtotal

        cart_items.append({
            'product': product,
            'quantity': quantity,
            'subtotal': subtotal,
        })

    return render(request, 'store/cart.html', {
        'cart_items': cart_items,
        'total': total,
    })


@require_POST
def cart_add(request, product_id):
    cart = request.session.get('cart', {})

    quantity = int(request.POST.get('quantity', 1))

    if str(product_id) in cart:
        cart[str(product_id)]['quantity'] += quantity
    else:
        cart[str(product_id)] = {'quantity': quantity}

    request.session['cart'] = cart
    request.session.modified = True

    return redirect('store:cart_detail')


@require_POST
def cart_update(request, product_id):
    cart = request.session.get('cart', {})

    if str(product_id) in cart:
        quantity = int(request.POST.get('quantity', 1))
        cart[str(product_id)]['quantity'] = quantity

    request.session['cart'] = cart
    request.session.modified = True

    return redirect('store:cart_detail')


def cart_remove(request, product_id):
    cart = request.session.get('cart', {})

    if str(product_id) in cart:
        del cart[str(product_id)]

    request.session['cart'] = cart
    request.session.modified = True

    return redirect('store:cart_detail')


# ===========================
#   CHECKOUT
# ===========================


def checkout(request):
    cart = request.session.get('cart', {})

    # Giỏ hàng trống
    if not cart:
        return redirect('store:product_list')

    if request.method == "POST":
        form = CheckoutForm(request.POST)

        if form.is_valid():
            order = form.save(commit=False)

            # Shipping + Payment
            shipping_method = request.POST.get("shipping_method", "store")
            payment_method = request.POST.get("payment_method", "cod")

            order.shipping_method = shipping_method
            order.payment_method = payment_method

            # Nếu nhận tại shop → tự động bỏ địa chỉ
            if shipping_method == "store":
                order.address = "Nhận tại shop"

            order.total = 0
            order.save()

            # Tính tổng và tạo OrderItem
            total = Decimal("0.00")
            product_ids = [int(pid) for pid in cart.keys()]
            products = Product.objects.filter(id__in=product_ids)

            for product in products:
                pid = str(product.id)
                quantity = cart[pid]["quantity"]
                price = product.price
                subtotal = price * quantity
                total += subtotal

                OrderItem.objects.create(
                    order=order,
                    product=product,
                    price=price,
                    quantity=quantity
                )

            # Phí ship
            if shipping_method == "hanoi_ship":
                total += Decimal("25000")

            order.total = total
            order.save()

            # ===========================
            #        GỬI EMAIL
            # ===========================
            try:
                subject = f"🛒 Đơn hàng mới #{order.id}"
                message = (
                    f"Bạn có đơn hàng mới #{order.id}\n\n"
                    f"Khách: {order.full_name}\n"
                    f"SĐT: {order.phone}\n"
                    f"Email: {order.email}\n"
                    f"Địa chỉ: {order.address}\n\n"
                    f"Phương thức nhận hàng: {order.shipping_method}\n"
                    f"Phương thức thanh toán: {order.payment_method}\n\n"
                    f"Tổng tiền: {order.total} VND"
                )

                send_mail(
                    subject,
                    message,
                    settings.EMAIL_HOST_USER,
                    [settings.EMAIL_HOST_USER],
                    fail_silently=False,  # RẤT QUAN TRỌNG
                )

            except Exception as e:
                print("ERROR SENDING EMAIL:", e)

            # Xóa giỏ
            request.session['cart'] = {}
            request.session.modified = True

            return redirect("store:checkout_success", order_id=order.id)

    else:
        form = CheckoutForm()

    return render(request, "store/checkout.html", {"form": form})



def checkout_success(request, order_id):
    order = get_object_or_404(Order, id=order_id)

    return render(request, 'store/checkout_success.html', {
        'order': order,
    })
