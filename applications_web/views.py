"""Классовые представления заявок, фильтрация и управление составом."""
from django.contrib.auth.mixins import LoginRequiredMixin
from django.db.models import F
from django.http import HttpResponseRedirect
from django.urls import reverse
from django.views.generic import ListView, DetailView, CreateView, UpdateView
from common_mixins import DataMixin
from .forms import ApplicationFilterForm, ApplicationForm, ApplicationItemFormSet
from .models import Application, ApplicationItem
from orm_utils import casefold_search


class ApplicationListView(LoginRequiredMixin, DataMixin, ListView):
    model = Application
    template_name = "applications/application_list.html"
    context_object_name = "applications"
    paginate_by = 5
    title_page = "Заявки на закупку"

    def get_queryset(self):
        items = Application.objects.all().prefetch_related("items__product")
        if not self.request.user.has_perm("applications_web.manage_all_applications"):
            items = items.filter(owner=self.request.user)
        self.filter_form = ApplicationFilterForm(self.request.GET or None)
        sort = "id"
        if self.filter_form.is_valid():
            data = self.filter_form.cleaned_data
            if data.get("q"):
                items = casefold_search(items, data["q"], ["id", "purpose"])
            if data.get("status"):
                items = items.filter(status=data["status"])
            if data.get("exclude_status"):
                items = items.exclude(status=data["exclude_status"])
            sort = data.get("sort") or "id"
        ordering = {"id": "id", "purpose": "purpose", "status": "status"}.get(sort, "id")
        return items.with_summary().order_by(ordering, "id")

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        context["filter_form"] = getattr(
            self, "filter_form", ApplicationFilterForm(self.request.GET or None)
        )
        context["demo_message"] = "доп контекст"
        return context


class ApplicationDetailView(LoginRequiredMixin, DataMixin, DetailView):
    model = Application
    template_name = "applications/application_detail.html"
    context_object_name = "application"
    pk_url_kwarg = "application_id"

    def get_queryset(self):
        qs = Application.objects.all()
        if not self.request.user.has_perm("applications_web.manage_all_applications"):
            qs = qs.filter(owner=self.request.user)
        return qs

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        context["items"] = ApplicationItem.objects.filter(application=self.object).annotate(
            name=F("product__name"), price=F("unit_price")
        ).values("id", "name", "price", "quantity", "line_total").order_by("name")
        return context


class ApplicationCreateView(LoginRequiredMixin, DataMixin, CreateView):
    model = Application
    form_class = ApplicationForm
    template_name = "applications/application_form.html"
    title_page = "Создание заявки"

    def get_formset(self, instance=None):
        return ApplicationItemFormSet(self.request.POST or None, instance=instance)

    def get(self, request, *args, **kwargs):
        self.object = None
        return self.render_to_response(self.get_context_data(
            form=self.get_form(), formset=self.get_formset(), is_create=True))

    def post(self, request, *args, **kwargs):
        self.object = None
        form, formset = self.get_form(), self.get_formset()
        if form.is_valid() and formset.is_valid():
            return self.forms_valid(form, formset)
        return self.render_to_response(self.get_context_data(
            form=form, formset=formset, is_create=True))

    def forms_valid(self, form, formset):
        self.object = form.save(commit=False)
        self.object.owner = self.request.user
        self.object.save()
        formset.instance = self.object
        formset.save()
        return HttpResponseRedirect(self.get_success_url())

    def get_success_url(self):
        return reverse("applications:detail", kwargs={"application_id": self.object.pk})


class ApplicationUpdateView(LoginRequiredMixin, DataMixin, UpdateView):
    model = Application
    form_class = ApplicationForm
    template_name = "applications/application_form.html"
    pk_url_kwarg = "application_id"
    title_page = "Редактирование заявки"

    def get_queryset(self):
        qs = Application.objects.all()
        if not self.request.user.has_perm("applications_web.manage_all_applications"):
            qs = qs.filter(owner=self.request.user)
        return qs

    def get_formset(self):
        return ApplicationItemFormSet(self.request.POST or None, instance=self.object)

    def get(self, request, *args, **kwargs):
        self.object = self.get_object()
        return self.render_to_response(self.get_context_data(
            form=self.get_form(), formset=self.get_formset()))

    def post(self, request, *args, **kwargs):
        self.object = self.get_object()
        form, formset = self.get_form(), self.get_formset()
        if form.is_valid() and formset.is_valid():
            form.save()
            formset.save()
            return HttpResponseRedirect(self.get_success_url())
        return self.render_to_response(self.get_context_data(form=form, formset=formset))

    def get_success_url(self):
        return reverse("applications:detail", kwargs={"application_id": self.object.pk})
