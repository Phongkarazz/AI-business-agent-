from __future__ import annotations
from server.llm.prompts._imports import *  # noqa: F401,F403

def _sp_sp_get_db_specific_rules_s2_b4(*, k=None, schema_low=None, **_extra):
    if any(k in schema_low for k in ["order details", "orderid", "categoryname", "productid"]) and "order_details" not in schema_low:
        return """   - QUY TẮC CSDL NORTHWIND CLASSIC (SQLite / PascalCase):
 + CHÚ Ý TÊN BẢNG CÓ KHOẢNG TRẮNG: Bảng chi tiết đơn hàng là `"Order Details"` — BẮT BUỘC đặt trong ngoặc kép `"Order Details"` hoặc backtick `` `Order Details` `` ở mọi chỗ `FROM`/`JOIN`!
 + Khóa chính & khóa ngoại chuẩn:
   * `Orders` (`o`): `o.OrderID`, `o.CustomerID`, `o.EmployeeID`, `o.OrderDate`, `o.ShipCountry`, `o.Freight`
   * `"Order Details"` (`od`): `od.OrderID`, `od.ProductID`, `od.UnitPrice`, `od.Quantity`, `od.Discount`
   * `Products` (`p`): `p.ProductID`, `p.ProductName`, `p.CategoryID`, `p.SupplierID`, `p.UnitPrice`
   * `Categories` (`cat`): `cat.CategoryID`, `cat.CategoryName`, `cat.Description`
   * `Customers` (`c`): `c.CustomerID`, `c.CompanyName`, `c.ContactName`, `c.City`, `c.Country`
   * `Employees` (`e`): `e.EmployeeID`, `e.FirstName`, `e.LastName`, `e.Title`, `e.City`, `e.Country` (Ghép tên SQLite: `e.FirstName || ' ' || e.LastName`)
 + Doanh thu: `ROUND(SUM(od.UnitPrice * od.Quantity * (1 - COALESCE(od.Discount, 0))), 2) AS TotalRevenue`."""
    return """   - QUY TẮC CSDL NORTHWIND TRADERS (ENTERPRISE ERP & SALES):
 + Bảng `products` (Bí danh bắt buộc: `p`):
   * Cột: `id` (Khóa chính), `product_name`, `product_code`, `category`, `standard_cost`, `list_price`, `discontinued`.
   * TUYỆT ĐỐI KHÔNG DÙNG bảng `product` (số ít), BẮT BUỘC là `products` (số nhiều có s)!
   * Khóa chính là `p.id`, TUYỆT ĐỐI KHÔNG DÙNG `p.product_id`!
 + Bảng `order_details` (Bí danh bắt buộc: `od`):
   * Cột: `id`, `order_id`, `product_id`, `quantity`, `unit_price`, `discount`, `status_id`.
   * TUYỆT ĐỐI KHÔNG DÙNG bảng `order_detail` (số ít), BẮT BUỘC là `order_details`!
   * Cột đơn giá là `unit_price`, TUYỆT ĐỐI KHÔNG DÙNG `price`!
   * Doanh thu sản phẩm: `ROUND(SUM(od.quantity * od.unit_price * (1 - od.discount)), 2) AS TotalRevenue`.
   * Liên kết với products: `JOIN products p ON od.product_id = p.id`.
 + Bảng `orders` (Bí danh bắt buộc: `o`):
   * Cột: `id` (Khóa chính), `employee_id`, `customer_id`, `order_date`, `shipped_date`, `shipper_id`, `ship_country_region`.
   * TUYỆT ĐỐI KHÔNG DÙNG `order` (từ khóa SQL), BẮT BUỘC là `orders`!
   * Khóa chính là `o.id`, liên kết: `JOIN order_details od ON o.id = od.order_id`.
 + Bảng `customers` (Bí danh bắt buộc: `c`):
   * Cột: `id` (Khóa chính), `company`, `first_name`, `last_name`, `email_address`, `job_title`, `city`, `country_region`.
   * Cột quốc gia là `c.country_region` (TUYỆT ĐỐI KHÔNG DÙNG `c.country`).
 + Bảng `employees` (Bí danh bắt buộc: `e`):
   * Cột: `id` (Khóa chính), `first_name`, `last_name`, `email_address`, `job_title`, `city`.
   * Họ tên đầy đủ: `CONCAT(e.first_name, ' ', e.last_name) AS EmployeeName`.
   * Vị trí công việc / Chức danh: `e.job_title` (TUYỆT ĐỐI KHÔNG DÙNG bảng `titles`, `dept_emp`, `departments`, `salaries`!).
   * Liên kết với hóa đơn (invoices): `employees e JOIN orders o ON e.id = o.employee_id JOIN invoices i ON o.id = i.order_id`.
 + MẪU CHUẨN TOP N SẢN PHẨM CÓ DOANH THU CAO NHẤT (Top Products by Revenue):
   SELECT 
       p.product_name AS Product,
       ROUND(SUM(od.quantity * od.unit_price * (1 - od.discount)), 2) AS TotalRevenue
   FROM order_details od
   JOIN products p ON od.product_id = p.id
   GROUP BY p.id, p.product_name
   ORDER BY TotalRevenue DESC
   LIMIT 5;
 + MẪU CHUẨN DOANH SỐ THEO NHÂN VIÊN (Top Sales by Employee):
   SELECT 
       CONCAT(e.first_name, ' ', e.last_name) AS EmployeeName,
       ROUND(SUM(od.quantity * od.unit_price * (1 - od.discount)), 2) AS TotalSales,
       COUNT(DISTINCT o.id) AS TotalOrders
   FROM orders o
   JOIN order_details od ON o.id = od.order_id
   JOIN employees e ON o.employee_id = e.id
   GROUP BY e.id, EmployeeName
   ORDER BY TotalSales DESC
   LIMIT 5;
 + MẪU CHUẨN DOANH THU THEO QUỐC GIA (Revenue by Country):
   SELECT 
       c.country_region AS Country,
       COUNT(DISTINCT o.id) AS TotalOrders,
       ROUND(SUM(od.quantity * od.unit_price * (1 - od.discount)), 2) AS TotalRevenue
   FROM customers c
   JOIN orders o ON c.id = o.customer_id
   JOIN order_details od ON o.id = od.order_id
   GROUP BY c.country_region
   ORDER BY TotalRevenue DESC;
 + CẢNH BÁO BẮT BUỘC:
   1. Tên bảng luôn là số nhiều: `products`, `order_details`, `orders`, `customers`, `employees`!
   2. Khóa chính của `products`, `orders`, `customers`, `employees` đều là `id`!
   3. Cột giá là `unit_price`, cột quốc gia là `country_region`!"""


CHOCOLATES_PRODUCTS = [
    '50% Dark Bites', '70% Dark Bites', '85% Dark Bars', '99% Dark & Pure',
    'After Nines', 'Almond Choco', "Baker's Choco Chips", 'Caramel Stuffed Bars',
    'Choco Coated Almonds', 'Drinking Coco', 'Eclairs', 'Fruit & Nut Bars',
    'Manuka Honey Choco', 'Milk Bars', 'Mint Chip Choco', 'Orange Choco',
    'Organic Choco Syrup', 'Peanut Butter Cubes', 'Raspberry Choco',
    'Smooth Sliky Salty', 'Spicy Special Slims', 'White Choc'
]


CHOCOLATES_PEOPLE = [
    'Andria Kimpton', 'Barr Faughny', 'Benny Karolovsky', 'Beverie Moffet', 'Brien Boise',
    'Camilla Castle', 'Ches Bonnell', 'Curtice Advani', 'Dennison Crosswaite', 'Dotty Strutley',
    'Dyna Doucette', 'Ebonee Roxburgh', 'Gigi Bohling', 'Gray Seamon', 'Gunar Cockshoot',
    'Husein Augar', 'Jan Morforth', 'Janene Hairsine', 'Jehu Rudeforth', 'Kaine Padly',
    'Karlen McCaffrey', 'Kelci Walkden', 'Madelene Upcott', 'Mallorie Waber', "Marney O'Breen",
    'Niall Selesnick', 'Oby Sorrel', 'Orton Livick', 'Rafaelita Blaksland', 'Roddy Speechley',
    'Van Tuxwell', "Wilone O'Kielt", 'Zach Polon'
]


def match_chocolates_specific_product(text: str):
    """Khớp tên sản phẩm cụ thể trong CSDL Chocolates từ văn bản người dùng hoặc SQL."""
    if not text:
        return None
    t_clean = re.sub(r"['’\"`]", "", text.lower())
    for prod in sorted(CHOCOLATES_PRODUCTS, key=len, reverse=True):
        p_clean = re.sub(r"['’\"`]", "", prod.lower())
        if p_clean in t_clean:
            return prod
    for pct, prod in [("85%", "85% Dark Bars"), ("70%", "70% Dark Bites"), ("50%", "50% Dark Bites"), ("99%", "99% Dark & Pure")]:
        if pct in text:
            return prod
    return None


def match_chocolates_specific_person(text: str):
    """Khớp tên nhân viên bán hàng cụ thể trong CSDL Chocolates."""
    if not text:
        return None
    t_clean = re.sub(r"['’\"`]", "", text.lower())
    for person in sorted(CHOCOLATES_PEOPLE, key=len, reverse=True):
        p_clean = re.sub(r"['’\"`]", "", person.lower())
        if p_clean in t_clean:
            return person
        parts = person.split()
        for part in parts:
            if len(part) >= 5 and re.search(rf"\b{re.escape(part.lower())}\b", t_clean):
                return person
    return None


def match_chocolates_specific_country(text: str):
    """Khớp tên quốc gia/thị trường cụ thể trong CSDL Chocolates."""
    if not text:
        return None
    t_clean = text.lower()
    country_patterns = {
        "india": "India", "ấn độ": "India", "an do": "India",
        "usa": "USA", "mỹ": "USA", "hoa kỳ": "USA", "united states": "USA",
        "canada": "Canada",
        "new zealand": "New Zealand",
        "australia": "Australia", "úc": "Australia",
        "uk": "UK", "nước anh": "UK", "vương quốc anh": "UK", "united kingdom": "UK"
    }
    for cp_key, cp_val in country_patterns.items():
        if re.search(rf"\b{re.escape(cp_key)}\b", t_clean):
            return cp_val
    return None


def match_chocolates_specific_team(text: str):
    """Khớp tên đội ngũ/team kinh doanh cụ thể trong CSDL Chocolates (Delish, Yummies, Jucies)."""
    if not text:
        return None
    t_clean = text.lower()
    team_patterns = {
        "delish": "Delish",
        "yummies": "Yummies",
        "jucies": "Jucies",
    }
    for tp_key, tp_val in team_patterns.items():
        if re.search(rf"\b{re.escape(tp_key)}\b", t_clean):
            return tp_val
    return None


def parse_top_bottom_extremes(user_query: str) -> tuple[bool, int, int]:
    """Nhận diện câu hỏi yêu cầu đồng thời cả nhóm Cao Nhất (Top N) VÀ nhóm Thấp Nhất (Bottom M)
    trên ngôn ngữ tự nhiên (Tiếng Việt & Tiếng Anh).
    Trả về: (is_dual_extreme, top_n, bottom_n)
    """
    if not user_query:
        return False, 0, 0
    q_low = user_query.lower().strip()

    # 1. Loại trừ các câu hỏi giao thoa đơn tập (nhưng/mà lại), bách phân vị (top 10%), hoặc biến động qua các tháng
    if any(k in q_low for k in ["nhưng", "mà lại", "tuy nhiên", "trong nhóm", "trong số", "bách phân vị", "percentile"]):
        return False, 0, 0
    if re.search(r"\btop\s*\d+\s*(?:%|phần\s*trăm|percent)", q_low):
        return False, 0, 0
    if any(k in q_low for k in ["sự thay đổi", "biến động", "dao động", "biên độ", "volatility", "fluctuation"]) and any(k in q_low for k in ["trong các tháng", "qua các tháng", "giữa các tháng", "theo tháng"]):
        return False, 0, 0

    # Nếu câu hỏi hỏi về khoảng cách/chênh lệch chung (spread) mà không yêu cầu lấy N thực thể cụ thể
    if any(k in q_low for k in ["chênh lệch", "khoảng cách", "biên độ", "phân hóa", "disparity", "spread", "gap"]):
        if not re.search(r"\b(?:top\s*\d+|bottom\s*\d+|\d+\s+(?:sản phẩm|nhân viên|nhân sự|khách hàng|quốc gia|thị trường|phòng ban|chức danh|bộ phim|mặt hàng))\b", q_low):
            return False, 0, 0

    # 2. Kiểm tra sự xuất hiện đồng thời của tính từ cực đại (High) và tính từ cực tiểu (Low)
    high_regex = r"\b(cao nhất|lớn nhất|nhiều nhất|tốt nhất|bán chạy nhất|nhiều hộp nhất|nhiều đơn nhất|đắt nhất|hiệu quả nhất|lâu năm nhất|lâu nhất|dẫn đầu|đứng đầu|lãi nhất|highest|largest|most|best|top\s+selling)\b"
    low_regex = r"\b(thấp nhất|nhỏ nhất|kém nhất|bán chậm nhất|ít hộp nhất|ít đơn nhất|rẻ nhất|tệ nhất|ngắn nhất|cuối bảng|đội sổ|lowest|smallest|least|worst|bottom)\b|\bít nhất\b(?!\s*\d+)"

    m_high = re.search(high_regex, q_low)
    m_low = re.search(low_regex, q_low)
    has_top_bottom_pair = bool(re.search(r"\btop\b", q_low) and re.search(r"\bbottom\b", q_low))

    if not ((m_high and m_low) or has_top_bottom_pair):
        return False, 0, 0

    # 3. Yêu cầu có từ nối liên kết hai vế
    if not re.search(r"\b(và|cùng|với|hoặc|hay|vs|and)\b|[,;&]", q_low):
        return False, 0, 0

    # 4. Trích xuất số lượng N (cao nhất) và M (thấp nhất), loại bỏ năm/quý/tháng/%
    q_num = re.sub(r"\b(?:19\d{2}|20\d{2})\b", " ", q_low)
    q_num = re.sub(r"\b(?:năm|year)\s*\d+\b", " ", q_num)
    q_num = re.sub(r"\b(?:quý|quarter|q)\s*[1-4]\b", " ", q_num)
    q_num = re.sub(r"\b(?:tháng|month)\s*(?:1[0-2]|[1-9])\b", " ", q_num)
    q_num = re.sub(r"\b\d+(?:[.,]\d+)?\s*(?:%|phần\s*trăm|percent|usd|\$|đô)\b", " ", q_num)

    nums = [int(x) for x in re.findall(r"\b(\d+)\b", q_num) if 1 <= int(x) <= 100]

    high_pos = m_high.start() if m_high else (re.search(r"\btop\b", q_low).start() if re.search(r"\btop\b", q_low) else 0)
    low_pos = m_low.start() if m_low else (re.search(r"\bbottom\b", q_low).start() if re.search(r"\bbottom\b", q_low) else 9999)
    high_first = high_pos <= low_pos

    if len(nums) >= 2:
        top_n, bottom_n = (nums[0], nums[1]) if high_first else (nums[1], nums[0])
    elif len(nums) == 1:
        top_n = bottom_n = nums[0]
    else:
        top_n = bottom_n = 1

    return True, top_n, bottom_n

