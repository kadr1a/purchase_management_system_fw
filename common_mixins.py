from django.core.paginator import Paginator


class DataMixin:
    """Общие настройки заголовков, пагинации и дополнительного контекста."""
    title_page = "Система управления закупками"
    paginate_by = 5
    allow_empty = True

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        context.setdefault("title", self.title_page)
        context.setdefault("page_title", self.title_page)
        return context
