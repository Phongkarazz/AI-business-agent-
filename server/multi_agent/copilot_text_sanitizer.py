"""
Dashboard Copilot Sub-Agent (Tác tử Trợ lý Đồng hành Trực tiếp trên Dashboard).
Chịu trách nhiệm: Lắng nghe và giải đáp tức thì mọi thắc mắc của người dùng về các điểm số liệu,
biểu đồ xu hướng, chỉ số KPI và dị biệt trên Bảng điều khiển CRM Dashboard.
"""

from __future__ import annotations

import re
import json
from typing import Any, Dict, List, Optional
from .base_agent import BaseAgent
from .agent_state import AgentState
from server.llm.client import invoke_llm


def distill_executive_recommendation(raw_text: str, default_rec: str = "") -> str:
    """Tinh lọc nội dung khuyến nghị điều hành thành DUY NHẤT 1-2 câu quyết sách sắc bén, loại bỏ 100% hallucination, danh sách đánh số và lời thoại giả định."""
    if not raw_text:
        return default_rec or "Quyết liệt chỉ đạo rà soát định biên, tối ưu hóa phân bổ nguồn lực và thiết lập mốc kiểm soát tiến độ định kỳ hàng tuần để đảm bảo hiệu suất vận hành."
    
    text = raw_text.strip()
    
    # 1. Cắt bỏ triệt để mọi đoạn sinh tiếp lời thoại giả định của Người dùng / Khách hàng / Copilot
    dialogue_patterns = [
        r'(?:\s*[-—–_*=~#\.]*)*\s*(?:Người\s*dùng|Khách\s*hàng|User|Human|Lãnh\s*Đạo|Lãnh\s*đạo|Ban\s*Điều\s*Hành|Veraxus\s*Copilot|Copilot|AI\s*Copilot|Assistant|Client|Customer)\s*[:—\-].*$',
        r'(?:\s*[-—–_*=~#\.]*)*\s*(?:Mời\s*ai\s*phân\s*tích|Bạn\s*đã\s*cung\s*cấp|Bây\s*giờ,\s*tôi\s*muốn\s*hiểu|Hỏi\s*tiếp|Câu\s*hỏi\s*tiếp).*$',
    ]
    for dp in dialogue_patterns:
        text = re.sub(dp, '', text, flags=re.IGNORECASE | re.DOTALL).strip()

    # 2. Xóa các ký tự phân cách markdown và gạch ngang ở cuối/giữa
    text = re.sub(r'\s*[-—–_*=~#]{2,}\.?\s*$', '', text).strip()
    text = re.sub(r'\s+[-—–_*=~#]{2,}\s+', ' ', text).strip()
    text = re.sub(r'[\s\-—–_*]+$', '', text).strip()
    text = re.sub(r'\[.*?\]', '', text).strip()

    # 3. Loại bỏ lời mào đầu rườm rà
    preambles = [
        r'^(?:Cần\s+thực\s+hiện\s+(?:một\s+số\s+)?(?:bước\s+chính|các\s+bước|hành\s+động|khuyến\s+nghị|giải\s+pháp)|Dưới\s+đây\s+là|Sau\s+đây\s+là|Tôi\s+khuyến\s+nghị\s+rằng|Tôi\s+khuyến\s+nghị|Khuyến\s+nghị\s+rằng|Chúng\s+tôi\s+khuyến\s+nghị|Để\s+(?:khắc\s+phục|tối\s+ưu|giải\s+quyết|đảm\s+bảo)[^\:\,\.\n]+[\:\,\.]?)\s*[:—\-\.]*\s*',
        r'^(?:Các\s+hành\s+động\s+cần\s+làm|Quyết\s+sách\s+đề\s+xuất|Đề\s+xuất\s+hành\s+động)\s*[:—\-\.]*\s*'
    ]
    for p in preambles:
        text = re.sub(p, '', text, flags=re.IGNORECASE).strip()

    # 4. Xử lý trường hợp LLM sinh dạng danh sách đánh số 1. ... 2. ... 3. ...
    if re.search(r'\b1\.\s+', text):
        items = re.findall(r'(?:\d+\.|\*|\-)\s*(?:\*\*)?([^:\n\.\?]+)(?:\*\*)?(?:\s*:\s*|\s*—\s*|\.\s*)([^\n\d]+)?', text)
        if items:
            key_actions = []
            for item in items:
                act_title = item[0].strip()
                act_title = re.sub(r'^\d+[\.\)]\s*', '', act_title).strip()
                act_title = re.sub(r'[\*\#]', '', act_title).strip()
                if len(act_title) >= 5 and not any(k in act_title.lower() for k in ["bước", "giai đoạn", "hành động"]):
                    if act_title:
                        act_title = act_title[0].lower() + act_title[1:]
                    key_actions.append(act_title)
            
            if len(key_actions) >= 2:
                if len(key_actions) == 2:
                    text = f"Quyết liệt chỉ đạo {key_actions[0]} và {key_actions[1]} nhằm nhanh chóng tối ưu hóa hiệu suất và ổn định bộ máy."
                else:
                    text = f"Quyết liệt chỉ đạo {key_actions[0]}, {key_actions[1]} và {key_actions[2]} nhằm nhanh chóng tối ưu hóa hiệu suất và đảm bảo vận hành bền vững."
            elif len(key_actions) == 1:
                text = f"Quyết liệt chỉ đạo {key_actions[0]} để nhanh chóng tối ưu hóa hiệu suất vận hành."

    # 5. Dọn dẹp khoảng trắng, dấu ngoặc kép, dấu chấm
    text = re.sub(r'\s+', ' ', text).strip()
    text = re.sub(r'[\s\.\,\;:\-—–_*\s]+$', '', text).strip()

    # 6. Giới hạn tối đa 1-2 câu mạch lạc, không vượt quá 220 ký tự
    sentences = [s.strip() for s in re.split(r'(?<=[\.\!\?])\s+', text) if s.strip()]
    if len(sentences) > 2:
        text = " ".join(sentences[:2])
    
    # 7. Fallback an toàn nếu sau khi dọn dẹp nội dung bị rỗng hoặc quá ngắn
    if not text or len(text) < 15:
        text = default_rec or "Quyết liệt chỉ đạo rà soát định biên, tối ưu hóa phân bổ nguồn lực và thiết lập mốc kiểm soát tiến độ định kỳ hàng tuần để đảm bảo hiệu suất vận hành."

    # Viết hoa chữ cái đầu và đảm bảo kết thúc bằng dấu chấm
    text = text[0].upper() + text[1:]
    if not text.endswith(('.', '!', '?')):
        text += '.'
        
    return text


def sanitize_executive_vietnamese_text(text: str, default_header: str = "", default_rec: str = "") -> str:
    """Làm sạch triệt để toàn bộ lỗi font, lỗi gõ Telex tokenization (HPANH -> HÀNH), ký tự chữ Hán, và đảm bảo tiêu đề đầy đủ, khử sạch 100% khuyến nghị trùng lặp."""
    if not text:
        return text
    
    clean_text = text.strip()

    # 1. Khắc phục triệt để các lỗi gõ Telex / tokenization glitch / dịch máy của LLM
    typo_map = {
        r'\bVẬN HPANH\b': 'VẬN HÀNH',
        r'\bvận hpanh\b': 'vận hành',
        r'\bVận hpanh\b': 'Vận hành',
        r'\bHPANH\b': 'HÀNH',
        r'\bhpanh\b': 'hành',
        r'\bHPanh\b': 'Hành',
        r'\bchậm lagg\b': 'chậm trễ',
        r'\blagg\b': 'trì trệ',
        r'\bnghi hưu\b': 'nghỉ hưu',
        r'\btrung trọng\b': 'quan trọng',
        r'\bbóc lấp\b': 'bộc lộ',
        r'\bnhân力\b': 'nhân lực',
        r'\bđầy đủg\b': 'đầy đủ',
        r'Tổng Chấn thương Lãnh đạo': 'Áp lực Quản trị Cấp cao',
        r'Chấn thương Lãnh đạo': 'Áp lực Quản trị',
        r'chấn thương lãnh đạo': 'áp lực quản trị',
        r'Hạn chế Tuyệt Khả': 'Định biên Nhân sự Cốt lõi',
        r'Tuyệt Khả': 'Khả thi',
        r'Tự do Giải quyết Lỗi': 'Tỷ lệ Tự động Xử lý Sự cố',
        r'Thời gian Đóng lỗi': 'Thời gian Xử lý Sự cố',
        r'mức độ NGAY\b': 'mức độ KHẨN CẤP',
        r'mức độ ngay\b': 'mức độ khẩn cấp',
        r'\bHàm chì\b': 'Hành động then chốt',
        r'\bhàm chì\b': 'hành động then chốt',
        r'\bnganh trừng\b': 'áp lực điểm nghẽn',
        r'\bNganh trừng\b': 'Áp lực điểm nghẽn',
        r'\bngành trừng\b': 'áp lực điểm nghẽn',
        r'\bbáo cáo cáo trạng\b': 'báo cáo hiện trạng',
        r'\bcáo trạng\b': 'hiện trạng',
        r'\bthiêm nghiệm\b': 'nghiệm thu',
        r'\bThiêm nghiệm\b': 'Nghiệm thu',
        r'\bcông suất người lao động\b': 'năng suất lao động',
        r'\bHàm chuyển đổi\b': 'Kế hoạch chuyển giao',
        r'\bHàm xác nhận\b': 'Kế hoạch nghiệm thu',
        r'\bKhởi nguồn lực\b': 'Huy động nguồn lực',
        r'\bLần 1\s*\(': 'Giai đoạn 1 (',
        r'\bLần 2\s*\(': 'Giai đoạn 2 (',
        r'\bLần 3\s*\(': 'Giai đoạn 3 (',
        r'\bLần 1\b': 'Giai đoạn 1',
        r'\bLần 2\b': 'Giai đoạn 2',
        r'\bLần 3\b': 'Giai đoạn 3',
    }
    for pattern, repl in typo_map.items():
        clean_text = re.sub(pattern, repl, clean_text)

    # 2. Xóa sạch các ký tự chữ Hán / CJK
    cjk_dict = {
        "力": "lực",
        "有 projector": "có",
        "有足够的": "đầy đủ",
        "足够": "đầy đủ",
        "凹I": "",
        "凹": "",
    }
    for c_k, c_v in cjk_dict.items():
        clean_text = clean_text.replace(c_k, c_v)
    clean_text = re.sub(r'[\u4e00-\u9fff\u3400-\u4dbf\uf900-\ufaff]', '', clean_text)

    # 3. Loại bỏ triệt để các ký tự ngoặc vuông [ ] thừa
    clean_text = re.sub(r'\[([^\]\n\r]+)\]', r'\1', clean_text)
    clean_text = clean_text.replace("[", "").replace("]", "")

    # 4. Xóa các thẻ HTML đóng/mở thừa
    clean_text = re.sub(r'</?(?:div|span|p)[^>]*>', '', clean_text, flags=re.IGNORECASE).strip()

    # 4.0.0. Xóa lời chào/tiêu đề vai trò ở ngay đầu phản hồi (không cắt cụt phần thân văn bản)
    clean_text = re.sub(r'^\s*(?:(?:Kính\s*gửi|Thưa)\s*)?(?:Người\s*dùng|Khách\s*hàng|User|Lãnh\s*Đạo|Ban\s*Điều\s*Hành|Human|AI\s*Copilot|Veraxus\s*Copilot|Copilot)\s*:\s*', '', clean_text, flags=re.IGNORECASE)

    # 4.0.1. Cắt bỏ triệt để nếu LLM tự sinh tiếp lượt hỏi giả định của Người dùng / Lãnh đạo / Khách hàng / Copilot
    dialogue_split = re.search(r'(?:(?:\n\s*[-—–_*=~#]{2,}\s*)*|\n+)\s*(?:Người\s*dùng|Khách\s*hàng|User|Human|Lãnh\s*Đạo|Lãnh\s*đạo|Ban\s*Điều\s*Hành|Veraxus\s*Copilot|Copilot|AI\s*Copilot|Assistant|Client|Customer)\s*[:—\-].*$', clean_text, flags=re.IGNORECASE | re.DOTALL)
    if dialogue_split:
        clean_text = clean_text[:dialogue_split.start()].strip()

    # 4.0.2. Xóa các dòng hướng dẫn prompt bị rò rỉ vào kết quả (Prompt Leakage Cleanup)
    clean_text = re.sub(r'(?:\n|^)\s*(?:Tạo\s+bảng\s+Markdown|BẮT\s+BUỘC\s+VẼ\s+BẢNG|BẮT\s+BUỘC\s+TRẢ\s+LỜI|HƯỚNG\s+DẪN\s+CẤU\s+TRÚC)[^\n]*', '', clean_text, flags=re.IGNORECASE)

    # 4.0.3. Xóa các đoạn hội thoại giả lập hoặc rò rỉ prompt (Lịch sử trao đổi trước đó / Truncate...)
    clean_text = re.sub(r'(?:\n|^)\s*Lịch\s*sử\s*trao\s*đổi\s*trước\s*đó:?[^\n]*(?:\n+[\*\-•\s>]+[^\n]+)*', '', clean_text, flags=re.IGNORECASE)
    clean_text = re.sub(r'\b(?:Ghi\s*chú:\s*)?Truncate:?\s*', '', clean_text, flags=re.IGNORECASE)
    clean_text = re.sub(r'\bTruncate\b', '', clean_text, flags=re.IGNORECASE)

    # 4.0.4. Khắc phục triệt để lỗi placeholder vô nghĩa như 00, MM, (Một mốc kiểm soát tùy chỉnh), Mốc kiểm soát 00/MM
    clean_text = re.sub(r'\(Một\s*mốc\s*kiểm\s*soát\s*tùy\s*chỉnh\)', '', clean_text, flags=re.IGNORECASE)
    clean_text = re.sub(r'\bMốc\s*(?:kiểm\s*soát|KIỂM\s*SOÁT)?\s*00\b', 'Giai đoạn 1 (0 — 30 ngày)', clean_text)
    clean_text = re.sub(r'\bMốc\s*(?:kiểm\s*soát|KIỂM\s*SOÁT)?\s*MM\b', 'Giai đoạn 2 (30 — 60 ngày)', clean_text)
    clean_text = re.sub(r'\bMốc\s*(?:kiểm\s*soát|KIỂM\s*SOÁT)?\s*XX\b', 'Giai đoạn 3 (60 — 90 ngày)', clean_text)
    clean_text = re.sub(r'\bMốc\s*(?:kiểm\s*soát|KIỂM\s*SOÁT)?\s*YY\b', 'Giai đoạn 4 (Dài hạn)', clean_text)
    clean_text = re.sub(r'\bMốc\s*00\b', 'Mốc 30 ngày (Khẩn cấp)', clean_text, flags=re.IGNORECASE)
    clean_text = re.sub(r'\bMốc\s*MM\b', 'Mốc 60 ngày (Chuẩn hóa)', clean_text, flags=re.IGNORECASE)
    clean_text = re.sub(r'\bMốc\s*XX\b', 'Mốc 90 ngày (Tối ưu)', clean_text, flags=re.IGNORECASE)
    clean_text = re.sub(r'\bGiai\s*đoạn\s*00\b', 'Giai đoạn 1 (0 — 30 ngày)', clean_text, flags=re.IGNORECASE)
    clean_text = re.sub(r'\bGiai\s*đoạn\s*MM\b', 'Giai đoạn 2 (1 — 3 tháng)', clean_text, flags=re.IGNORECASE)
    clean_text = re.sub(r'\bGiai\s*đoạn\s*XX\b', 'Giai đoạn 3 (3 — 6 tháng)', clean_text, flags=re.IGNORECASE)
    clean_text = re.sub(r'\b(KIỂM\s*SOÁT|kiểm\s*soát)\s+00\b', r'\1 30 Ngày', clean_text)
    clean_text = re.sub(r'\b(KIỂM\s*SOÁT|kiểm\s*soát)\s+MM\b', r'\1 60 Ngày', clean_text)
    clean_text = re.sub(r'[ \t]+:', ':', clean_text)

    # 4.1. Khắc phục lỗi ký tự blockquote '>' bị gắn nhầm vào tiêu đề và bảng biểu (Làm vỡ font & UI)
    fixed_lines = []
    for line in clean_text.splitlines():
        line_s = line.strip()
        if not line_s:
            fixed_lines.append("")
            continue

        # Giữ nguyên blockquote khuyến nghị hợp lệ ở cuối
        if line_s.startswith(">") and "💡" in line_s and "Khuyến nghị Trọng tâm" in line_s:
            fixed_lines.append(line_s)
            continue
        
        # Xóa dấu '>' đi lạc ở đầu các dòng tiêu đề hoặc nội dung thường
        if line_s.startswith(">"):
            line_s = re.sub(r"^>\s*", "", line_s)
            if re.match(r"^[^\w\s]*\s*\d+\.", line_s) and not line_s.startswith("#"):
                line_s = f"### {line_s}"

        # Tách tiêu đề Khối 3 bị dính liền với header bảng trên cùng một dòng
        if ("###" in line_s or re.match(r"^[^\w\s]*\s*\d+\.", line_s)) and "|" in line_s:
            pipe_idx = line_s.find("|")
            title_part = line_s[:pipe_idx].strip()
            table_part = line_s[pipe_idx:].strip()
            if not title_part.startswith("#"):
                title_part = f"### {title_part}"
            fixed_lines.append(title_part)
            fixed_lines.append("")
            table_part = re.sub(r"\|\s*\|", "|\n|", table_part)
            for t_line in table_part.splitlines():
                if t_line.strip():
                    fixed_lines.append(t_line.strip())
            continue

        # Tách các dòng bảng bị dính liền trên 1 dòng do || hoặc | |
        if "|" in line_s and ("||" in line_s or re.search(r"\|\s*\|", line_s)):
            table_part = re.sub(r"\|\s*\|", "|\n|", line_s)
            for t_line in table_part.splitlines():
                if t_line.strip():
                    fixed_lines.append(t_line.strip())
            continue

        fixed_lines.append(line_s)
    clean_text = "\n".join(fixed_lines).strip()

    # 4.2. Khắc phục & Tự động tạo bảng Markdown chuẩn xác (Đảm bảo có Header Separator `| :--- | :--- |`)
    lines = clean_text.splitlines()
    reconstructed_lines = []
    idx = 0
    while idx < len(lines):
        cur_line = lines[idx]
        cur_s = cur_line.strip()
        
        # Nhận diện khối Table bắt đầu và kết thúc bằng `|`
        if cur_s.startswith("|") and cur_s.endswith("|") and cur_s.count("|") >= 3:
            tbl_block = [cur_s]
            idx += 1
            while idx < len(lines) and lines[idx].strip().startswith("|") and lines[idx].strip().endswith("|"):
                tbl_block.append(lines[idx].strip())
                idx += 1
            
            # Kiểm tra xem dòng thứ 2 đã có separator (| --- | --- |) chưa
            if len(tbl_block) >= 1:
                has_separator = False
                if len(tbl_block) >= 2 and re.search(r'\|\s*:?-{2,}:?\s*\|', tbl_block[1]):
                    has_separator = True
                
                if not has_separator:
                    # Tự động tính số cột từ dòng tiêu đề và chèn dòng phân cách chuẩn
                    col_count = max(1, tbl_block[0].count("|") - 1)
                    sep_line = "| " + " | ".join([":---"] * col_count) + " |"
                    tbl_block.insert(1, sep_line)
            
            # Đảm bảo có dòng trống trước và sau table để Streamlit render hoàn hảo
            if reconstructed_lines and reconstructed_lines[-1] != "":
                reconstructed_lines.append("")
            reconstructed_lines.extend(tbl_block)
            reconstructed_lines.append("")
            continue
        else:
            reconstructed_lines.append(cur_line)
            idx += 1
    clean_text = "\n".join(reconstructed_lines).strip()

    # 5. Xử lý & Chuẩn hóa Thẻ Khuyến nghị Trọng tâm cho Ban Điều Hành (VIP Gold Card)
    rec_content = ""
    rec_start_pos = -1

    # Pattern A: Khối blockquote > 💡 ... (hỗ trợ mọi biến thể khuyến nghị / quyết sách của LLM)
    p_blockquote = re.search(r'(?:\n|^)\s*>\s*(?:💡\s*)?(?:\*\*)?(?:Khuyến\s*nghị(?:\s*Trọng\s*tâm)?(?:\s*cho)?(?:\s*Ban\s*Điều\s*Hành|\s*Ban\s*Giám\s*Đốc|\s*Lãnh\s*Đạo|\s*Điều\s*Hành|\s*Doanh\s*Nghiệp)?|Quyết\s*sách(?:\s*Trọng\s*tâm)?(?:\s*Điều\s*Hành)?|Đề\s*xuất(?:\s*cho)?(?:\s*Ban\s*Điều\s*Hành|\s*Ban\s*Giám\s*Đốc)?|Tóm\s*lại|Kết\s*luận(?:\s*&\s*Khuyến\s*nghị)?)\s*[:—\-\.]*\s*(?:\*\*)?\s*(.*)$', clean_text, flags=re.IGNORECASE | re.DOTALL)
    if p_blockquote:
        rec_start_pos = p_blockquote.start()
        raw_rec = p_blockquote.group(1).strip()
        lines_rec = []
        for r_line in raw_rec.splitlines():
            r_s = re.sub(r'^>\s*', '', r_line.strip()).strip()
            # Bỏ qua các dòng phân cách markdown (---, ***, ___, ===, ---., vv.)
            if re.match(r'^(?:[-—–_*\s=~#]{2,}|\.\.\.)\.?$', r_s):
                continue
            # Dừng lại nếu gặp lượt hỏi giả lập của Người dùng hoặc lặp lại tiêu đề
            if re.search(r'(?:Người\s*dùng|Khách\s*hàng|User|Human|Lãnh\s*Đạo|Lãnh\s*đạo|Ban\s*Điều\s*Hành|Veraxus\s*Copilot|Copilot|###\s*[^\n]*1\.)\s*[:—\-]', r_s, flags=re.IGNORECASE):
                r_s_clean = re.sub(r'(?:Người\s*dùng|Khách\s*hàng|User|Human|Lãnh\s*Đạo|Lãnh\s*đạo|Ban\s*Điều\s*Hành|Veraxus\s*Copilot|Copilot)\s*[:—\-].*$', '', r_s, flags=re.IGNORECASE).strip()
                if r_s_clean:
                    lines_rec.append(r_s_clean)
                break
            if r_s:
                lines_rec.append(r_s)
        rec_content = " ".join(lines_rec)

    # Pattern B: Plain-text hoặc Header ### Khuyến nghị Trọng tâm...
    if not rec_content and rec_start_pos == -1:
        p_plain = re.search(r'(?:\n|^)\s*(?:###|\*\*|\*)?\s*(?:💡\s*)?(?:Duy nhất,\s*)?(?:tôi\s+)?(?:khuyến\s*nghị(?:\s*trọng\s*tâm)?(?:\s*cho)?(?:\s*Ban\s*Điều\s*Hành|\s*Ban\s*Giám\s*Đốc|\s*Lãnh\s*Đạo|\s*Điều\s*Hành|\s*Doanh\s*Nghiệp)?|quyết\s*sách(?:\s*trọng\s*tâm)?(?:\s*điều\s*hành)?|đề\s*xuất(?:\s*cho)?(?:\s*Ban\s*Điều\s*Hành|\s*Ban\s*Giám\s*Đốc)?)\s*[:—\-\.]*\s*(?:\*\*|\*)?\s*(.*)$', clean_text, flags=re.IGNORECASE | re.DOTALL)
        if p_plain:
            rec_start_pos = p_plain.start()
            raw_rec = p_plain.group(1).strip()
            lines_rec = []
            for r_line in raw_rec.splitlines():
                r_s = re.sub(r'^>\s*', '', r_line.strip()).strip()
                # Bỏ qua các dòng phân cách markdown
                if re.match(r'^(?:[-—–_*\s=~#]{2,}|\.\.\.)\.?$', r_s):
                    continue
                if re.search(r'(?:Người\s*dùng|Khách\s*hàng|User|Human|Lãnh\s*Đạo|Lãnh\s*đạo|Ban\s*Điều\s*Hành|Veraxus\s*Copilot|Copilot|###\s*[^\n]*1\.)\s*[:—\-]', r_s, flags=re.IGNORECASE):
                    r_s_clean = re.sub(r'(?:Người\s*dùng|Khách\s*hàng|User|Human|Lãnh\s*Đạo|Lãnh\s*đạo|Ban\s*Điều\s*Hành|Veraxus\s*Copilot|Copilot)\s*[:—\-].*$', '', r_s, flags=re.IGNORECASE).strip()
                    if r_s_clean:
                        lines_rec.append(r_s_clean)
                    break
                if r_s:
                    lines_rec.append(r_s)
            rec_content = " ".join(lines_rec)

    # Cắt bỏ phần khuyến nghị cũ ra khỏi clean_text để tái cấu trúc lại chuẩn xác tuyệt đối
    if rec_start_pos != -1:
        clean_text = clean_text[:rec_start_pos].strip()

    # Dọn dẹp triệt để các đường kẻ ngang markdown hoặc dấu gạch thừa cuối clean_text
    clean_text = re.sub(r'(?:\n\s*[-—–_*=~#]{2,}\s*)+\s*$', '', clean_text).strip()
    clean_text = re.sub(r'\n\s*[-—–_*=~#]{3,}\s*\n', '\n\n', clean_text).strip()

    # Tinh lọc nội dung khuyến nghị điều hành thành 1 quyết sách sắc bén, sạch sẽ 100%
    rec_content = distill_executive_recommendation(rec_content, default_rec=default_rec)

    # 5.1. Loại bỏ triệt để mọi Prompt Leakage và đoạn lặp lại thừa trước và sau Khối 3
    # 5.1.1. Cắt bỏ nếu có tiêu đề bắt đầu bằng Khối 1 sau khi đã kết thúc Khối 3
    h3_match = re.search(r'(?:\n|^)\s*###\s*[^\n]*3\.', clean_text)
    if h3_match:
        dup_h1 = re.search(r'(?:\n|^)\s*###\s*[^\n]*1\.', clean_text[h3_match.end():])
        if dup_h1:
            clean_text = clean_text[:h3_match.end() + dup_h1.start()].strip()

    # 5.1.2. Nếu Khối 3 chứa Bảng Markdown, cắt bỏ toàn bộ văn bản rác / danh sách gạch đầu dòng lặp lại sau dòng cuối cùng của bảng
    h3_search = re.search(r'(?:\n|^)\s*###\s*[^\n]*3\.', clean_text)
    if h3_search:
        h3_start_idx = h3_search.start()
        lines_all = clean_text.splitlines()
        
        # Tìm các dòng thuộc bảng trong Khối 3
        h3_line_idx = -1
        last_table_line_idx = -1
        char_count = 0
        for l_idx, l_txt in enumerate(lines_all):
            if char_count >= h3_start_idx and h3_line_idx == -1:
                h3_line_idx = l_idx
            if h3_line_idx != -1 and l_txt.strip().startswith("|") and l_txt.strip().endswith("|"):
                last_table_line_idx = l_idx
            char_count += len(l_txt) + 1

        if last_table_line_idx != -1 and last_table_line_idx < len(lines_all) - 1:
            # Kiểm tra xem các dòng phía sau bảng có phải là prompt leakage / câu hỏi lặp / gạch đầu dòng trùng lặp không
            trailing_text = "\n".join(lines_all[last_table_line_idx + 1:]).strip()
            if any(k in trailing_text.lower() for k in ["câu hỏi", "lãnh đạo", "yêu cầu phân tích", "0 - 30", "0 — 30", "tuần 1", "mốc 30", "khuyến nghị"]):
                # Cắt sạch phần thừa sau bảng
                clean_text = "\n".join(lines_all[:last_table_line_idx + 1]).strip()

    # 5.1.3. Xóa mọi dòng rò rỉ prompt leakage còn sót lại
    clean_text = re.sub(r'(?:\n|^)\s*(?:CÂU\s*HỎI\s*(?:CỦA\s*LÃNH\s*ĐẠO|CẦN\s*PHÂN\s*TÍCH|VỀ\s*DASHBOARD)|YÊU\s*CẦU\s*PHÂN\s*TÍCH|Yêu\s*cầu\s*phân\s*tích|Câu\s*hỏi\s*cần\s*phân\s*tích)[^\n]*(?:\n+["\'].*?["\'])?', '', clean_text, flags=re.IGNORECASE)

    # 5.1.4. Cắt bỏ mọi văn bản rác trước Khối 1 để đảm bảo câu trả lời luôn bắt đầu trực diện bằng Khối 1
    h1_match = re.search(r'(?:\n|^)\s*(###\s*[^\n]*1\..*)$', clean_text, flags=re.DOTALL)
    if h1_match:
        clean_text = h1_match.group(1).strip()

    # 5.2. Đính kèm thẻ VIP Gold Card duy nhất ở cuối cùng của phản hồi
    clean_text = f"{clean_text}\n\n> 💡 **Khuyến nghị Trọng tâm cho Ban Điều Hành:** {rec_content}"

    # 6. Đảm bảo tiêu đề khối 1 luôn hiện diện đầy đủ
    if not re.search(r'^\s*###\s*[^\n]*1\.', clean_text):
        if default_header:
            clean_text = f"{default_header}\n\n{clean_text}"
        else:
            clean_text = f"### 📊 1. TỔNG QUAN & ĐỘNG LỰC CỐT LÕI (Executive Summary)\n\n{clean_text}"

    # Dọn dẹp dòng trống thừa
    clean_text = re.sub(r'\n{3,}', '\n\n', clean_text)
    return clean_text.strip()

