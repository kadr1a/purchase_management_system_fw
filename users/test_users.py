import pytest
from django.urls import reverse
from django.contrib.auth import get_user_model

pytestmark = pytest.mark.django_db
User = get_user_model()


def test_registration_and_profile_owner():
    from django.test import Client
    client = Client()
    response = client.post(reverse("users:register"), {
        "username": "newuser", "display_name": "Новый пользователь",
        "email": "new@example.com", "password1": "SafePass123!", "password2": "SafePass123!",
    })
    assert response.status_code == 302
    user = User.objects.get(username="newuser")
    assert user.display_name == "Новый пользователь"
    assert client.get(reverse("users:profile")).status_code == 200
    assert client.get(reverse("users:profile_edit")).status_code == 200


def test_application_is_private_to_its_owner():
    from django.test import Client
    from applications_web.models import Application
    owner = User.objects.create_user(username="owner", password="SafePass123!")
    other = User.objects.create_user(username="other", password="SafePass123!")
    application = Application.objects.create(
        id="PRIVATE-1", purpose="Секретная закупка", owner=owner
    )
    client = Client()
    client.force_login(other)
    assert client.get(reverse("applications:detail", args=[application.pk])).status_code == 404
    assert client.get(reverse("applications:update", args=[application.pk])).status_code == 404


def test_order_is_private_to_application_owner():
    from django.test import Client
    from django.urls import reverse
    from applications_web.models import Application
    from products_web.models import Product
    from suppliers_web.models import Supplier
    from applications_web.models import ApplicationItem
    from orders_web.models import PurchaseOrder
    from decimal import Decimal

    owner = User.objects.create_user(username="order-owner", password="SafePass123!")
    stranger = User.objects.create_user(username="order-stranger", password="SafePass123!")
    product = Product.objects.create(id="PRIV-P", name="Защищённый товар", price=Decimal("10"))
    supplier = Supplier.objects.create(id="PRIV-S", name="Поставщик", rating=5)
    application = Application.objects.create(
        id="PRIV-A", purpose="Закупка владельца", owner=owner
    )
    ApplicationItem.objects.create(application=application, product=product, quantity=1)
    order = PurchaseOrder.objects.create(
        id="PRIV-O", application=application, supplier=supplier, total=Decimal("10")
    )

    client = Client()
    client.force_login(stranger)
    assert client.get(reverse("orders:detail", args=[order.pk])).status_code == 404
    assert client.post(reverse("orders:cancel", args=[order.pk])).status_code == 404
    order.refresh_from_db()
    assert order.status == PurchaseOrder.Status.ORDERED


def test_setup_group_command_assigns_permissions_and_user():
    from django.core.management import call_command
    from django.contrib.auth.models import Group
    user = User.objects.create_user(username="manager", password="SafePass123!")
    call_command("setup_procurement_groups", username="manager")
    group = Group.objects.get(name="Менеджеры закупок")
    assert user.groups.filter(pk=group.pk).exists()
    user.refresh_from_db()
    assert user.has_perm("applications_web.manage_all_applications")
