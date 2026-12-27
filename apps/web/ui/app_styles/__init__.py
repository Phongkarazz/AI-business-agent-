"""Main Veraxus app CSS stylesheet."""

from apps.web.ui.app_styles.tokens import APP_CSS_TOKENS
from apps.web.ui.app_styles.part_1 import APP_CSS_PART_1
from apps.web.ui.app_styles.part_2 import APP_CSS_PART_2
from apps.web.ui.app_styles.chat_agent import APP_CSS_CHAT_AGENT
from apps.web.ui.app_styles.responsive import APP_CSS_RESPONSIVE

APP_MAIN_CSS = (
    APP_CSS_TOKENS
    + APP_CSS_PART_1
    + APP_CSS_PART_2
    + APP_CSS_CHAT_AGENT
    + APP_CSS_RESPONSIVE
)
