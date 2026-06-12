from django.shortcuts import render
from .models import Product

def product_list(request):
    """Вивід всіх доступних товарів на головну сторінку"""
    products = Product.objects.filter(is_available=True)
    return render(request, 'shop/product_list.html', {'products': products})