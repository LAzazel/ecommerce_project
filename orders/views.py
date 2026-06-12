from django.shortcuts import render, redirect, get_object_or_404
from django.contrib.auth.decorators import login_required
from django.contrib import messages
from django.db import transaction
from django.core.mail import send_mail
from django.template.loader import render_to_string
from django.conf import settings

from cart.cart import get_cart
from .models import Order, OrderItem, ShippingAddress, OrderStatusHistory
from .forms import ShippingAddressForm, OrderCheckoutForm


@login_required
def checkout(request):
    cart = get_cart(request)

    if len(cart) == 0:
        messages.warning(request, 'Ваш кошик порожній')
        return redirect('shop:product_list')  # Замените на ваш актуальный URL

    addresses = ShippingAddress.objects.filter(user=request.user)

    if request.method == 'POST':
        if 'select_address' in request.POST:
            address_id = request.POST.get('address_id')
            request.session['shipping_address_id'] = address_id
            return redirect('orders:checkout_confirm')  # Замените на ваш актуальный URL

        elif 'add_new_address' in request.POST:
            form = ShippingAddressForm(request.POST)
            if form.is_valid():
                address = form.save(commit=False)
                address.user = request.user
                address.save()

                request.session['shipping_address_id'] = address.id
                messages.success(request, 'Адресу додано успішно')
                return redirect('orders:checkout_confirm')  # Замените на ваш актуальный URL
    else:
        form = ShippingAddressForm()

    return render(request, 'orders/checkout.html', {
        'cart': cart,
        'addresses': addresses,
        'form': form,
    })


@login_required
def checkout_confirm(request):
    cart = get_cart(request)

    address_id = request.session.get('shipping_address_id')
    if not address_id:
        messages.warning(request, 'Будь ласка, оберіть адресу доставки')
        return redirect('orders:checkout')

    address = get_object_or_404(ShippingAddress, id=address_id, user=request.user)

    if request.method == 'POST':
        form = OrderCheckoutForm(request.POST)
        if form.is_valid():
            order = create_order(
                request=request,
                cart=cart,
                address=address,
                payment_method=form.cleaned_data['payment_method'],
                notes=form.cleaned_data['notes']
            )

            if order:
                send_order_confirmation_email(order)
                cart.clear()
                if 'shipping_address_id' in request.session:
                    del request.session['shipping_address_id']

                messages.success(request, f'Замовлення #{order.order_number} успішно створено!')
                return redirect('orders:order_success', order_number=order.order_number)
            else:
                messages.error(request, 'Помилка створення замовлення')
    else:
        form = OrderCheckoutForm()

    return render(request, 'orders/checkout_confirm.html', {
        'cart': cart,
        'address': address,
        'form': form,
    })


@transaction.atomic
def create_order(request, cart, address, payment_method, notes):
    try:
        order = Order.objects.create(
            user=request.user,
            shipping_full_name=address.full_name,
            shipping_phone=address.phone,
            shipping_country=address.country,
            shipping_city=address.city,
            shipping_postal_code=address.postal_code,
            shipping_address_line1=address.address_line1,
            shipping_address_line2=address.address_line2,
            total_amount=cart.get_total_price(),
            notes=notes
        )

        for item in cart:
            product = item['product']

            OrderItem.objects.create(
                order=order,
                product=product,
                product_name=product.name,
                price=product.price,  # Измените price на item['price'] если price динамический
                quantity=item['quantity']
            )

        OrderStatusHistory.objects.create(
            order=order,
            status='pending',
            note=f'Замовлення створено. Спосіб оплати: {payment_method}',
            created_by=request.user
        )

        return order

    except Exception as e:
        messages.error(request, f'Помилка: {str(e)}')
        return None


def send_order_confirmation_email(order):
    subject = f'Підтвердження замовлення #{order.order_number}'

    html_message = render_to_string('orders/emails/order_confirmation.html', {'order': order})

    plain_message = f"""
    Дякуємо за замовлення!
    Номер: {order.order_number}
    Сума: {order.total_amount} грн
    """

    send_mail(
        subject=subject,
        message=plain_message,
        from_email=settings.DEFAULT_FROM_EMAIL,
        recipient_list=[order.user.email],
        html_message=html_message,
        fail_silently=True,
    )


@login_required
def order_success(request, order_number):
    order = get_object_or_404(Order, order_number=order_number, user=request.user)
    return render(request, 'orders/order_success.html', {'order': order})


@login_required
def order_list(request):
    """Список замовлень користувача"""
    orders = Order.objects.filter(
        user=request.user
    ).prefetch_related('items__product').order_by('-created_at')

    return render(request, 'orders/order_list.html', {
        'orders': orders
    })


@login_required
def order_detail(request, order_number):
    """Деталі замовлення"""
    order = get_object_or_404(
        Order.objects.select_related('user').prefetch_related(
            'items__product',
            'status_history'
        ),
        order_number=order_number,
        user=request.user
    )

    return render(request, 'orders/order_detail.html', {
        'order': order
    })