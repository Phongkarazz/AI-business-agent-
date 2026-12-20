"""Generate 3 realistic multi-industry Vietnamese SME workspaces under data/demo_businesses/."""

from __future__ import annotations

import datetime as dt
import pathlib
import sys

import openpyxl

PROJECT_ROOT = pathlib.Path(__file__).resolve().parent.parent
if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))

BASE = PROJECT_ROOT / "data" / "seeds" / "demo_businesses"


def build_cafe_pho_viet() -> None:
    ws = BASE / "cafe_pho_viet"
    ws.mkdir(parents=True, exist_ok=True)

    wb = openpyxl.Workbook()
    s1 = wb.active
    s1.title = "DonHang"
    s1.append(["BÁO CÁO ĐƠN HÀNG QUÁN CAFE PHỐ VIỆT - THÁNG 10/2026"])
    s1.append(["Cơ sở: Quận 1 - TP.HCM", "", "", "", ""])
    s1.append(["ma_don", "ngay_ban", "ten_mon", "so_luong", "thanh_tien", "trang_thai"])
    rows_s1 = [
        ("CF001", "01/10/2026", "Cà phê sữa đá", 3, "105.000 đ", "Hoàn thành"),
        ("CF002", "01/10/2026", "Bạc xỉu", 2, "78.000 đ", "Hoàn thành"),
        ("CF003", "02/10/2026", "Trà đào cam sả", 4, "180.000 đ", "Hoàn thành"),
        ("CF004", "03/10/2026", "Matcha đá xay", 2, "110.000 đ", "Đã hủy"),
        ("CF005", "03/10/2026", "Cà phê sữa đá", 5, "175.000 đ", "Hoàn thành"),
        ("CF006", "04/10/2026", "Trà sen vàng", 3, "147.000 đ", "Hoàn thành"),
        ("CF007", "05/10/2026", "Cà phê muối", 4, "160.000 đ", "Hoàn thành"),
        ("CF008", "05/10/2026", "Bạc xỉu", 3, "117.000 đ", "Hoàn thành"),
        ("CF009", "06/10/2026", "Trà đào cam sả", 2, "90.000 đ", "Hoàn thành"),
        ("CF010", "06/10/2026", "Cà phê sữa đá", 6, "210.000 đ", "Hoàn thành"),
        ("CF011", "06/10/2026", "Matcha đá xay", 1, "55.000 đ", "Trả lại"),
    ]
    for r in rows_s1:
        s1.append(list(r))

    s2 = wb.create_sheet("DanhMucMon")
    s2.append(["ten_mon", "nhom_mon", "don_gia"])
    for r in [
        ("Cà phê sữa đá", "Cà phê", 35000),
        ("Bạc xỉu", "Cà phê", 39000),
        ("Cà phê muối", "Cà phê", 40000),
        ("Trà đào cam sả", "Trà trái cây", 45000),
        ("Trà sen vàng", "Trà trái cây", 49000),
        ("Matcha đá xay", "Đá xay", 55000),
    ]:
        s2.append(list(r))

    wb.save(ws / "bao_cao_ban_hang.xlsx")
    (ws / "README.md").write_text(
        "# Quán Cafe Phố Việt\n"
        "- File Excel gồm 2 sheet: `DonHang` (đơn hàng bán lẻ hàng ngày) và `DanhMucMon` (menu đồ uống).\n"
        "- Doanh thu thực tế chỉ tính các đơn có `trang_thai = 'Hoàn thành'` (loại trừ `'Đã hủy'` và `'Trả lại'`).\n"
        "- Quán không ghi thông tin khách hàng hay tồn kho nguyên liệu trong file này.\n",
        encoding="utf-8",
    )


def build_nha_thuoc_an_tam() -> None:
    ws = BASE / "nha_thuoc_an_tam"
    ws.mkdir(parents=True, exist_ok=True)

    (ws / "hoa_don_ban.csv").write_text(
        "ma_hd,ngay_gd,ten_thuoc,don_vi,so_luong,doanh_thu,kenh_ban,trang_thai\n"
        "HD01,2026-10-01,Panadol Extra,Hộp,4,240000,Tại quầy,Hoàn tất\n"
        "HD02,2026-10-01,Vitamin C 500mg,Lọ,2,190000,Zalo,Hoàn tất\n"
        "HD03,2026-10-02,Nước muối sinh lý,Chai,10,120000,Tại quầy,Hoàn tất\n"
        "HD04,2026-10-03,Men tiêu hóa Enterogermina,Hộp,3,480000,Tại quầy,Hoàn tất\n"
        "HD05,2026-10-03,Panadol Extra,Hộp,1,60000,Zalo,Đã hủy\n"
        "HD06,2026-10-04,Si rô ho Bảo Thanh,Chai,3,165000,Tại quầy,Hoàn tất\n"
        "HD07,2026-10-05,Panadol Extra,Hộp,5,300000,Zalo,Hoàn tất\n"
        "HD08,2026-10-05,Vitamin C 500mg,Lọ,3,285000,Tại quầy,Hoàn tất\n",
        encoding="utf-8",
    )
    (ws / "phieu_nhap_thuoc.csv").write_text(
        "ma_phieu,ngay_nhap,ten_thuoc,nha_cung_cap,so_luong_nhap,gia_nhap\n"
        "PN01,2026-09-25,Panadol Extra,Dược Hậu Giang,20,42000\n"
        "PN02,2026-09-26,Vitamin C 500mg,Traphaco,15,65000\n"
        "PN03,2026-09-28,Men tiêu hóa Enterogermina,Sanofi VN,10,115000\n"
        "PN04,2026-10-01,Nước muối sinh lý,Vĩnh Phúc,30,7000\n"
        "PN05,2026-10-02,Si rô ho Bảo Thanh,Hoa Linh,12,38000\n",
        encoding="utf-8",
    )
    (ws / "README.md").write_text(
        "# Nhà Thuốc An Tâm\n"
        "- `hoa_don_ban`: doanh thu theo kênh (`Tại quầy`, `Zalo`). Chỉ tính đơn `Hoàn tất`.\n"
        "- `phieu_nhap_thuoc`: đơn giá nhập theo đơn vị thuốc (`gia_nhap` * `so_luong_nhap` là tổng tiền nhập).\n"
        "- Không lưu giới tính hay địa chỉ bệnh nhân.\n",
        encoding="utf-8",
    )


def build_vlxd_minh_phat() -> None:
    ws = BASE / "vlxd_minh_phat"
    ws.mkdir(parents=True, exist_ok=True)

    wb = openpyxl.Workbook()
    s = wb.active
    s.title = "CongNoBanHang"
    s.append(["ma_don", "ngay_ban", "ten_khach_hang", "vat_lieu", "tong_tien", "da_thanh_toan", "trang_thai"])
    rows = [
        ("VL01", dt.date(2026, 10, 1), "Công ty Xây dựng Hùng Vương", "Xi măng Hà Tiên", 15000000, 10000000, "Đã giao"),
        ("VL02", dt.date(2026, 10, 2), "Nguyễn Thanh Tâm", "Thép Pomina phi 10", 8500000, 8500000, "Đã giao"),
        ("VL03", dt.date(2026, 10, 3), "Nhà thầu Minh Đức", "Gạch ống Tuynel", 12000000, 5000000, "Đã giao"),
        ("VL04", dt.date(2026, 10, 4), "Công ty Xây dựng Hùng Vương", "Cát xây dựng", 6000000, 2000000, "Đã giao"),
        ("VL05", dt.date(2026, 10, 4), "Trần Quốc Bảo", "Sơn Dulux nội thất", 4200000, 0, "Đã hủy"),
        ("VL06", dt.date(2026, 10, 5), "Nhà thầu Minh Đức", "Xi măng Hà Tiên", 9000000, 9000000, "Đã giao"),
    ]
    for r in rows:
        s.append(list(r))

    wb.save(ws / "so_theo_doi_vlxd.xlsx")
    (ws / "README.md").write_text(
        "# Cửa Hàng Vật Liệu Xây Dựng Minh Phát\n"
        "- Bảng `CongNoBanHang` theo dõi doanh thu và thu tiền từng đơn.\n"
        "- Công nợ còn thiếu của mỗi đơn hợp lệ (`trang_thai != 'Đã hủy'`) = `tong_tien - da_thanh_toan`.\n",
        encoding="utf-8",
    )


if __name__ == "__main__":
    build_cafe_pho_viet()
    build_nha_thuoc_an_tam()
    build_vlxd_minh_phat()
    print("Created demo_businesses successfully at:", BASE)
