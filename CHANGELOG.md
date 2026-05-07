# Changelog

## [Unreleased]

### Added
- **Streamlit cloud button** — when `cloud_url` is set in `apps.json`, a `↗` button appears next to the app row and opens the cloud-hosted version directly in the browser. Useful for apps that run both locally and on e.g. Streamlit Community Cloud.
- **Per-app ping URL** — `ping_url` is now a field on each app entry in `apps.json`. Only apps with both `"ping": true` and a `"ping_url"` are checked. Previously ping targets were hardcoded in the launcher.
- **Live theme reload** — changing the theme in SETTINGS and clicking SAVE now reloads the CSS immediately without a restart. Language changes still require a restart (noted in the save confirmation).

### Changed
- `ping_all()` now reads `ping_url` from each app entry instead of a separate internal dict.
- Save confirmation message now distinguishes between settings that apply immediately and those that require a restart.

---

## [0.2.0] — 2026-04-27

### Added
- **i18n** — `T()` translation function, `locales/` folder, language selector in SETTINGS. Ships with English, Danish, and Swedish.
- **Themes** — `themes/` folder, theme selector in SETTINGS. Ships with Dark, Light, and Nord.
- **Setup wizard** — first-run dialog to configure launcher name, root directory, and Firefox profiles without editing files manually.
- **Help section** in SETTINGS with quick-start guide.
- `setup_done` config key to track first-run state.

---

## [0.1.0] — 2026-04-18

### Added
- Initial release: GTK3 + VTE launcher with LAUNCH, DAILY, TERMINAL, LOG, and SETTINGS tabs.
- Data-driven apps via `apps.json` — browser, streamlit, and terminal types.
- Daily scripts with auto-run at 13:00 ± 30 min.
- Activity log with auto-refresh.
- Browser mode buttons (Firefox profile 1/2, incognito, Chrome incognito).
- Embedded VTE terminal with tabs, scrollback, and right-click copy/paste.
