-- Контрольные представления и запросы варианта 19 «Магазин ремней».
CREATE VIEW catalog AS
SELECT i.item_id,p.name,c.name AS category,sc.name AS subcategory,
 m.name AS manufacturer,z.label AS size,i.available,p.price,p.image_path
FROM stock_item i JOIN product p USING(product_id)
JOIN subcategory sc USING(subcategory_id) JOIN category c USING(category_id)
JOIN manufacturer m USING(manufacturer_id) JOIN size z USING(size_id);
SELECT * FROM catalog ORDER BY name,size;

CREATE VIEW order_totals AS
SELECT o.order_id,o.ordered_at,
 CONCAT_WS(' ',c.last_name,c.first_name,NULLIF(c.patronymic,'')) AS customer,
 CAST(SUM(l.quantity*l.unit_price) AS DECIMAL(14,2)) AS total
FROM sales_order o JOIN customer c USING(customer_id)
JOIN order_line l USING(order_id)
GROUP BY o.order_id,o.ordered_at,c.customer_id,c.last_name,c.first_name,c.patronymic;
SELECT * FROM order_totals ORDER BY order_id;

SELECT l.order_id,k.name,k.manufacturer,k.size,l.quantity,l.unit_price,
 l.quantity*l.unit_price AS line_total
FROM order_line l JOIN catalog k USING(item_id) ORDER BY l.order_id,k.name;
SELECT COUNT(*) AS broken_links FROM order_line l
LEFT JOIN sales_order o USING(order_id) LEFT JOIN stock_item s USING(item_id)
WHERE o.order_id IS NULL OR s.item_id IS NULL;

SELECT 'product' AS object_name,COUNT(*) AS rows_count FROM product
UNION ALL SELECT 'size' AS object_name,COUNT(*) AS rows_count FROM size
UNION ALL SELECT 'stock_item' AS object_name,COUNT(*) AS rows_count FROM stock_item
UNION ALL SELECT 'customer' AS object_name,COUNT(*) AS rows_count FROM customer
UNION ALL SELECT 'sales_order' AS object_name,COUNT(*) AS rows_count FROM sales_order
UNION ALL SELECT 'order_line' AS object_name,COUNT(*) AS rows_count FROM order_line;
SELECT SUM(available) AS available_total FROM stock_item;
SELECT SUM(total) AS historical_total FROM order_totals;
