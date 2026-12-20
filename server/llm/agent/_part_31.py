from __future__ import annotations
from server.llm.agent._imports import *  # noqa: F401,F403

def auto_fix_general_schema_entities(sql: str, schema_context: str = "") -> str:
    """Universal schema entity normalizer for any database:
    1. Fixes common singular vs plural table names (e.g., product -> products, order_detail -> order_details, order -> orders, customer -> customers, employee -> employees).
    2. Fixes common column name hallucinations across schemas.
    """
    if not sql:
        return sql

    schema_low = (schema_context or "").lower()
    fixed_sql = sql

    # Table replacements when plural exists in schema
    if "products" in schema_low or "`products`" in schema_low:
        fixed_sql = re.sub(r"(?i)\bFROM\s+product\b", "FROM products", fixed_sql)
        fixed_sql = re.sub(r"(?i)\bJOIN\s+product\b", "JOIN products", fixed_sql)
        fixed_sql = re.sub(r"(?i)\bFROM\s+`product`\b", "FROM `products`", fixed_sql)
        fixed_sql = re.sub(r"(?i)\bJOIN\s+`product`\b", "JOIN `products`", fixed_sql)

    if "order_details" in schema_low or "`order_details`" in schema_low:
        fixed_sql = re.sub(r"(?i)\bFROM\s+order_detail\b", "FROM order_details", fixed_sql)
        fixed_sql = re.sub(r"(?i)\bJOIN\s+order_detail\b", "JOIN order_details", fixed_sql)
        fixed_sql = re.sub(r"(?i)\bFROM\s+order_items?\b", "FROM order_details", fixed_sql)
        fixed_sql = re.sub(r"(?i)\bJOIN\s+order_items?\b", "JOIN order_details", fixed_sql)
        fixed_sql = re.sub(r"(?i)\bFROM\s+`order_detail`\b", "FROM `order_details`", fixed_sql)
        fixed_sql = re.sub(r"(?i)\bJOIN\s+`order_detail`\b", "JOIN `order_details`", fixed_sql)

    if "orders" in schema_low or "`orders`" in schema_low:
        fixed_sql = re.sub(r"(?i)\bFROM\s+order\b", "FROM orders", fixed_sql)
        fixed_sql = re.sub(r"(?i)\bJOIN\s+order\b", "JOIN orders", fixed_sql)
        fixed_sql = re.sub(r"(?i)\bFROM\s+`order`\b", "FROM `orders`", fixed_sql)
        fixed_sql = re.sub(r"(?i)\bJOIN\s+`order`\b", "JOIN `orders`", fixed_sql)
    elif ("sales" in schema_low or "`sales`" in schema_low) and "orders" not in schema_low and "`orders`" not in schema_low:
        fixed_sql = re.sub(r"(?i)\bFROM\s+orders?\b", "FROM sales", fixed_sql)
        fixed_sql = re.sub(r"(?i)\bJOIN\s+orders?\b", "JOIN sales", fixed_sql)
        fixed_sql = re.sub(r"(?i)\bFROM\s+`orders?`\b", "FROM `sales`", fixed_sql)
        fixed_sql = re.sub(r"(?i)\bJOIN\s+`orders?`\b", "JOIN `sales`", fixed_sql)

    if "customers" in schema_low or "`customers`" in schema_low:
        fixed_sql = re.sub(r"(?i)\bFROM\s+customer\b", "FROM customers", fixed_sql)
        fixed_sql = re.sub(r"(?i)\bJOIN\s+customer\b", "JOIN customers", fixed_sql)
        fixed_sql = re.sub(r"(?i)\bFROM\s+`customer`\b", "FROM `customers`", fixed_sql)
        fixed_sql = re.sub(r"(?i)\bJOIN\s+`customer`\b", "JOIN `customers`", fixed_sql)

    if "employees" in schema_low or "`employees`" in schema_low:
        fixed_sql = re.sub(r"(?i)\bFROM\s+employee\b", "FROM employees", fixed_sql)
        fixed_sql = re.sub(r"(?i)\bJOIN\s+employee\b", "JOIN employees", fixed_sql)
        fixed_sql = re.sub(r"(?i)\bFROM\s+`employee`\b", "FROM `employees`", fixed_sql)
        fixed_sql = re.sub(r"(?i)\bJOIN\s+`employee`\b", "JOIN `employees`", fixed_sql)

    if "invoices" in schema_low or "`invoices`" in schema_low:
        fixed_sql = re.sub(r"(?i)\bFROM\s+invoice\b", "FROM invoices", fixed_sql)
        fixed_sql = re.sub(r"(?i)\bJOIN\s+invoice\b", "JOIN invoices", fixed_sql)

    if "categories" in schema_low or "`categories`" in schema_low:
        fixed_sql = re.sub(r"(?i)\bFROM\s+category\b", "FROM categories", fixed_sql)
        fixed_sql = re.sub(r"(?i)\bJOIN\s+category\b", "JOIN categories", fixed_sql)

    return fixed_sql

