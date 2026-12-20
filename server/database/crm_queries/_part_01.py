from server.database.crm_queries._imports import *  # noqa: F401,F403

def detect_dashboard_domain(engine) -> str:
    """Tự động nhận diện nghiệp vụ của CSDL đang kết nối:
    - 'northwind_erp': Quản lý chuỗi cung ứng, đơn hàng, khách hàng, sản phẩm (Northwind Traders: order_details, orders, products, customers...)
    - 'hr_employees': Quản lý nhân sự, tiền lương (Employees benchmark DB: salaries, departments, dept_emp, titles...)
    - 'sales_commerce': Bán hàng & thương mại (Awesome Chocolates: sales, people, geo, products...)
    - 'sakila_rental': Phim ảnh & cho thuê (Sakila: film, rental, payment, inventory...)
    - 'crm_support': Chăm sóc khách hàng & Tickets (crm_tickets, tickets...)
    - 'generic': Cơ sở dữ liệu tổng quát bất kỳ khác (tự động phân tích schema và sinh dashboard thích ứng).
    """
    if not engine:
        return "generic"
    try:
        insp = inspect(engine)
        tables = [t.lower() for t in insp.get_table_names()]
        
        # 1. Northwind ERP Domain (order_details / "Order Details", orders, products, customers, suppliers...)
        if any(t in tables for t in ["order_details", "order details", "order_details_status", "purchase_orders", "inventory_transactions"]) or \
           ("orders" in tables and "products" in tables and ("customers" in tables or "shippers" in tables)):
            return "northwind_erp"

        # 2. Sakila Film & Rental Domain
        if "rental" in tables and any(t in tables for t in ["film", "inventory", "actor", "payment"]):
            return "sakila_rental"

        # 3. Awesome Chocolates / Commercial Sales Domain
        if "sales" in tables and any(t in tables for t in ["geo", "people", "boxes"]):
            return "sales_commerce"

        # 4. HR & Payroll Benchmark DB (strictly requires departments and salaries or dept_emp or titles)
        if "departments" in tables and any(t in tables for t in ["salaries", "dept_emp", "dept_manager", "titles"]):
            return "hr_employees"
        if "employees" in tables and "salaries" in tables:
            return "hr_employees"

        # 5. CRM Support Tickets
        if any(t in tables for t in ["crm_tickets", "tickets", "support_tickets"]):
            return "crm_support"

        return "generic"
    except Exception:
        return "generic"


def _table_exists(engine, table_name: str) -> bool:
    if not engine:
        return False
    try:
        insp = inspect(engine)
        return table_name.lower() in [t.lower() for t in insp.get_table_names()]
    except Exception:
        return False


def _is_sqlite(engine) -> bool:
    return bool(engine and "sqlite" in str(engine.url).lower())

