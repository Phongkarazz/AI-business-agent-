from __future__ import annotations
from server.analytics.heuristics._imports import *  # noqa: F401,F403

def _split_insight_sections_step_2(*, cleaned=None, dept_pattern=None, df=None, is_en=None, k=None, l=None, part_21=None, part_22=None, part_23=None, q_low=None, term=None, text=None, user_query=None, w=None, **_extra):
    def clean_cfo_artifacts(text: str) -> str:
        if not text:
            return text
        # Sửa "Nhân sự Sales" -> "Phòng ban Sales"
        text = re.sub(dept_pattern, r"Phòng ban \1", text)
        # Sửa triệt để lỗi gọi Đội ngũ / Nhóm bán hàng (Delish, Jucies, Yummies, Tempo) là "Kỳ", "Giai đoạn đạt đỉnh", "Kỳ đạt đỉnh"
        text = re.sub(r"(?i)\bKỳ\s+đạt\s+đỉnh(?:\s*\(Peak\s+Period\))?:\s*['\"]?(Delish|Jucies|Yummies|Tempo)\b", r"Đội ngũ đạt đỉnh: \1", text)
        text = re.sub(r"(?i)\bKỳ\s+chạm\s+đáy(?:\s*\(Trough\s+Period\))?:\s*['\"]?(Delish|Jucies|Yummies|Tempo)\b", r"Đội ngũ cần kích cầu: \1", text)
        text = re.sub(r"(?i)\bMốc\s+tham\s+chiếu\s+kỳ\s+đỉnh:\s*['\"]?(Delish|Jucies|Yummies|Tempo)\b", r"Mốc tham chiếu đạt đỉnh: Đội ngũ \1", text)
        text = re.sub(r"(?i)\bKỳ\s+trọng\s+điểm\s+cần\s+kích\s+cầu:\s*['\"]?(Delish|Jucies|Yummies|Tempo)\b", r"Đội ngũ trọng điểm cần kích cầu: \1", text)
        text = re.sub(r"(?i)\bgiai\s+đoạn\s+đạt\s+đỉnh\s+(?:\*\*)?['\"]?(Delish|Jucies|Yummies|Tempo)['\"]?(?:\*\*)?", r"giai đoạn đạt đỉnh của Đội ngũ \1", text)
        text = re.sub(r"(?i)\btương\s+tự\s+kỳ\s+(?:\*\*)?['\"]?(Delish|Jucies|Yummies|Tempo)['\"]?(?:\*\*)?", r"tương tự Đội ngũ \1", text)
        text = re.sub(r"(?i)\b(?:kỳ|chu\s+kỳ)\s+['\"]?(Delish|Jucies|Yummies|Tempo)['\"]?\b", r"Đội ngũ \1", text)
        text = re.sub(r"(?i)\bkỳ\s+(?:đỉnh|đáy)\s+['\"]?(Delish|Jucies|Yummies|Tempo)['\"]?\b", r"Đội ngũ \1", text)
        text = re.sub(r"(?i)\bPeak\s+Period:\s*['\"]?(Delish|Jucies|Yummies|Tempo)\b", r"Peak Team: \1", text)
        text = re.sub(r"(?i)\bTrough\s+Period:\s*['\"]?(Delish|Jucies|Yummies|Tempo)\b", r"Underperforming Team: \1", text)
        # Sửa triệt để các lỗi dùng từ sai khi gọi năm/thời gian là "Nhóm", "Đơn vị", "Nhân sự", "Phòng ban"
        text = re.sub(r"(?i)\b(?:nhóm|đơn vị|nhân sự|phòng ban)\s+(\*?\*?(?:19\d\d|20\d\d)\*?\*?)\b", r"Năm \1", text)
        text = re.sub(r"(?i)\b(?:nhóm|đơn vị)\s+dẫn\s+đầu\s+(\*?\*?(?:19\d\d|20\d\d)\*?\*?)\b", r"năm dẫn đầu \1", text)
        text = re.sub(r"(?i)\b(?:group|unit|personnel|department)\s+(\*?\*?(?:19\d\d|20\d\d)\*?\*?)\b", r"Year \1", text)
        text = re.sub(r"(?i)\bleading\s+(?:group|unit|personnel|department)\s+(\*?\*?(?:19\d\d|20\d\d)\*?\*?)\b", r"peak year \1", text)
        text = re.sub(r"(?i)\b(?:mũi nhọn dẫn đầu|đơn vị dẫn đầu|nhóm dẫn đầu)\s+(\*?\*?(?:19\d\d|20\d\d)\*?\*?)\b", r"năm dẫn đầu \1", text)
        text = re.sub(r"(?i)\b(?:các đơn vị|từng đơn vị|các nhóm)\s+(\*?\*?(?:19\d\d|20\d\d)\*?\*?)\b", r"năm \1", text)
        text = re.sub(r"(?i)\bGiai đoạn\s+(\*?\*?(?:19\d\d|20\d\d)\*?\*?)\b", r"Năm \1", text)
        # Loại bỏ cụm thừa "(hoặc vị trí dẫn đầu ...)" / "(hoặc đơn vị dẫn đầu ...)" nếu không có df để tái tạo
        text = re.sub(r"\s*\(hoặc (?:vị trí|đơn vị|nhóm) dẫn đầu\s+([^\)]+)\)", r", tương ứng vị trí dẫn đầu \1", text, flags=re.IGNORECASE)
        text = re.sub(r"Biên độ thấp hơn 100(?:\.0)?%\s*\(([^\)]+)\)\s*so với (?:vị trí|đơn vị|nhóm) dẫn đầu", r"Khoảng cách chênh lệch tuyệt đối \1 so với vị trí dẫn đầu", text, flags=re.IGNORECASE)
        # Loại bỏ các so sánh ngô nghê "thấp hơn 100.0%" hoặc "thấp hơn 0.0%"
        text = re.sub(r"\s*\((?:thấp|kém|nhỏ|ít) hơn 100(?:\.0)?% so với [^\)]+\)", "", text)
        text = re.sub(r"\s*(?:thấp|kém|nhỏ|ít) hơn 100(?:\.0)?% so với [^\,\.\n\)]+", "", text)
        text = re.sub(r"(?:thấp|kém|nhỏ|ít) hơn 0(?:\.0)?% so với [^\,\.\n\)]+", "ở mức tương đương so với chuẩn dẫn đầu", text)
        # Sửa "thấp hơn 0.0%" độc lập
        text = re.sub(r"thấp hơn 0(?:\.0)?%", "ở mức tương đương", text)

        # Tự động quy đổi phần trăm quá lớn (>= 1000%) sang hệ số lần (ví dụ: "vượt +946254.1%" -> "gấp hơn 9,463 lần") hoặc thêm dấu phẩy hàng nghìn
        def _replace_huge_pct(m):
            prefix_word = m.group(1) or ""
            raw_num = m.group(2).replace(",", "")
            try:
                val = float(raw_num)
            except ValueError:
                return m.group(0)
            if val >= 1000:
                mult = (val / 100.0) + 1.0
                if any(w in prefix_word.lower() for w in ["vượt", "cao hơn", "tăng", "hơn"]):
                    if mult >= 100:
                        return f"gấp hơn {mult:,.0f} lần"
                    return f"gấp {mult:,.1f} lần"
                return f"{prefix_word}{val:,.1f}%"
            return m.group(0)

        text = re.sub(r"((?:vượt|cao hơn|tăng|hơn)\s*\+?|\+)(\d{4,}(?:\.\d+)?)%", _replace_huge_pct, text, flags=re.IGNORECASE)

        # Format dấu phẩy hàng nghìn cho mọi con số phần trăm >= 1000% còn lại chưa có dấu phẩy
        def _comma_pct(m):
            sign = m.group(1) or ""
            num_s = m.group(2)
            try:
                v = float(num_s)
                if v >= 1000:
                    return f"{sign}{v:,.1f}%"
            except ValueError:
                pass
            return m.group(0)

        text = re.sub(r"([+\-]?)(\d{4,}(?:\.\d+)?)%", _comma_pct, text)

        # Sửa khoảng trắng thừa hoặc ngoặc rỗng do regex tạo ra
        text = re.sub(r"\(\s*\)", "", text)
        text = re.sub(r"[ \t]{2,}", " ", text)
        # BẮT BUỘC: Mỗi một ý (gạch đầu dòng • hoặc icon 🔴🟡🟢) phải xuống dòng cách đoạn (\n\n) rõ ràng
        text = re.sub(r"(?<=[^\n])\s*•\s*", "\n\n• ", text)
        text = re.sub(r"(?<=[^\n])\s*(?=[🔴🟡🟢])", "\n\n• ", text)
        # Chuẩn hóa từng dòng, loại bỏ bullet lặp, chấm thừa hoặc khoảng trắng ở đầu dòng nhưng bảo tồn trọn vẹn dấu ** in đậm
        raw_lines = [l.strip() for l in text.split("\n") if l.strip()]
        formatted_lines = []
        for l in raw_lines:
            l = re.sub(r"^[•\.\-\s]+", "", l).strip()
            if not l:
                continue
            # Tự động sửa lỗi orphaned **: nếu thiếu dấu mở ** (VD: "Tag**:" -> "**Tag**:")
            l = re.sub(r"^(?!\*\*)([^\n\*:]+)\*\*\s*:", r"**\1**:", l)
            l = f"• {l}"
            formatted_lines.append(l)
        return "\n\n".join(formatted_lines)

    part_21 = clean_cfo_artifacts(part_21)
    part_22 = clean_cfo_artifacts(part_22)
    part_23 = clean_cfo_artifacts(part_23)

    # Nếu truy vấn về lãnh đạo/giới tính quản lý nhưng action plan bị nhiễm từ khóa khủng hoảng nhân sự ngô nghê -> ép dùng bộ tạo chuẩn CFO
    is_mgr_query = any(k in q_low for k in ["dept_manager", "quản lý", "trưởng phòng", "manager", "lãnh đạo", "giám đốc", "giới tính", "gender"])
    if is_mgr_query:
        hr_panic_terms = ["đãi ngộ", "stay-interview", "exit interview", "phỏng vấn thôi việc", "nguy cơ thôi việc", "chảy máu chất xám", "bù đắp thâm hụt"]
        if any(term in part_23.lower() for term in hr_panic_terms):
            part_23 = generate_data_grounded_action_plan(df, is_en=is_en, user_query=user_query)
        if any(term in part_22.lower() for term in ["chảy máu chất xám", "nguy cơ thôi việc"]):
            part_22 = generate_data_grounded_hypotheses(df, user_query=user_query, is_en=is_en)

    if not part_21 and not part_22 and not part_23:
        lines_fallback = [re.sub(r"^#+\s*", "", l).strip() for l in cleaned.split("\n") if l.strip() and not l.strip().startswith("#")]
        part_21 = "\n\n".join(lines_fallback)

    return {
        "anomaly": escape_markdown_currency_symbols(part_21),
        "hypothesis": escape_markdown_currency_symbols(part_22),
        "action_plan": escape_markdown_currency_symbols(part_23),
    }


def normalize_diagnostic_dataframe(df: pd.DataFrame, user_query: str = "") -> pd.DataFrame:
    """Chuẩn hóa mọi DataFrame (kể cả bảng giao dịch thô `SELECT * FROM table` hoặc bảng danh mục chỉ chứa văn bản
    từ BẤT KỲ cơ sở dữ liệu nào) thành bảng thực thể phân tích chuẩn để `generate_hypothesis_tree`,
    `extract_selectable_units` và `generate_persona_action_plan` hoạt động 100% động trên mọi schema.
    """
    if df is None or df.empty:
        return df

    primary_col, label_col = select_primary_insight_columns(df, user_query=user_query)
    time_col = find_time_column(df)

    if primary_col and is_id_like(primary_col):
        primary_col = None
    if not primary_col:
        num_cols = [c for c in df.select_dtypes(include="number").columns if not is_id_like(c)]
        primary_col = num_cols[0] if num_cols else None

    # Trường hợp 1: Bảng chỉ chứa văn bản / danh mục (VD: Customers, Suppliers, Directory) chưa có cột số phi-ID
    if not primary_col:
        best_cat = None
        best_score = -1
        for col in df.columns:
            if is_id_like(col) or _is_status_or_eval_column(df, col):
                continue
            s_clean = df[col].dropna().astype(str).str.strip()
            s_clean = s_clean[~s_clean.str.lower().isin(["", "nan", "none", "null"])]
            if s_clean.empty:
                continue
            n_uniq = s_clean.nunique()
            if 2 <= n_uniq <= max(30, len(df) - 1):
                c_low = str(col).lower()
                score = 10
                if any(k in c_low for k in ["country", "region", "city", "category", "type", "department", "team", "status", "title", "role", "segment", "industry", "airline", "hospital", "branch", "store", "channel"]):
                    score += 50
                if n_uniq < len(s_clean):
                    score += 35
                if score > best_score:
                    best_score = score
                    best_cat = col
        if best_cat is None:
            best_cat = label_col or df.columns[0]
        grouped = (
            df.dropna(subset=[best_cat])
            .assign(_grp_val=lambda x: x[best_cat].astype(str).str.strip())
            .query("_grp_val != '' and _grp_val.str.lower() not in ['nan', 'none', 'null']")
            .groupby("_grp_val", as_index=False)
            .size()
            .rename(columns={"_grp_val": best_cat, "size": "RecordCount"})
            .sort_values("RecordCount", ascending=False)
            .reset_index(drop=True)
        )
        return grouped if not grouped.empty else df

    # Trường hợp 2: Bảng giao dịch thô nhiều dòng lặp lại theo chiều phân loại (VD: Orders, Transactions, Logs)
    if label_col and label_col in df.columns:
        s_lbl = df[label_col].dropna().astype(str).str.strip()
        n_uniq = s_lbl.nunique()
        is_multi_ts = bool(
            time_col and time_col != label_col and get_row_identity_column(df) is None and len(df.columns) <= 5
        )
        if 2 <= n_uniq < len(df) and n_uniq <= max(35, int(len(df) * 0.8)) and not is_multi_ts:
            agg_spec = {}
            for col in df.columns:
                if col == label_col or is_id_like(col):
                    continue
                if pd.api.types.is_numeric_dtype(df[col]):
                    c_low = str(col).lower()
                    if any(k in c_low for k in ["avg", "average", "trung bình", "bình quân", "mean", "pct", "percent", "ratio", "tỷ lệ", "rate", "share", "margin", "price", "unitprice"]):
                        agg_spec[col] = "mean"
                    else:
                        agg_spec[col] = "sum"
            if primary_col in agg_spec:
                work = df.dropna(subset=[label_col]).copy()
                work[label_col] = work[label_col].astype(str).str.strip()
                work = work[~work[label_col].str.lower().isin(["", "nan", "none", "null"])]
                if not work.empty:
                    grouped = work.groupby(label_col, as_index=False).agg(agg_spec)
                    if len(grouped) >= 2:
                        grouped = grouped.sort_values(primary_col, ascending=False).reset_index(drop=True)
                        return grouped

    return df


def _format_diagnostic_metric_value(
    v: float,
    primary_col: str,
    is_money: bool,
    is_vnd_primary: bool,
    is_count_metric: bool,
    is_en: bool = False,
) -> str:
    """Format diagnostic metric value with proper currency/unit suffix and preserve 1 decimal place on non-integer count averages."""
    col_l = str(primary_col or "").lower()
    if is_money and is_vnd_primary:
        return _format_insight_currency_impl(v, primary_col, is_count_metric=False, force_vnd=True)
    if is_count_metric:
        if col_l == "recordcount":
            unit_sfx = " records" if is_en else " bản ghi"
        elif any(k in col_l for k in ("so_don", "sodon", "don_hang", "hoa_don", "orders", "order_count", "ticket")):
            unit_sfx = " orders" if is_en else " đơn"
        elif any(k in col_l for k in ("boxes", "so_hop", "sohop")):
            unit_sfx = " boxes" if is_en else " hộp"
        else:
            unit_sfx = ""
        if abs(v - round(v)) >= 0.05 and abs(v) < 100:
            return f"{v:,.1f}{unit_sfx}"
        return f"{int(round(v)):,}{unit_sfx}"
    prefix = "$" if is_money else ""
    if abs(v) >= 100:
        return f"{prefix}{v:,.0f}"
    if abs(v - round(v)) < 1e-4:
        return f"{prefix}{int(round(v)):,}"
    return f"{prefix}{v:,.2f}"


def _get_diagnostic_entity_nouns(
    entity_type: str,
    label_col: str = "",
    user_query: str = "",
) -> dict:
    """Return natural Vietnamese & English nouns for the analyzed entity (eliminating robotic 'Thực thể dẫn đầu')."""
    lbl_low = f"{label_col or ''} {user_query or ''}".lower()
    if any(k in lbl_low for k in ("kenh", "kênh", "channel")):
        return {
            "leader_vi": "Kênh bán đứng đầu",
            "leader_short_vi": "kênh bán đứng đầu",
            "bot_vi": "kênh bán thấp hơn",
            "plural_vi": "các kênh bán",
            "leader_en": "Leading channel",
        }
    if any(k in lbl_low for k in ("khach", "khách", "customer")):
        return {
            "leader_vi": "Khách hàng đứng đầu",
            "leader_short_vi": "khách hàng đứng đầu",
            "bot_vi": "khách hàng xếp cuối bảng",
            "plural_vi": "các khách hàng",
            "leader_en": "Top customer",
        }
    if any(k in lbl_low for k in ("nha_cung_cap", "nhà cung cấp", "ncc", "supplier")):
        return {
            "leader_vi": "Nhà cung cấp đứng đầu",
            "leader_short_vi": "nhà cung cấp đứng đầu",
            "bot_vi": "nhà cung cấp xếp cuối bảng",
            "plural_vi": "các nhà cung cấp",
            "leader_en": "Leading supplier",
        }
    if entity_type == "product" or any(k in lbl_low for k in ("thuoc", "thuốc", "mon", "món", "vat_lieu", "vật liệu", "san_pham", "sản phẩm", "mat_hang", "mặt hàng", "product")):
        return {
            "leader_vi": "Mặt hàng đứng đầu",
            "leader_short_vi": "mặt hàng chủ lực",
            "bot_vi": "mặt hàng xếp cuối bảng",
            "plural_vi": "các mặt hàng",
            "leader_en": "Leading product",
        }
    if entity_type == "geo":
        return {
            "leader_vi": "Khu vực đứng đầu",
            "leader_short_vi": "khu vực dẫn đầu",
            "bot_vi": "khu vực xếp cuối bảng",
            "plural_vi": "các khu vực",
            "leader_en": "Leading market",
        }
    if entity_type == "employee":
        if re.search(r"(?:^|_)(?:tho|thợ)", str(label_col or "").lower()):
            return {
                "leader_vi": "Thợ đứng đầu",
                "leader_short_vi": "thợ đứng đầu",
                "bot_vi": "thợ xếp cuối bảng",
                "plural_vi": "các thợ",
                "leader_en": "Top technician",
            }
        return {
            "leader_vi": "Nhân sự đứng đầu",
            "leader_short_vi": "nhân sự dẫn đầu",
            "bot_vi": "nhân sự xếp cuối bảng",
            "plural_vi": "các nhân sự",
            "leader_en": "Top performer",
        }
    if entity_type == "room":
        return {
            "leader_vi": "Phòng đứng đầu",
            "leader_short_vi": "phòng dẫn đầu",
            "bot_vi": "phòng xếp cuối bảng",
            "plural_vi": "các phòng",
            "leader_en": "Leading room",
        }
    if entity_type == "customer":
        return {
            "leader_vi": "Khách hàng đứng đầu",
            "leader_short_vi": "khách hàng đứng đầu",
            "bot_vi": "khách hàng xếp cuối bảng",
            "plural_vi": "các khách hàng",
            "leader_en": "Top customer",
        }
    if entity_type == "supplier":
        return {
            "leader_vi": "Nhà cung cấp đứng đầu",
            "leader_short_vi": "nhà cung cấp đứng đầu",
            "bot_vi": "nhà cung cấp xếp cuối bảng",
            "plural_vi": "các nhà cung cấp",
            "leader_en": "Leading supplier",
        }
    if entity_type == "department":
        return {
            "leader_vi": "Phòng ban đứng đầu",
            "leader_short_vi": "phòng ban dẫn đầu",
            "bot_vi": "phòng ban quy mô gọn nhất",
            "plural_vi": "các phòng ban",
            "leader_en": "Leading department",
        }
    if entity_type == "team":
        return {
            "leader_vi": "Nhóm đứng đầu",
            "leader_short_vi": "nhóm dẫn đầu",
            "bot_vi": "nhóm xếp cuối bảng",
            "plural_vi": "các nhóm",
            "leader_en": "Leading team",
        }
    return {
        "leader_vi": "Vị trí đứng đầu",
        "leader_short_vi": "mục đứng đầu",
        "bot_vi": "mục xếp cuối bảng",
        "plural_vi": "các mục khảo sát",
        "leader_en": "Leading item",
    }

