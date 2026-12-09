-- 1. Completed volume per currency (never add currencies together)
SELECT currency, COUNT(*) AS transactions, SUM(amount) AS total_amount
FROM transactions
WHERE status = 'completed'
GROUP BY currency
ORDER BY currency;

-- 2. Activity and failure rate by transaction type
SELECT transaction_type,
       COUNT(*) AS transactions,
       ROUND(100 * SUM(status = 'failed') / COUNT(*), 2) AS failed_pct
FROM transactions
GROUP BY transaction_type
ORDER BY transactions DESC;

-- 3. Top 5 customers by completed volume (customers have one currency, so this is safe)
SELECT customer_id, currency, SUM(amount) AS total_amount, COUNT(*) AS transactions
FROM transactions
WHERE status = 'completed'
GROUP BY customer_id, currency
ORDER BY total_amount DESC
LIMIT 5;

-- 4. Pipeline freshness: minutes since the last load
SELECT MAX(loaded_at) AS last_load,
       TIMESTAMPDIFF(MINUTE, MAX(loaded_at), NOW()) AS minutes_ago
FROM transactions;

-- 5. Batch health: any batch that does not have exactly 500 rows
SELECT batch_id, COUNT(*) AS rows_loaded
FROM transactions
GROUP BY batch_id
HAVING COUNT(*) <> 500;

-- 6. Load delay per batch: gap between the newest transaction and the load
SELECT batch_id,
       MAX(transaction_time) AS newest_transaction,
       MAX(loaded_at)        AS loaded_at,
       TIMESTAMPDIFF(SECOND, MAX(transaction_time), MAX(loaded_at)) AS seconds_delay
FROM transactions
GROUP BY batch_id
ORDER BY batch_id DESC
LIMIT 10;