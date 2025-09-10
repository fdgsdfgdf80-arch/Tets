-- 2.1. Получение информации о сумме товаров заказанных под каждого клиента (Наименование клиента, сумма)
SELECT 
    c.name AS "Наименование клиента",
    SUM(oi.quantity * oi.price) AS "Сумма"
FROM 
    customers c
JOIN 
    orders o ON c.id = o.customer_id
JOIN 
    order_items oi ON o.id = oi.order_id
GROUP BY 
    c.id, c.name
ORDER BY 
    c.name;

-- 2.2. Найти количество дочерних элементов первого уровня вложенности для категорий номенклатуры
SELECT 
    p.name AS "Категория",
    COUNT(c.id) AS "Количество дочерних элементов"
FROM 
    categories p
LEFT JOIN 
    categories c ON p.id = c.parent_id
WHERE 
    p.parent_id IS NULL -- Выбираем только категории верхнего уровня
GROUP BY 
    p.id, p.name
ORDER BY 
    p.name;

-- 2.3.1. Запрос для отчета «Топ-5 самых покупаемых товаров за последний месяц» (по количеству штук в заказах)
SELECT 
    p.name AS "Наименование товара",
    parent_cat.name AS "Категория 1-го уровня",
    SUM(oi.quantity) AS "Общее количество проданных штук"
FROM 
    order_items oi
JOIN 
    products p ON oi.product_id = p.id
JOIN 
    orders o ON oi.order_id = o.id
JOIN 
    categories cat ON p.category_id = cat.id
LEFT JOIN 
    categories parent_cat ON cat.parent_id = parent_cat.id OR (cat.parent_id IS NULL AND cat.id = parent_cat.id)
WHERE 
    o.order_date >= (CURRENT_DATE - INTERVAL '1 month')
GROUP BY 
    p.id, p.name, parent_cat.name
ORDER BY 
    SUM(oi.quantity) DESC
LIMIT 5;

-- 2.3.2. Анализ и оптимизация запроса из п. 2.3.1
/*
Варианты оптимизации запроса и общей схемы данных для повышения производительности:

1. Индексы:
   - Создать составной индекс на order_date в таблице orders для быстрой фильтрации по дате
   - Создать составной индекс на (product_id, quantity) в таблице order_items
   - Добавить индекс на поле parent_id в таблице categories

2. Материализованные представления:
   - Создать материализованное представление для часто запрашиваемых отчетов
   - Обновлять его по расписанию (например, раз в день или час)

3. Партиционирование:
   - Партиционировать таблицу orders по дате (например, по месяцам)
   - Партиционировать таблицу order_items по order_id

4. Денормализация:
   - Добавить поле top_level_category_id в таблицу products для прямого доступа к категории верхнего уровня
   - Хранить агрегированные данные о продажах в отдельной таблице

5. Кеширование:
   - Использовать кеширование на уровне приложения для часто запрашиваемых данных
   - Применить Redis или другие системы кеширования

6. Оптимизация запроса:
   - Использовать WITH для создания временных таблиц
   - Предварительно фильтровать данные перед соединением таблиц

Пример оптимизированного запроса с использованием WITH:
*/

-- Оптимизированный запрос для отчета «Топ-5 самых покупаемых товаров за последний месяц»
WITH recent_orders AS (
    SELECT id 
    FROM orders 
    WHERE order_date >= (CURRENT_DATE - INTERVAL '1 month')
),
product_sales AS (
    SELECT 
        oi.product_id,
        SUM(oi.quantity) AS total_quantity
    FROM 
        order_items oi
    JOIN 
        recent_orders ro ON oi.order_id = ro.id
    GROUP BY 
        oi.product_id
),
top_level_categories AS (
    SELECT 
        c.id AS category_id,
        COALESCE(parent.id, c.id) AS top_level_id,
        COALESCE(parent.name, c.name) AS top_level_name
    FROM 
        categories c
    LEFT JOIN 
        categories parent ON c.parent_id = parent.id AND parent.parent_id IS NULL
    WHERE 
        c.parent_id IS NULL OR parent.parent_id IS NULL
)
SELECT 
    p.name AS "Наименование товара",
    tlc.top_level_name AS "Категория 1-го уровня",
    ps.total_quantity AS "Общее количество проданных штук"
FROM 
    product_sales ps
JOIN 
    products p ON ps.product_id = p.id
JOIN 
    top_level_categories tlc ON p.category_id = tlc.category_id
ORDER BY 
    ps.total_quantity DESC
LIMIT 5;