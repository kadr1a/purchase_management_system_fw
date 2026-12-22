from django.urls import path
from . import views
app_name = "orders"
urlpatterns = [
    path("", views.OrderListView.as_view(), name="list"),
    path("create/", views.OrderCreateView.as_view(), name="create"),
    path("<str:order_id>/cancel/", views.OrderCancelView.as_view(), name="cancel"),
    path("<str:order_id>/", views.OrderDetailView.as_view(), name="detail"),
]
