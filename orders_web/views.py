"""Классовые представления заказов с проверкой владельца заявки."""
from django.contrib.auth.mixins import LoginRequiredMixin
from django.db.models import F
from django.http import HttpResponseRedirect
from django.shortcuts import get_object_or_404
from django.urls import reverse
from django.views import View
from django.views.generic import ListView, DetailView, CreateView
from common_mixins import DataMixin
from applications_web.models import Application
from .forms import OrderFilterForm, PurchaseOrderForm
from .models import PurchaseOrder
from orm_utils import casefold_search


class OrderListView(LoginRequiredMixin, DataMixin, ListView):
    model = PurchaseOrder
    template_name = "orders/order_list.html"
    context_object_name = "orders"
    paginate_by = 5
    title_page = "Заказы поставщикам"

    def get_queryset(self):
        items = PurchaseOrder.objects.select_related("application", "supplier")
        if not self.request.user.has_perm("applications_web.manage_all_applications"):
            items = items.filter(application__owner=self.request.user)
        self.filter_form = OrderFilterForm(self.request.GET or None)
        sort = "id"
        if self.filter_form.is_valid():
            data = self.filter_form.cleaned_data
            if data.get("q"):
                items = casefold_search(
                    items, data["q"], ["id", "application__purpose", "supplier__name"]
                )
            if data.get("status"):
                items = items.filter(status=data["status"])
            sort = data.get("sort") or "id"
        sort_fields = {
            "id": "id", "total": "total", "supplier": "supplier__name",
            "application": "application__purpose",
        }
        return items.annotate(
            purpose=F("application__purpose"), supplier_name=F("supplier__name")
        ).order_by(sort_fields.get(sort, "id"), "id")

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        context["filter_form"] = getattr(
            self, "filter_form", OrderFilterForm(self.request.GET or None)
        )
        return context


class OrderDetailView(LoginRequiredMixin, DataMixin, DetailView):
    model = PurchaseOrder
    template_name = "orders/order_detail.html"
    context_object_name = "order"
    pk_url_kwarg = "order_id"

    def get_queryset(self):
        qs = PurchaseOrder.objects.select_related("application", "supplier")
        if not self.request.user.has_perm("applications_web.manage_all_applications"):
            qs = qs.filter(application__owner=self.request.user)
        return qs

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        order = self.object
        order.application_id_display = order.application_id
        order.purpose = order.application.purpose
        order.supplier_name = order.supplier.name
        order.contact = order.supplier.contact
        return context


class OrderCreateView(LoginRequiredMixin, DataMixin, CreateView):
    model = PurchaseOrder
    form_class = PurchaseOrderForm
    template_name = "orders/order_form.html"
    title_page = "Оформление заказа"

    def get_form(self, form_class=None):
        form = super().get_form(form_class)
        if not self.request.user.has_perm("applications_web.manage_all_applications"):
            form.fields["application"].queryset = Application.objects.filter(
                owner=self.request.user, purchase_order__isnull=True
            )
        return form

    def form_valid(self, form):
        self.object = form.save(commit=False)
        if (
            not self.request.user.has_perm("applications_web.manage_all_applications")
            and self.object.application.owner_id != self.request.user.pk
        ):
            form.add_error("application", "Можно оформить заказ только по собственной заявке.")
            return self.form_invalid(form)
        summary = Application.objects.with_summary().get(pk=self.object.application_id)
        self.object.total = summary.application_total
        return super().form_valid(form)

    def get_success_url(self):
        return reverse("orders:detail", kwargs={"order_id": self.object.pk})


class OrderCancelView(LoginRequiredMixin, View):
    http_method_names = ["post", "options"]

    def post(self, request, order_id):
        orders = PurchaseOrder.objects.ordered()
        if not request.user.has_perm("applications_web.manage_all_applications"):
            orders = orders.filter(application__owner=request.user)
        order = get_object_or_404(orders, pk=order_id)
        order.cancel()
        return HttpResponseRedirect(reverse("orders:detail", kwargs={"order_id": order.pk}))
