# Internationalization (i18n) & Localization Guardrails

- **Architecture Standard**: `GNU gettext + Babel (pybabel) + Accept-Language Middleware`
- **Active Supported Locales**: `vi`, `en` (Default/Fallback: `vi`)
- **Tooling & Access Pattern**: `gettext.gettext / _("translatable_text") + Babel PO/MO catalogs`

## 1. Zero Hardcoded Strings Rule
Every user-facing label, button title, placeholder, dialog prompt, validation error, and notification string MUST be resolved through the centralized string catalog. Raw string literals (e.g. `"Đọc truyện"`, `"Submit"`, `"Cancel"`) in presentation views, screens, or view models are strictly prohibited.

## 2. Decoupled State & Context-Free ViewModels
- Never pass UI framework context (`android.content.Context`, `BuildContext`, or DOM window) into ViewModels, Presenters, or UseCases.
- For dynamic parameters (e.g. `"Trang %1$d / %2$d"`), return typed message identifiers, enums, or sealed wrapper models (`UiText.DynamicString` / `UiText.StringResourceId`) that the presentation layer resolves with its active locale.

## 3. Platform-Tailored Implementation
Configure Babel catalogs in locales/{en,vi}/LC_MESSAGES/. Resolve client locale from Accept-Language header via request middleware into contextvars. Wrap user-facing exception details and messages with _(...).

## 4. Adding New Strings & Locales
1. When creating a new UI string, add the key to the base catalog (`vi`) and all configured locales (`vi`, `en`).
2. Ensure fallback resolution is deterministic when a translation is pending.
3. Keep naming semantic: `<module>_<screen>_<element>` (e.g. `auth_login_title`, `downloads_hub_empty_label`).
