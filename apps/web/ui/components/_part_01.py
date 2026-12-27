from apps.web.ui.components._imports import *  # noqa: F401,F403

def render_voice_input_button(key: str = "voice_input_widget", compact: bool = True):
    """Tích hợp nút Micro nhập liệu bằng giọng nói tiếng Việt thời gian thực (Web Speech API)
    trực tiếp vào bên trong thanh tìm kiếm Hero Search (và Chat Input).

    Quy tắc UX theo yêu cầu người dùng:
    - Nút micro nằm ngay bên trong mép phải của thanh tìm kiếm (không nằm rời rạc ở cột riêng).
    - Khi ô tìm kiếm rỗng: hiển thị biểu tượng micro SVG tối giản.
    - Khi người dùng gõ bất kỳ ký tự nào vào ô: nút micro TỰ ĐỘNG BIẾN MẤT ngay lập tức.
    - Khi người dùng xóa hết chữ: nút micro TỰ ĐỘNG XUẤT HIỆN trở lại.
    - Khi nói xong: tự động điền câu hỏi vào ô tìm kiếm và ẩn micro để người dùng sẵn sàng gửi.
    """
    voice_html = """
    <body style="margin: 0; padding: 0; overflow: hidden; background: transparent;">
    <script>
    (function() {
        const parentDoc = window.parent.document;
        const parentWin = window.parent;
        if (!parentDoc || !parentWin) return;

        // 1. Ẩn iframe container này để không chiếm diện tích trên giao diện
        try {
            if (window.frameElement) {
                const f = window.frameElement;
                f.style.cssText = "position:absolute !important; width:0px !important; height:0px !important; min-height:0px !important; max-height:0px !important; border:none !important; margin:0px !important; padding:0px !important; opacity:0 !important; pointer-events:none !important; z-index:-9999 !important;";
                if (f.parentElement) {
                    f.parentElement.style.cssText = "height:0px !important; min-height:0px !important; margin:0px !important; padding:0px !important; overflow:hidden !important;";
                }
            }
        } catch(e) {}

        // 2. Chèn CSS dùng chung cho Micro và Animation vào parent document nếu chưa có
        if (!parentDoc.getElementById('integrated-voice-mic-styles')) {
            const style = parentDoc.createElement('style');
            style.id = 'integrated-voice-mic-styles';
            style.textContent = `
                @keyframes micWavePulse {
                    0% { transform: translateY(-50%) scale(1); box-shadow: 0 0 0 0 rgba(239, 68, 68, 0.45); }
                    70% { transform: translateY(-50%) scale(1.1); box-shadow: 0 0 0 8px rgba(239, 68, 68, 0); }
                    100% { transform: translateY(-50%) scale(1); box-shadow: 0 0 0 0 rgba(239, 68, 68, 0); }
                }
                .integrated-hero-mic-btn {
                    position: absolute !important;
                    right: 12px !important;
                    top: 50% !important;
                    transform: translateY(-50%) !important;
                    z-index: 10 !important;
                    width: 32px !important;
                    height: 32px !important;
                    border-radius: 8px !important;
                    border: 1px solid transparent !important;
                    background: transparent !important;
                    color: #64748B !important;
                    cursor: pointer !important;
                    display: inline-flex !important;
                    align-items: center !important;
                    justify-content: center !important;
                    font-size: 17px !important;
                    padding: 0 !important;
                    margin: 0 !important;
                    transition: all 0.15s ease !important;
                    outline: none !important;
                    user-select: none !important;
                }
                .integrated-hero-mic-btn:hover {
                    background: rgba(255, 255, 255, 0.08) !important;
                    color: #F8FAFC !important;
                    border-color: rgba(255, 255, 255, 0.14) !important;
                }
                .integrated-hero-mic-btn.recording {
                    background: rgba(239, 68, 68, 0.14) !important;
                    color: #EF4444 !important;
                    border-color: rgba(239, 68, 68, 0.4) !important;
                    animation: micWavePulse 1.2s infinite ease-in-out !important;
                }
                .integrated-chat-mic-btn {
                    border: none !important;
                    background: transparent !important;
                    color: #64748B !important;
                    cursor: pointer !important;
                    display: inline-flex !important;
                    align-items: center !important;
                    justify-content: center !important;
                    font-size: 16px !important;
                    padding: 6px !important;
                    margin-right: 4px !important;
                    border-radius: 6px !important;
                    transition: all 0.15s ease !important;
                    outline: none !important;
                }
                .integrated-chat-mic-btn:hover {
                    background: rgba(255, 255, 255, 0.08) !important;
                    color: #F8FAFC !important;
                }
                .integrated-chat-mic-btn.recording {
                    background: rgba(239, 68, 68, 0.14) !important;
                    color: #EF4444 !important;
                    border-radius: 50% !important;
                    animation: micWavePulse 1.2s infinite ease-in-out !important;
                }
                @media (max-width: 768px) {
                    .integrated-hero-mic-btn {
                        width: 44px !important;
                        height: 44px !important;
                        right: 4px !important;
                    }
                    .integrated-chat-mic-btn {
                        min-width: 44px !important;
                        min-height: 44px !important;
                        padding: 10px !important;
                    }
                }
            `;
            parentDoc.head.appendChild(style);
        }

        const MIC_SVG_IDLE = '<svg width="16" height="16" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><path d="M12 2a3 3 0 0 0-3 3v7a3 3 0 0 0 6 0V5a3 3 0 0 0-3-3Z"/><path d="M19 10v2a7 7 0 0 1-14 0v-2"/><line x1="12" y1="19" x2="12" y2="22"/></svg>';
        const MIC_DOT_REC = '<span style="width:9px;height:9px;border-radius:50%;background:#EF4444;display:inline-block;"></span>';

        let globalRecognition = null;
        let isListening = false;

        function startVoiceCapture(targetInput, micBtn, isChatArea) {
            const SpeechRec = parentWin.SpeechRecognition || parentWin.webkitSpeechRecognition || window.SpeechRecognition || window.webkitSpeechRecognition;
            if (!SpeechRec) {
                alert('Trình duyệt của bạn chưa hỗ trợ nhận diện giọng nói (Web Speech API). Vui lòng dùng Chrome, Edge hoặc Safari.');
                return;
            }

            if (isListening) {
                if (globalRecognition) {
                    try { globalRecognition.stop(); } catch(e) {}
                }
                isListening = false;
                stopButtonUI(micBtn, targetInput);
                return;
            }

            try {
                globalRecognition = new SpeechRec();
                globalRecognition.lang = 'vi-VN';
                globalRecognition.continuous = false;
                globalRecognition.interimResults = false;

                globalRecognition.onstart = function() {
                    isListening = true;
                    micBtn.classList.add('recording');
                    micBtn.innerHTML = MIC_DOT_REC;
                    micBtn.title = 'Đang lắng nghe tiếng Việt... Bấm để dừng';
                    micBtn.style.display = 'inline-flex';
                };

                globalRecognition.onresult = function(event) {
                    isListening = false;
                    const transcript = event.results[0][0].transcript.trim();
                    if (transcript && targetInput) {
                        const proto = isChatArea 
                            ? parentWin.HTMLTextAreaElement.prototype 
                            : parentWin.HTMLInputElement.prototype;
                        const setter = Object.getOwnPropertyDescriptor(proto, 'value')?.set;
                        if (setter) {
                            setter.call(targetInput, transcript);
                        } else {
                            targetInput.value = transcript;
                        }
                        targetInput.dispatchEvent(new parentWin.Event('input', { bubbles: true }));
                        targetInput.dispatchEvent(new parentWin.Event('change', { bubbles: true }));

                        targetInput.focus();
                        try {
                            targetInput.setSelectionRange(targetInput.value.length, targetInput.value.length);
                        } catch(e) {}
                    }
                    stopButtonUI(micBtn, targetInput);
                };

                globalRecognition.onerror = function(event) {
                    isListening = false;
                    stopButtonUI(micBtn, targetInput);
                };

                globalRecognition.onend = function() {
                    isListening = false;
                    stopButtonUI(micBtn, targetInput);
                };

                globalRecognition.start();
            } catch(err) {
                isListening = false;
                stopButtonUI(micBtn, targetInput);
            }
        }

        function stopButtonUI(micBtn, targetInput) {
            if (!micBtn) return;
            micBtn.classList.remove('recording');
            micBtn.innerHTML = MIC_SVG_IDLE;
            micBtn.title = 'Nói câu hỏi bằng Tiếng Việt (Voice Input)';

            if (targetInput) {
                const hasVal = targetInput.value && targetInput.value.trim().length > 0;
                micBtn.style.display = hasVal ? 'none' : 'inline-flex';
            }
        }

        // 3. Tích hợp trực tiếp vào Hero Search Bar
        function attachHeroSearchMic() {
            const heroInput = parentDoc.querySelector('form[data-testid="stForm"] input[type="text"]') || 
                              parentDoc.querySelector('div[data-testid="stTextInput"] input[type="text"]') ||
                              parentDoc.querySelector('input[aria-label="Search"]');
            if (!heroInput) return;

            const container = heroInput.parentElement;
            if (!container) return;

            // Đảm bảo container relative và input có padding-right chống đè icon
            container.style.position = 'relative';
            heroInput.style.paddingRight = '46px';

            let micBtn = container.querySelector('#integratedHeroMicBtn');
            if (!micBtn) {
                micBtn = parentDoc.createElement('button');
                micBtn.id = 'integratedHeroMicBtn';
                micBtn.type = 'button';
                micBtn.className = 'integrated-hero-mic-btn';
                micBtn.innerHTML = MIC_SVG_IDLE;
                micBtn.title = 'Nói câu hỏi bằng Tiếng Việt (Voice Input)';

                micBtn.onclick = function(e) {
                    e.preventDefault();
                    e.stopPropagation();
                    startVoiceCapture(heroInput, micBtn, false);
                };

                container.appendChild(micBtn);
            }

            // Tự động biến mất khi nhập câu hỏi, tự động xuất hiện khi rỗng
            function checkHeroVisibility() {
                if (!micBtn) return;
                if (micBtn.classList.contains('recording')) {
                    micBtn.style.display = 'inline-flex';
                    return;
                }
                const hasText = heroInput.value && heroInput.value.trim().length > 0;
                micBtn.style.display = hasText ? 'none' : 'inline-flex';
            }

            ['input', 'keyup', 'keydown', 'change', 'paste', 'cut'].forEach(evt => {
                heroInput.removeEventListener(evt, checkHeroVisibility);
                heroInput.addEventListener(evt, checkHeroVisibility);
            });

            checkHeroVisibility();
        }

        // 4. Tích hợp vào Chat Input ở chân trang (khi đang trong hội thoại)
        function attachChatInputMic() {
            const chatInputContainer = parentDoc.querySelector('div[data-testid="stChatInput"]');
            if (!chatInputContainer) return;

            const chatTextArea = chatInputContainer.querySelector('textarea');
            const submitBtn = chatInputContainer.querySelector('button[data-testid="stChatInputSubmitButton"]');
            if (!chatTextArea) return;

            let chatMicBtn = chatInputContainer.querySelector('#integratedChatMicBtn');
            if (!chatMicBtn) {
                chatMicBtn = parentDoc.createElement('button');
                chatMicBtn.id = 'integratedChatMicBtn';
                chatMicBtn.type = 'button';
                chatMicBtn.className = 'integrated-chat-mic-btn';
                chatMicBtn.innerHTML = MIC_SVG_IDLE;
                chatMicBtn.title = 'Nói câu hỏi bằng Tiếng Việt (Voice Input)';

                chatMicBtn.onclick = function(e) {
                    e.preventDefault();
                    e.stopPropagation();
                    startVoiceCapture(chatTextArea, chatMicBtn, true);
                };

                if (submitBtn && submitBtn.parentElement) {
                    submitBtn.parentElement.insertBefore(chatMicBtn, submitBtn);
                } else {
                    chatInputContainer.appendChild(chatMicBtn);
                }
            }

            function checkChatVisibility() {
                if (!chatMicBtn) return;
                if (chatMicBtn.classList.contains('recording')) {
                    chatMicBtn.style.display = 'inline-flex';
                    return;
                }
                const hasText = chatTextArea.value && chatTextArea.value.trim().length > 0;
                chatMicBtn.style.display = hasText ? 'none' : 'inline-flex';
            }

            ['input', 'keyup', 'keydown', 'change', 'paste', 'cut'].forEach(evt => {
                chatTextArea.removeEventListener(evt, checkChatVisibility);
                chatTextArea.addEventListener(evt, checkChatVisibility);
            });

            checkChatVisibility();
        }

        function init() {
            attachHeroSearchMic();
            attachChatInputMic();
        }

        init();

        let count = 0;
        const intervalId = setInterval(() => {
            init();
            count++;
            if (count >= 10) clearInterval(intervalId);
        }, 300);
    })();
    </script>
    </body>
    """
    st.components.v1.html(voice_html, height=0)


def notify(message: str, detail: str = None, icon: str = "⚠️", toast_only: bool = False):
    """Hiển thị thông báo bằng toast góc màn hình và caption rõ ràng."""
    st.toast(message, icon=icon)
    if not toast_only:
        st.caption(f"{icon} {message}")
        if detail:
            with st.expander("Xem chi tiết kỹ thuật", expanded=False):
                st.code(detail)


def render_executive_kpi_cards(df: pd.DataFrame, is_en: bool = False, user_query: str = "", sql_query: str = ""):
    """Hiển thị cụm thẻ tóm tắt chỉ số điều hành (Executive KPI Summary Cards) trên đầu kết quả.
    Tự động nhận diện cột trung bình/tỷ lệ để tránh lỗi cộng dồn (Sum of averages fallacy) và làm nổi bật đối tượng mục tiêu.
    Tự động thoát ký tự $ trong tất cả st.caption và st.markdown để ngăn chặn lỗi KaTeX toán học inline làm hỏng định dạng **...**.
    """
    if df is None or df.empty:
        return

    _orig_st_caption = st.caption
    _orig_st_markdown = st.markdown

    def _safe_st_caption(body, *args, **kwargs):
        if isinstance(body, str):
            body = escape_markdown_currency_symbols(body)
        return _orig_st_caption(body, *args, **kwargs)

    def _safe_st_markdown(body, *args, **kwargs):
        if isinstance(body, str):
            body = escape_markdown_currency_symbols(body)
        return _orig_st_markdown(body, *args, **kwargs)

    st.caption = _safe_st_caption
    st.markdown = _safe_st_markdown
    try:
        _render_executive_kpi_cards_impl(df, is_en=is_en, user_query=user_query, sql_query=sql_query)
    finally:
        st.caption = _orig_st_caption
        st.markdown = _orig_st_markdown

