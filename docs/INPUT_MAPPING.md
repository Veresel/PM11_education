# Карта источников — вариант 19 «Магазин ремней»

Исходники: `data/variant-19`. Файлы не пересохранялись в Excel. `source_row=2` — первая запись после заголовка CSV.

## products.csv
Строк данных: 5. Промежуточная таблица: `stg_products`. Назначение: `category`, `subcategory`, `manufacturer`, `product`.

| Заголовок CSV | Поле | Пример |
| --- | --- | --- |
| category | category | Ремни |
| subcategory | subcategory | Основной ассортимент |
| image_path | image_path | (пусто) |
| name | name | Ремень кожаный |
| manufacturer | manufacturer | Учебная фабрика |
| description | description | Водостойкий материал, модель для ежедневного использования. |
| composition | composition | Текстиль и полимер |
| price | price | 119 |

## sizes.csv
Строк данных: 2. `stg_sizes` → `size`.

| Заголовок CSV | Поле | Значения набора |
| --- | --- | --- |
| label | label | 100 см; 90 см |

## stock.csv
Строк данных: 10. `stg_stock` → `stock_item`. Ключ позиции: модель + производитель + маркировка.

| Заголовок CSV | Поле |
| --- | --- |
| name | name |
| manufacturer | manufacturer |
| size | size |
| available | available |

Сумма `available` = 19 (включая нулевой остаток «Ремень кожаный — резервная модель», 100 см).

## users.csv
Строк данных: 2. `stg_users` → `app_role`, `customer`.

| Заголовок CSV | Поле |
| --- | --- |
| last_name | last_name |
| first_name | first_name |
| patronymic | patronymic |
| login | login |
| role | role |

Клиенты: Иванов Иван Иванович (`client`), Петрова Анна Сергеевна (`buyer`). Роль: «Клиент».

## orders.csv
Строк данных: 1. `stg_orders` → `sales_order`, `order_line`.

| Заголовок CSV | Поле |
| --- | --- |
| order_id | order_id |
| ordered_at | ordered_at |
| full_name | full_name |
| category | category |
| name | name |
| manufacturer | manufacturer |
| size | size |
| quantity | quantity |
| unit_price | unit_price |

Одна исходная строка: заказ 1 от 2026-09-01 10:00:00, клиент Иванов Иван Иванович, «Ремень кожаный» / Учебная фабрика / 90 см, quantity=1, unit_price=119. Историческая сумма `1 * 119 = 119` совпадает с `context.json`.

## Контроль
5 моделей, 2 маркировки, 10 размерных позиций, 2 клиента, 1 заказ / 1 строка. Остатки 19. История 119.00. Текущая цена `product.price` не подменяет `order_line.unit_price`.

Справочники получаются из уникальных значений CSV. ФИО заказа сопоставляется ровно с одним клиентом. Неизвестная связь останавливает перенос; строка не удаляется, внешние ключи не отключаются.
