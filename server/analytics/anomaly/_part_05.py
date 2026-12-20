from server.analytics.anomaly._imports import *  # noqa: F401,F403

def _scan_dashboard_anomalies_and_strategies_step_3(*, anomalies=None, clean_anomalies_text=None, clean_imm=None, clean_okr=None, clean_str=None, clean_sus=None, headline=None, health_score=None, health_status=None, immediate_actions=None, is_en=None, layer_id=None, okrs=None, structural_optimizations=None, sustainable_strategies=None, time_label=None, **_extra):
    if is_en:
        ai_prompt_payload = f"""SENIOR LEAD DATA ANALYST EXECUTIVE REPORT:
- Domain layer: {layer_id}
- Time period: {time_label}
- Operational health: {health_status} (Score: {health_score}/100)
- Detected anomalies: {len(anomalies)}

CRITICAL ANOMALIES:
{clean_anomalies_text}
STRATEGIC ACTION PLAN:
- Immediate (0-30 days): {'; '.join(clean_imm)}
- Restructuring (1-2 quarters): {'; '.join(clean_str)}
- Sustainability (1-3 years): {'; '.join(clean_sus)}
- OKR metrics: {'; '.join(clean_okr)}

Request: Perform deeper analytics on these findings, draft an Executive Board Memo and create a detailed RACI action matrix for leadership.
"""
    else:
        ai_prompt_payload = f"""BÁO CÁO CHUYÊN SÂU TỪ SENIOR LEAD DATA ANALYST:
- Phân hệ khảo sát: {layer_id}
- Thời gian khảo sát: {time_label}
- Trạng thái sức khỏe vận hành: {health_status} (Điểm số: {health_score}/100)
- Số điểm bất thường phát hiện: {len(anomalies)}

DANH SÁCH BẤT THƯỜNG TRỌNG YẾU:
{clean_anomalies_text}
ĐỀ XUẤT CHIẾN LƯỢC HÀNH ĐỘNG:
- Ngắn hạn (0-30 ngày): {'; '.join(clean_imm)}
- Trung hạn (1-2 quý): {'; '.join(clean_str)}
- Dài hạn (1-3 năm): {'; '.join(clean_sus)}
- Chỉ số OKR đo lường: {'; '.join(clean_okr)}

Yêu cầu: Hãy phân tích sâu hơn nữa về các điểm bất thường trên, soạn thảo văn bản tham mưu chiến lược (Executive Board Memo) và xây dựng bảng phân bổ hành động (Action Plan Gantt) chi tiết cho Ban Điều Hành.
"""

    return {
        "health_status": health_status,
        "health_score": health_score,
        "headline": headline,
        "anomalies": anomalies,
        "immediate_actions": immediate_actions,
        "structural_optimizations": structural_optimizations,
        "sustainable_strategies": sustainable_strategies,
        "okrs": okrs,
        "ai_prompt_payload": ai_prompt_payload.strip(),
        "time_label": time_label,
    }

