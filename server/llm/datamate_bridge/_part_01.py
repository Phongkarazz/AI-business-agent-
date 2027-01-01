from __future__ import annotations
from server.llm.datamate_bridge._imports import *  # noqa: F401,F403

def _compact_prompt_on_context_overflow(text: str, max_chars: int = 8500) -> str:
    """Strip inline examples and verbose value previews when an LLM hits context-length limits."""
    compact = re.sub(r";\s*e\.g\.\s*[^)|]+", "", text or "")

    def _shrink_vals(match: re.Match[str]) -> str:
        items = [p.strip() for p in match.group(1).split(",") if p.strip()]
        return "; values: " + ", ".join(items[:4])

    compact = re.sub(r";\s*values:\s*([^)]+)", _shrink_vals, compact)
    if len(compact) > max_chars:
        compact = compact[: max_chars - 64].rsplit("\n", 1)[0] + "\n...[lược bớt ví dụ để vừa ngữ cảnh]..."
    return compact


class VeraxusClientLLMBackend(LLMBackend):
    """Adapter wrapping Veraxus UI's connected LLM client into DataMate's LLMBackend interface."""

    def __init__(self, client: Any, provider: str, model_name: str) -> None:
        self.client = client
        self.provider = provider or ""
        self.model_name = model_name or ""

    def _is_openrouter(self) -> bool:
        base_str = str(getattr(self.client, "base_url", "") or "").lower()
        return self.provider == "OpenRouter" or "openrouter.ai" in base_str

    def generate(
        self,
        prompt: str,
        system_prompt: str = "",
        temperature: float = 0.0,
        max_tokens: int = 1024,
        json_mode: bool = False,
    ) -> str:
        if not self.client:
            raise RuntimeError("Chưa khởi tạo kết nối AI Client.")

        is_or = self._is_openrouter()
        if self.provider == "Gemini (Google)" and not is_or:
            return self._call_gemini(prompt, system_prompt, temperature, max_tokens, json_mode)

        target_model = normalize_model_for_openrouter(self.model_name) if is_or else self.model_name
        return self._call_openai(target_model, prompt, system_prompt, temperature, max_tokens, json_mode)

    def _call_gemini(
        self,
        prompt: str,
        system_prompt: str,
        temperature: float,
        max_tokens: int,
        json_mode: bool,
    ) -> str:
        clean_model = (self.model_name or "gemini-3.7-flash").strip().split("/")[-1]
        if any(old in clean_model.lower() for old in ("1.0", "1.5", "2.0", "2.5")) or not clean_model:
            clean_model = "gemini-3.7-flash"

        candidates = [clean_model]
        for fb in ("gemini-3.7-flash", "gemini-3.5-flash-lite", "gemini-3.8-flash"):
            if fb not in candidates:
                candidates.append(fb)

        last_exc: Optional[Exception] = None
        for m in candidates:
            try:
                from google.genai import types

                cfg_kwargs: Dict[str, Any] = {
                    "max_output_tokens": max_tokens,
                    "temperature": temperature,
                }
                if system_prompt:
                    cfg_kwargs["system_instruction"] = system_prompt
                if json_mode:
                    cfg_kwargs["response_mime_type"] = "application/json"

                try:
                    resp = self.client.models.generate_content(
                        model=m,
                        contents=prompt,
                        config=types.GenerateContentConfig(**cfg_kwargs),
                    )
                except Exception:
                    merged = f"{system_prompt}\n\n{prompt}" if system_prompt else prompt
                    resp = self.client.models.generate_content(
                        model=m,
                        contents=merged,
                        config=types.GenerateContentConfig(max_output_tokens=max_tokens, temperature=temperature),
                    )
                if resp and getattr(resp, "text", None):
                    return str(resp.text)
            except Exception as exc:
                last_exc = exc
                err_low = str(exc).lower()
                if any(k in err_low for k in ("404", "429", "503", "504", "deadline_exceeded", "deadline expired", "not found", "quota", "unavailable", "rate_limit")):
                    time.sleep(0.4)
                    continue
                raise
        if last_exc:
            raise last_exc
        return ""

    def _call_openai(
        self,
        model_name: str,
        prompt: str,
        system_prompt: str,
        temperature: float,
        max_tokens: int,
        json_mode: bool,
    ) -> str:
        messages: List[Dict[str, str]] = []
        if system_prompt:
            messages.append({"role": "system", "content": system_prompt})
        messages.append({"role": "user", "content": prompt})

        kwargs: Dict[str, Any] = {
            "model": model_name,
            "messages": messages,
            "temperature": temperature,
            "max_tokens": max_tokens,
        }
        if json_mode:
            kwargs["response_format"] = {"type": "json_object"}

        for attempt in range(3):
            try:
                comp = self.client.chat.completions.create(**kwargs)
                return str(comp.choices[0].message.content or "")
            except Exception as exc:
                err_low = str(exc).lower()
                is_ctx_overflow = any(
                    k in err_low
                    for k in ("exceeds the available context size", "context_length_exceeded", "maximum context length")
                )
                if is_ctx_overflow:
                    if messages:
                        messages[-1]["content"] = _compact_prompt_on_context_overflow(
                            messages[-1]["content"], max_chars=7000 if attempt == 0 else 4500
                        )
                        if len(messages) >= 2 and len(messages[0]["content"]) > 4000:
                            messages[0]["content"] = _compact_prompt_on_context_overflow(messages[0]["content"], max_chars=4000)
                    kwargs["max_tokens"] = min(int(kwargs.get("max_tokens", 512)), 320)
                    continue
                if str(kwargs.get("model", "")).startswith("veraxus-coder:") and ("not found" in err_low or "404" in err_low):
                    kwargs["model"] = "qwen2.5-coder:3b"
                    continue
                if json_mode and ("response_format" in err_low or "json_object" in err_low or "400" in err_low):
                    kwargs.pop("response_format", None)
                    json_mode = False
                    continue
                if attempt == 0 and any(k in err_low for k in ("429", "503", "504", "deadline_exceeded", "timeout", "connection")):
                    time.sleep(0.6)
                    continue
                raise
        return ""


def resolve_interactive_as_of_date(
    knowledge: WorkspaceKnowledge,
    explicit_as_of: Optional[str] = None,
) -> str:
    """Use explicit as_of_date or dataset max date so interactive BI queries land cleanly in history."""
    if explicit_as_of and explicit_as_of.strip():
        return explicit_as_of.strip()[:10]
    if knowledge.data_max_date:
        return knowledge.data_max_date
    return dt.date.today().isoformat()


def augment_vietnamese_query_with_temporal(user_query: str) -> str:
    """
    Lightweight helper for non-DataMate Veraxus DBs: resolves Vietnamese teencode/relative words
    into clean hint text when detected, leaving standard/English queries unchanged.
    """
    q_raw = (user_query or "").strip()
    if not q_raw:
        return q_raw
    qn_plain = norm_vn(q_raw)
    qn_clean = normalize_vn_question(q_raw)
    if qn_clean != qn_plain and any(
        tok in qn_plain.split()
        for tok in ("hnay", "hqua", "dthu", "bnhiu", "bnhieu", "naof", "nhaats", "trc", "ddon", "toongr")
    ):
        return f"{q_raw}\n[Chuẩn hoá ý định tiếng Việt: {qn_clean}]"
    return q_raw


_VI_SCHEMA_TOKEN_LABELS: Dict[str, str] = {
    "ds_phong": "danh sách phòng",
    "danh_sach_phong": "danh sách phòng",
    "gia_thue": "giá thuê",
    "tien_phong": "tiền phòng",
    "tien_thue": "tiền thuê",
    "dien_moi": "chỉ số điện mới",
    "dien_cu": "chỉ số điện cũ",
    "nuoc_moi": "chỉ số nước mới",
    "nuoc_cu": "chỉ số nước cũ",
    "da_thu": "tiền đã thu",
    "da_tra": "tiền đã trả",
    "con_no": "công nợ",
    "cong_no": "công nợ",
    "tong_no": "tổng nợ",
    "du_no": "dư nợ",
    "tra_do": "phiếu trả đồ",
    "lich_thue": "lịch thuê",
    "danh_ba": "danh bạ khách",
    "danhbakhach": "danh bạ khách",
    "danhsachtho": "danh sách thợ",
    "banggia": "bảng giá",
    "bang_gia": "bảng giá",
    "sothu": "sổ thu",
    "sothutien": "sổ thu tiền",
    "dich_vu": "dịch vụ",
    "phong": "phòng",
    "phieu": "phiếu",
    "den": "tiền đền bù",
    "tien": "số tiền",
    "gia": "đơn giá",
    "tho": "thợ",
    "tho_chinh": "thợ chính",
    "khach": "khách hàng",
    "khach_thue": "khách thuê",
    "khach_hang": "khách hàng",
    "ho_ten": "họ tên",
    "hay_goi": "tên thường gọi",
    "ten_goi": "tên thợ",
    "so_luong": "số lượng",
    "thanh_tien": "thành tiền",
    "doanh_thu": "doanh thu",
    "chi_phi": "chi phí",
    "tien_coc": "tiền cọc",
    "so_tien": "số tiền",
    "danh_muc": "danh mục",
    "nhom": "nhóm",
    "khoan_chi": "khoản chi",
    "nguon_thu": "nguồn thu",
    "nguoi_thuc_hien": "người thực hiện",
    "nguoi_chi": "người chi",
    "nguoi_dung": "người dùng",
    "thanh_vien": "thành viên",
    "nganhanga_saoke": "sao kê ngân hàng A",
    "nganhangb_giaodich": "giao dịch ngân hàng B",
    "vidientu_lichsu": "lịch sử ví điện tử",
    "so_chi": "sổ chi",
    "thu": "bảng thu",
    "sotienmung": "sổ tiền mừng",
    "unggiup": "sổ ứng giúp",
}


def _humanize_vi_schema_label(raw_name: Optional[str], sql_name: str, is_table: bool = False) -> str:
    """Turn SQL snake_case / messy headers into clean, natural Vietnamese phrases."""
    s_low = str(sql_name or "").strip().lower()
    if s_low in _VI_SCHEMA_TOKEN_LABELS:
        return _VI_SCHEMA_TOKEN_LABELS[s_low]
    raw_clean = re.sub(r"^(?:TIỀN|NGÀY|SỐ|THÔNG TIN)\s*-\s*", "", str(raw_name or "").strip(), flags=re.IGNORECASE)
    raw_clean = re.sub(r"\s+", " ", raw_clean).strip()
    if not is_table:
        try:
            from server.shared.column_labels import expand_vn_abbreviations

            for cand in (raw_clean, s_low):
                abbr_hit = expand_vn_abbreviations(cand)
                if abbr_hit:
                    return abbr_hit.lower()
        except Exception:
            pass
    if raw_clean and "_" not in raw_clean and any(ord(ch) > 127 or ch == " " for ch in raw_clean):
        return raw_clean.lower() if not raw_clean.isupper() else raw_clean
    parts = [p for p in re.split(r"[_.\s]+", s_low) if p]
    mapped = [_VI_SCHEMA_TOKEN_LABELS.get(p, p) for p in parts]
    joined = " ".join(mapped).strip()
    return ("bảng " + joined if is_table and "bảng" not in joined and not any(joined.startswith(k) for k in ("danh ", "sổ ", "phiếu ", "lịch ", "bảng ")) else joined) or sql_name

