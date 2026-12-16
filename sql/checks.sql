-- Run these yourself against output/target.db after a migration.

-- 1. How many accounts and how much money per product?
SELECT product, COUNT(*) AS accounts, SUM(balance_cents) / 100.0 AS total_balance
FROM accounts
GROUP BY product
ORDER BY total_balance DESC;

-- 2. Accounts with no matching customer (should return nothing)
SELECT a.account_id
FROM accounts a
LEFT JOIN customers c ON c.customer_id = a.customer_id
WHERE c.customer_id IS NULL;

-- 3. Customers with more than one account
SELECT customer_id, COUNT(*) AS accounts
FROM accounts
GROUP BY customer_id
HAVING COUNT(*) > 1;

-- 4. How complete is the email field?
SELECT COUNT(*) AS customers,
       SUM(CASE WHEN email IS NULL THEN 1 ELSE 0 END) AS missing_email
FROM customers;
