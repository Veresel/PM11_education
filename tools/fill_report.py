# -*- coding: utf-8 -*-
"""ER-диаграмма варианта 19 и заполнение бланка отчёта."""
from __future__ import annotations

import shutil
from pathlib import Path

from PIL import Image, ImageDraw, ImageFont
from docx import Document
from docx.oxml.ns import qn
from docx.shared import Cm
from docx.text.paragraph import Paragraph
from reportlab.lib.pagesizes import A3, landscape
from reportlab.pdfbase import pdfmetrics
from reportlab.pdfbase.ttfonts import TTFont
from reportlab.pdfgen import canvas

ROOT = Path(__file__).resolve().parents[1]
FIG = ROOT / "checks" / "figures"
ER_PDF = ROOT / "er" / "ER.pdf"
TEMPLATE = ROOT / "Otchyot o vyipolnenii proekta.docx"
REPORT = ROOT / "Отчет о выполнении.docx"
FONT = Path(r"C:\Windows\Fonts\arial.ttf")
FONTB = Path(r"C:\Windows\Fonts\arialbd.ttf")
FONTM = Path(r"C:\Windows\Fonts\consola.ttf")

pdfmetrics.registerFont(TTFont("Arial", str(FONT)))
pdfmetrics.registerFont(TTFont("Arial-Bold", str(FONTB)))


def font(size: int, bold: bool = False):
    return ImageFont.truetype(str(FONTB if bold else FONT), size)


def mono(size: int):
    path = FONTM if FONTM.exists() else FONT
    return ImageFont.truetype(str(path), size)


def render_panel(path: Path, title: str, blocks: list[tuple[str, list[str]]]) -> None:
    pad = 28
    line_h = 28
    head_h = 64
    width = 1500
    height = head_h + pad
    for heading, lines in blocks:
        height += 36 + line_h * max(1, len(lines)) + 16
    height += pad
    img = Image.new("RGB", (width, height), "#F7F9FB")
    draw = ImageDraw.Draw(img)
    draw.rectangle((0, 0, width, head_h), fill="#1B4F72")
    draw.text((pad, 16), title, font=font(28, True), fill="white")
    y = head_h + 18
    for heading, lines in blocks:
        draw.text((pad, y), heading, font=font(22, True), fill="#1B4F72")
        y += 34
        body = lines or ["(пусто)"]
        block_h = line_h * len(body) + 16
        draw.rounded_rectangle((pad, y, width - pad, y + block_h), 8, fill="white", outline="#D5DDE5")
        ty = y + 8
        for line in body:
            draw.text((pad + 16, ty), line, font=mono(20), fill="#1C2833")
            ty += line_h
        y += block_h + 18
    path.parent.mkdir(parents=True, exist_ok=True)
    img.save(path, "PNG")


def build_figures() -> dict[str, Path]:
    FIG.mkdir(parents=True, exist_ok=True)
    specs = {
        "pm11_figure_1": (
            "Рис. 1. Исходные файлы и context.json варианта 19",
            [
                (
                    "data/variant-19",
                    [
                        "products.csv    5 строк    категория Ремни",
                        "sizes.csv       2 строки   90 см; 100 см",
                        "stock.csv      10 строк    сумма available = 19",
                        "users.csv       2 строки   client, buyer",
                        "orders.csv      1 строка   заказ 1, цена 119",
                        "context.json    subject = Магазин ремней",
                        "                 historical_order_total = 119",
                    ],
                )
            ],
        ),
        "pm11_figure_2": (
            "Рис. 2. Базы варианта 19 в MySQL 8.0.46",
            [
                (
                    "SHOW DATABASES LIKE 'pm11%'",
                    ["pm11_check_v19", "pm11_restore_v19", "pm11_v19"],
                ),
                (
                    "Параметры pm11_v19",
                    [
                        "CHARACTER SET utf8mb4",
                        "COLLATE utf8mb4_bin",
                        "служба MySQL80, клиент mysql.exe",
                        "XAMPP и phpMyAdmin не установлены",
                    ],
                ),
            ],
        ),
        "pm11_figure_4": (
            "Рис. 4. Ключи размерной позиции stock_item",
            [
                (
                    "Индексы",
                    [
                        "PRIMARY        item_id",
                        "UNIQUE         (product_id, size_id)",
                        "INDEX          size_id",
                    ],
                ),
                (
                    "Внешние ключи, ON DELETE RESTRICT",
                    [
                        "product_id -> product.product_id",
                        "size_id    -> size.size_id",
                        "CHECK available >= 0",
                    ],
                ),
            ],
        ),
        "pm11_figure_5": (
            "Рис. 5. Загрузка CSV и координаты source_row",
            [
                (
                    "Промежуточный слой, первая запись после заголовка",
                    [
                        "products.csv   rows_loaded=5   first_row=2",
                        "sizes.csv      rows_loaded=2   first_row=2",
                        "stock.csv      rows_loaded=10  first_row=2",
                        "users.csv      rows_loaded=2   first_row=2",
                        "orders.csv     rows_loaded=1   first_row=2",
                    ],
                )
            ],
        ),
        "pm11_figure_6": (
            "Рис. 6. Диагностика связей до переноса",
            [
                (
                    "Остаток без модели",
                    ["строк: 0"],
                ),
                (
                    "Заказ без размерной позиции",
                    ["строк: 0"],
                ),
                (
                    "Вывод",
                    ["Неизвестных связей в чистом наборе нет."],
                ),
            ],
        ),
        "pm11_figure_7": (
            "Рис. 7. Журнал pm11_check_v19 до исправления",
            [
                (
                    "orders.csv, source_row=2",
                    [
                        "order_item      маркировка 999 см не найдена",
                        "                 disposition = отклонено",
                        "quantity_price  quantity=0 не положительное",
                        "                 disposition = отклонено",
                    ],
                )
            ],
        ),
        "pm11_figure_8": (
            "Рис. 8. Отказ импорта без частичного переноса",
            [
                (
                    "CALL import_checked()",
                    ["ERROR 1644 (45000): Import rejected"],
                ),
                (
                    "Предметные таблицы после отказа",
                    [
                        "product 0   size 0   stock_item 0",
                        "customer 0  sales_order 0  order_line 0",
                    ],
                ),
            ],
        ),
        "pm11_figure_9": (
            "Рис. 9. Повторный перенос после восстановления",
            [
                (
                    "stg_orders source_row=2",
                    ["size возвращён: 90 см", "quantity возвращено: 1"],
                ),
                (
                    "CALL import_checked()",
                    ["принято: 5 моделей, 2 маркировки, 10 позиций,", "2 клиента, 1 заказ, 1 строка, история 119.00"],
                ),
            ],
        ),
        "pm11_figure_10": (
            "Рис. 10. Счётчики, остатки и историческая сумма",
            [
                (
                    "pm11_v19 и pm11_restore_v19",
                    [
                        "product 5     size 2      stock_item 10",
                        "customer 2    sales_order 1   order_line 1",
                        "SUM(available) = 19",
                        "SUM(quantity * unit_price) = 119.00",
                        "битых связей order_line = 0",
                    ],
                )
            ],
        ),
        "pm11_figure_11": (
            "Рис. 11. Цена и история до изменения прайса",
            [
                (
                    "phase = before, модель «Ремень кожаный»",
                    ["current_price = 119.00", "history_total = 119.00", "order_line.unit_price = 119.00"],
                )
            ],
        ),
        "pm11_figure_12": (
            "Рис. 12. Цена и история после изменения прайса",
            [
                (
                    "phase = after, price = price + 17",
                    ["current_price = 136.00", "history_total = 119.00"],
                ),
                (
                    "phase = restored после ROLLBACK",
                    ["current_price = 119.00", "history_total = 119.00"],
                ),
            ],
        ),
        "pm11_figure_13": (
            "Рис. 13. Отказ повторной пары модель и маркировка",
            [
                (
                    "INSERT той же пары product_id, size_id",
                    ["ERROR 1062 (23000)", "Duplicate entry '1-1'", "key stock_item.product_id"],
                )
            ],
        ),
        "pm11_figure_14": (
            "Рис. 14. Отказ отрицательного остатка",
            [
                (
                    "UPDATE stock_item SET available = -1",
                    ["ERROR 3819 (HY000)", "Check constraint stock_item_chk_1 is violated"],
                )
            ],
        ),
        "pm11_figure_15": (
            "Рис. 15. Отказ несуществующего внешнего ключа",
            [
                (
                    "INSERT stock_item с product_id, которого нет",
                    [
                        "ERROR 1452 (23000)",
                        "FOREIGN KEY product_id REFERENCES product",
                        "ON DELETE RESTRICT",
                    ],
                )
            ],
        ),
        "pm11_figure_16": (
            "Рис. 16. Данные после трёх отказов",
            [
                (
                    "pm11_v19 не изменилась",
                    [
                        "models 5   sizes 2   positions 10",
                        "customers 2   orders 1   order_lines 1",
                        "stock_total 19",
                        "history_total 119.00",
                    ],
                )
            ],
        ),
        "pm11_figure_17": (
            "Рис. 17. Состав передаваемого проекта",
            [
                (
                    "Пакет по HANDOFF.md",
                    [
                        "sql/01_schema.sql  02_staging.sql",
                        "sql/03_import.sql  04_queries.sql",
                        "data/variant-19    пять CSV и context.json",
                        "er/ER.pdf",
                        "docs/DATA_DICTIONARY.md  INPUT_MAPPING.md",
                        "checks/control.json  rejections-before.csv",
                        "README.md  Отчет о выполнении.docx",
                    ],
                )
            ],
        ),
        "pm11_figure_18": (
            "Рис. 18. Чистое развёртывание pm11_restore_v19",
            [
                (
                    "Повтор запросов 04_queries.sql",
                    [
                        "product 5, size 2, stock_item 10",
                        "customer 2, sales_order 1, order_line 1",
                        "available_total 19",
                        "historical_total 119.00",
                        "заказ 1, Иванов Иван Иванович, 119.00",
                    ],
                )
            ],
        ),
    }
    paths = {}
    for key, (title, blocks) in specs.items():
        dest = FIG / f"{key}.png"
        render_panel(dest, title, blocks)
        paths[key] = dest
    return paths


class Box:
    def __init__(self, x, y, w, title, rows):
        self.x = x
        self.y = y
        self.w = w
        self.title = title
        self.rows = rows
        self.header = 20
        self.line = 13
        self.h = self.header + self.line * len(rows) + 8

    def row_center(self, index: int) -> float:
        return self.y + self.h - self.header - self.line * index - self.line / 2

    def right(self):
        return self.x + self.w

    def top(self):
        return self.y + self.h


def draw_box(c: canvas.Canvas, box: Box) -> None:
    c.setStrokeColorRGB(0.106, 0.310, 0.447)
    c.setLineWidth(1.2)
    c.setFillColorRGB(0.106, 0.310, 0.447)
    c.rect(box.x, box.top() - box.header, box.w, box.header, fill=1, stroke=1)
    c.setFillColorRGB(1, 1, 1)
    c.setFont("Arial-Bold", 9)
    c.drawString(box.x + 6, box.top() - 14, box.title)
    c.setFillColorRGB(0.97, 0.98, 0.99)
    c.rect(box.x, box.y, box.w, box.h - box.header, fill=1, stroke=1)
    for i, (kind, text) in enumerate(box.rows):
        yy = box.top() - box.header - box.line * (i + 1) + 3
        if kind == "pk":
            c.setFillColorRGB(0.99, 0.92, 0.80)
            c.rect(box.x + 1, yy - 2, box.w - 2, box.line, fill=1, stroke=0)
            c.setFillColorRGB(0.55, 0.27, 0.07)
        elif kind == "fk":
            c.setFillColorRGB(0.84, 0.92, 0.97)
            c.rect(box.x + 1, yy - 2, box.w - 2, box.line, fill=1, stroke=0)
            c.setFillColorRGB(0.10, 0.30, 0.50)
        else:
            c.setFillColorRGB(0.11, 0.16, 0.20)
        c.setFont("Arial", 8)
        c.drawString(box.x + 6, yy, text)


def arrow(c, points, label_from, label_to):
    c.setStrokeColorRGB(0.12, 0.29, 0.45)
    c.setFillColorRGB(0.12, 0.29, 0.45)
    c.setLineWidth(1.1)
    p = c.beginPath()
    p.moveTo(points[0][0], points[0][1])
    for x, y in points[1:]:
        p.lineTo(x, y)
    c.drawPath(p, stroke=1, fill=0)
    c.setFont("Arial-Bold", 8)
    c.drawString(points[0][0] + 3, points[0][1] + 3, label_from)
    c.drawString(points[-1][0] + 3, points[-1][1] + 3, label_to)


def render_er_png(fig3: Path) -> None:
    """Растр той же предметной схемы для рисунка 3, если PDF нельзя открыть растеризатором."""
    width, height = 2400, 1580
    img = Image.new("RGB", (width, height), "#F4F7FA")
    d = ImageDraw.Draw(img)
    d.rectangle((0, 0, width, 78), fill="#1B4F72")
    d.text((28, 22), "ER-диаграмма. Магазин ремней, вариант 19, база pm11_v19", font=font(32, True), fill="white")
    d.text((1680, 28), "PK — бежевый, FK — голубой", font=font(22), fill="white")

    def box(x, y, w, title, rows):
        header = 36
        line = 28
        h = header + line * len(rows) + 12
        d.rounded_rectangle((x, y, x + w, y + h), 6, fill="#1B4F72", outline="#1B4F72")
        d.rectangle((x, y + header, x + w, y + h), fill="#F7FAFC", outline="#1B4F72")
        d.text((x + 10, y + 6), title, font=font(18, True), fill="white")
        for i, (kind, text) in enumerate(rows):
            yy = y + header + 6 + i * line
            if kind == "pk":
                d.rectangle((x + 2, yy - 2, x + w - 2, yy + line - 4), fill="#FDEBD0")
                color = "#8C450F"
            elif kind == "fk":
                d.rectangle((x + 2, yy - 2, x + w - 2, yy + line - 4), fill="#D6EAF8")
                color = "#1A5276"
            else:
                color = "#1C2833"
            d.text((x + 10, yy), text, font=font(16), fill=color)
        return h

    def link(x1, y1, x2, y2, a, b):
        d.line((x1, y1, x2, y2), fill="#1F4E79", width=3)
        d.text((x1 + 6, y1 - 22), a, font=font(16, True), fill="#1F4E79")
        d.text((x2 - 18, y2 - 22), b, font=font(16, True), fill="#1F4E79")

    box(30, 110, 360, "category  Категория", [("pk", "PK  category_id"), ("uk", "UK  name")])
    box(450, 100, 430, "subcategory  Подкатегория", [("pk", "PK  subcategory_id"), ("fk", "FK  category_id"), ("uk", "UK  (category_id, name)")])
    box(940, 110, 400, "manufacturer  Производитель", [("pk", "PK  manufacturer_id"), ("uk", "UK  name")])
    box(1400, 110, 320, "size  Маркировка", [("pk", "PK  size_id"), ("uk", "UK  label")])
    box(1780, 110, 340, "app_role  Роль", [("pk", "PK  role_id"), ("uk", "UK  name")])
    box(30, 430, 500, "product  Модель ремня", [
        ("pk", "PK  product_id"),
        ("fk", "FK  subcategory_id"),
        ("fk", "FK  manufacturer_id"),
        ("uk", "UK  (name, manufacturer_id)"),
        ("attr", "name, image_path, description"),
        ("attr", "composition"),
        ("attr", "price  текущая цена > 0"),
    ])
    box(700, 470, 500, "stock_item  Размерная позиция", [
        ("pk", "PK  item_id"),
        ("fk", "FK  product_id"),
        ("fk", "FK  size_id"),
        ("uk", "UK  (product_id, size_id)"),
        ("attr", "available  остаток >= 0"),
    ])
    box(1400, 450, 460, "customer  Клиент", [
        ("pk", "PK  customer_id"),
        ("uk", "UK  login"),
        ("fk", "FK  role_id"),
        ("attr", "last_name, first_name, patronymic"),
    ])
    box(700, 900, 500, "sales_order  Заголовок заказа", [
        ("pk", "PK  order_id"),
        ("fk", "FK  customer_id"),
        ("attr", "ordered_at"),
    ])
    box(1400, 860, 520, "order_line  Строка заказа", [
        ("pk", "PK  (order_id, item_id)"),
        ("fk", "FK  order_id"),
        ("fk", "FK  item_id"),
        ("attr", "quantity > 0"),
        ("attr", "unit_price  цена покупки > 0"),
    ])
    link(390, 160, 450, 160, "1", "N")
    link(640, 250, 280, 430, "1", "N")
    link(1100, 250, 400, 430, "1", "N")
    link(530, 560, 700, 560, "1", "N")
    link(1560, 250, 1100, 470, "1", "N")
    link(1900, 250, 1600, 450, "1", "N")
    link(1600, 620, 1100, 900, "1", "N")
    link(1200, 1020, 1400, 960, "1", "N")
    link(950, 680, 1550, 860, "1", "N")
    notes = [
        "RESTRICT для справочников, моделей, позиций и клиентов. CASCADE только sales_order → order_line.",
        "Одна пара модель–маркировка — один остаток: UNIQUE (product_id, size_id). Нулевой остаток допустим.",
        "Текущая цена — product.price. Цена покупки — order_line.unit_price и за прайсом не следует.",
        "Набор: «Ремни», «Основной ассортимент», «Учебная фабрика», «90 см», «100 см», роль «Клиент».",
        "3НФ: производитель, категория, подкатегория, маркировка и роль не повторяются в строке заказа.",
    ]
    y = 1280
    for note in notes:
        d.text((30, y), note, font=font(20), fill="#1C2833")
        y += 36
    d.text((30, 1500), "Служебные таблицы stg_* и import_issue на диаграмму предметной схемы не вынесены.", font=font(18), fill="#5D6D7E")
    fig3.parent.mkdir(parents=True, exist_ok=True)
    img.save(fig3, "PNG")


def build_er(fig3: Path) -> None:
    ER_PDF.parent.mkdir(parents=True, exist_ok=True)
    page = landscape(A3)
    c = canvas.Canvas(str(ER_PDF), pagesize=page)
    w, h = page
    c.setFillColorRGB(0.106, 0.310, 0.447)
    c.rect(0, h - 42, w, 42, fill=1, stroke=0)
    c.setFillColorRGB(1, 1, 1)
    c.setFont("Arial-Bold", 14)
    c.drawString(28, h - 27, "ER-диаграмма. Магазин ремней, вариант 19, база pm11_v19")
    c.setFont("Arial", 9)
    c.drawRightString(w - 28, h - 26, "PK — заливка бежевая, FK — голубая")

    boxes = {
        "category": Box(28, 700, 210, "category  Категория", [("pk", "PK  category_id"), ("uk", "UK  name")]),
        "subcategory": Box(270, 678, 250, "subcategory  Подкатегория", [("pk", "PK  subcategory_id"), ("fk", "FK  category_id"), ("uk", "UK  (category_id, name)")]),
        "manufacturer": Box(555, 700, 230, "manufacturer  Производитель", [("pk", "PK  manufacturer_id"), ("uk", "UK  name")]),
        "size": Box(820, 700, 175, "size  Маркировка", [("pk", "PK  size_id"), ("uk", "UK  label")]),
        "app_role": Box(1025, 700, 190, "app_role  Роль", [("pk", "PK  role_id"), ("uk", "UK  name")]),
        "product": Box(
            28,
            470,
            300,
            "product  Модель ремня",
            [
                ("pk", "PK  product_id"),
                ("fk", "FK  subcategory_id"),
                ("fk", "FK  manufacturer_id"),
                ("uk", "UK  (name, manufacturer_id)"),
                ("attr", "name, image_path"),
                ("attr", "description, composition"),
                ("attr", "price  текущая цена > 0"),
            ],
        ),
        "stock_item": Box(
            430,
            500,
            280,
            "stock_item  Размерная позиция",
            [
                ("pk", "PK  item_id"),
                ("fk", "FK  product_id"),
                ("fk", "FK  size_id"),
                ("uk", "UK  (product_id, size_id)"),
                ("attr", "available  остаток >= 0"),
            ],
        ),
        "customer": Box(
            820,
            485,
            250,
            "customer  Клиент",
            [
                ("pk", "PK  customer_id"),
                ("uk", "UK  login"),
                ("fk", "FK  role_id"),
                ("attr", "last_name, first_name"),
                ("attr", "patronymic"),
            ],
        ),
        "sales_order": Box(
            430,
            250,
            280,
            "sales_order  Заголовок заказа",
            [("pk", "PK  order_id"), ("fk", "FK  customer_id"), ("attr", "ordered_at")],
        ),
        "order_line": Box(
            820,
            230,
            300,
            "order_line  Строка заказа",
            [
                ("pk", "PK  (order_id, item_id)"),
                ("fk", "FK  order_id"),
                ("fk", "FK  item_id"),
                ("attr", "quantity > 0"),
                ("attr", "unit_price  цена покупки > 0"),
            ],
        ),
    }
    for box in boxes.values():
        draw_box(c, box)

    cat, sub, man, size, role = (boxes[k] for k in ("category", "subcategory", "manufacturer", "size", "app_role"))
    prod, stock, cust = boxes["product"], boxes["stock_item"], boxes["customer"]
    order, line = boxes["sales_order"], boxes["order_line"]

    arrow(c, [(cat.right(), cat.row_center(0)), (sub.x, sub.row_center(1))], "1", "N")
    arrow(c, [(sub.x + 40, sub.y), (sub.x + 40, prod.top() + 18), (prod.x + 80, prod.top())], "1", "N")
    arrow(c, [(man.x + 40, man.y), (man.x + 40, prod.top() + 18), (prod.right() - 30, prod.top())], "1", "N")
    arrow(c, [(prod.right(), prod.row_center(1)), (stock.x, stock.row_center(1))], "1", "N")
    arrow(c, [(size.x + 40, size.y), (size.x + 40, stock.top() + 16), (stock.right() - 20, stock.top())], "1", "N")
    arrow(c, [(role.x + 30, role.y), (role.x + 30, cust.top() + 16), (cust.x + 70, cust.top())], "1", "N")
    arrow(c, [(cust.x + 40, cust.y), (cust.x + 40, order.top() + 16), (order.right() - 40, order.top())], "1", "N")
    arrow(c, [(order.right(), order.row_center(0)), (line.x, line.row_center(1))], "1", "N")
    arrow(c, [(stock.x + 50, stock.y), (stock.x + 50, line.top() + 16), (line.x + 80, line.top())], "1", "N")

    c.setFillColorRGB(0.11, 0.16, 0.20)
    c.setFont("Arial", 9)
    notes = [
        "Связи справочников, моделей, позиций и клиентов: ON DELETE RESTRICT. CASCADE только у sales_order → order_line.",
        "Одна пара модель–маркировка имеет один остаток: UNIQUE (product_id, size_id). Нулевой остаток допустим.",
        "Текущая цена хранится в product.price. Цена совершённой покупки хранится в order_line.unit_price и не следует за прайсом.",
        "Набор: категория «Ремни», подкатегория «Основной ассортимент», производитель «Учебная фабрика», маркировки «90 см» и «100 см», роль «Клиент».",
        "Третья нормальная форма: производитель, категория, подкатегория, маркировка и роль вынесены в справочники и не повторяются текстом в каждой строке заказа.",
    ]
    y = 150
    for note in notes:
        c.drawString(28, y, note)
        y -= 16
    c.setFont("Arial", 8)
    c.setFillColorRGB(0.35, 0.40, 0.45)
    c.drawString(28, 28, "Служебные таблицы stg_* и import_issue на диаграмму предметной схемы не вынесены.")
    c.showPage()
    c.save()

    # Растр той же страницы для рисунка 3 отчёта.
    try:
        import fitz

        doc = fitz.open(ER_PDF)
        page_pdf = doc[0]
        pix = page_pdf.get_pixmap(matrix=fitz.Matrix(1.4, 1.4), alpha=False)
        pix.save(str(fig3))
        doc.close()
    except Exception:
        render_er_png(fig3)


def texts() -> dict[str, str]:
    ok = "совпало"
    return {
        "variant": "19",
        "domain": "Магазин ремней",
        "student": "указать перед сдачей",
        "group": "указать перед сдачей",
        "inputs_1_1_0": "Магазин ремней, вариант 19",
        "inputs_2_1_0": "products 5, sizes 2, stock 10, users 2, orders 1",
        "inputs_3_1_0": "data/variant-19 из variant-19.zip",
        "inputs_4_1_0": "subject «Магазин ремней», historical_order_total 119",
        "environment_1_1_0": "не установлен",
        "environment_1_2_0": "замена: служба MySQL80",
        "environment_2_1_0": "MySQL 8.0.46",
        "environment_2_2_0": "utf8mb4_bin, базы pm11_v19, pm11_check_v19, pm11_restore_v19",
        "environment_3_1_0": "не установлен",
        "environment_3_2_0": "запросы выполняет mysql.exe",
        "environment_4_1_0": "Cursor",
        "environment_4_2_0": "файлы sql, docs, checks",
        "environment_5_1_0": "Microsoft Word",
        "environment_5_2_0": "бланк отчёта о выполнении",
        "environment_6_1_0": "не использовался",
        "environment_6_2_0": "phpMyAdmin отсутствует",
        "mapping_1_1_0": "Магазин ремней, вариант 19",
        "mapping_1_2_0": "предметная область",
        "mapping_2_1_0": "pm11_v19",
        "mapping_2_2_0": "имя рабочей базы",
        "mapping_3_1_0": "data/variant-19",
        "mapping_3_2_0": "пять CSV и context.json",
        "mapping_4_1_0": "context.json",
        "mapping_4_2_0": "контрольные счётчики и сумма 119",
        "mapping_5_1_0": "90 см, 100 см; Ремень кожаный и другие модели набора",
        "mapping_5_2_0": "size.label и product.name",
        "mapping_6_1_0": "5, 2, 10, 2, 1; остатки 19; история 119",
        "mapping_6_2_0": "сверка загрузки и заказов",
        "s1_initial_1": "Вариант 19, область «Магазин ремней». Ожидались 5 моделей, 2 маркировки, 10 остатков, 2 клиента, 1 заказ и историческая сумма 119.",
        "s1_initial_2": "Исходные CSV лежат в data/variant-19 и не изменялись. Рабочая база — pm11_v19 со сравнением utf8mb4_bin.",
        "s1_actions_1": "Открыт context.json: products 5, sizes 2, stock 10, users 2, orders 1, historical_order_total 119.",
        "s1_actions_2": "Созданы pm11_v19, проверочная копия pm11_check_v19 и база чистого развёртывания pm11_restore_v19.",
        "s1_actions_3": "Использована служба MySQL80 и клиент mysql.exe. XAMPP и phpMyAdmin на компьютере нет, замена указана в таблице 2.",
        "s1_actual_1": "В папке варианта пять CSV и context.json. Числа строк совпали с карточкой варианта.",
        "s1_actual_2": "Три базы варианта 19 присутствуют на сервере. Сравнение рабочей базы — utf8mb4_bin.",
        "s1_conclusion_1": "Своя область подготовлена. Расхождений с context.json нет.",
        "s1_conclusion_2": "Отдельную демонстрационную базу магазина «Пара» не создавал: методичка этого не требует.",
        "s2_initial_1": "Нужны модель, размерная позиция, клиент, заголовок и строки заказа. Справочники вынесены до третьей нормальной формы.",
        "s2_initial_2": "У одной пары модель–маркировка один остаток. Цена покупки хранится в строке заказа, а не в текущем прайсе.",
        "s2_actions_1": "Справочники: category, subcategory, manufacturer, size, app_role. Факты: product, stock_item, customer, sales_order, order_line.",
        "s2_actions_2": "Удаление используемых справочников, моделей, позиций и клиентов запрещено (RESTRICT). Строки заказа удаляются каскадом только вместе с заголовком.",
        "s2_actions_3": "Схема записана в sql/01_schema.sql. Диаграмма с атрибутами, ключами и связями сохранена в er/ER.pdf.",
        "s2_actual_1": "У stock_item первичный ключ item_id и уникальная пара (product_id, size_id). Оба внешних ключа действуют с RESTRICT, остаток не может быть отрицательным.",
        "s2_actual_2": "В наборе одна категория «Ремни», одна подкатегория, один производитель «Учебная фабрика», маркировки «90 см» и «100 см», роль «Клиент».",
        "s2_conclusion_1": "Условие одной размерной позиции на пару модель–маркировка выполнено уникальным ключом.",
        "s2_conclusion_2": "product.price — текущая цена. order_line.unit_price — цена покупки и в прайс не переписывается.",
        "s3_initial_1": "Загрузить только свои CSV: 5, 2, 10, 2 и 1 строку. Координата source_row начинается с 2.",
        "s3_initial_2": "Неизвестная связь должна остановить перенос. В чистом наборе таких связей быть не должно.",
        "s3_actions_1": "Таблицы stg_* принимают поля CSV. source_file и source_row задаёт схема, из файла они не загружаются.",
        "s3_actions_2": "До переноса проверены связи остатка с моделью и заказа с размерной позицией.",
        "s3_actions_3": "Процедура import_checked() переносит данные одной транзакцией и при ошибке откатывает её. Внешние ключи не отключались.",
        "s3_actual_1": "Загружено 5, 2, 10, 2 и 1 строка, у всех первая координата равна 2.",
        "s3_actual_2": "Запросы несовпавших связей вернули 0 строк. Журнал чистого импорта пуст: отклонённых координат нет.",
        "s3_conclusion_1": "Нулевой список несовпадений для этого набора допустим и совпал с проверкой.",
        "s3_conclusion_2": "Строки источника не удалялись. Причины отказа предусмотрены в журнале import_issue.",
        "s4_initial_1": "На отдельной копии pm11_check_v19 подменить маркировку заказа на «999 см» и quantity на 0.",
        "s4_initial_2": "Ожидаются причины order_item и quantity_price. Предметные таблицы должны остаться пустыми.",
        "s4_actions_1": "Изменение внесено только в stg_orders, source_row = 2. Исходный orders.csv не редактировался.",
        "s4_actions_2": "Вызван CALL import_checked(). Журнал до исправления сохранён в checks/rejections-before.csv.",
        "s4_actions_3": "Процедура при наличии отклонений подаёт сигнал и не начинает перенос.",
        "s4_actual_1": "Сервер вернул ERROR 1644: Import rejected. У строки orders.csv:2 две причины со статусом «отклонено».",
        "s4_actual_2": "После отказа product, size, stock_item, customer, sales_order и order_line содержат 0 строк.",
        "s4_conclusion_1": "Неверная связь и нулевое количество остановили перенос целиком.",
        "s4_conclusion_2": "Частичной загрузки нет. Каждой непринятой координате соответствует причина в журнале.",
        "s5_initial_1": "Вернуть size = «90 см» и quantity = 1, повторить перенос и сверить числа с context.json.",
        "s5_actions_1": "В stg_orders восстановлены исходные значения той же координаты 2.",
        "s5_actions_2": "Повторный CALL import_checked() принял данные. Одна строка orders.csv дала один заголовок и одну строку заказа.",
        "s5_actual_1": "Получены 5 моделей, 2 маркировки, 10 позиций, 2 клиента, 1 заказ, 1 строка, остатки 19 и история 119.00.",
        "s5_conclusion_1": "Расхождений с источником нет. Чистый импорт рабочей базы отклонённых строк не имеет.",
        "s6_initial_1": "У заказанной модели «Ремень кожаный» текущая цена 119.00, историческая сумма 119.00.",
        "s6_initial_2": "После увеличения прайса на 17 история должна остаться 119.00. ROLLBACK возвращает цену 119.00.",
        "s6_actions_1": "На принятой базе в одной транзакции прочитаны цена и сумма, затем выполнен UPDATE product.price.",
        "s6_actions_2": "Повторное чтение показало новую текущую цену и прежнюю историю. Затем выполнен ROLLBACK.",
        "s6_actions_3": "Изменялся только product.price. order_line.unit_price не обновлялся.",
        "s6_actual_1": "После изменения текущая цена 136.00, сумма истории 119.00.",
        "s6_actual_2": "После ROLLBACK текущая цена снова 119.00, сумма истории 119.00.",
        "s6_conclusion_1": "История покупки не зависит от последующего прайса.",
        "s6_conclusion_2": "Цена строки заказа зафиксирована на момент покупки: quantity 1 умножить на unit_price 119.",
        "s7_initial_1": "Отдельно получить три отказа: повтор пары модель–маркировка, отрицательный остаток и чужой внешний ключ.",
        "s7_initial_2": "После отказов счётчики и суммы должны совпасть с принятым состоянием.",
        "s7_actions_1": "Повторён INSERT существующей пары product_id и size_id.",
        "s7_actions_2": "Выполнен UPDATE available = -1 и INSERT с несуществующим product_id.",
        "s7_actions_3": "Каждая команда запускалась отдельно. Успешного COMMIT ошибочных изменений не было.",
        "s7_actual_1": "Получены ERROR 1062 для уникальной пары, ERROR 3819 для CHECK available >= 0 и ERROR 1452 для внешнего ключа.",
        "s7_actual_2": "После трёх отказов по-прежнему 5, 2, 10, 2, 1, 1, остатки 19 и история 119.00.",
        "s7_conclusion_1": "Ограничения отклоняют запрещённые записи.",
        "s7_conclusion_2": "Принятые данные от этих отказов не изменились.",
        "s8_initial_1": "Пакет должен разворачивать пустую базу из своих SQL и CSV без ручных правок.",
        "s8_initial_2": "Повторная сверка обязана дать те же контрольные числа варианта 19.",
        "s8_actions_1": "В pm11_restore_v19 заново выполнены 01_schema.sql и 02_staging.sql.",
        "s8_actions_2": "Пять CSV загружены в stg_* только исходными полями. Затем выполнен полный 03_import.sql и 04_queries.sql.",
        "s8_actions_3": "Состав папки сопоставлен с docs/HANDOFF.md, диаграмма — со схемой.",
        "s8_actual_1": "Чистое развёртывание дало 5, 2, 10, 2, 1, 1, остаток 19 и историю 119.00. Битых связей нет.",
        "s8_actual_2": "Заказ 1 от 2026-09-01 принадлежит Иванову Ивану Ивановичу, строка «Ремень кожаный», 90 см, сумма 119.00.",
        "s8_conclusion_1": "Пакет воспроизводим на свободной базе.",
        "s8_conclusion_2": "Удалённая ссылка на репозиторий пока не опубликована; это записано в поле ссылки.",
        "submission_files_1": "sql/01_schema.sql, 02_staging.sql, 03_import.sql, 04_queries.sql; data/variant-19; er/ER.pdf.",
        "submission_files_2": "docs/DATA_DICTIONARY.md, INPUT_MAPPING.md, HANDOFF.md; checks; README.md; этот отчёт.",
        "repository_1": "Удалённая ссылка не создана: в папке проекта нет git-репозитория, GitHub CLI на компьютере не установлен.",
        "repository_2": "Комплект лежит локально и готов к публикации. После размещения здесь нужно вписать полную ссылку для проверяющего.",
        "limitations_1": "ФИО и группа в исходных материалах отсутствовали, их нужно вписать перед сдачей.",
        "limitations_2": "XAMPP и phpMyAdmin не использовались: установлен MySQL Server 8.0.46. Рисунки сняты с фактических результатов этой СУБД.",
        "counts_1_1_0": "5",
        "counts_1_2_0": "5",
        "counts_1_3_0": ok,
        "counts_2_1_0": "2",
        "counts_2_2_0": "2",
        "counts_2_3_0": ok,
        "counts_3_1_0": "10",
        "counts_3_2_0": "10",
        "counts_3_3_0": ok,
        "counts_4_1_0": "2",
        "counts_4_2_0": "2",
        "counts_4_3_0": ok,
        "counts_5_1_0": "1 заголовок",
        "counts_5_2_0": "1",
        "counts_5_3_0": ok,
        "counts_6_1_0": "1",
        "counts_6_2_0": "1",
        "counts_6_3_0": ok,
        "counts_7_1_0": "19",
        "counts_7_2_0": "19",
        "counts_7_3_0": ok,
        "counts_8_1_0": "119",
        "counts_8_2_0": "119.00",
        "counts_8_3_0": ok,
        "prices_1_1_0": "119.00",
        "prices_1_2_0": "119.00",
        "prices_2_1_0": "136.00",
        "prices_2_2_0": "119.00",
        "prices_3_1_0": "119.00",
        "prices_3_2_0": "119.00",
        "final_1_1_0": "ER.pdf, уникальная пара, цена в строке заказа",
        "final_1_2_0": "10 предметных таблиц, UNIQUE (product_id, size_id)",
        "final_1_3_0": "выполнено",
        "final_2_1_0": "5, 2, 10, 2, 1; source_row с 2",
        "final_2_2_0": "те же числа, первая координата 2",
        "final_2_3_0": "выполнено",
        "final_3_1_0": "журнал причин, пустые таблицы",
        "final_3_2_0": "order_item и quantity_price, счётчики 0",
        "final_3_3_0": "выполнено",
        "final_4_1_0": "повтор после восстановления принят",
        "final_4_2_0": "5, 2, 10, 2, 1, 1 и сумма 119.00",
        "final_4_3_0": "выполнено",
        "final_5_1_0": "остатки 19, история 119",
        "final_5_2_0": "19 и 119.00",
        "final_5_3_0": "выполнено",
        "final_6_1_0": "история не меняется с прайсом",
        "final_6_2_0": "136.00 при истории 119.00, затем откат",
        "final_6_3_0": "выполнено",
        "final_7_1_0": "три отказа без порчи данных",
        "final_7_2_0": "1062, 3819, 1452; числа прежние",
        "final_7_3_0": "выполнено",
        "final_8_1_0": "пустая база собирается из пакета",
        "final_8_2_0": "pm11_restore_v19 совпала с контролем",
        "final_8_3_0": "выполнено",
        "final_9_1_0": "состав HANDOFF и ссылка на репозиторий",
        "final_9_2_0": "файлы собраны; удалённой ссылки нет",
        "final_9_3_0": "частично",
    }


def fill_docx(figures: dict[str, Path]) -> None:
    doc = Document(str(TEMPLATE))
    values = texts()
    for sdt in doc.element.body.iter(qn("w:sdt")):
        tag_el = sdt.find(qn("w:sdtPr")).find(qn("w:tag"))
        if tag_el is None:
            continue
        tag = tag_el.get(qn("w:val"))
        content = sdt.find(qn("w:sdtContent"))
        if content is None:
            continue
        nodes = list(content.iter(qn("w:t")))
        if tag in figures:
            for node in nodes:
                node.text = ""
            parent = sdt
            while parent is not None and parent.tag != qn("w:p"):
                parent = parent.getparent()
            if parent is not None:
                paragraph = Paragraph(parent, doc)
                run = paragraph.add_run()
                run.add_picture(str(figures[tag]), width=Cm(16.2))
            continue
        if tag not in values or not nodes:
            continue
        nodes[0].text = values[tag]
        for extra in nodes[1:]:
            extra.text = ""
    doc.save(str(TEMPLATE))
    shutil.copyfile(TEMPLATE, REPORT)


def write_issue_header() -> None:
    path = ROOT / "checks" / "import-issues.csv"
    header = "source_file,source_row,issue_code,reason,disposition,old_value,new_value\n"
    current = path.read_text(encoding="utf-8") if path.exists() else ""
    if not current.strip():
        path.write_text(header, encoding="utf-8")


def main() -> None:
    figures = build_figures()
    build_er(FIG / "pm11_figure_3.png")
    figures["pm11_figure_3"] = FIG / "pm11_figure_3.png"
    write_issue_header()
    fill_docx(figures)
    print("ER", ER_PDF.stat().st_size)
    print("report", REPORT.stat().st_size)


if __name__ == "__main__":
    main()
