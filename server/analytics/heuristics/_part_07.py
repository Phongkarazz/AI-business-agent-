from __future__ import annotations
from server.analytics.heuristics._imports import *  # noqa: F401,F403

def parse_schema_elements(tables: list[str], schema_context: str = "") -> dict:
    """Tự động phân tích sâu toàn bộ CSDL đang kết nối: Trích xuất Bảng, Cột đo lường, Cột thời gian, Chiều phân loại và Dữ liệu mẫu."""
    tbl_cols_map = {}
    time_cols = []
    metric_cols = []
    dim_cols = []
    entity_cols = []
    sample_values = {}

    # 1. Bóc tách danh sách cột từ schema_context
    lines = (schema_context or "").splitlines()
    curr_tbl = None
    for line in lines:
        l_str = line.strip()
        tbl_dm_match = re.match(r"^-\s*Bảng\s*[`'\"]?(\w+)[`'\"]?\s*\(\d+\s*dòng[^:]*\):\s*$", l_str, re.IGNORECASE)
        tbl_match = re.match(r"^-\s*Bảng\s*[`'\"]?(\w+)[`'\"]?:\s*(.*)$", l_str, re.IGNORECASE)
        if tbl_dm_match:
            curr_tbl = tbl_dm_match.group(1)
            tbl_cols_map.setdefault(curr_tbl, [])
        elif l_str.startswith("Cột:") and curr_tbl:
            raw_parts = l_str[len("Cột:"):].split("|")
            cols = []
            for c_part in raw_parts:
                c_clean = c_part.strip().split("(")[0].split()[0].replace("`", "").replace("'", "").replace('"', "").strip()
                if c_clean:
                    cols.append(c_clean)
            if cols:
                tbl_cols_map[curr_tbl] = cols
        elif tbl_match:
            t_name = tbl_match.group(1)
            raw_cols = tbl_match.group(2)
            curr_tbl = t_name
            cols = []
            for c_part in raw_cols.split(","):
                c_clean = c_part.split("(")[0].replace("`", "").replace("'", "").replace('"', "").strip()
                if c_clean:
                    cols.append(c_clean)
            tbl_cols_map[t_name] = cols
        elif l_str.startswith("• Bảng") and "cột" in l_str:
            # Trích xuất sample values: • Bảng `products` (cột `Category`): 'Bars', 'Bites'
            samp_match = re.search(r"Bảng\s*[`'\"]?(\w+)[`'\"]?\s*\(cột\s*[`'\"]?(\w+)[`'\"]?\):\s*(.*)$", l_str)
            if samp_match:
                c_name = samp_match.group(2)
                raw_samps = samp_match.group(3)
                s_list = [s.strip().strip("'\"`") for s in raw_samps.split(",") if s.strip()]
                if s_list:
                    sample_values[c_name.lower()] = s_list[:5]

    # Nếu không parse được từ text, dùng danh sách tables mặc định
    if not tbl_cols_map and tables:
        for t in tables:
            tbl_cols_map[t] = []

    # 2. Phân loại ngữ nghĩa cho tất cả các cột
    for t_name, cols in tbl_cols_map.items():
        for c in cols:
            c_low = c.lower()
            if is_id_like(c) and not any(k in c_low for k in ["name", "title", "spid", "pid"]):
                continue

            # Thời gian
            if any(k in c_low for k in ["date", "time", "year", "month", "quarter", "ngay", "nam", "thang", "created", "hire", "sale"]):
                if c not in time_cols:
                    time_cols.append(c)
            # Đo lường số liệu (Metrics)
            elif any(k in c_low for k in ["sales", "amount", "price", "cost", "profit", "salary", "boxes", "qty", "quantity", "revenue", "fee", "balance", "total", "spent", "fare", "count", "rating", "score", "duration", "hours", "tien", "luong", "doanh_thu", "doanh_so", "chi_phi", "so_luong", "thanh_tien", "tong_tien", "don_gia", "gia_ban", "gia_nhap", "gia_von", "con_no", "da_thanh_toan", "loi_nhuan"]):
                if c not in metric_cols:
                    metric_cols.append(c)
            # Chiều phân loại (Dimensions - đặt trước entity để không nuốt mất nhóm_món/danh_mục)
            elif any(k in c_low for k in ["category", "type", "status", "country", "city", "geo", "region", "team", "department", "dept", "branch", "gender", "segment", "class", "genre", "trang_thai", "loai", "phong_ban", "quoc_gia", "seat", "nhom_", "nhom", "danh_muc", "khu_vuc", "kenh"]):
                if c not in dim_cols:
                    dim_cols.append(c)
            # Tên thực thể
            elif any(k in c_low for k in [
                "name", "title", "salesperson", "fullname", "product", "customer", "employee",
                "patient", "doctor", "student", "airline", "passenger", "ten_", "ten", "mon",
                "thuoc", "vat_lieu", "khach", "nha_cung_cap", "nguoi_thuc_hien", "nguoi_chi",
                "nguoi_dung", "nguoi_nhan", "nguoi_mung", "thanh_vien", "chu_tai_khoan",
                "khoan_chi", "nguon_thu", "dich_vu", "k_muc", "ma_do",
            ]) or c_low in {"tho", "tho_chinh"}:
                if c not in entity_cols:
                    entity_cols.append(c)
            else:
                # Phân loại bổ sung
                if len(cols) <= 4 and c not in dim_cols:
                    dim_cols.append(c)

    # Sắp xếp ưu tiên: Các chỉ số tiền tệ / tài chính / doanh thu chủ đạo lên đầu
    def _metric_priority(m: str) -> int:
        ml = m.lower()
        if any(k in ml for k in ["revenue", "sales", "totalamount", "amount", "totalsales", "salary", "totalsalary", "profit", "thanh_tien", "doanh_thu", "tong_tien", "doanh_so", "tien_hang", "loi_nhuan", "fare", "ticket_price"]):
            return 0
        if any(k in ml for k in ["cost", "fee", "balance", "boxes", "quantity", "qty", "orders", "so_luong", "don_gia", "gia_ban", "con_no", "da_thanh_toan", "price"]):
            return 1
        return 2

    metric_cols = sorted(metric_cols, key=_metric_priority)

    def _dim_priority(d: str) -> int:
        dl = d.lower()
        if any(k in dl for k in ["category", "department", "dept", "team", "airline", "country", "city", "branch", "type", "nhom", "danh_muc", "khu_vuc", "kenh"]):
            return 0
        if any(k in dl for k in ["status", "trang_thai", "gender", "seat", "role", "segment"]):
            return 1
        return 2

    dim_cols = sorted(dim_cols, key=_dim_priority)

    return {
        "tables": list(tbl_cols_map.keys()) or tables,
        "tbl_cols_map": tbl_cols_map,
        "time_cols": time_cols,
        "metric_cols": metric_cols,
        "dim_cols": dim_cols,
        "entity_cols": entity_cols,
        "sample_values": sample_values
    }


def _svg_icon(name: str, color: str = "#00F0FF") -> str:
    """Trả về SVG icon chuẩn Lucide tối giản, sắc nét cho SaaS cao cấp."""
    icons = {
        "trend": f'<svg width="15" height="15" viewBox="0 0 24 24" fill="none" stroke="{color}" stroke-width="2.2" stroke-linecap="round" stroke-linejoin="round" style="vertical-align:-2px; margin-right:4px;"><polyline points="23 6 13.5 15.5 8.5 10.5 1 18"></polyline><polyline points="17 6 23 6 23 12"></polyline></svg>',
        "calendar": f'<svg width="15" height="15" viewBox="0 0 24 24" fill="none" stroke="{color}" stroke-width="2.2" stroke-linecap="round" stroke-linejoin="round" style="vertical-align:-2px; margin-right:4px;"><rect x="3" y="4" width="18" height="18" rx="2" ry="2"></rect><line x1="16" y1="2" x2="16" y2="6"></line><line x1="8" y1="2" x2="8" y2="6"></line><line x1="3" y1="10" x2="21" y2="10"></line></svg>',
        "peak": f'<svg width="15" height="15" viewBox="0 0 24 24" fill="none" stroke="{color}" stroke-width="2.2" stroke-linecap="round" stroke-linejoin="round" style="vertical-align:-2px; margin-right:4px;"><polygon points="12 2 15.09 8.26 22 9.27 17 14.14 18.18 21.02 12 17.77 5.82 21.02 7 14.14 2 9.27 8.91 8.26 12 2"></polygon></svg>',
        "ranking": f'<svg width="15" height="15" viewBox="0 0 24 24" fill="none" stroke="{color}" stroke-width="2.2" stroke-linecap="round" stroke-linejoin="round" style="vertical-align:-2px; margin-right:4px;"><circle cx="12" cy="8" r="7"></circle><polyline points="8.21 13.89 7 23 12 20 17 23 15.79 13.88"></polyline></svg>',
        "layers": f'<svg width="15" height="15" viewBox="0 0 24 24" fill="none" stroke="{color}" stroke-width="2.2" stroke-linecap="round" stroke-linejoin="round" style="vertical-align:-2px; margin-right:4px;"><polygon points="12 2 2 7 12 12 22 7 12 2"></polygon><polyline points="2 17 12 22 22 17"></polyline><polyline points="2 12 12 17 22 12"></polyline></svg>',
        "balance": f'<svg width="15" height="15" viewBox="0 0 24 24" fill="none" stroke="{color}" stroke-width="2.2" stroke-linecap="round" stroke-linejoin="round" style="vertical-align:-2px; margin-right:4px;"><line x1="12" y1="3" x2="12" y2="21"></line><path d="M17 7l4 4-4 4"></path><path d="M7 17l-4-4 4-4"></path></svg>',
        "target": f'<svg width="15" height="15" viewBox="0 0 24 24" fill="none" stroke="{color}" stroke-width="2.2" stroke-linecap="round" stroke-linejoin="round" style="vertical-align:-2px; margin-right:4px;"><circle cx="12" cy="12" r="10"></circle><circle cx="12" cy="12" r="6"></circle><circle cx="12" cy="12" r="2"></circle></svg>',
        "dollar": f'<svg width="15" height="15" viewBox="0 0 24 24" fill="none" stroke="{color}" stroke-width="2.2" stroke-linecap="round" stroke-linejoin="round" style="vertical-align:-2px; margin-right:4px;"><line x1="12" y1="1" x2="12" y2="23"></line><path d="M17 5H9.5a3.5 3.5 0 0 0 0 7h5a3.5 3.5 0 0 1 0 7H6"></path></svg>',
        "search": f'<svg width="15" height="15" viewBox="0 0 24 24" fill="none" stroke="{color}" stroke-width="2.2" stroke-linecap="round" stroke-linejoin="round" style="vertical-align:-2px; margin-right:4px;"><circle cx="11" cy="11" r="8"></circle><line x1="21" y1="21" x2="16.65" y2="16.65"></line></svg>',
        "chart": f'<svg width="15" height="15" viewBox="0 0 24 24" fill="none" stroke="{color}" stroke-width="2.2" stroke-linecap="round" stroke-linejoin="round" style="vertical-align:-2px; margin-right:4px;"><line x1="18" y1="20" x2="18" y2="10"></line><line x1="12" y1="20" x2="12" y2="4"></line><line x1="6" y1="20" x2="6" y2="14"></line></svg>',
        "activity": f'<svg width="15" height="15" viewBox="0 0 24 24" fill="none" stroke="{color}" stroke-width="2.2" stroke-linecap="round" stroke-linejoin="round" style="vertical-align:-2px; margin-right:4px;"><polyline points="22 12 18 12 15 21 9 3 6 12 2 12"></polyline></svg>'
    }
    return icons.get(name, icons["chart"])

