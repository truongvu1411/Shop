from django.urls import path
from . import views

app_name = 'store'

urlpatterns = [
    # TRANG CHÍNH (Home + Shop)
    path('', views.product_list, name='product_list'),

    # CHI TIẾT SẢN PHẨM
    path('product/<slug:slug>/', views.product_detail, name='product_detail'),

    # CART
    path('cart/', views.cart_detail, name='cart_detail'),
    path('cart/add/<int:product_id>/', views.cart_add, name='cart_add'),
    path('cart/update/<int:product_id>/', views.cart_update, name='cart_update'),
    path('cart/remove/<int:product_id>/', views.cart_remove, name='cart_remove'),

    # CHECKOUT
    path('checkout/', views.checkout, name='checkout'),
    path('checkout/success/<int:order_id>/', views.checkout_success, name='checkout_success'),
]
