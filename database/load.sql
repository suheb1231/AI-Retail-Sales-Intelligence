BEGIN;
CREATE TABLE IF NOT EXISTS public.superstore_alert_history (
  order_id text PRIMARY KEY, alerted_at timestamptz NOT NULL DEFAULT CURRENT_TIMESTAMP
);
CREATE TABLE IF NOT EXISTS public.superstore_lines(
 row_id integer primary key, order_id text not null check(order_id<>''), order_date date not null,
 region text not null, segment text not null, category text not null, subcategory text not null,
 sales numeric not null check(sales>=0), qty integer not null check(qty>0),
 discount numeric not null check(discount between 0 and 1), profit numeric not null);
CREATE TEMP TABLE incoming (LIKE public.superstore_lines INCLUDING ALL) ON COMMIT DROP;
\copy incoming FROM 'stage.csv' WITH (FORMAT csv, ENCODING 'UTF8')
INSERT INTO public.superstore_lines AS t SELECT * FROM incoming
ON CONFLICT(row_id) DO UPDATE SET
(order_id,order_date,region,segment,category,subcategory,sales,qty,discount,profit)=
(excluded.order_id,excluded.order_date,excluded.region,excluded.segment,excluded.category,excluded.subcategory,excluded.sales,excluded.qty,excluded.discount,excluded.profit);
DO $$ BEGIN IF EXISTS(SELECT order_id FROM public.superstore_lines GROUP BY order_id HAVING min(order_date)<>max(order_date)) THEN RAISE EXCEPTION 'Conflicting order dates'; END IF; END $$;
CREATE OR REPLACE VIEW public.superstore_bi AS
WITH orders AS (SELECT order_id,sum(sales) AS amount,sum(profit) AS net FROM public.superstore_lines GROUP BY order_id),
bounds AS (SELECT count(*) n,percentile_cont(0.25) WITHIN GROUP (ORDER BY amount::float8) q1,percentile_cont(0.75) WITHIN GROUP (ORDER BY amount::float8) q3 FROM orders)
SELECT l.*,to_char(order_date,'YYYY-MM') AS month_key,extract(year from order_date)::int AS yr,
CASE WHEN discount>=0.30 THEN '30% or more' ELSE 'Under 30%' END AS discount_band,
CASE WHEN n<5 THEN 'Small sample' WHEN amount>q3+1.5*(q3-q1) OR amount<q1-1.5*(q3-q1) THEN 'Review' ELSE 'Typical' END AS review,
CASE WHEN net<0 THEN 'Loss' ELSE 'Non-loss' END AS outcome
FROM public.superstore_lines l JOIN orders USING(order_id) CROSS JOIN bounds;
SELECT count(*) AS lines,count(distinct order_id) AS orders,sum(sales),sum(profit),count(distinct order_id) FILTER (WHERE review='Review') AS flagged FROM public.superstore_bi;
COMMIT;
