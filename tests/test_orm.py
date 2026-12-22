1
2
3
4
5
6
7
8
9
10
11
12
13
14
15
16
17
18
19
20
21
22
23
24
25
26
27
28
29
30
31
32
33
34
35
36
37
38
39
40
"""Интеграционные проверки моделей, связей и ORM-представлений."""
from decimal import Decimal

import pytest
from django.test import Client
from django.urls import reverse

from products_web.models import Product
from suppliers_web.models import Supplier
from applications_web.models import Application, ApplicationItem
from orders_web.models import PurchaseOrder

pytestmark = pytest.mark.django_db


@pytest.fixture
def sample_data(django_user_model):
    user = django_user_model.objects.create_user(
        username="orm_test_user",
        password="test-password",
    )

    product = Product.objects.create(
        id="T001",
        name="Тестовый монитор",
        price=Decimal("1200.00"),
        description="Экран для офиса",
    )
    supplier = Supplier.objects.create(
        id="S900",
        name="Тестовый поставщик",
        contact="test@example.com",
        rating=5,
    )
    application = Application.objects.create(
        id="A900",
        purpose="Оборудование кабинета",
        status=Application.Status.APPROVED,
        owner=user,
    )