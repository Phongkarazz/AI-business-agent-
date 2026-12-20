"""Smart and follow-up suggestion chip builders for DashboardCopilotAgent."""

from typing import Dict, Any, List

def generate_smart_chips(self, ctx: Dict[str, Any], lang: str = "vi") -> List[str]:
    """Tự động sinh ra 3-4 câu hỏi đào sâu thông minh 1-click dựa trên dị biệt sống của Dashboard."""
    is_en = (lang == "en")
    chips = []
    anomalies = ctx.get("anomalies", [])
    layer_name = ctx.get("layer_title", "Tổng quan doanh nghiệp")
    time_label = ctx.get("time_label", "1985 - 2002")

    if anomalies:
        for a in anomalies[:3]:
            title = a.get("title", "")
            if title:
                if is_en:
                    chips.append(f"Why is there {title.lower()} in {time_label}?")
                else:
                    chips.append(f"💡 Vì sao xuất hiện '{title}' trong giai đoạn {time_label}?")

    if not chips:
        if is_en:
            chips = [
                f"Explain the primary business drivers in {layer_name} for {time_label}.",
                f"What actionable steps should leadership take regarding {time_label} metrics?",
                f"Which department requires immediate resource reallocation?"
            ]
        else:
            chips = [
                f"💡 Giải thích các động lực chính của {layer_name} trong kỳ {time_label}.",
                f"💡 Ban điều hành cần ưu tiên hành động gì đối với các chỉ số hiện tại?",
                f"💡 Đánh giá nguy cơ và giải pháp phân bổ nguồn lực tối ưu nhất."
            ]

    return chips[:4]



def generate_followup_chips(
    self,
    question: str,
    answer: str,
    ctx: Dict[str, Any],
    lang: str = "vi"
) -> List[str]:
    """Tự động sinh ra bộ câu hỏi đào sâu thông minh tiếp theo sau khi trả lời một câu hỏi."""
    is_en = (lang == "en")
    layer_name = ctx.get("layer_title", "Tổng quan Doanh nghiệp")
    time_label = ctx.get("time_label", "1985 - 2002")

    q_lower = question.lower()
    if is_en:
        if any(k in q_lower for k in ["why", "cause", "reason", "explain", "driver", "anomaly", "skew"]):
            return [
                f"What immediate action should the Executive Board take in the next 30 days?",
                f"What are the operational and financial risks if left unaddressed?",
                f"How should executive leadership reallocate budget and headcount?"
            ]
        elif any(k in q_lower for k in ["kpi", "okr", "metric", "measure", "scorecard"]):
            return [
                f"What is the risk contingency plan if targets are not met?",
                f"What is the detailed month-by-month execution roadmap?",
                f"How should executive leadership reallocate budget across teams?"
            ]
        elif any(k in q_lower for k in ["roadmap", "timeline", "milestone", "plan"]):
            return [
                f"Which specific KPIs/OKRs will verify milestone completion?",
                f"What contingency steps are triggered if milestones are delayed?",
                f"What is the financial cost optimization achieved after this roadmap?"
            ]
        elif any(k in q_lower for k in ["risk", "impact", "financial", "exposure", "cost"]):
            return [
                f"How should executive leadership reallocate budget and headcount to prevent this?",
                f"Which early warning KPIs should leadership monitor weekly?",
                f"What are the immediate 30-day emergency mitigation actions?"
            ]
        elif any(k in q_lower for k in ["budget", "reallocate", "headcount", "resource"]):
            return [
                f"Which specific KPIs/OKRs will measure ROI after reallocation?",
                f"What is the risk mitigation plan during resource restructuring?",
                f"What is the detailed month-by-month execution roadmap?"
            ]
        else:
            return [
                f"How should budget and headcount be reallocated for {layer_name}?",
                f"What are the financial and operational risks if not fixed?",
                f"What is the detailed 30-60-90 day execution roadmap?"
            ]
    else:
        # Nhóm 0: Câu hỏi vừa rồi về Chẩn đoán / Nguyên nhân / Dị biệt / Lệch pha -> Gợi ý Hành động ưu tiên, Kế hoạch rủi ro, Phân bổ lại ngân sách
        if any(k in q_lower for k in ["vì sao", "tại sao", "nguyên nhân", "lý do", "giải thích", "lệch pha", "dị biệt", "bất thường", "xuất hiện"]):
            return [
                f"💡 Ban Giám Đốc cần ưu tiên hành động gì ngay trong 30 ngày tới?",
                f"💡 Đánh giá tác động tài chính & nhân sự nếu không xử lý điểm gãy này?",
                f"💡 Ban Giám Đốc nên phân bổ lại ngân sách và nhân sự như thế nào?"
            ]
        # Nhóm 1: Câu hỏi vừa rồi về KPI / Đo lường hiệu quả -> Gợi ý về Rủi ro dự phòng, Lộ trình, Tác động tài chính
        elif any(k in q_lower for k in ["kpi", "okr", "chỉ số", "đo lường", "đánh giá hiệu quả"]):
            return [
                f"💡 Kế hoạch kiểm soát rủi ro và phương án dự phòng khi các chỉ số không đạt?",
                f"💡 Lộ trình hành động chi tiết và phân công trách nhiệm theo từng mốc?",
                f"💡 Đánh giá mức độ tiết kiệm chi phí và tối ưu ROI dự kiến?"
            ]
        # Nhóm 2: Câu hỏi vừa rồi về Lộ trình / Kế hoạch triển khai -> Gợi ý về KPI đo lường mốc, Phương án dự phòng, Tái phân bổ ngân sách
        elif any(k in q_lower for k in ["lộ trình", "mốc", "milestone", "kế hoạch triển khai", "tiến độ"]):
            return [
                f"💡 Bộ chỉ số KPI kiểm tra định kỳ tại các mốc 30-60-90 ngày?",
                f"💡 Kế hoạch dự phòng khẩn cấp nếu tiến độ bị chậm so với dự kiến?",
                f"💡 Phương án phân bổ ngân sách tối ưu để đảm bảo đúng tiến độ?"
            ]
        # Nhóm 3: Câu hỏi vừa rồi về Tác động tài chính / Rủi ro -> Gợi ý về Phân bổ ngân sách, Cảnh báo sớm, Lộ trình khẩn cấp
        elif any(k in q_lower for k in ["tác động", "tài chính", "rủi ro", "hậu quả", "thiệt hại", "tổn thất"]):
            return [
                f"💡 Ban Giám Đốc nên phân bổ lại ngân sách và nhân sự để chặn đứng rủi ro?",
                f"💡 Bộ chỉ số cảnh báo sớm (Early Warning KPIs) cần theo dõi hàng tuần?",
                f"💡 Lộ trình hành động khẩn cấp trong 30 ngày tới để kiểm soát tổn thất?"
            ]
        # Nhóm 4: Câu hỏi vừa rồi về Tái phân bổ ngân sách / Nhân sự -> Gợi ý về KPI đo lường hiệu quả, Kế hoạch rủi ro, Lộ trình
        elif any(k in q_lower for k in ["phân bổ", "ngân sách", "bố trí", "tái cấu trúc", "nguồn lực"]):
            return [
                f"💡 Bộ chỉ số KPI đo lường hiệu quả sau khi tái phân bổ nguồn lực?",
                f"💡 Kế hoạch kiểm soát rủi ro và phương án dự phòng khi tái cấu trúc?",
                f"💡 Lộ trình triển khai chi tiết theo từng mốc (Tháng 1 — 3 — 6)?"
            ]
        # Nhóm 5: Câu hỏi chẩn đoán / Tổng quan / Mặc định -> Gợi ý phân bổ, rủi ro, lộ trình
        else:
            return [
                f"💡 Ban Giám Đốc nên phân bổ lại ngân sách và nhân sự như thế nào?",
                f"💡 Đánh giá tác động tài chính & nhân sự nếu không xử lý điểm gãy này?",
                f"💡 Lộ trình hành động khẩn cấp trong 30 ngày tới cho {layer_name}?"
            ]

