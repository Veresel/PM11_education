# Словарь полей — Магазин ремней (вариант 19)

PK — первичный ключ; FK — внешний ключ. Полные типы и ограничения — в `sql/01_schema.sql`.

Текущая цена модели хранится в `product.price`. Цена совершённой покупки хранится в `order_line.unit_price` и не обновляется вместе с прайсом.

## category — Категория ассортимента ремней
`category_id` — PK; `name` — уникальное непустое название (в наборе: «Ремни»).

## subcategory — Подкатегория
`subcategory_id` — PK; `category_id` — FK на category, ON DELETE RESTRICT; `name` — название. Пара `(category_id, name)` уникальна. В наборе: «Основной ассортимент».

## manufacturer — Производитель
`manufacturer_id` — PK; `name` — уникальное название. В наборе: «Учебная фабрика». Производитель вынесен в справочник (3НФ), а не повторяется текстом в каждой модели.

## size — Маркировка длины ремня
`size_id` — PK; `label` — уникальная строковая маркировка. В наборе: «90 см», «100 см».

## product — Модель ремня
`product_id` — PK; `subcategory_id` и `manufacturer_id` — FK, ON DELETE RESTRICT. `name` — модель; `image_path` — относительный путь (в CSV пустая строка); `description` — описание; `composition` — состав; `price` — текущая положительная цена DECIMAL(12,2). Пара `(name, manufacturer_id)` уникальна.

## stock_item — Размерная позиция
`item_id` — PK; `product_id` и `size_id` — FK, ON DELETE RESTRICT; `available` — целый неотрицательный остаток. Пара `(product_id, size_id)` уникальна: у одной пары модель–маркировка один остаток.

## app_role — Роль клиента исходной системы
`role_id` — PK; `name` — уникальное название роли. Не является учётной записью СУБД. В наборе: «Клиент».

## customer — Клиент
`customer_id` — PK; `login` — уникальный логин; `last_name`, `first_name`; `patronymic` — отчество или пустая строка; `role_id` — FK, ON DELETE RESTRICT.

## sales_order — Исторический заказ
`order_id` — PK, номер из источника; `customer_id` — FK, ON DELETE RESTRICT; `ordered_at` — дата и время. Общая сумма не хранится, а вычисляется из строк.

## order_line — Историческая строка заказа
Составной PK `(order_id, item_id)` — оба FK. `quantity` — положительное целое; `unit_price` — положительная цена покупки DECIMAL(12,2). ON DELETE CASCADE только от заголовка к строкам; остатки автоматически не возвращаются.

## Промежуточный слой и журнал
Пять `stg_`-таблиц повторяют поля CSV как TEXT. `source_file` — имя источника; `source_row` — номер исходной записи с учётом заголовка, начинается с 2. `import_issue`: `source_file`, `source_row`, `issue_code`, `reason`, `disposition`, `old_value`, `new_value`.

## Правила удаления
RESTRICT сохраняет используемые справочники, модели, позиции и клиентов. CASCADE действует только от `sales_order` к `order_line`.
