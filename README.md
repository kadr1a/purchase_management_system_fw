# Система управления закупками

Индивидуальный проект по дисциплине «Технологии разработки приложений на базе фреймворков». Проект продолжает предыдущие практические работы: консольная версия и исходные JSON/SQL-данные сохранены, веб-интерфейс переведён на Django ORM (ПР9), а в ПР10 настроена административная панель и расширены возможности ORM.

## Предметная область и возможности

- каталог товаров с ценами и описаниями;
- поставщики с контактами и рейтингом;
- заявки на закупку со списком товаров и количеством;
- заказы поставщикам, связанные с заявками и поставщиками;
- карточки сущностей, поиск, фильтрация и сортировка;
- статистика по количеству сущностей, суммам заказов и ценам товаров;
- административный CRUD через Django Admin: поиск, фильтры, сортировка, редактирование в списке, inline-связи и массовая отмена заказов;
- русскоязычная админ-панель с группировкой приложений и понятными названиями полей;
- карточки товаров с уникальными латинскими slug-адресами;
- снимок цены товара в позиции заявки и вычисляемая базой данных сумма `line_total`;
- общий контекстный процессор с количеством товаров, поставщиков, заявок и заказов;
- Django Debug Toolbar для анализа SQL в режиме разработки (подключается при установленной зависимости).

## ПР11 — Django Forms

В проект добавлены формы Django для предметной области закупок:

- `ProductFilterForm`, `SupplierFilterForm`, `ApplicationFilterForm`, `OrderFilterForm` обрабатывают фильтры и поиск через GET, выполняют преобразование типов и показывают ошибки валидации;
- `ProductForm` и `SupplierForm` создают и редактируют товары и поставщиков через `ModelForm`; идентификаторы генерируются на сервере;
- `ApplicationForm` вместе с `ApplicationItemFormSet` создаёт и редактирует заявку и её товарные позиции, включая проверку количества;
- `PurchaseOrderForm` оформляет заказ на основе заявки и поставщика; итоговая сумма рассчитывается на сервере по агрегату заявки и не принимается от пользователя;
- изменение статуса заказа выполняется отдельным POST-представлением `order_cancel` с CSRF-токеном и вызовом метода модели `cancel()`;
- все изменяющие формы используют POST и `{% csrf_token %}`, а представления принимают только GET/POST или только POST для отмены;
- шаблоны показывают подписи, подсказки, ошибки отдельных полей и общие ошибки формы, используют Bootstrap;
- к модели `Product` добавлено необязательное поле `ImageField`; изображения сохраняются в `media/products/`, отображаются в карточке и на странице товара, поддерживается загрузка и замена через пользовательскую форму и Django Admin.

Медиафайлы настраиваются через `MEDIA_ROOT` и `MEDIA_URL`. В режиме разработки Django раздаёт их через `static()` из корневого `urls.py`. Для обработки изображений используется Pillow.

Основные маршруты:
- `/products/create/`, `/products/<id>/edit/`;
- `/suppliers/create/`, `/suppliers/<id>/edit/`;
- `/applications/create/`, `/applications/<id>/edit/`;
- `/orders/create/`, `/orders/<id>/cancel/` (отмена — только POST).

Новая миграция ПР11: `products_web/migrations/0003_product_image.py`.

## Стек

- Python 3.12+;
- Django 5.2;
- SQLite через Django ORM (для `GeneratedField` требуется SQLite 3.31 или новее);
- pytest, pytest-django, flake8;
- Bootstrap 5;
- Django Debug Toolbar (разработка и анализ SQL).

## Модели и связи

| Django-модель | Поля | Связи |
|---|---|---|
| `Product` (`products_web`) | строковый PK `id`, `name`, уникальный `slug`, `price`, `description` | товар используется в позициях заявок; `get_absolute_url()` строит URL по slug |
| `Supplier` (`suppliers_web`) | строковый PK `id`, `name`, `contact`, `rating` | один поставщик связан со многими заказами |
| `Application` (`applications_web`) | строковый PK `id`, `purpose`, `status` (`TextChoices`) | заявка содержит позиции товаров |
| `ApplicationItem` (`applications_web`) | `application`, `product`, `quantity`, `unit_price`, вычисляемое `line_total` | `ForeignKey` на заявку (`CASCADE`) и товар (`PROTECT`); цена фиксируется на момент добавления, сумма рассчитывается `GeneratedField` на стороне БД |
| `PurchaseOrder` (`orders_web`) | строковый PK `id`, `application`, `supplier`, `total`, `status` (`TextChoices`) | `OneToOneField` на заявку (`PROTECT`), `ForeignKey` на поставщика (`PROTECT`) |

Для связей заданы `related_name`: `Application.items`, `Product.application_items`, `Supplier.purchase_orders`, `Application.purchase_order`. Строковые первичные ключи сохраняют идентификаторы прежней системы. Для цены, рейтинга, количества и суммы добавлены ограничения целостности.

## ORM в представлениях

Представления больше не импортируют `db.repository` и не выполняют SQL-запросы. Используются:

- `all()`, `filter()`, `exclude()`, `get_object_or_404()` / `get()`, логические `Q`-условия;
- фильтры `icontains`, `istartswith`, `iexact`, числовые сравнения;
- поиск по нескольким полям и полям связанных моделей;
- `order_by()` с белыми списками разрешённых полей;
- `values()`, `annotate()`, `aggregate()`, пользовательские `ApplicationQuerySet.with_summary()` / `ApplicationManager` и `PurchaseOrderQuerySet.ordered()` / `.cancelled()`;
- `Count`, `Sum`, `Avg`, `Min`, `Max`;
- `select_related()` и `prefetch_related()`;
- `Paginator` с сохранением GET-параметров в навигации.

SQLite по умолчанию не выполняет Unicode case-folding для кириллицы в `LIKE`. В `orm_utils.py` добавлена небольшая совместимая функция поиска: ORM `icontains` дополняется поиском Python `casefold()`, поэтому поиск на русском не зависит от регистра. Параметры сортировки ограничены белым списком; некорректные значения фильтров не приводят к падению страницы.

## Страницы

| URL | Назначение |
|---|---|
| `/` | главная страница и сводные показатели |
| `/products/` | каталог, поиск, фильтр по минимальной цене, сортировка, пагинация |
| `/products/<id>/` | совместимый маршрут карточки товара по ID |
| `/products/slug/<slug>/` | карточка товара по уникальному латинскому slug |
| `/suppliers/` | поставщики, поиск и фильтр по рейтингу |
| `/suppliers/<id>/` | карточка поставщика |
| `/applications/` | заявки, поиск, фильтр по статусу, исключение статуса, сортировка, пагинация |
| `/applications/<id>/` | заявка и её товарные позиции |
| `/orders/` | заказы, поиск по заказу/заявке/поставщику, фильтр по статусу, пагинация |
| `/orders/<id>/` | карточка заказа |
| `/statistics/` | агрегированная статистика |

Несуществующие объекты возвращают 404. Невалидные параметры поиска/фильтрации обрабатываются без аварийного завершения.

## Структура проекта

- `procurement/` — настройки и корневые URL Django;
- `homepage/` — главная страница и статистика;
- `products_web/`, `suppliers_web/`, `applications_web/`, `orders_web/` — модели, миграции, представления, маршруты и шаблоны разделов;
- `templates/` — базовый шаблон, навигация и 404;
- `db/` — исходные SQL-модули ПР7 и скрипты инспекции/переноса данных;
- `models/`, `storage.py`, `main.py` — предметные классы и консольная версия предыдущих работ;
- `data/` — исходные JSON и SQLite ПР7;
- `sql/` — исходная SQL-схема и запросы ПР7;
- `tests/` — тесты предметной области и Django ORM.

## Административная панель

Откройте `/admin/` и войдите под суперпользователем. Модели `Product`, `Supplier`, `Application` и `PurchaseOrder` зарегистрированы в админке. Для заявок настроено inline-редактирование позиций; в карточках поставщиков отображаются связанные заказы, а в карточках товаров — позиции заявок. Списки содержат столбцы, поиск, фильтры, сортировку и постраничный вывод. В списке заказов доступно массовое действие отмены оформленных заказов.

Создать администратора (один раз):

```bash
python manage.py createsuperuser
```

## Установка и запуск

Из корня проекта:

```bash
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
python manage.py check
python manage.py migrate
```

### Перенос данных ПР7

Перед переносом можно посмотреть структуру и количество записей исходной SQLite:

```bash
python db/inspect_source_db.py
```

Перенос из `data/procurement.sqlite3` в новую БД Django (`db.sqlite3`):

```bash
python db/import_sqlite_to_orm.py
```

Исходная база ПР7 не изменяется. Перенос выполняется в транзакции, использует `update_or_create()` по прежним ID и допускает повторный запуск. Альтернативный импорт из исходных JSON-файлов:

```bash
python db/import_json_to_orm.py
```

Проверка данных:

```bash
python manage.py shell
```

```python
from products_web.models import Product
from suppliers_web.models import Supplier
from applications_web.models import Application, ApplicationItem
from orders_web.models import PurchaseOrder

print(Product.objects.count(), Supplier.objects.count())
print(Application.objects.count(), ApplicationItem.objects.count())
print(PurchaseOrder.objects.count())
```

Запуск сервера:

```bash
python manage.py runserver
```

Откройте `http://127.0.0.1:8000/`. Для CRUD откройте `/admin/` и войдите под созданным суперпользователем (`python manage.py createsuperuser`).

## Дополнительные возможности PR10

- `ApplicationItem.unit_price` хранит цену товара на момент включения в заявку; изменение текущей цены товара не меняет уже сформированную заявку.
- Статусы заявок и заказов заданы через `TextChoices`, а повторно используемые выборки вынесены в пользовательские `QuerySet` и менеджеры.
- `ApplicationItem.line_total` — `GeneratedField`, вычисляемый SQLite как произведение `unit_price` на `quantity`.
- `Product.slug` создаётся автоматически с транслитерацией русских названий, уникализируется суффиксом и используется в `get_absolute_url()`. Старый URL по ID сохранён для совместимости.
- `homepage.context_processors.procurement_context` передаёт общие счётчики в навигацию.
- Django Debug Toolbar добавляется в `INSTALLED_APPS`, middleware и URL только если пакет установлен и включён `DEBUG`. Зависимость включена в `requirements.txt`; после `pip install -r requirements.txt` панель доступна по `/__debug__/` на локальном адресе.

## Проверки

```bash
python manage.py check
python manage.py makemigrations --check --dry-run
python manage.py showmigrations
pytest -v
flake8 . --extend-exclude=venv,.venv
```

Тесты покрывают связи и обратные связи, поиск, фильтрацию, агрегаты, карточки, 404, отмену заказа, админ-регистрацию, slug, контекстный процессор и вычисляемую сумму позиции заявки.

## Важные замечания

- Миграции находятся в `*/migrations/` и должны храниться в Git.
- `db.sqlite3` — локальная ORM-база, не добавлять её в Git.
- `data/procurement.sqlite3`, SQL-схема и JSON сохранены как исходные данные предыдущих практических работ.
- Старые `db/database.py` и `db/repository.py` оставлены для демонстрации ПР7; веб-представления их больше не используют.
- Консольное приложение и доменные классы не удалены.

## Git

Коммит этой практической работы: `PR10: настройка Django Admin и расширение ORM`.

```bash
git status
git diff
git add .
git commit -m "PR10: настройка Django Admin и расширение ORM"
git push
```


## ПР13 — классовые представления Django (добавлено)

- Главная страница переведена на `HomePageView(TemplateView)`.
- Заявки: `ApplicationListView(ListView)` с пагинацией, фильтрацией и сортировкой; `ApplicationDetailView(DetailView)`; `ApplicationCreateView(CreateView)` и `ApplicationUpdateView(UpdateView)` с сохранением `ApplicationForm` и `ApplicationItemFormSet`.
- Заказы: `OrderListView(ListView)` с пагинацией и фильтрацией; `OrderDetailView(DetailView)`; `OrderCreateView(CreateView)`.
- Повторяемое формирование заголовка и контекста вынесено в `common_mixins.DataMixin`.
- Ссылки пагинации в шаблонах сохраняют GET-параметры, кроме `page`.

## ПР14 — пользователи и разграничение доступа (добавлено)

- Добавлено приложение `users` и пользовательская модель `User(AbstractUser)` с полем `display_name`; `AUTH_USER_MODEL = "users.User"`.
- Регистрация, вход, выход (POST), просмотр и редактирование собственного профиля.
- Логин не входит в форму профиля и не редактируется.
- Смена и восстановление пароля используют стандартные представления Django.
- Письма восстановления пароля сохраняются файловым бэкендом в `sent_emails/`.
- Автор заявки хранится в `Application.owner`; владельцем заявки при создании становится текущий пользователь на сервере.
- Список, просмотр и редактирование заявок ограничены владельцем. Пользователь с разрешением `applications_web.manage_all_applications` может просматривать заявки всех пользователей.
- Заказ наследует владельца через связанную заявку; просмотр и отмена заказа также проверяют владельца на сервере.
- Команда `python manage.py setup_procurement_groups` создаёт группу «Менеджеры закупок» и назначает ей разрешения просмотра, создания, изменения и специальное `manage_all_applications`. Добавьте существующего тестового пользователя командой `python manage.py setup_procurement_groups --username ЛОГИН` либо через `/admin/`.
- Добавлены пользовательские страницы 403, 404, 500 и CSRF 403.

### Важное о данных предыдущей версии

Миграция `applications_web.0004_application_owner` добавляет nullable-связь владельца, поэтому существующие заявки не удаляются и миграция не требует заранее созданного пользователя. Старые заявки останутся без владельца; назначьте их пользователю через административную панель или Django shell. Новые заявки автоматически получают владельца.

### Запуск после обновления

```bash
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
python manage.py migrate
python manage.py createsuperuser
python manage.py setup_procurement_groups
python manage.py check
pytest -v
python manage.py runserver
```

Откройте `http://127.0.0.1:8000/`. Регистрация: `/users/register/`, вход: `/users/login/`, профиль: `/users/profile/`, административная панель: `/admin/`. Восстановление пароля: `/users/password/reset/`; локальные письма появляются в `sent_emails/`.

Для защиты приватных разделов теперь необходимо войти в систему. Каталог товаров, поставщики и статистика остаются доступными без входа.
\nПодробная инструкция по объединению ZIP-архивов, запуску на macOS и демонстрации доступа находится в `ИНСТРУКЦИЯ_MAC.md`. Сводная проверка каждого пункта чек-листов — в `CHECKLIST_PR13_PR14.md`.\n