-- Run in pgAdmin on ai_sales_automation. Save the result as CSV with headers.
SELECT row_id, order_id, to_char(order_date,'YYYY-MM-DD') AS order_date,
       region, segment, category, subcategory, sales, qty, discount, profit
FROM public.superstore_lines
ORDER BY row_id;
