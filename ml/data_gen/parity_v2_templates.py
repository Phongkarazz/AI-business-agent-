"""Multi-domain SQL template generators & hard-negative DPO builders for Veraxus Parity v2."""

from __future__ import annotations

import random
from typing import Any, Dict, List


def _fmt_sql(template: str, **vals: Any) -> str:
    """Substitute trusted static template placeholders into synthetic training SQL strings."""
    result = template
    for key, val in vals.items():
        result = result.replace("{" + key + "}", str(val))
    return result.strip()


def _rec(
    source: str,
    query: str,
    sql: str,
    *,
    lang: str = "vi",
    category: str = "general",
    history: List[Dict[str, Any]] | None = None,
    unanswerable: bool = False,
) -> Dict[str, Any]:
    return {
        "source": source,
        "query": query,
        "sql": sql.strip(),
        "lang": lang,
        "category": category,
        "history": history or [],
        "unanswerable": unanswerable,
    }


def build_chocolate_candidates() -> List[Dict[str, Any]]:
    out: List[Dict[str, Any]] = []
    years = ["2021", "2022", "2023"]
    regions = ["APAC", "Americas", "Europe"]
    geos = ["India", "USA", "UK", "Canada", "Australia", "New Zealand"]
    cats = ["Bars", "Bites", "Other"]
    teams = ["Yummies", "Delish", "Jucies"]
    top_ns = [3, 4, 5, 6, 8, 10]
    metrics = [
        ("SUM(s.Amount)", "tổng giá trị bán hàng", "total sales value"),
        ("SUM(s.Boxes)", "tổng sản lượng hộp", "total boxes shipped"),
        ("COUNT(*)", "số lượt giao dịch", "number of transactions"),
        ("ROUND(SUM(s.Amount) * 1.0 / NULLIF(SUM(s.Boxes), 0), 2)", "giá trị bình quân mỗi hộp", "average revenue per box"),
    ]

    for expr, label_vi, label_en in metrics:
        for y in years:
            sql_y = _fmt_sql("SELECT {expr} AS MetricVal FROM sales s WHERE substr(s.SaleDate, 1, 4) = '{y}'", expr=expr, y=y)
            out.append(_rec("demo_chocolate", f"Cho biết {label_vi} trong năm {y}", sql_y, category="kpi"))
            out.append(_rec("demo_chocolate", f"What is the {label_en} for year {y}?", sql_y, lang="en", category="kpi"))
        for r in regions:
            sql_r = _fmt_sql("SELECT {expr} AS MetricVal FROM sales s JOIN geo g ON s.GeoID = g.GeoID WHERE g.Region = '{r}'", expr=expr, r=r)
            out.append(_rec("demo_chocolate", f"Tính {label_vi} tại vùng thị trường {r}", sql_r, category="multi_join"))
            out.append(_rec("demo_chocolate", f"Compute {label_en} in region {r}", sql_r, lang="en", category="multi_join"))
        for geo in geos:
            sql_g = _fmt_sql("SELECT {expr} AS MetricVal FROM sales s JOIN geo g ON s.GeoID = g.GeoID WHERE g.Geo = '{geo}'", expr=expr, geo=geo)
            out.append(_rec("demo_chocolate", f"Thống kê {label_vi} riêng nước {geo}", sql_g, category="multi_join"))
            for y in years:
                sql_gy = _fmt_sql("SELECT {expr} AS MetricVal FROM sales s JOIN geo g ON s.GeoID = g.GeoID WHERE g.Geo = '{geo}' AND substr(s.SaleDate, 1, 4) = '{y}'", expr=expr, geo=geo, y=y)
                out.append(_rec("demo_chocolate", f"Cho xem {label_vi} tại {geo} năm {y}", sql_gy, category="multi_join"))
        for c in cats:
            sql_c = _fmt_sql("SELECT {expr} AS MetricVal FROM sales s JOIN products pr ON s.PID = pr.PID WHERE pr.Category = '{c}'", expr=expr, c=c)
            out.append(_rec("demo_chocolate", f"Tính {label_vi} của dòng sản phẩm {c}", sql_c, category="multi_join"))
            for r in regions:
                sql_cr = _fmt_sql("SELECT {expr} AS MetricVal FROM sales s JOIN products pr ON s.PID = pr.PID JOIN geo g ON s.GeoID = g.GeoID WHERE pr.Category = '{c}' AND g.Region = '{r}'", expr=expr, c=c, r=r)
                out.append(_rec("demo_chocolate", f"Thống kê {label_vi} dòng {c} tại khu vực {r}", sql_cr, category="multi_join"))
                out.append(_rec("demo_chocolate", f"Show {label_en} for category {c} in {r}", sql_cr, lang="en", category="multi_join"))
        for t in teams:
            sql_t = _fmt_sql("SELECT {expr} AS MetricVal FROM sales s JOIN people pe ON s.SPID = pe.SPID WHERE pe.Team = '{t}'", expr=expr, t=t)
            out.append(_rec("demo_chocolate", f"Tính {label_vi} của team {t}", sql_t, category="multi_join"))
            for y in years:
                sql_ty = _fmt_sql("SELECT {expr} AS MetricVal FROM sales s JOIN people pe ON s.SPID = pe.SPID WHERE pe.Team = '{t}' AND substr(s.SaleDate, 1, 4) = '{y}'", expr=expr, t=t, y=y)
                out.append(_rec("demo_chocolate", f"Báo cáo {label_vi} cho team {t} trong năm {y}", sql_ty, category="multi_join"))

    for n in top_ns:
        for y in years:
            sql_py = _fmt_sql("SELECT pr.Product, SUM(s.Amount) AS TotalSales FROM sales s JOIN products pr ON s.PID = pr.PID WHERE substr(s.SaleDate, 1, 4) = '{y}' GROUP BY pr.Product ORDER BY TotalSales DESC LIMIT {n}", y=y, n=n)
            sql_ey = _fmt_sql("SELECT pe.Salesperson, SUM(s.Amount) AS TotalSales FROM sales s JOIN people pe ON s.SPID = pe.SPID WHERE substr(s.SaleDate, 1, 4) = '{y}' GROUP BY pe.Salesperson ORDER BY TotalSales DESC LIMIT {n}", y=y, n=n)
            out.append(_rec("demo_chocolate", f"Liệt kê {n} mặt hàng dẫn đầu về doanh thu trong năm {y}", sql_py, category="topn"))
            out.append(_rec("demo_chocolate", f"Top {n} selling products by revenue in {y}", sql_py, lang="en", category="topn"))
            out.append(_rec("demo_chocolate", f"Liệt kê {n} nhân sự có doanh số cao nhất năm {y}", sql_ey, category="topn"))
        for r in regions:
            sql_pr = _fmt_sql("SELECT pr.Product, SUM(s.Amount) AS TotalSales FROM sales s JOIN products pr ON s.PID = pr.PID JOIN geo g ON s.GeoID = g.GeoID WHERE g.Region = '{r}' GROUP BY pr.Product ORDER BY TotalSales DESC LIMIT {n}", r=r, n=n)
            sql_br = _fmt_sql("SELECT pr.Product, SUM(s.Boxes) AS TotalBoxes FROM sales s JOIN products pr ON s.PID = pr.PID JOIN geo g ON s.GeoID = g.GeoID WHERE g.Region = '{r}' GROUP BY pr.Product ORDER BY TotalBoxes DESC LIMIT {n}", r=r, n=n)
            sql_er = _fmt_sql("SELECT pe.Salesperson, SUM(s.Amount) AS TotalSales FROM sales s JOIN people pe ON s.SPID = pe.SPID JOIN geo g ON s.GeoID = g.GeoID WHERE g.Region = '{r}' GROUP BY pe.Salesperson ORDER BY TotalSales DESC LIMIT {n}", r=r, n=n)
            out.append(_rec("demo_chocolate", f"Top {n} sản phẩm bán tốt nhất ở {r}", sql_pr, category="multi_join"))
            out.append(_rec("demo_chocolate", f"Top {n} products by boxes sold in {r}", sql_br, lang="en", category="multi_join"))
            out.append(_rec("demo_chocolate", f"Danh sách {n} nhân viên dẫn đầu doanh thu vùng {r}", sql_er, category="multi_join"))
        for geo in geos:
            sql_pg = _fmt_sql("SELECT pr.Product, SUM(s.Amount) AS TotalSales FROM sales s JOIN products pr ON s.PID = pr.PID JOIN geo g ON s.GeoID = g.GeoID WHERE g.Geo = '{geo}' GROUP BY pr.Product ORDER BY TotalSales DESC LIMIT {n}", geo=geo, n=n)
            out.append(_rec("demo_chocolate", f"Xếp hạng {n} sản phẩm mang lại doanh thu cao nhất ở {geo}", sql_pg, category="multi_join"))

    for y in years:
        for r in regions:
            sql_tr = _fmt_sql("SELECT substr(s.SaleDate, 1, 7) AS Month, SUM(s.Amount) AS TotalSales FROM sales s JOIN geo g ON s.GeoID = g.GeoID WHERE g.Region = '{r}' AND substr(s.SaleDate, 1, 4) = '{y}' GROUP BY Month ORDER BY Month ASC", r=r, y=y)
            sql_tb = _fmt_sql("SELECT substr(s.SaleDate, 1, 7) AS Month, SUM(s.Boxes) AS TotalBoxes FROM sales s JOIN geo g ON s.GeoID = g.GeoID WHERE g.Region = '{r}' AND substr(s.SaleDate, 1, 4) = '{y}' GROUP BY Month ORDER BY Month ASC", r=r, y=y)
            out.append(_rec("demo_chocolate", f"Diễn biến doanh thu hàng tháng của vùng {r} năm {y}", sql_tr, category="trend"))
            out.append(_rec("demo_chocolate", f"Monthly sales boxes trend for {r} in {y}", sql_tb, lang="en", category="trend"))
        for c in cats:
            sql_tc = _fmt_sql("SELECT substr(s.SaleDate, 1, 7) AS Month, SUM(s.Amount) AS TotalSales FROM sales s JOIN products pr ON s.PID = pr.PID WHERE pr.Category = '{c}' AND substr(s.SaleDate, 1, 4) = '{y}' GROUP BY Month ORDER BY Month ASC", c=c, y=y)
            out.append(_rec("demo_chocolate", f"Chuỗi doanh thu theo tháng của nhóm {c} năm {y}", sql_tc, category="trend"))
        for t in teams:
            sql_tt = _fmt_sql("SELECT substr(s.SaleDate, 1, 7) AS Month, SUM(s.Amount) AS TotalSales FROM sales s JOIN people pe ON s.SPID = pe.SPID WHERE pe.Team = '{t}' AND substr(s.SaleDate, 1, 4) = '{y}' GROUP BY Month ORDER BY Month ASC", t=t, y=y)
            out.append(_rec("demo_chocolate", f"Kiểm tra bất thường doanh số từng tháng của đội {t} năm {y}", sql_tt, category="anomaly"))
        for geo in geos:
            sql_tg = _fmt_sql("SELECT substr(s.SaleDate, 1, 7) AS Month, SUM(s.Amount) AS TotalSales FROM sales s JOIN geo g ON s.GeoID = g.GeoID WHERE g.Geo = '{geo}' AND substr(s.SaleDate, 1, 4) = '{y}' GROUP BY Month ORDER BY Month ASC", geo=geo, y=y)
            out.append(_rec("demo_chocolate", f"Biến động doanh thu từng tháng tại {geo} năm {y}", sql_tg, category="trend"))

    for y in years:
        for r in regions:
            sql_cte = _fmt_sql(
                "WITH SalesAgg AS (SELECT GeoID, SUM(Amount) AS TotalSales FROM sales WHERE substr(SaleDate, 1, 4) = '{y}' GROUP BY GeoID), "
                "TicketAgg AS (SELECT GeoID, COUNT(DISTINCT TicketID) AS TicketCount FROM crm_tickets WHERE substr(CreatedAt, 1, 4) = '{y}' GROUP BY GeoID) "
                "SELECT g.Geo, sa.TotalSales, ta.TicketCount FROM geo g JOIN SalesAgg sa ON g.GeoID = sa.GeoID JOIN TicketAgg ta ON g.GeoID = ta.GeoID WHERE g.Region = '{r}'",
                y=y, r=r,
            )
            out.append(_rec("demo_chocolate", f"Đối chiếu doanh số bán hàng và số ticket chăm sóc khách hàng vùng {r} năm {y}", sql_cte, category="multi_join"))
        for ttype in ("Bug", "Sales", "Features"):
            sql_tp = _fmt_sql("SELECT g.Geo, COUNT(DISTINCT t.TicketID) AS TicketCount FROM crm_tickets t JOIN geo g ON t.GeoID = g.GeoID WHERE t.Type = '{tt}' AND substr(t.CreatedAt, 1, 4) = '{y}' GROUP BY g.Geo", tt=ttype, y=y)
            sql_trh = _fmt_sql("SELECT t.Channel, ROUND(AVG(t.FullResolveHours), 2) AS AvgResolveHours FROM crm_tickets t WHERE t.Type = '{tt}' AND substr(t.CreatedAt, 1, 4) = '{y}' GROUP BY t.Channel", tt=ttype, y=y)
            out.append(_rec("demo_chocolate", f"Thống kê số lượng ticket loại {ttype} theo từng quốc gia năm {y}", sql_tp, category="multi_join"))
            out.append(_rec("demo_chocolate", f"Thời gian xử lý hoàn tất TB của ticket {ttype} theo kênh trong năm {y}", sql_trh, category="multi_join"))
        for st in ("Solved", "Open", "Responded", "Created"):
            sql_st = _fmt_sql("SELECT t.CustomerType, COUNT(t.TicketID) AS TicketCount FROM crm_tickets t WHERE t.Status = '{st}' AND substr(t.CreatedAt, 1, 4) = '{y}' GROUP BY t.CustomerType", st=st, y=y)
            out.append(_rec("demo_chocolate", f"Đếm ticket trạng thái {st} theo loại khách hàng năm {y}", sql_st, category="kpi"))

    h_prod = [{"query": "Liệt kê 6 sản phẩm bán chạy nhất", "sql": "SELECT pr.Product, SUM(s.Amount) AS TotalSales FROM sales s JOIN products pr ON s.PID = pr.PID GROUP BY pr.Product ORDER BY TotalSales DESC LIMIT 6", "columns": ["Product", "TotalSales"], "row_count": 6}]
    h_emp = [{"query": "Danh sách 4 nhân sự doanh thu cao nhất", "sql": "SELECT pe.Salesperson, SUM(s.Amount) AS TotalSales FROM sales s JOIN people pe ON s.SPID = pe.SPID GROUP BY pe.Salesperson ORDER BY TotalSales DESC LIMIT 4", "columns": ["Salesperson", "TotalSales"], "row_count": 4}]
    for r in regions:
        for y in years:
            sql_mp = _fmt_sql("SELECT pr.Product, SUM(s.Amount) AS TotalSales FROM sales s JOIN products pr ON s.PID = pr.PID JOIN geo g ON s.GeoID = g.GeoID WHERE g.Region = '{r}' AND substr(s.SaleDate, 1, 4) = '{y}' GROUP BY pr.Product ORDER BY TotalSales DESC LIMIT 6", r=r, y=y)
            sql_me = _fmt_sql("SELECT pe.Salesperson, SUM(s.Amount) AS TotalSales FROM sales s JOIN people pe ON s.SPID = pe.SPID JOIN geo g ON s.GeoID = g.GeoID WHERE g.Region = '{r}' AND substr(s.SaleDate, 1, 4) = '{y}' GROUP BY pe.Salesperson ORDER BY TotalSales DESC LIMIT 4", r=r, y=y)
            out.append(_rec("demo_chocolate", f"Lọc riêng vùng {r} năm {y} nhé", sql_mp, category="multi_turn", history=h_prod))
            out.append(_rec("demo_chocolate", f"Filter to {r} in {y} only", sql_me, lang="en", category="multi_turn", history=h_emp))
    for geo in geos:
        sql_mgp = _fmt_sql("SELECT pr.Product, SUM(s.Amount) AS TotalSales FROM sales s JOIN products pr ON s.PID = pr.PID JOIN geo g ON s.GeoID = g.GeoID WHERE g.Geo = '{geo}' GROUP BY pr.Product ORDER BY TotalSales DESC LIMIT 6", geo=geo)
        sql_mge = _fmt_sql("SELECT pe.Salesperson, SUM(s.Amount) AS TotalSales FROM sales s JOIN people pe ON s.SPID = pe.SPID JOIN geo g ON s.GeoID = g.GeoID WHERE g.Geo = '{geo}' GROUP BY pe.Salesperson ORDER BY TotalSales DESC LIMIT 4", geo=geo)
        out.append(_rec("demo_chocolate", f"Chỉ xem tại {geo} thôi", sql_mgp, category="multi_turn", history=h_prod))
        out.append(_rec("demo_chocolate", f"Only for {geo}", sql_mge, lang="en", category="multi_turn", history=h_emp))
    return out


def build_yen_sao_candidates() -> List[Dict[str, Any]]:
    out: List[Dict[str, Any]] = []
    years = ["2023", "2024"]
    channels = ["Bán sỉ đại lý", "Trực tiếp tại tiệm", "Zalo / Hotline", "Facebook"]
    tiers = ["Đại lý sỉ", "Cộng tác viên", "Khách VIP", "Khách lẻ"]
    areas = ["Hà Nội", "TP.HCM", "Đà Nẵng", "Hải Phòng", "Cần Thơ", "Bình Dương", "Đồng Nai"]
    cats = ["Yến tinh chế", "Yến thô", "Yến chưng sẵn", "Hộp quà biếu"]
    statuses = ["Đã thanh toán", "Còn nợ gối đầu"]
    metrics = [
        ("SUM(dh.tong_tien)", "tổng doanh thu"),
        ("SUM(dh.tien_da_tra)", "tổng tiền đã thu"),
        ("SUM(dh.con_no)", "tổng công nợ còn lại"),
        ("COUNT(dh.ma_don)", "số đơn hàng"),
    ]

    for expr, label in metrics:
        for y in years:
            for ch in channels:
                sql_ch = _fmt_sql("SELECT {expr} AS MetricVal FROM don_hang dh WHERE dh.kenh_ban = '{ch}' AND substr(dh.ngay_dat, 1, 4) = '{y}'", expr=expr, ch=ch, y=y)
                out.append(_rec("demo_yen_sao", f"Tính {label} của kênh {ch} năm {y}", sql_ch, category="kpi"))
            for tier in tiers:
                sql_tr = _fmt_sql("SELECT {expr} AS MetricVal FROM don_hang dh JOIN khach_hang kh ON dh.ma_kh = kh.ma_kh WHERE kh.loai_khach = '{tier}' AND substr(dh.ngay_dat, 1, 4) = '{y}'", expr=expr, tier=tier, y=y)
                out.append(_rec("demo_yen_sao", f"Cho biết {label} từ nhóm {tier} năm {y}", sql_tr, category="multi_join"))
            for area in areas:
                sql_ar = _fmt_sql("SELECT {expr} AS MetricVal FROM don_hang dh JOIN khach_hang kh ON dh.ma_kh = kh.ma_kh WHERE kh.khu_vuc = '{area}' AND substr(dh.ngay_dat, 1, 4) = '{y}'", expr=expr, area=area, y=y)
                out.append(_rec("demo_yen_sao", f"Thống kê {label} tại {area} năm {y}", sql_ar, category="multi_join"))
            for st in statuses:
                sql_st = _fmt_sql("SELECT {expr} AS MetricVal FROM don_hang dh WHERE dh.trang_thai = '{st}' AND substr(dh.ngay_dat, 1, 4) = '{y}'", expr=expr, st=st, y=y)
                out.append(_rec("demo_yen_sao", f"Tính {label} với trạng thái {st} trong năm {y}", sql_st, category="kpi"))

    for c in cats:
        for ch in channels:
            sql_cc = _fmt_sql("SELECT SUM(ct.thanh_tien) AS TotalRevenue FROM chi_tiet_don_hang ct JOIN san_pham sp ON ct.ma_sp = sp.ma_sp JOIN don_hang dh ON ct.ma_don = dh.ma_don WHERE sp.danh_muc = '{c}' AND dh.kenh_ban = '{ch}'", c=c, ch=ch)
            out.append(_rec("demo_yen_sao", f"Doanh thu dòng {c} bán qua kênh {ch}", sql_cc, category="multi_join"))
        for area in areas:
            sql_ca = _fmt_sql("SELECT SUM(ct.so_luong) AS TotalQty, SUM(ct.thanh_tien) AS TotalRevenue FROM chi_tiet_don_hang ct JOIN san_pham sp ON ct.ma_sp = sp.ma_sp JOIN don_hang dh ON ct.ma_don = dh.ma_don JOIN khach_hang kh ON dh.ma_kh = kh.ma_kh WHERE sp.danh_muc = '{c}' AND kh.khu_vuc = '{area}'", c=c, area=area)
            out.append(_rec("demo_yen_sao", f"Sản lượng và doanh thu {c} tại {area}", sql_ca, category="multi_join"))
        for y in years:
            sql_gp = _fmt_sql("SELECT ROUND(SUM(ct.thanh_tien - ct.so_luong * sp.gia_von), 2) AS GrossProfit FROM chi_tiet_don_hang ct JOIN san_pham sp ON ct.ma_sp = sp.ma_sp JOIN don_hang dh ON ct.ma_don = dh.ma_don WHERE sp.danh_muc = '{c}' AND substr(dh.ngay_dat, 1, 4) = '{y}'", c=c, y=y)
            sql_tr = _fmt_sql("SELECT substr(dh.ngay_dat, 1, 7) AS Month, SUM(ct.thanh_tien) AS TotalRevenue FROM chi_tiet_don_hang ct JOIN san_pham sp ON ct.ma_sp = sp.ma_sp JOIN don_hang dh ON ct.ma_don = dh.ma_don WHERE sp.danh_muc = '{c}' AND substr(dh.ngay_dat, 1, 4) = '{y}' GROUP BY Month ORDER BY Month ASC", c=c, y=y)
            out.append(_rec("demo_yen_sao", f"Lợi nhuận gộp ước tính của {c} năm {y}", sql_gp, category="multi_join"))
            out.append(_rec("demo_yen_sao", f"Chuỗi doanh thu theo tháng của {c} năm {y}", sql_tr, category="trend"))

    for n in (3, 5, 8):
        for y in years:
            sql_tp = _fmt_sql("SELECT sp.ten_sp, SUM(ct.thanh_tien) AS TotalRevenue FROM chi_tiet_don_hang ct JOIN san_pham sp ON ct.ma_sp = sp.ma_sp JOIN don_hang dh ON ct.ma_don = dh.ma_don WHERE substr(dh.ngay_dat, 1, 4) = '{y}' GROUP BY sp.ten_sp ORDER BY TotalRevenue DESC LIMIT {n}", y=y, n=n)
            sql_tk = _fmt_sql("SELECT kh.ten_khach_hang, SUM(dh.tong_tien) AS TotalSpend FROM don_hang dh JOIN khach_hang kh ON dh.ma_kh = kh.ma_kh WHERE substr(dh.ngay_dat, 1, 4) = '{y}' GROUP BY kh.ten_khach_hang ORDER BY TotalSpend DESC LIMIT {n}", y=y, n=n)
            out.append(_rec("demo_yen_sao", f"Liệt kê {n} sản phẩm bán tốt nhất năm {y}", sql_tp, category="topn"))
            out.append(_rec("demo_yen_sao", f"Liệt kê {n} khách hàng chi tiêu lớn nhất năm {y}", sql_tk, category="topn"))
        for area in areas:
            sql_ta = _fmt_sql("SELECT sp.ten_sp, SUM(ct.thanh_tien) AS TotalRevenue FROM chi_tiet_don_hang ct JOIN san_pham sp ON ct.ma_sp = sp.ma_sp JOIN don_hang dh ON ct.ma_don = dh.ma_don JOIN khach_hang kh ON dh.ma_kh = kh.ma_kh WHERE kh.khu_vuc = '{area}' GROUP BY sp.ten_sp ORDER BY TotalRevenue DESC LIMIT {n}", area=area, n=n)
            out.append(_rec("demo_yen_sao", f"Top {n} mặt hàng bán chạy ở {area}", sql_ta, category="multi_join"))

    for area in areas:
        for y in years:
            sql_my = _fmt_sql("SELECT substr(dh.ngay_dat, 1, 7) AS Month, SUM(dh.tong_tien) AS TotalRevenue FROM don_hang dh JOIN khach_hang kh ON dh.ma_kh = kh.ma_kh WHERE kh.khu_vuc = '{area}' AND substr(dh.ngay_dat, 1, 4) = '{y}' GROUP BY Month ORDER BY Month ASC", area=area, y=y)
            out.append(_rec("demo_yen_sao", f"Diễn biến doanh thu hàng tháng ở {area} năm {y}", sql_my, category="trend"))

    h_prod = [{"query": "Top 4 sản phẩm doanh thu cao nhất", "sql": "SELECT sp.ten_sp, SUM(ct.thanh_tien) AS TotalRevenue FROM chi_tiet_don_hang ct JOIN san_pham sp ON ct.ma_sp = sp.ma_sp GROUP BY sp.ten_sp ORDER BY TotalRevenue DESC LIMIT 4", "columns": ["ten_sp", "TotalRevenue"], "row_count": 4}]
    for ch in channels:
        sql_mch = _fmt_sql("SELECT sp.ten_sp, SUM(ct.thanh_tien) AS TotalRevenue FROM chi_tiet_don_hang ct JOIN san_pham sp ON ct.ma_sp = sp.ma_sp JOIN don_hang dh ON ct.ma_don = dh.ma_don WHERE dh.kenh_ban = '{ch}' GROUP BY sp.ten_sp ORDER BY TotalRevenue DESC LIMIT 4", ch=ch)
        out.append(_rec("demo_yen_sao", f"Riêng kênh {ch} thôi", sql_mch, category="multi_turn", history=h_prod))
    for tier in tiers:
        sql_mt = _fmt_sql("SELECT sp.ten_sp, SUM(ct.thanh_tien) AS TotalRevenue FROM chi_tiet_don_hang ct JOIN san_pham sp ON ct.ma_sp = sp.ma_sp JOIN don_hang dh ON ct.ma_don = dh.ma_don JOIN khach_hang kh ON dh.ma_kh = kh.ma_kh WHERE kh.loai_khach = '{tier}' GROUP BY sp.ten_sp ORDER BY TotalRevenue DESC LIMIT 4", tier=tier)
        out.append(_rec("demo_yen_sao", f"Chỉ tính nhóm {tier}", sql_mt, category="multi_turn", history=h_prod))
    return out


def build_sme_workspace_candidates() -> List[Dict[str, Any]]:
    """Generate real SQL candidates for the 3 Vietnamese SME workspaces."""
    out: List[Dict[str, Any]] = []
    for n in (3, 5, 8, 10):
        out.append(_rec("ws:cafe_pho_viet", f"Top {n} món có doanh thu cao nhất", _fmt_sql("SELECT ten_mon, SUM(thanh_tien) AS TotalRevenue FROM donhang GROUP BY ten_mon ORDER BY TotalRevenue DESC LIMIT {n}", n=n), category="topn"))
        out.append(_rec("ws:cafe_pho_viet", f"Top {n} món bán chạy theo số lượng", _fmt_sql("SELECT ten_mon, SUM(so_luong) AS TotalQty FROM donhang GROUP BY ten_mon ORDER BY TotalQty DESC LIMIT {n}", n=n), category="topn"))
        out.append(_rec("ws:nha_thuoc_an_tam", f"Top {n} loại thuốc doanh thu cao nhất", _fmt_sql("SELECT ten_thuoc, SUM(doanh_thu) AS TotalRevenue FROM hoa_don_ban GROUP BY ten_thuoc ORDER BY TotalRevenue DESC LIMIT {n}", n=n), category="topn"))
        out.append(_rec("ws:nha_thuoc_an_tam", f"Top {n} thuốc nhập số lượng nhiều nhất", _fmt_sql("SELECT ten_thuoc, SUM(so_luong_nhap) AS TotalImported FROM phieu_nhap_thuoc GROUP BY ten_thuoc ORDER BY TotalImported DESC LIMIT {n}", n=n), category="topn"))
        out.append(_rec("ws:vlxd_minh_phat", f"Top {n} khách hàng có công nợ lớn nhất", _fmt_sql("SELECT ten_khach_hang, SUM(tong_tien - da_thanh_toan) AS Debt FROM congnobanhang GROUP BY ten_khach_hang ORDER BY Debt DESC LIMIT {n}", n=n), category="topn"))
        out.append(_rec("ws:vlxd_minh_phat", f"Top {n} vật liệu xây dựng doanh thu cao nhất", _fmt_sql("SELECT vat_lieu, SUM(tong_tien) AS TotalRevenue FROM congnobanhang GROUP BY vat_lieu ORDER BY TotalRevenue DESC LIMIT {n}", n=n), category="topn"))
    out.extend([
        _rec("ws:cafe_pho_viet", "Doanh thu theo từng nhóm món", "SELECT m.nhom_mon, SUM(d.thanh_tien) AS TotalRevenue FROM donhang d JOIN danhmucmon m ON d.ten_mon = m.ten_mon GROUP BY m.nhom_mon ORDER BY TotalRevenue DESC", category="multi_join"),
        _rec("ws:cafe_pho_viet", "Số lượng ly/món bán ra theo nhóm món", "SELECT m.nhom_mon, SUM(d.so_luong) AS TotalQty FROM donhang d JOIN danhmucmon m ON d.ten_mon = m.ten_mon GROUP BY m.nhom_mon ORDER BY TotalQty DESC", category="multi_join"),
        _rec("ws:cafe_pho_viet", "Xu hướng doanh thu quán theo từng tháng", "SELECT substr(ngay_ban, 1, 7) AS Month, SUM(thanh_tien) AS TotalRevenue FROM donhang GROUP BY Month ORDER BY Month ASC", category="trend"),
        _rec("ws:cafe_pho_viet", "Tổng doanh thu và số đơn hàng theo trạng thái", "SELECT trang_thai, COUNT(ma_don) AS Orders, SUM(thanh_tien) AS TotalRevenue FROM donhang GROUP BY trang_thai", category="kpi"),
        _rec("ws:cafe_pho_viet", "Giá bán trung bình theo nhóm món trong thực đơn", "SELECT nhom_mon, ROUND(AVG(don_gia), 2) AS AvgPrice FROM danhmucmon GROUP BY nhom_mon", category="kpi"),
        _rec("ws:nha_thuoc_an_tam", "Doanh thu bán thuốc theo từng kênh bán", "SELECT kenh_ban, SUM(doanh_thu) AS TotalRevenue FROM hoa_don_ban GROUP BY kenh_ban ORDER BY TotalRevenue DESC", category="kpi"),
        _rec("ws:nha_thuoc_an_tam", "Tổng chi phí nhập thuốc theo từng nhà cung cấp", "SELECT nha_cung_cap, SUM(so_luong_nhap * gia_nhap) AS ImportCost FROM phieu_nhap_thuoc GROUP BY nha_cung_cap ORDER BY ImportCost DESC", category="kpi"),
        _rec("ws:nha_thuoc_an_tam", "Xu hướng doanh thu nhà thuốc theo tháng", "SELECT substr(ngay_gd, 1, 7) AS Month, SUM(doanh_thu) AS TotalRevenue FROM hoa_don_ban GROUP BY Month ORDER BY Month ASC", category="trend"),
        _rec("ws:nha_thuoc_an_tam", "Số hóa đơn theo từng trạng thái giao dịch", "SELECT trang_thai, COUNT(ma_hd) AS InvoiceCount, SUM(doanh_thu) AS TotalRevenue FROM hoa_don_ban GROUP BY trang_thai", category="kpi"),
        _rec("ws:vlxd_minh_phat", "Tổng doanh thu, đã thanh toán và còn nợ theo trạng thái", "SELECT trang_thai, SUM(tong_tien) AS TotalAmount, SUM(da_thanh_toan) AS Paid, SUM(tong_tien - da_thanh_toan) AS Debt FROM congnobanhang GROUP BY trang_thai", category="kpi"),
        _rec("ws:vlxd_minh_phat", "Xu hướng doanh thu vật liệu theo từng tháng", "SELECT substr(ngay_ban, 1, 7) AS Month, SUM(tong_tien) AS TotalRevenue FROM congnobanhang GROUP BY Month ORDER BY Month ASC", category="trend"),
    ])
    return out


def build_unanswerable_candidates() -> List[Dict[str, Any]]:
    """Curated missing-column / out-of-scope examples (kept strictly at 5-8% of SFT)."""
    specs = [
        ("demo_chocolate", "Doanh thu theo trình độ học vấn của khách hàng", "UNANSWERABLE: Dữ liệu hiện tại không có cột trình độ học vấn của khách hàng.", "vi"),
        ("demo_chocolate", "Chi phí quảng cáo Google Ads theo từng quốc gia", "UNANSWERABLE: Dữ liệu hiện tại không có cột chi phí quảng cáo Google Ads.", "vi"),
        ("demo_chocolate", "Lương cơ bản hàng tháng của từng nhân viên bán hàng", "UNANSWERABLE: Dữ liệu hiện tại không có cột lương của nhân viên.", "vi"),
        ("demo_chocolate", "Số ngày nghỉ phép của mỗi nhân sự trong năm 2023", "UNANSWERABLE: Dữ liệu hiện tại không có thông tin ngày nghỉ phép.", "vi"),
        ("demo_chocolate", "Revenue segmented by customer income bracket", "UNANSWERABLE: The schema does not contain customer income bracket data.", "en"),
        ("demo_chocolate", "Average delivery lead time in days by country", "UNANSWERABLE: The schema does not contain delivery lead time columns.", "en"),
        ("demo_chocolate", "Net promoter score (NPS) by sales team", "UNANSWERABLE: The schema does not contain NPS survey columns.", "en"),
        ("demo_chocolate", "Warehouse rent expenses by region", "UNANSWERABLE: The schema does not contain warehouse rent expense data.", "en"),
        ("demo_chocolate", "Biến động tỷ giá USD/VND hôm nay", "UNANSWERABLE: Dữ liệu hiện tại không có thông tin tỷ giá ngoại tệ theo thời gian thực.", "vi"),
        ("demo_chocolate", "Tỷ lệ khách hàng hủy đăng ký bản tin email", "UNANSWERABLE: Dữ liệu hiện tại không có cột theo dõi bản tin email.", "vi"),
        ("demo_yen_sao", "Doanh thu theo trình độ học vấn khách hàng", "UNANSWERABLE: Dữ liệu hiện tại không có cột trình độ học vấn.", "vi"),
        ("demo_yen_sao", "Chi phí thuê mặt bằng từng cửa hàng", "UNANSWERABLE: Dữ liệu hiện tại không có bảng hoặc cột chi phí thuê mặt bằng.", "vi"),
        ("demo_yen_sao", "Thời gian giao hàng trung bình tính theo giờ", "UNANSWERABLE: Dữ liệu hiện tại không có cột thời gian giao hàng.", "vi"),
        ("demo_yen_sao", "Mức thưởng hoa hồng từng nhân viên sale", "UNANSWERABLE: Dữ liệu hiện tại không có thông tin nhân viên hoặc hoa hồng.", "vi"),
        ("demo_yen_sao", "Số lượt xem video TikTok theo từng sản phẩm yến", "UNANSWERABLE: Dữ liệu hiện tại không có dữ liệu lượt xem TikTok.", "vi"),
        ("ws:cafe_pho_viet", "Tỷ lệ khách hàng quay lại theo độ tuổi", "UNANSWERABLE: Dữ liệu hiện tại không có thông tin độ tuổi khách hàng.", "vi"),
        ("ws:cafe_pho_viet", "Điểm đánh giá Google Maps của quán theo tháng", "UNANSWERABLE: Dữ liệu hiện tại không có dữ liệu đánh giá Google Maps.", "vi"),
        ("ws:nha_thuoc_an_tam", "Doanh thu theo mã bảo hiểm y tế của bệnh nhân", "UNANSWERABLE: Dữ liệu hiện tại không có cột bảo hiểm y tế.", "vi"),
        ("ws:vlxd_minh_phat", "Biển số xe giao hàng chở nhiều tấn nhất", "UNANSWERABLE: Dữ liệu hiện tại không có thông tin xe giao hàng.", "vi"),
    ]
    return [_rec(src, q, ans, lang=lang, category="unanswerable", unanswerable=True) for src, q, ans, lang in specs]


def generate_hard_negative_dpo_pairs(
    sft_answerable: List[Dict[str, Any]],
    sft_unanswerable: List[Dict[str, Any]],
    seed: int = 42,
    total_pairs: int = 360,
) -> List[Dict[str, Any]]:
    """Build balanced DPO pairs: ~70% anti-over-refusal, ~22% SQL-quality, ~8% true refusal."""
    rng = random.Random(seed)
    ans_pool = list(sft_answerable)
    rng.shuffle(ans_pool)
    refusal_pool = [
        "UNANSWERABLE: Dữ liệu hiện tại không có cột/thông tin để trả lời câu hỏi này.",
        "UNANSWERABLE: Schema không chứa chỉ số doanh thu/số lượng được yêu cầu.",
        "UNANSWERABLE: Không tìm thấy cột phù hợp trong bảng hiện tại.",
        "UNANSWERABLE: Thiếu bảng dữ liệu liên kết cần thiết để thực hiện phép tính.",
    ]
    n_anti = int(round(total_pairs * 0.70))
    n_bug = int(round(total_pairs * 0.22))
    n_true = max(1, total_pairs - n_anti - n_bug)
    pairs: List[Dict[str, Any]] = []
    for idx, rec in enumerate(ans_pool[:n_anti]):
        pairs.append({"pair_type": "anti_over_refusal", "source": rec["source"], "system": rec["system"], "prompt": rec["user"], "chosen": rec["assistant"], "rejected": refusal_pool[idx % len(refusal_pool)]})
    for rec in ans_pool[n_anti : n_anti + n_bug]:
        sql = rec["assistant"]
        if "ORDER BY Month ASC" in sql:
            bad_sql = sql.replace("ORDER BY Month ASC", "ORDER BY Month DESC LIMIT 10")
        elif "LIMIT " in sql:
            bad_sql = sql.split("LIMIT ")[0].strip() + " LIMIT 1"
        elif "GROUP BY " in sql:
            bad_sql = sql.split("GROUP BY ")[0].strip()
        else:
            bad_sql = sql.replace("FROM ", "FROM missing_tbl ")
        if bad_sql == sql:
            bad_sql = "SELECT unknown_col FROM missing_tbl"
        pairs.append({"pair_type": "sql_quality", "source": rec["source"], "system": rec["system"], "prompt": rec["user"], "chosen": sql, "rejected": bad_sql})
    unans_pool = list(sft_unanswerable)
    rng.shuffle(unans_pool)
    for rec in unans_pool[:n_true]:
        pairs.append({"pair_type": "true_refusal", "source": rec["source"], "system": rec["system"], "prompt": rec["user"], "chosen": rec["assistant"], "rejected": "SELECT customer_age, SUM(Amount) AS Revenue FROM sales GROUP BY customer_age"})
    rng.shuffle(pairs)
    return pairs


def expand_with_paraphrases(candidates: List[Dict[str, Any]], target_count: int = 1700, seed: int = 42) -> List[Dict[str, Any]]:
    """Expand verified candidate pool using natural Vietnamese/English query paraphrases."""
    if len(candidates) >= target_count:
        return candidates
    rng = random.Random(seed)
    vi_prefixes = ["Hãy cho biết ", "Vui lòng thống kê ", "Báo cáo chi tiết: ", "Cho tôi xem ", "Phân tích nhanh ", "Tổng hợp giúp tôi: "]
    en_prefixes = ["Please show ", "Report on ", "Quick analysis: ", "Calculate for me: "]
    base = list(candidates)
    rng.shuffle(base)
    expanded = list(candidates)
    seen = {(c["source"], c["query"].strip().lower()) for c in expanded}
    round_idx = 0
    while len(expanded) < target_count and round_idx < 8:
        for c in base:
            if len(expanded) >= target_count:
                break
            plist = en_prefixes if c["lang"] == "en" else vi_prefixes
            q_orig = c["query"].strip()
            new_q = plist[round_idx % len(plist)] + (q_orig[0].lower() + q_orig[1:] if q_orig and not q_orig[:3].isupper() else q_orig)
            key = (c["source"], new_q.strip().lower())
            if key in seen:
                continue
            seen.add(key)
            expanded.append({**c, "query": new_q})
        round_idx += 1
    return expanded


__all__ = [
    "build_chocolate_candidates",
    "build_yen_sao_candidates",
    "build_sme_workspace_candidates",
    "build_unanswerable_candidates",
    "generate_hard_negative_dpo_pairs",
    "expand_with_paraphrases",
]
