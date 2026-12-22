"""Проверки шаблонного веб-интерфейса Django."""
import pytest
from django.test import Client, override_settings
from django.urls import reverse

from decimal import Decimal

from products_web.models import Product
from suppliers_web.models import Supplier
from users.models import User


@pytest.fixture(autouse=True)
def seed_catalog():
    Product.objects.get_or_create(
        pk="P001",
        defaults={
            "name": "Монитор 24 дюйма",
            "price": Decimal("12500.00"),
            "description": "IPS, Full HD",
        },
    )
    Product.objects.get_or_create(
        pk="P002",
        defaults={
            "name": "Клавиатура",
            "price": Decimal("2800.00"),
            "description": "Механическая",
        },
    )
    Product.objects.get_or_create(
        pk="P003",
        defaults={
            "name": "Мышь",
            "price": Decimal("1500.00"),
            "description": "Оптическая",
        },
    )
    Supplier.objects.get_or_create(
        pk="S001",
        defaults={
            "name": "ТехноСнаб",
            "contact": "sales@example.com",
            "rating": 5,
        },
    )


pytestmark = pytest.mark.django_db


def test_main_page_uses_base_template_and_navigation():
    response = Client().get(reverse("homepage:index"))
    html = response.content.decode()
    assert response.status_code == 200
    assert "Система управления закупками" in html
    assert "Товары" in html
    assert "Поставщики" in html
    assert "/static/homepage/css/style.css" in html


@pytest.mark.parametrize(
    "route_name, heading",
    [
        ("products:list", "Товары"),
        ("suppliers:list", "Поставщики"),
        ("applications:list", "Заявки на закупку"),
        ("orders:list", "Заказы поставщикам"),
        ("homepage:statistics", "Статистика закупок"),
    ],
)
def test_section_pages_render(route_name, heading):
    client = Client()
    if route_name in {"applications:list", "orders:list"}:
        user = User.objects.create_user(username="viewer", password="StrongPass123!")
        client.force_login(user)
    response = client.get(reverse(route_name))
    assert response.status_code == 200
    assert heading in response.content.decode()


@pytest.mark.parametrize(
    "url",
    [
        "/products/UNKNOWN/",
        "/suppliers/UNKNOWN/",
        "/applications/UNKNOWN/",
        "/orders/UNKNOWN/",
    ],
)
def test_missing_entities_return_404(url):
    client = Client()
    if url.startswith(("/applications/", "/orders/")):
        user = User.objects.create_user(username="viewer404", password="StrongPass123!")
        client.force_login(user)
    response = client.get(url)
    assert response.status_code == 404
    assert "не найден" in response.content.decode().lower()


@override_settings(DEBUG=False)
def test_custom_404_page():
    response = Client().get("/this-page-does-not-exist/")
    assert response.status_code == 404
    assert "Страница не найдена" in response.content.decode()
    assert "На главную" in response.content.decode()


def test_product_price_filter_uses_query_parameter():
    """Страница каталога принимает минимальную цену через GET-параметр."""
    response = Client().get(reverse("products:list"), {"min_price": "3000"})
    assert response.status_code == 200
    html = response.content.decode()
    assert "Монитор 24 дюйма" in html
    assert "Мышь" not in html
