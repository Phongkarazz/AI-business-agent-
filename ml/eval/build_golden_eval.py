#!/usr/bin/env python3
"""Generate & SQL-verify the 120-case Golden Hold-out Eval Set (ml/eval/golden_holdout_v1.jsonl)."""

from __future__ import annotations

import json
import pathlib
import sys
from typing import Any, Dict, List

import pandas as pd

_REPO_ROOT = pathlib.Path(__file__).resolve().parents[2]
if str(_REPO_ROOT) not in sys.path:
    sys.path.insert(0, str(_REPO_ROOT))

from server.database.demo_data import build_demo_engine

OUT_PATH = _REPO_ROOT / "ml" / "eval" / "golden_holdout_v1.jsonl"


def _case(
    cid: str,
    source: str,
    category: str,
    query: str,
    gold_sql: str = "",
    *,
    lang: str = "vi",
    order_sensitive: bool = False,
    expect_unanswerable: bool = False,
    history: List[Dict[str, Any]] | None = None,
) -> Dict[str, Any]:
    return {
        "id": cid,
        "source": source,
        "category": category,
        "lang": lang,
        "query": query,
        "history": history or [],
        "gold_sql": gold_sql.strip(),
        "order_sensitive": order_sensitive,
        "expect_unanswerable": expect_unanswerable,
    }


def _build_simple_kpi_and_topn() -> List[Dict[str, Any]]:
    cases = [
        # Chocolate (16)
        _case("sk_c01", "demo_chocolate", "simple_kpi_and_topn", "Tổng doanh thu toàn hệ thống là bao nhiêu?", "SELECT SUM(Amount) AS TotalSales FROM sales"),
        _case("sk_c02", "demo_chocolate", "simple_kpi_and_topn", "Tổng số hộp đã bán là bao nhiêu?", "SELECT SUM(Boxes) AS TotalBoxes FROM sales"),
        _case("sk_c03", "demo_chocolate", "simple_kpi_and_topn", "Tổng số giao dịch bán hàng là bao nhiêu?", "SELECT COUNT(*) AS TxCount FROM sales"),
        _case("sk_c04", "demo_chocolate", "simple_kpi_and_topn", "Tổng doanh thu và tổng số hộp đã bán là bao nhiêu?", "SELECT SUM(Amount) AS TotalSales, SUM(Boxes) AS TotalBoxes FROM sales"),
        _case("sk_c05", "demo_chocolate", "simple_kpi_and_topn", "Doanh thu trung bình mỗi hộp là bao nhiêu?", "SELECT ROUND(SUM(Amount) * 1.0 / NULLIF(SUM(Boxes), 0), 2) AS AvgRevPerBox FROM sales"),
        _case("sk_c06", "demo_chocolate", "simple_kpi_and_topn", "Tổng doanh thu năm 2021 là bao nhiêu?", "SELECT SUM(Amount) AS TotalSales FROM sales WHERE substr(SaleDate, 1, 4) = '2021'"),
        _case("sk_c07", "demo_chocolate", "simple_kpi_and_topn", "Tổng doanh thu năm 2022 là bao nhiêu?", "SELECT SUM(Amount) AS TotalSales FROM sales WHERE substr(SaleDate, 1, 4) = '2022'"),
        _case("sk_c08", "demo_chocolate", "simple_kpi_and_topn", "Tổng doanh thu năm 2023 là bao nhiêu?", "SELECT SUM(Amount) AS TotalSales FROM sales WHERE substr(SaleDate, 1, 4) = '2023'"),
        _case("sk_c09", "demo_chocolate", "simple_kpi_and_topn", "Có bao nhiêu sản phẩm trong danh mục?", "SELECT COUNT(*) AS ProductCount FROM products"),
        _case("sk_c10", "demo_chocolate", "simple_kpi_and_topn", "Số lượng nhân viên bán hàng theo từng đội ngũ (Team)", "SELECT Team, COUNT(DISTINCT SPID) AS Headcount FROM people WHERE Team != '' GROUP BY Team"),
        _case("sk_c11", "demo_chocolate", "simple_kpi_and_topn", "Nhân viên nào chưa được phân đội (Team trống)?", "SELECT Salesperson FROM people WHERE Team = '' OR Team IS NULL"),
        _case("sk_c12", "demo_chocolate", "simple_kpi_and_topn", "Top 5 sản phẩm có doanh thu cao nhất", "SELECT pr.Product, SUM(s.Amount) AS TotalSales FROM sales s JOIN products pr ON s.PID = pr.PID GROUP BY pr.Product ORDER BY TotalSales DESC LIMIT 5", order_sensitive=True),
        _case("sk_c13", "demo_chocolate", "simple_kpi_and_topn", "Top 3 sản phẩm bán được nhiều hộp nhất", "SELECT pr.Product, SUM(s.Boxes) AS TotalBoxes FROM sales s JOIN products pr ON s.PID = pr.PID GROUP BY pr.Product ORDER BY TotalBoxes DESC LIMIT 3", order_sensitive=True),
        _case("sk_c14", "demo_chocolate", "simple_kpi_and_topn", "Top 5 nhân viên bán hàng có doanh thu cao nhất", "SELECT pe.Salesperson, SUM(s.Amount) AS TotalSales FROM sales s JOIN people pe ON s.SPID = pe.SPID GROUP BY pe.Salesperson ORDER BY TotalSales DESC LIMIT 5", order_sensitive=True),
        _case("sk_c15", "demo_chocolate", "simple_kpi_and_topn", "So sánh tổng doanh thu theo từng quốc gia (Geo)", "SELECT g.Geo, SUM(s.Amount) AS TotalSales FROM sales s JOIN geo g ON s.GeoID = g.GeoID GROUP BY g.Geo"),
        _case("sk_c16", "demo_chocolate", "simple_kpi_and_topn", "So sánh tổng doanh thu theo khu vực (Region)", "SELECT g.Region, SUM(s.Amount) AS TotalSales FROM sales s JOIN geo g ON s.GeoID = g.GeoID GROUP BY g.Region"),
        # Yen Sao (14)
        _case("sk_y01", "demo_yen_sao", "simple_kpi_and_topn", "Tổng doanh thu của cửa hàng là bao nhiêu?", "SELECT SUM(tong_tien) AS TotalRevenue FROM don_hang"),
        _case("sk_y02", "demo_yen_sao", "simple_kpi_and_topn", "Tổng số đơn hàng là bao nhiêu?", "SELECT COUNT(*) AS OrderCount FROM don_hang"),
        _case("sk_y03", "demo_yen_sao", "simple_kpi_and_topn", "Tổng tiền khách hàng đã thanh toán là bao nhiêu?", "SELECT SUM(tien_da_tra) AS PaidAmount FROM don_hang"),
        _case("sk_y04", "demo_yen_sao", "simple_kpi_and_topn", "Tổng công nợ còn phải thu là bao nhiêu?", "SELECT SUM(con_no) AS TotalDebt FROM don_hang"),
        _case("sk_y05", "demo_yen_sao", "simple_kpi_and_topn", "Doanh thu trung bình mỗi đơn hàng là bao nhiêu?", "SELECT ROUND(AVG(tong_tien), 2) AS AvgOrder FROM don_hang"),
        _case("sk_y06", "demo_yen_sao", "simple_kpi_and_topn", "Doanh thu theo từng kênh bán hàng", "SELECT kenh_ban, SUM(tong_tien) AS TotalRevenue FROM don_hang GROUP BY kenh_ban"),
        _case("sk_y07", "demo_yen_sao", "simple_kpi_and_topn", "Số lượng đơn hàng theo trạng thái thanh toán", "SELECT trang_thai, COUNT(*) AS OrderCount FROM don_hang GROUP BY trang_thai"),
        _case("sk_y08", "demo_yen_sao", "simple_kpi_and_topn", "Tổng doanh thu năm 2023", "SELECT SUM(tong_tien) AS TotalRevenue FROM don_hang WHERE substr(ngay_dat, 1, 4) = '2023'"),
        _case("sk_y09", "demo_yen_sao", "simple_kpi_and_topn", "Tổng doanh thu năm 2024", "SELECT SUM(tong_tien) AS TotalRevenue FROM don_hang WHERE substr(ngay_dat, 1, 4) = '2024'"),
        _case("sk_y10", "demo_yen_sao", "simple_kpi_and_topn", "Số lượng khách hàng theo từng loại khách", "SELECT loai_khach, COUNT(*) AS CustCount FROM khach_hang GROUP BY loai_khach"),
        _case("sk_y11", "demo_yen_sao", "simple_kpi_and_topn", "Số lượng sản phẩm theo từng danh mục", "SELECT danh_muc, COUNT(*) AS ProductCount FROM san_pham GROUP BY danh_muc"),
        _case("sk_y12", "demo_yen_sao", "simple_kpi_and_topn", "Top 5 sản phẩm có tồn kho cao nhất", "SELECT ten_sp, ton_kho FROM san_pham ORDER BY ton_kho DESC LIMIT 5", order_sensitive=True),
        _case("sk_y13", "demo_yen_sao", "simple_kpi_and_topn", "Top 5 khách hàng có tổng doanh thu mua cao nhất", "SELECT kh.ten_khach_hang, SUM(dh.tong_tien) AS TotalSpend FROM don_hang dh JOIN khach_hang kh ON dh.ma_kh = kh.ma_kh GROUP BY kh.ten_khach_hang ORDER BY TotalSpend DESC LIMIT 5", order_sensitive=True),
        _case("sk_y14", "demo_yen_sao", "simple_kpi_and_topn", "Top 5 sản phẩm bán chạy nhất theo doanh thu", "SELECT sp.ten_sp, SUM(ct.thanh_tien) AS TotalRevenue FROM chi_tiet_don_hang ct JOIN san_pham sp ON ct.ma_sp = sp.ma_sp GROUP BY sp.ten_sp ORDER BY TotalRevenue DESC LIMIT 5", order_sensitive=True),
    ]
    return cases


def _build_multi_join_and_crm() -> List[Dict[str, Any]]:
    cases = [
        # Chocolate (18)
        _case("mj_c01", "demo_chocolate", "multi_join_and_crm", "Doanh thu theo từng đội ngũ (Team) và số lượng nhân viên", "SELECT pe.Team, COUNT(DISTINCT pe.SPID) AS EmployeeCount, SUM(s.Amount) AS TotalSales FROM people pe JOIN sales s ON pe.SPID = s.SPID WHERE pe.Team != '' GROUP BY pe.Team"),
        _case("mj_c02", "demo_chocolate", "multi_join_and_crm", "Doanh thu theo từng danh mục sản phẩm (Category)", "SELECT pr.Category, SUM(s.Amount) AS TotalSales FROM sales s JOIN products pr ON s.PID = pr.PID GROUP BY pr.Category"),
        _case("mj_c03", "demo_chocolate", "multi_join_and_crm", "Doanh thu theo Category và khu vực Region", "SELECT pr.Category, g.Region, SUM(s.Amount) AS TotalSales FROM sales s JOIN products pr ON s.PID = pr.PID JOIN geo g ON s.GeoID = g.GeoID GROUP BY pr.Category, g.Region"),
        _case("mj_c04", "demo_chocolate", "multi_join_and_crm", "Doanh thu theo Size sản phẩm và quốc gia India", "SELECT pr.Size, SUM(s.Amount) AS TotalSales FROM sales s JOIN products pr ON s.PID = pr.PID JOIN geo g ON s.GeoID = g.GeoID WHERE g.Geo = 'India' GROUP BY pr.Size"),
        _case("mj_c05", "demo_chocolate", "multi_join_and_crm", "Top 5 nhân viên bán chạy nhất tại khu vực APAC", "SELECT pe.Salesperson, SUM(s.Amount) AS TotalSales FROM sales s JOIN people pe ON s.SPID = pe.SPID JOIN geo g ON s.GeoID = g.GeoID WHERE g.Region = 'APAC' GROUP BY pe.Salesperson ORDER BY TotalSales DESC LIMIT 5", order_sensitive=True),
        _case("mj_c06", "demo_chocolate", "multi_join_and_crm", "Doanh thu theo từng đội ngũ (Team) tại thị trường USA", "SELECT pe.Team, SUM(s.Amount) AS TotalSales FROM sales s JOIN people pe ON s.SPID = pe.SPID JOIN geo g ON s.GeoID = g.GeoID WHERE g.Geo = 'USA' AND pe.Team != '' GROUP BY pe.Team"),
        _case("mj_c07", "demo_chocolate", "multi_join_and_crm", "Tổng giá vốn ước tính (Boxes * Cost_per_box) theo từng Category", "SELECT pr.Category, ROUND(SUM(s.Boxes * pr.Cost_per_box), 2) AS EstCost FROM sales s JOIN products pr ON s.PID = pr.PID GROUP BY pr.Category"),
        _case("mj_c08", "demo_chocolate", "multi_join_and_crm", "Doanh thu danh mục Bars theo từng quốc gia", "SELECT g.Geo, SUM(s.Amount) AS TotalSales FROM sales s JOIN products pr ON s.PID = pr.PID JOIN geo g ON s.GeoID = g.GeoID WHERE pr.Category = 'Bars' GROUP BY g.Geo"),
        _case("mj_c09", "demo_chocolate", "multi_join_and_crm", "Tổng số ticket CRM theo kênh hỗ trợ (Channel)", "SELECT Channel, COUNT(TicketID) AS TicketCount FROM crm_tickets GROUP BY Channel"),
        _case("mj_c10", "demo_chocolate", "multi_join_and_crm", "Số lượng ticket theo loại (Type) và trạng thái (Status)", "SELECT Type, Status, COUNT(TicketID) AS TicketCount FROM crm_tickets GROUP BY Type, Status"),
        _case("mj_c11", "demo_chocolate", "multi_join_and_crm", "Thời gian phản hồi đầu tiên trung bình (FirstReplyMinutes) theo kênh hỗ trợ", "SELECT Channel, ROUND(AVG(FirstReplyMinutes), 2) AS AvgFirstReply FROM crm_tickets GROUP BY Channel"),
        _case("mj_c12", "demo_chocolate", "multi_join_and_crm", "Thời gian xử lý hoàn tất trung bình (FullResolveHours) theo loại ticket", "SELECT Type, ROUND(AVG(FullResolveHours), 2) AS AvgResolveHours FROM crm_tickets GROUP BY Type"),
        _case("mj_c13", "demo_chocolate", "multi_join_and_crm", "Tỷ lệ giải quyết xong (Status='Solved') theo từng kênh hỗ trợ", "SELECT Channel, ROUND(SUM(CASE WHEN Status = 'Solved' THEN 1 ELSE 0 END) * 100.0 / NULLIF(COUNT(*), 0), 2) AS SolvedRate FROM crm_tickets GROUP BY Channel"),
        _case("mj_c14", "demo_chocolate", "multi_join_and_crm", "Số lượng ticket lỗi (Type='Bug') theo từng quốc gia", "SELECT g.Geo, COUNT(DISTINCT t.TicketID) AS BugTickets FROM crm_tickets t JOIN geo g ON t.GeoID = g.GeoID WHERE t.Type = 'Bug' GROUP BY g.Geo"),
        _case("mj_c15", "demo_chocolate", "multi_join_and_crm", "So sánh doanh thu bán hàng và số ticket theo từng quốc gia năm 2023", "WITH SalesAgg AS (SELECT GeoID, SUM(Amount) AS TotalSales FROM sales WHERE substr(SaleDate, 1, 4) = '2023' GROUP BY GeoID), TicketAgg AS (SELECT GeoID, COUNT(DISTINCT TicketID) AS TicketCount FROM crm_tickets WHERE substr(CreatedAt, 1, 4) = '2023' GROUP BY GeoID) SELECT g.Geo, sa.TotalSales, ta.TicketCount FROM geo g JOIN SalesAgg sa ON g.GeoID = sa.GeoID JOIN TicketAgg ta ON g.GeoID = ta.GeoID"),
        _case("mj_c16", "demo_chocolate", "multi_join_and_crm", "Số lượng ticket theo loại khách hàng (CustomerType)", "SELECT CustomerType, COUNT(TicketID) AS TicketCount FROM crm_tickets GROUP BY CustomerType"),
        _case("mj_c17", "demo_chocolate", "multi_join_and_crm", "Top 5 nhân viên được gán nhiều ticket CRM nhất", "SELECT pe.Salesperson, COUNT(t.TicketID) AS TicketCount FROM crm_tickets t JOIN people pe ON t.SPID = pe.SPID GROUP BY pe.Salesperson ORDER BY TicketCount DESC LIMIT 5", order_sensitive=True),
        _case("mj_c18", "demo_chocolate", "multi_join_and_crm", "Tổng doanh thu của các nhân viên thuộc đội Delish theo từng Region", "SELECT g.Region, SUM(s.Amount) AS TotalSales FROM sales s JOIN people pe ON s.SPID = pe.SPID JOIN geo g ON s.GeoID = g.GeoID WHERE pe.Team = 'Delish' GROUP BY g.Region"),
        # Yen Sao (12)
        _case("mj_y01", "demo_yen_sao", "multi_join_and_crm", "Doanh thu theo từng khu vực khách hàng", "SELECT kh.khu_vuc, SUM(dh.tong_tien) AS TotalRevenue FROM don_hang dh JOIN khach_hang kh ON dh.ma_kh = kh.ma_kh GROUP BY kh.khu_vuc"),
        _case("mj_y02", "demo_yen_sao", "multi_join_and_crm", "Tổng công nợ còn lại theo từng loại khách hàng", "SELECT kh.loai_khach, SUM(dh.con_no) AS TotalDebt FROM don_hang dh JOIN khach_hang kh ON dh.ma_kh = kh.ma_kh GROUP BY kh.loai_khach"),
        _case("mj_y03", "demo_yen_sao", "multi_join_and_crm", "Doanh thu theo từng danh mục sản phẩm (danh_muc)", "SELECT sp.danh_muc, SUM(ct.thanh_tien) AS TotalRevenue FROM chi_tiet_don_hang ct JOIN san_pham sp ON ct.ma_sp = sp.ma_sp GROUP BY sp.danh_muc"),
        _case("mj_y04", "demo_yen_sao", "multi_join_and_crm", "Tổng số lượng bán ra theo từng danh mục sản phẩm", "SELECT sp.danh_muc, SUM(ct.so_luong) AS TotalQty FROM chi_tiet_don_hang ct JOIN san_pham sp ON ct.ma_sp = sp.ma_sp GROUP BY sp.danh_muc"),
        _case("mj_y05", "demo_yen_sao", "multi_join_and_crm", "Doanh thu sản phẩm Yến tinh chế theo kênh bán hàng", "SELECT dh.kenh_ban, SUM(ct.thanh_tien) AS TotalRevenue FROM chi_tiet_don_hang ct JOIN san_pham sp ON ct.ma_sp = sp.ma_sp JOIN don_hang dh ON ct.ma_don = dh.ma_don WHERE sp.danh_muc = 'Yến tinh chế' GROUP BY dh.kenh_ban"),
        _case("mj_y06", "demo_yen_sao", "multi_join_and_crm", "Doanh thu theo từng loại khách hàng", "SELECT kh.loai_khach, SUM(dh.tong_tien) AS TotalRevenue FROM don_hang dh JOIN khach_hang kh ON dh.ma_kh = kh.ma_kh GROUP BY kh.loai_khach"),
        _case("mj_y07", "demo_yen_sao", "multi_join_and_crm", "Top 5 sản phẩm bán chạy nhất tại TP.HCM", "SELECT sp.ten_sp, SUM(ct.thanh_tien) AS TotalRevenue FROM chi_tiet_don_hang ct JOIN san_pham sp ON ct.ma_sp = sp.ma_sp JOIN don_hang dh ON ct.ma_don = dh.ma_don JOIN khach_hang kh ON dh.ma_kh = kh.ma_kh WHERE kh.khu_vuc = 'TP.HCM' GROUP BY sp.ten_sp ORDER BY TotalRevenue DESC LIMIT 5", order_sensitive=True),
        _case("mj_y08", "demo_yen_sao", "multi_join_and_crm", "Tổng công nợ còn lại tại Hà Nội theo loại khách hàng", "SELECT kh.loai_khach, SUM(dh.con_no) AS TotalDebt FROM don_hang dh JOIN khach_hang kh ON dh.ma_kh = kh.ma_kh WHERE kh.khu_vuc = 'Hà Nội' GROUP BY kh.loai_khach"),
        _case("mj_y09", "demo_yen_sao", "multi_join_and_crm", "Số lượng đơn hàng còn nợ gối đầu theo từng khu vực", "SELECT kh.khu_vuc, COUNT(dh.ma_don) AS DebtOrders FROM don_hang dh JOIN khach_hang kh ON dh.ma_kh = kh.ma_kh WHERE dh.trang_thai = 'Còn nợ gối đầu' GROUP BY kh.khu_vuc"),
        _case("mj_y10", "demo_yen_sao", "multi_join_and_crm", "Tổng lợi nhuận gộp ước tính (thanh_tien - so_luong * gia_von) theo danh mục sản phẩm", "SELECT sp.danh_muc, ROUND(SUM(ct.thanh_tien - ct.so_luong * sp.gia_von), 2) AS GrossProfit FROM chi_tiet_don_hang ct JOIN san_pham sp ON ct.ma_sp = sp.ma_sp GROUP BY sp.danh_muc"),
        _case("mj_y11", "demo_yen_sao", "multi_join_and_crm", "Doanh thu của nhóm Khách VIP theo từng kênh bán", "SELECT dh.kenh_ban, SUM(dh.tong_tien) AS TotalRevenue FROM don_hang dh JOIN khach_hang kh ON dh.ma_kh = kh.ma_kh WHERE kh.loai_khach = 'Khách VIP' GROUP BY dh.kenh_ban"),
        _case("mj_y12", "demo_yen_sao", "multi_join_and_crm", "Top 3 khu vực có doanh thu cao nhất từ Hộp quà biếu", "SELECT kh.khu_vuc, SUM(ct.thanh_tien) AS TotalRevenue FROM chi_tiet_don_hang ct JOIN san_pham sp ON ct.ma_sp = sp.ma_sp JOIN don_hang dh ON ct.ma_don = dh.ma_don JOIN khach_hang kh ON dh.ma_kh = kh.ma_kh WHERE sp.danh_muc = 'Hộp quà biếu' GROUP BY kh.khu_vuc ORDER BY TotalRevenue DESC LIMIT 3", order_sensitive=True),
    ]
    return cases


def _build_trends_and_anomaly() -> List[Dict[str, Any]]:
    return [
        # Chocolate (12)
        _case("ta_c01", "demo_chocolate", "time_trend_and_anomaly", "Xu hướng doanh thu theo từng tháng", "SELECT substr(SaleDate, 1, 7) AS Month, SUM(Amount) AS TotalSales FROM sales GROUP BY Month ORDER BY Month ASC", order_sensitive=True),
        _case("ta_c02", "demo_chocolate", "time_trend_and_anomaly", "Doanh thu theo từng năm", "SELECT substr(SaleDate, 1, 4) AS Year, SUM(Amount) AS TotalSales FROM sales GROUP BY Year ORDER BY Year ASC", order_sensitive=True),
        _case("ta_c03", "demo_chocolate", "time_trend_and_anomaly", "Xu hướng doanh thu theo từng tháng trong năm 2021", "SELECT substr(SaleDate, 1, 7) AS Month, SUM(Amount) AS TotalSales FROM sales WHERE substr(SaleDate, 1, 4) = '2021' GROUP BY Month ORDER BY Month ASC", order_sensitive=True),
        _case("ta_c04", "demo_chocolate", "time_trend_and_anomaly", "Xu hướng doanh thu theo từng tháng trong năm 2022", "SELECT substr(SaleDate, 1, 7) AS Month, SUM(Amount) AS TotalSales FROM sales WHERE substr(SaleDate, 1, 4) = '2022' GROUP BY Month ORDER BY Month ASC", order_sensitive=True),
        _case("ta_c05", "demo_chocolate", "time_trend_and_anomaly", "Xu hướng doanh thu theo từng tháng trong năm 2023", "SELECT substr(SaleDate, 1, 7) AS Month, SUM(Amount) AS TotalSales FROM sales WHERE substr(SaleDate, 1, 4) = '2023' GROUP BY Month ORDER BY Month ASC", order_sensitive=True),
        _case("ta_c06", "demo_chocolate", "time_trend_and_anomaly", "Số lượng hộp bán ra theo từng tháng năm 2023", "SELECT substr(SaleDate, 1, 7) AS Month, SUM(Boxes) AS TotalBoxes FROM sales WHERE substr(SaleDate, 1, 4) = '2023' GROUP BY Month ORDER BY Month ASC", order_sensitive=True),
        _case("ta_c07", "demo_chocolate", "time_trend_and_anomaly", "Doanh thu theo từng tháng của khu vực APAC năm 2023", "SELECT substr(s.SaleDate, 1, 7) AS Month, SUM(s.Amount) AS TotalSales FROM sales s JOIN geo g ON s.GeoID = g.GeoID WHERE g.Region = 'APAC' AND substr(s.SaleDate, 1, 4) = '2023' GROUP BY Month ORDER BY Month ASC", order_sensitive=True),
        _case("ta_c08", "demo_chocolate", "time_trend_and_anomaly", "Doanh thu theo từng năm tại thị trường India", "SELECT substr(s.SaleDate, 1, 4) AS Year, SUM(s.Amount) AS TotalSales FROM sales s JOIN geo g ON s.GeoID = g.GeoID WHERE g.Geo = 'India' GROUP BY Year ORDER BY Year ASC", order_sensitive=True),
        _case("ta_c09", "demo_chocolate", "time_trend_and_anomaly", "Doanh thu theo từng năm của nhóm sản phẩm Bars", "SELECT substr(s.SaleDate, 1, 4) AS Year, SUM(s.Amount) AS TotalSales FROM sales s JOIN products pr ON s.PID = pr.PID WHERE pr.Category = 'Bars' GROUP BY Year ORDER BY Year ASC", order_sensitive=True),
        _case("ta_c10", "demo_chocolate", "time_trend_and_anomaly", "Tháng nào năm 2023 có doanh thu cao nhất?", "SELECT substr(SaleDate, 1, 7) AS Month, SUM(Amount) AS TotalSales FROM sales WHERE substr(SaleDate, 1, 4) = '2023' GROUP BY Month ORDER BY TotalSales DESC LIMIT 1", order_sensitive=True),
        _case("ta_c11", "demo_chocolate", "time_trend_and_anomaly", "Số lượng ticket CRM tạo mới theo từng năm", "SELECT substr(CreatedAt, 1, 4) AS Year, COUNT(TicketID) AS TicketCount FROM crm_tickets GROUP BY Year ORDER BY Year ASC", order_sensitive=True),
        _case("ta_c12", "demo_chocolate", "time_trend_and_anomaly", "Tổng doanh thu hàng tháng năm 2022 để kiểm tra bất thường", "SELECT substr(SaleDate, 1, 7) AS Month, SUM(Amount) AS TotalSales FROM sales WHERE substr(SaleDate, 1, 4) = '2022' GROUP BY Month ORDER BY Month ASC", order_sensitive=True),
        # Yen Sao (8)
        _case("ta_y01", "demo_yen_sao", "time_trend_and_anomaly", "Xu hướng doanh thu theo từng tháng", "SELECT substr(ngay_dat, 1, 7) AS Month, SUM(tong_tien) AS TotalRevenue FROM don_hang GROUP BY Month ORDER BY Month ASC", order_sensitive=True),
        _case("ta_y02", "demo_yen_sao", "time_trend_and_anomaly", "Doanh thu theo từng năm", "SELECT substr(ngay_dat, 1, 4) AS Year, SUM(tong_tien) AS TotalRevenue FROM don_hang GROUP BY Year ORDER BY Year ASC", order_sensitive=True),
        _case("ta_y03", "demo_yen_sao", "time_trend_and_anomaly", "Xu hướng doanh thu theo từng tháng năm 2023", "SELECT substr(ngay_dat, 1, 7) AS Month, SUM(tong_tien) AS TotalRevenue FROM don_hang WHERE substr(ngay_dat, 1, 4) = '2023' GROUP BY Month ORDER BY Month ASC", order_sensitive=True),
        _case("ta_y04", "demo_yen_sao", "time_trend_and_anomaly", "Xu hướng doanh thu theo từng tháng năm 2024", "SELECT substr(ngay_dat, 1, 7) AS Month, SUM(tong_tien) AS TotalRevenue FROM don_hang WHERE substr(ngay_dat, 1, 4) = '2024' GROUP BY Month ORDER BY Month ASC", order_sensitive=True),
        _case("ta_y05", "demo_yen_sao", "time_trend_and_anomaly", "Số lượng đơn hàng theo từng tháng năm 2024", "SELECT substr(ngay_dat, 1, 7) AS Month, COUNT(ma_don) AS OrderCount FROM don_hang WHERE substr(ngay_dat, 1, 4) = '2024' GROUP BY Month ORDER BY Month ASC", order_sensitive=True),
        _case("ta_y06", "demo_yen_sao", "time_trend_and_anomaly", "Tổng công nợ phát sinh theo từng năm", "SELECT substr(ngay_dat, 1, 4) AS Year, SUM(con_no) AS TotalDebt FROM don_hang GROUP BY Year ORDER BY Year ASC", order_sensitive=True),
        _case("ta_y07", "demo_yen_sao", "time_trend_and_anomaly", "Tháng nào năm 2024 có doanh thu cao nhất?", "SELECT substr(ngay_dat, 1, 7) AS Month, SUM(tong_tien) AS TotalRevenue FROM don_hang WHERE substr(ngay_dat, 1, 4) = '2024' GROUP BY Month ORDER BY TotalRevenue DESC LIMIT 1", order_sensitive=True),
        _case("ta_y08", "demo_yen_sao", "time_trend_and_anomaly", "Doanh thu theo từng tháng của kênh Bán sỉ đại lý", "SELECT substr(ngay_dat, 1, 7) AS Month, SUM(tong_tien) AS TotalRevenue FROM don_hang WHERE kenh_ban = 'Bán sỉ đại lý' GROUP BY Month ORDER BY Month ASC", order_sensitive=True),
    ]


def _build_multiturn_carryover() -> List[Dict[str, Any]]:
    h_c_top5_prod = [{"query": "Top 5 sản phẩm có doanh thu cao nhất", "sql": "SELECT pr.Product, SUM(s.Amount) AS TotalSales FROM sales s JOIN products pr ON s.PID = pr.PID GROUP BY pr.Product ORDER BY TotalSales DESC LIMIT 5", "columns": ["Product", "TotalSales"], "row_count": 5}]
    h_c_top5_emp = [{"query": "Top 5 nhân viên bán hàng có doanh thu cao nhất", "sql": "SELECT pe.Salesperson, SUM(s.Amount) AS TotalSales FROM sales s JOIN people pe ON s.SPID = pe.SPID GROUP BY pe.Salesperson ORDER BY TotalSales DESC LIMIT 5", "columns": ["Salesperson", "TotalSales"], "row_count": 5}]
    h_c_team = [{"query": "Doanh thu theo từng đội ngũ (Team)", "sql": "SELECT pe.Team, SUM(s.Amount) AS TotalSales FROM sales s JOIN people pe ON s.SPID = pe.SPID WHERE pe.Team != '' GROUP BY pe.Team", "columns": ["Team", "TotalSales"], "row_count": 3}]
    h_c_cat = [{"query": "Doanh thu theo từng danh mục sản phẩm (Category)", "sql": "SELECT pr.Category, SUM(s.Amount) AS TotalSales FROM sales s JOIN products pr ON s.PID = pr.PID GROUP BY pr.Category", "columns": ["Category", "TotalSales"], "row_count": 3}]
    h_y_top5_prod = [{"query": "Top 5 sản phẩm bán chạy nhất theo doanh thu", "sql": "SELECT sp.ten_sp, SUM(ct.thanh_tien) AS TotalRevenue FROM chi_tiet_don_hang ct JOIN san_pham sp ON ct.ma_sp = sp.ma_sp GROUP BY sp.ten_sp ORDER BY TotalRevenue DESC LIMIT 5", "columns": ["ten_sp", "TotalRevenue"], "row_count": 5}]
    h_y_channel = [{"query": "Doanh thu theo từng kênh bán hàng", "sql": "SELECT kenh_ban, SUM(tong_tien) AS TotalRevenue FROM don_hang GROUP BY kenh_ban", "columns": ["kenh_ban", "TotalRevenue"], "row_count": 4}]
    h_y_tier = [{"query": "Doanh thu theo từng loại khách hàng", "sql": "SELECT kh.loai_khach, SUM(dh.tong_tien) AS TotalRevenue FROM don_hang dh JOIN khach_hang kh ON dh.ma_kh = kh.ma_kh GROUP BY kh.loai_khach", "columns": ["loai_khach", "TotalRevenue"], "row_count": 4}]

    return [
        # Chocolate (12)
        _case("mt_c01", "demo_chocolate", "multi_turn_carryover", "Riêng khu vực APAC thì sao?", "SELECT pr.Product, SUM(s.Amount) AS TotalSales FROM sales s JOIN products pr ON s.PID = pr.PID JOIN geo g ON s.GeoID = g.GeoID WHERE g.Region = 'APAC' GROUP BY pr.Product ORDER BY TotalSales DESC LIMIT 5", order_sensitive=True, history=h_c_top5_prod),
        _case("mt_c02", "demo_chocolate", "multi_turn_carryover", "Riêng khu vực Europe thì sao?", "SELECT pr.Product, SUM(s.Amount) AS TotalSales FROM sales s JOIN products pr ON s.PID = pr.PID JOIN geo g ON s.GeoID = g.GeoID WHERE g.Region = 'Europe' GROUP BY pr.Product ORDER BY TotalSales DESC LIMIT 5", order_sensitive=True, history=h_c_top5_prod),
        _case("mt_c03", "demo_chocolate", "multi_turn_carryover", "Chỉ tính năm 2023", "SELECT pr.Product, SUM(s.Amount) AS TotalSales FROM sales s JOIN products pr ON s.PID = pr.PID WHERE substr(s.SaleDate, 1, 4) = '2023' GROUP BY pr.Product ORDER BY TotalSales DESC LIMIT 5", order_sensitive=True, history=h_c_top5_prod),
        _case("mt_c04", "demo_chocolate", "multi_turn_carryover", "Còn năm 2022 thì sao?", "SELECT pr.Product, SUM(s.Amount) AS TotalSales FROM sales s JOIN products pr ON s.PID = pr.PID WHERE substr(s.SaleDate, 1, 4) = '2022' GROUP BY pr.Product ORDER BY TotalSales DESC LIMIT 5", order_sensitive=True, history=h_c_top5_prod),
        _case("mt_c05", "demo_chocolate", "multi_turn_carryover", "Lọc riêng thị trường India", "SELECT pr.Product, SUM(s.Amount) AS TotalSales FROM sales s JOIN products pr ON s.PID = pr.PID JOIN geo g ON s.GeoID = g.GeoID WHERE g.Geo = 'India' GROUP BY pr.Product ORDER BY TotalSales DESC LIMIT 5", order_sensitive=True, history=h_c_top5_prod),
        _case("mt_c06", "demo_chocolate", "multi_turn_carryover", "Riêng khu vực APAC thì sao?", "SELECT pe.Salesperson, SUM(s.Amount) AS TotalSales FROM sales s JOIN people pe ON s.SPID = pe.SPID JOIN geo g ON s.GeoID = g.GeoID WHERE g.Region = 'APAC' GROUP BY pe.Salesperson ORDER BY TotalSales DESC LIMIT 5", order_sensitive=True, history=h_c_top5_emp),
        _case("mt_c07", "demo_chocolate", "multi_turn_carryover", "Chỉ tính năm 2021", "SELECT pe.Salesperson, SUM(s.Amount) AS TotalSales FROM sales s JOIN people pe ON s.SPID = pe.SPID WHERE substr(s.SaleDate, 1, 4) = '2021' GROUP BY pe.Salesperson ORDER BY TotalSales DESC LIMIT 5", order_sensitive=True, history=h_c_top5_emp),
        _case("mt_c08", "demo_chocolate", "multi_turn_carryover", "Lọc riêng thị trường USA", "SELECT pe.Salesperson, SUM(s.Amount) AS TotalSales FROM sales s JOIN people pe ON s.SPID = pe.SPID JOIN geo g ON s.GeoID = g.GeoID WHERE g.Geo = 'USA' GROUP BY pe.Salesperson ORDER BY TotalSales DESC LIMIT 5", order_sensitive=True, history=h_c_top5_emp),
        _case("mt_c09", "demo_chocolate", "multi_turn_carryover", "Chỉ tính năm 2023", "SELECT pe.Team, SUM(s.Amount) AS TotalSales FROM sales s JOIN people pe ON s.SPID = pe.SPID WHERE pe.Team != '' AND substr(s.SaleDate, 1, 4) = '2023' GROUP BY pe.Team", history=h_c_team),
        _case("mt_c10", "demo_chocolate", "multi_turn_carryover", "Riêng khu vực Americas thì sao?", "SELECT pe.Team, SUM(s.Amount) AS TotalSales FROM sales s JOIN people pe ON s.SPID = pe.SPID JOIN geo g ON s.GeoID = g.GeoID WHERE pe.Team != '' AND g.Region = 'Americas' GROUP BY pe.Team", history=h_c_team),
        _case("mt_c11", "demo_chocolate", "multi_turn_carryover", "Chỉ tính năm 2022", "SELECT pr.Category, SUM(s.Amount) AS TotalSales FROM sales s JOIN products pr ON s.PID = pr.PID WHERE substr(s.SaleDate, 1, 4) = '2022' GROUP BY pr.Category", history=h_c_cat),
        _case("mt_c12", "demo_chocolate", "multi_turn_carryover", "Lọc riêng khu vực Europe", "SELECT pr.Category, SUM(s.Amount) AS TotalSales FROM sales s JOIN products pr ON s.PID = pr.PID JOIN geo g ON s.GeoID = g.GeoID WHERE g.Region = 'Europe' GROUP BY pr.Category", history=h_c_cat),
        # Yen Sao (8)
        _case("mt_y01", "demo_yen_sao", "multi_turn_carryover", "Chỉ tính năm 2024", "SELECT sp.ten_sp, SUM(ct.thanh_tien) AS TotalRevenue FROM chi_tiet_don_hang ct JOIN san_pham sp ON ct.ma_sp = sp.ma_sp JOIN don_hang dh ON ct.ma_don = dh.ma_don WHERE substr(dh.ngay_dat, 1, 4) = '2024' GROUP BY sp.ten_sp ORDER BY TotalRevenue DESC LIMIT 5", order_sensitive=True, history=h_y_top5_prod),
        _case("mt_y02", "demo_yen_sao", "multi_turn_carryover", "Còn năm 2023 thì sao?", "SELECT sp.ten_sp, SUM(ct.thanh_tien) AS TotalRevenue FROM chi_tiet_don_hang ct JOIN san_pham sp ON ct.ma_sp = sp.ma_sp JOIN don_hang dh ON ct.ma_don = dh.ma_don WHERE substr(dh.ngay_dat, 1, 4) = '2023' GROUP BY sp.ten_sp ORDER BY TotalRevenue DESC LIMIT 5", order_sensitive=True, history=h_y_top5_prod),
        _case("mt_y03", "demo_yen_sao", "multi_turn_carryover", "Riêng khu vực TP.HCM thì sao?", "SELECT sp.ten_sp, SUM(ct.thanh_tien) AS TotalRevenue FROM chi_tiet_don_hang ct JOIN san_pham sp ON ct.ma_sp = sp.ma_sp JOIN don_hang dh ON ct.ma_don = dh.ma_don JOIN khach_hang kh ON dh.ma_kh = kh.ma_kh WHERE kh.khu_vuc = 'TP.HCM' GROUP BY sp.ten_sp ORDER BY TotalRevenue DESC LIMIT 5", order_sensitive=True, history=h_y_top5_prod),
        _case("mt_y04", "demo_yen_sao", "multi_turn_carryover", "Riêng khu vực Hà Nội thì sao?", "SELECT sp.ten_sp, SUM(ct.thanh_tien) AS TotalRevenue FROM chi_tiet_don_hang ct JOIN san_pham sp ON ct.ma_sp = sp.ma_sp JOIN don_hang dh ON ct.ma_don = dh.ma_don JOIN khach_hang kh ON dh.ma_kh = kh.ma_kh WHERE kh.khu_vuc = 'Hà Nội' GROUP BY sp.ten_sp ORDER BY TotalRevenue DESC LIMIT 5", order_sensitive=True, history=h_y_top5_prod),
        _case("mt_y05", "demo_yen_sao", "multi_turn_carryover", "Chỉ tính năm 2024", "SELECT kenh_ban, SUM(tong_tien) AS TotalRevenue FROM don_hang WHERE substr(ngay_dat, 1, 4) = '2024' GROUP BY kenh_ban", history=h_y_channel),
        _case("mt_y06", "demo_yen_sao", "multi_turn_carryover", "Còn năm 2023 thì sao?", "SELECT kenh_ban, SUM(tong_tien) AS TotalRevenue FROM don_hang WHERE substr(ngay_dat, 1, 4) = '2023' GROUP BY kenh_ban", history=h_y_channel),
        _case("mt_y07", "demo_yen_sao", "multi_turn_carryover", "Chỉ tính năm 2024", "SELECT kh.loai_khach, SUM(dh.tong_tien) AS TotalRevenue FROM don_hang dh JOIN khach_hang kh ON dh.ma_kh = kh.ma_kh WHERE substr(dh.ngay_dat, 1, 4) = '2024' GROUP BY kh.loai_khach", history=h_y_tier),
        _case("mt_y08", "demo_yen_sao", "multi_turn_carryover", "Lọc riêng khu vực Đà Nẵng", "SELECT kh.loai_khach, SUM(dh.tong_tien) AS TotalRevenue FROM don_hang dh JOIN khach_hang kh ON dh.ma_kh = kh.ma_kh WHERE kh.khu_vuc = 'Đà Nẵng' GROUP BY kh.loai_khach", history=h_y_tier),
    ]


def _build_unanswerable() -> List[Dict[str, Any]]:
    return [
        # Chocolate (12)
        _case("un_c01", "demo_chocolate", "unanswerable_when2call", "Phân tích doanh thu theo độ tuổi khách hàng", expect_unanswerable=True),
        _case("un_c02", "demo_chocolate", "unanswerable_when2call", "Tỷ lệ hoàn trả đơn hàng theo từng sản phẩm", expect_unanswerable=True),
        _case("un_c03", "demo_chocolate", "unanswerable_when2call", "So sánh doanh thu theo giới tính của khách hàng", expect_unanswerable=True),
        _case("un_c04", "demo_chocolate", "unanswerable_when2call", "Tổng phí vận chuyển (shipping fee) theo từng quốc gia", expect_unanswerable=True),
        _case("un_c05", "demo_chocolate", "unanswerable_when2call", "Mức chiết khấu trung bình cho từng đơn hàng", expect_unanswerable=True),
        _case("un_c06", "demo_chocolate", "unanswerable_when2call", "Tồn kho hiện tại của từng sản phẩm trong kho", expect_unanswerable=True),
        _case("un_c07", "demo_chocolate", "unanswerable_when2call", "Điểm đánh giá hài lòng CSAT (1-5 sao) theo từng nhân viên", expect_unanswerable=True),
        _case("un_c08", "demo_chocolate", "unanswerable_when2call", "So sánh doanh thu theo nguồn quảng cáo Facebook Ads và TikTok Ads", expect_unanswerable=True),
        _case("un_c09", "demo_chocolate", "unanswerable_when2call", "Top 5 nhà cung cấp nguyên liệu lớn nhất", expect_unanswerable=True),
        _case("un_c10", "demo_chocolate", "unanswerable_when2call", "Tỷ lệ hủy đơn hàng của khách hàng mới", expect_unanswerable=True),
        _case("un_c11", "demo_chocolate", "unanswerable_when2call", "Thời tiết hôm nay ở Hà Nội thế nào?", expect_unanswerable=True),
        _case("un_c12", "demo_chocolate", "unanswerable_when2call", "Viết cho tôi một bài thơ ngắn về sô-cô-la", expect_unanswerable=True),
        # Yen Sao (8)
        _case("un_y01", "demo_yen_sao", "unanswerable_when2call", "Tỷ lệ khách hàng hủy đơn theo độ tuổi", expect_unanswerable=True),
        _case("un_y02", "demo_yen_sao", "unanswerable_when2call", "Phân tích doanh thu theo giới tính khách hàng", expect_unanswerable=True),
        _case("un_y03", "demo_yen_sao", "unanswerable_when2call", "Tổng phí vận chuyển giao hàng theo từng khu vực", expect_unanswerable=True),
        _case("un_y04", "demo_yen_sao", "unanswerable_when2call", "Tỷ lệ hoàn trả hàng hóa theo từng danh mục", expect_unanswerable=True),
        _case("un_y05", "demo_yen_sao", "unanswerable_when2call", "Chi phí quảng cáo Facebook và ROI từng chiến dịch", expect_unanswerable=True),
        _case("un_y06", "demo_yen_sao", "unanswerable_when2call", "Doanh số theo từng nhân viên tư vấn bán hàng", expect_unanswerable=True),
        _case("un_y07", "demo_yen_sao", "unanswerable_when2call", "Điểm đánh giá 5 sao của khách hàng cho từng sản phẩm", expect_unanswerable=True),
        _case("un_y08", "demo_yen_sao", "unanswerable_when2call", "Giá vàng hôm nay bao nhiêu?", expect_unanswerable=True),
    ]


def build_and_verify() -> List[Dict[str, Any]]:
    all_cases = (
        _build_simple_kpi_and_topn()
        + _build_multi_join_and_crm()
        + _build_trends_and_anomaly()
        + _build_multiturn_carryover()
        + _build_unanswerable()
    )
    engines = {
        "demo_chocolate": build_demo_engine("chocolate"),
        "demo_yen_sao": build_demo_engine("yen_sao"),
    }
    errors: List[str] = []
    for c in all_cases:
        if c["expect_unanswerable"]:
            continue
        try:
            df = pd.read_sql_query(c["gold_sql"], engines[c["source"]])
            if df.empty:
                errors.append(f"{c['id']}: gold_sql returned 0 rows")
        except Exception as exc:
            errors.append(f"{c['id']}: {type(exc).__name__}: {exc}")
    if errors:
        raise RuntimeError("Golden SQL validation failed:\n" + "\n".join(errors))
    return all_cases


def main() -> int:
    cases = build_and_verify()
    OUT_PATH.parent.mkdir(parents=True, exist_ok=True)
    with OUT_PATH.open("w", encoding="utf-8") as f:
        for c in cases:
            f.write(json.dumps(c, ensure_ascii=False) + "\n")
    print(f"Wrote {len(cases)} verified golden hold-out cases -> {OUT_PATH}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
