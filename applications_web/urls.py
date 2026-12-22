from django.urls import path
from . import views
app_name = "applications"
urlpatterns = [
    path("", views.ApplicationListView.as_view(), name="list"),
    path("create/", views.ApplicationCreateView.as_view(), name="create"),
    path("<str:application_id>/edit/", views.ApplicationUpdateView.as_view(), name="update"),
    path("<str:application_id>/", views.ApplicationDetailView.as_view(), name="detail"),
]
