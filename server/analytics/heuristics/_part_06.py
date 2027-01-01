from __future__ import annotations
from server.analytics.heuristics._imports import *  # noqa: F401,F403

def humanize_name_vi(name: str) -> str:
    """Chuyển đổi tên bảng hoặc tên cột kỹ thuật (e.g. order_date, total_amount, g_moi, T Tiền) sang cụm từ tiếng Việt tự nhiên."""
    if not name:
        return ""
    s = str(name).strip()
    norm = re.sub(r"[^a-zA-Z0-9]", "", s).lower()
    try:
        from server.shared.column_labels import expand_vn_abbreviations

        if norm not in ("sotien", "tongsotien", "thanhtien", "tongdoanhthu", "tongdoanhso"):
            abbr_hit = expand_vn_abbreviations(s)
            if abbr_hit:
                return abbr_hit
    except Exception:
        pass

    if any(c in s for c in "áàảãạăắằẳẵặâấầẩẫậéèẻẽẹêếềểễệóòỏõọôốồổỗộơớờởỡợúùủũụưứừửữựíìỉĩịđýỳỷỹỵÁÀẢÃẠĂẮẰẲẴẶÂẤẦẨẪẬÉÈẺẼẸÊẾỀỂỄỆÓÒỎÕỌÔỐỒỔỖỘƠỚỜỞỠỢÚÙỦŨỤƯỨỪỬỮỰÍÌỈĨỊĐÝỲỶỸỴ"):
        return s
    vi_terms = {
        "sales": "Doanh số",
        "totalsales": "Tổng doanh số",
        "revenue": "Doanh thu",
        "totalrevenue": "Tổng Doanh Thu",
        "tongdoanhthu": "Tổng Doanh Thu",
        "tongdoanhso": "Tổng Doanh Số",
        "sodonhople": "Số Đơn Hợp Lệ",
        "sodonhole": "Số Đơn Hợp Lệ",
        "donhople": "Đơn Hợp Lệ",
        "donhole": "Đơn Hợp Lệ",
        "sodonhang": "Số Đơn Hàng",
        "sodon": "Số Đơn",
        "soluongdon": "Số Lượng Đơn",
        "soluongdonhang": "Số Lượng Đơn Hàng",
        "soluongmon": "Số Lượng Món",
        "somon": "Số Món",
        "amount": "Số tiền",
        "totalamount": "Tổng tiền",
        "price": "Đơn giá",
        "unitprice": "Đơn giá",
        "cost": "Chi phí",
        "totalcost": "Tổng chi phí",
        "profit": "Lợi nhuận",
        "netprofit": "Lợi nhuận ròng",
        "salary": "Mức lương",
        "currentsalary": "Lương hiện tại",
        "totalsalary": "Tổng quỹ lương",
        "payroll": "Quỹ lương",
        "boxes": "Số lượng hộp",
        "totalboxes": "Tổng số hộp",
        "quantity": "Số lượng",
        "qty": "Số lượng",
        "orders": "Đơn hàng",
        "ordercount": "Số lượng đơn",
        "products": "Sản phẩm",
        "productname": "Sản phẩm",
        "category": "Nhóm hàng",
        "categoryname": "Danh mục",
        "team": "Team kinh doanh",
        "teamname": "Đội ngũ",
        "geo": "Thị trường",
        "country": "Quốc gia",
        "city": "Thành phố",
        "region": "Khu vực",
        "location": "Địa điểm",
        "department": "Phòng ban",
        "deptname": "Phòng ban",
        "title": "Chức danh",
        "jobtitle": "Vị trí công việc",
        "employees": "Nhân sự",
        "employeeschangeddepartment": "Số nhân sự đổi phòng ban",
        "transferredincount": "Số nhân viên chuyển đến",
        "transferredoutcount": "Số nhân viên chuyển đi",
        "transferredcount": "Số lượng nhân sự chuyển phòng",
        "fullname": "Họ và tên",
        "salesperson": "Chuyên viên bán hàng",
        "customers": "Khách hàng",
        "customername": "Khách hàng",
        "students": "Học viên",
        "courses": "Khóa học",
        "grades": "Điểm số",
        "patients": "Bệnh nhân",
        "doctors": "Bác sĩ",
        "doctorname": "Bác sĩ",
        "appointments": "Lịch hẹn khám",
        "appointmentdate": "Ngày khám",
        "flights": "Chuyến bay",
        "flightnumber": "Mã chuyến bay",
        "airports": "Sân bay",
        "airline": "Hãng bay",
        "airlinename": "Hãng bay",
        "airlines": "Hãng bay",
        "tickets": "Vé máy bay",
        "ticketprice": "Giá vé",
        "farepaid": "Tiền vé",
        "fare": "Giá vé",
        "seatclass": "Hạng ghế",
        "durationminutes": "Thời lượng bay (Phút)",
        "duration": "Thời lượng",
        "departuretime": "Thời gian khởi hành",
        "arrivaltime": "Thời gian hạ cánh",
        "accounts": "Tài khoản",
        "transactions": "Giao dịch",
        "invoices": "Hóa đơn",
        "status": "Trạng thái",
        "type": "Loại hình",
        "branch": "Chi nhánh",
        "rating": "Điểm đánh giá",
        "score": "Điểm số",
        "balance": "Số dư",
        "gender": "Giới tính",
        "hiredate": "Năm tuyển dụng",
        "saledate": "Thời gian bán",
        "orderdate": "Ngày đặt hàng",
        "createdat": "Thời gian tạo",
        "date": "Thời gian",
        "year": "Năm",
        "month": "Tháng",
        "quarter": "Quý",
        "fee": "Phí dịch vụ",
        "age": "Độ tuổi",
        "nhom": "Nhóm",
        "giatritrungbinh": "Giá Trị Trung Bình",
        "giatricaonhat": "Giá Trị Cao Nhất",
        "giatrithapnhat": "Giá Trị Thấp Nhất",
        "dochenhlech": "Độ Chênh Lệch",
        "soluong": "Số Lượng",
        "soluonggiaodich": "Số Lượng Giao Dịch",
        "tonggiatri": "Tổng Giá Trị",
        "tenthucthe": "Tên Thực Thể",
        "thoigian": "Thời Gian",
        "sogiaodich": "Số Giao Dịch",
        "sanpham": "Sản Phẩm",
        "tensp": "Tên Sản Phẩm",
        "donhang": "Đơn Hàng",
        "khachhang": "Khách Hàng",
        "chitietdonhang": "Chi Tiết Đơn Hàng",
        "giavon": "Giá Vốn",
        "giaban": "Giá Bán",
        "ngaydat": "Ngày Đặt",
        "ngaydatdon": "Ngày Đặt Đơn",
        "ngayban": "Ngày Bán",
        "ngaygd": "Ngày Giao Dịch",
        "ngaynhap": "Ngày Nhập",
        "yensao": "Yến Sào",
        "toyen": "Tổ Yến",
        "thanhtien": "Thành Tiền",
        "tongtien": "Tổng Tiền",
        "doanhthu": "Doanh Thu",
        "doanhso": "Doanh Số",
        "dongia": "Đơn Giá",
        "tenmon": "Tên Món",
        "nhommon": "Nhóm Món",
        "nhomhang": "Nhóm Hàng",
        "danhmuc": "Danh Mục",
        "danhmucmon": "Danh Mục Món",
        "madon": "Mã Đơn",
        "trangthai": "Trạng Thái",
        "kenhban": "Kênh Bán",
        "conno": "Còn Nợ",
        "dathanhtoan": "Đã Thanh Toán",
        "tenthuoc": "Tên Thuốc",
        "nhomthuoc": "Nhóm Thuốc",
        "tenkhachhang": "Tên Khách Hàng",
        "vatlieu": "Vật Liệu",
        "sotien": "Số Tiền",
        "tongsotien": "Tổng Số Tiền",
        "sodu": "Số Dư",
        "saoke": "Sao Kê",
        "khoanchi": "Khoản Chi",
        "nguonthu": "Nguồn Thu",
        "nguoithuchien": "Người Thực Hiện",
        "nguoichi": "Người Chi",
        "nguoidung": "Người Dùng",
        "nguoimung": "Người Mừng",
        "thanhvien": "Thành Viên",
        "dichvu": "Dịch Vụ",
    }
    if norm in vi_terms:
        return vi_terms[norm]

    try:
        from server.shared.column_labels import expand_vn_abbreviations

        abbr_hit = expand_vn_abbreviations(s)
        if abbr_hit:
            return abbr_hit
    except Exception:
        pass

    clean = re.sub(r"([a-z])([A-Z])", r"\1 \2", s).replace("_", " ").strip().title()
    restored = restore_vietnamese_diacritics(clean)
    if restored != clean:
        return restored

    # Nhận diện theo từ khóa thành phần (cho tên cột tiếng Anh thuần túy)
    if any(k in norm for k in ["price", "gia", "dongia"]):
        return "Đơn giá"
    if any(k in norm for k in ["cost", "chiphi", "giavon"]):
        return "Chi phí"
    if any(k in norm for k in ["profit", "loinhuan", "lai"]):
        return "Lợi nhuận"
    if any(k in norm for k in ["sales", "doanhso", "revenue", "doanhthu"]):
        return "Tổng Doanh Thu" if "tong" in norm or "total" in norm else "Doanh thu"
    if any(k in norm for k in ["salary", "luong", "payroll", "thunhap"]):
        return "Mức lương"
    if any(k in norm for k in ["count", "soluong", "qty", "quantity"]):
        return "Số lượng"
    if any(k in norm for k in ["date", "ngay"]):
        return "Ngày"
    if any(k in norm for k in ["time", "gio", "thoigian"]):
        return "Thời gian"

    return restored


def humanize_name_en(name: str) -> str:
    """Chuyển đổi tên bảng hoặc tên cột kỹ thuật (e.g. order_date, total_amount) sang cụm từ tiếng Anh tự nhiên."""
    if not name:
        return ""
    s = str(name).strip()
    norm = re.sub(r"[^a-zA-Z0-9]", "", s).lower()
    en_terms = {
        "sales": "Sales",
        "totalsales": "Total Sales",
        "revenue": "Revenue",
        "amount": "Amount",
        "totalamount": "Total Amount",
        "price": "Price",
        "unitprice": "Unit Price",
        "cost": "Cost",
        "totalcost": "Total Cost",
        "profit": "Profit",
        "netprofit": "Net Profit",
        "salary": "Salary",
        "currentsalary": "Current Salary",
        "totalsalary": "Total Payroll",
        "payroll": "Payroll",
        "boxes": "Boxes",
        "totalboxes": "Total Boxes",
        "quantity": "Quantity",
        "qty": "Quantity",
        "orders": "Orders",
        "totalorders": "Total Orders",
        "count": "Count",
        "headcount": "Headcount",
        "employees": "Employees",
        "employee": "Employee",
        "departments": "Departments",
        "department": "Department",
        "deptname": "Department",
        "deptno": "Department Code",
        "empno": "Employee ID",
        "firstname": "First Name",
        "lastname": "Last Name",
        "gender": "Gender",
        "birthdate": "Birth Date",
        "hiredate": "Hire Date",
        "fromdate": "From Date",
        "todate": "To Date",
        "title": "Title",
        "product": "Product",
        "products": "Products",
        "category": "Category",
        "team": "Team",
        "salesperson": "Salesperson",
        "geo": "Region / Country",
        "customers": "Customers",
        "customer": "Customer",
        "date": "Date",
        "orderdate": "Order Date",
        "year": "Year",
        "month": "Month",
        "quarter": "Quarter",
        "fee": "Service Fee",
        "age": "Age",
    }
    if norm in en_terms:
        return en_terms[norm]
    clean = re.sub(r"([a-z])([A-Z])", r"\1 \2", s).replace("_", " ").strip().title()
    return clean

