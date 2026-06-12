from django import forms
from .models import ShippingAddress


class ShippingAddressForm(forms.ModelForm):
    class Meta:
        model = ShippingAddress
        fields = [
            'full_name', 'phone', 'country', 'city',
            'postal_code', 'address_line1', 'address_line2',
            'is_default'
        ]
        widgets = {
            'full_name': forms.TextInput(attrs={'class': 'form-control', 'placeholder': 'Прізвище Ім\'я По батькові'}),
            'phone': forms.TextInput(attrs={'class': 'form-control', 'placeholder': '+380...'}),
            'city': forms.TextInput(attrs={'class': 'form-control', 'placeholder': 'Місто'}),
            'postal_code': forms.TextInput(attrs={'class': 'form-control', 'placeholder': '01001'}),
            'address_line1': forms.TextInput(
                attrs={'class': 'form-control', 'placeholder': 'Вулиця, будинок, квартира'}),
            'address_line2': forms.TextInput(attrs={'class': 'form-control', 'placeholder': 'Додаткова інформація'}),
        }

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        for field_name, field in self.fields.items():
            if field_name != 'address_line2' and field_name != 'is_default':
                field.required = True


class OrderCheckoutForm(forms.Form):
    PAYMENT_CHOICES = [
        ('cash', 'Готівкою при отриманні'),
        ('card', 'Оплата карткою онлайн'),
        ('bank', 'Банківський переказ'),
    ]

    payment_method = forms.ChoiceField(
        label='Спосіб оплати',
        choices=PAYMENT_CHOICES,
        widget=forms.RadioSelect(attrs={'class': 'form-check-input'})
    )

    notes = forms.CharField(
        label='Коментар до замовлення',
        required=False,
        widget=forms.Textarea(attrs={'class': 'form-control', 'rows': 3})
    )

    agree_terms = forms.BooleanField(
        label='Я погоджуюсь з умовами доставки та оплати',
        required=True,
        widget=forms.CheckboxInput(attrs={'class': 'form-check-input'})
    )