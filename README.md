# ∫ gtk-launcher

A minimal, keyboard-friendly desktop launcher for Linux built with GTK3 + VTE.  
Designed for people who live in the terminal but want a persistent sidebar to organize their tools, scripts, and web apps.

Built and maintained by [Hedegreen Research](https://hedegreenresearch.com).

---

## Features

- **Setup wizard** on first run — no config files to edit manually
- **Data-driven apps** — add, edit, and remove apps from the UI, no code changes needed
- **Built-in Claude and Codex CLI** — AI assistants ready to go from day one
- **Browser mode buttons** — open URLs in Firefox profile 1, profile 2, Firefox incognito, or Chrome incognito
- **Streamlit support** — launch Python web apps and auto-open them in the browser; add `cloud_url` to show a `↗` button that opens the hosted version
- **Daily scripts** — mark scripts to run once a day, auto-triggered around 13:00 with a random offset
- **Embedded terminal** — full VTE terminal with tabs, scrollback, and right-click copy/paste
- **Activity log** — timestamped history of everything you launched
- **Protected apps** — lock apps with a confirmation dialog before deletion
- **Live theme switching** — switch color themes without restarting
- **i18n** — drop a JSON file in `locales/` to add a new language
- **Custom themes** — drop a JSON file in `themes/` to add a new color scheme

---

## Requirements

- Python 3.10+
- GTK 3
- VTE 2.91
- PyGObject

```bash
sudo apt install python3-gi python3-gi-cairo gir1.2-gtk-3.0 gir1.2-vte-2.91
```

---

## Installation

```bash
git clone https://github.com/DennisHedegreen/gtk-launcher
cd gtk-launcher
chmod +x run.sh
./run.sh
```

The first run opens a setup wizard. Fill in your launcher name, root directory, and optionally your Firefox profile paths.

### Desktop shortcut (optional)

Create `~/.local/share/applications/gtk-launcher.desktop`:

```ini
[Desktop Entry]
Name=GTK Launcher
Exec=/path/to/gtk-launcher/run.sh
Icon=/path/to/gtk-launcher/icon.svg
Type=Application
Terminal=false
```

Then right-click the file and choose "Allow Launching" or run:

```bash
chmod +x ~/.local/share/applications/gtk-launcher.desktop
```

---

## Adding apps

Open **SETTINGS → APPS** and fill in the form:

| Field | Description |
|---|---|
| name | Display name shown in the launcher |
| url / command | Shell command, URL, or path depending on type |
| category | Section heading in the LAUNCH tab |
| port | Port number (Streamlit apps only) |
| type | `terminal`, `browser`, or `streamlit` |
| daily | Run automatically once per day |
| ping | Periodically check if a URL is reachable |
| ping_url | URL to check when `ping` is true |
| cloud_url | Streamlit only — adds a `↗` button to open the cloud-hosted version |
| track run | Show a dot indicating if the app has been opened today |
| 🔒 protected | Require confirmation before deleting |

Click an existing app row to edit it. Changes appear immediately — no restart needed.

---

## Tabs

| Tab | Description |
|---|---|
| LAUNCH | All your apps, grouped by category |
| DAILY | Scripts marked as daily, with run status and manual trigger |
| TERMINAL | Embedded VTE terminal with one tab per running app |
| LOG | Timestamped launch history, auto-refreshes every 5 seconds |
| SETTINGS | Configuration, app management, language, theme, and help |

---

## Languages

The launcher ships with English, Danish, and Swedish.  
To switch language: **SETTINGS → language → SAVE SETTINGS** (restart to apply).

To add a new language, see [TRANSLATING.md](TRANSLATING.md).

Current translations:

| Code | Language | File |
|---|---|---|
| `en` | English | `locales/en.json` |
| `da` | Dansk | `locales/da.json` |
| `sv` | Svenska | `locales/sv.json` |

---

## Themes

The launcher ships with Dark, Light, and Nord.  
To switch theme: **SETTINGS → theme → SAVE SETTINGS** (applies immediately).

To add a new theme, see [THEMES.md](THEMES.md).

| Name | File |
|---|---|
| Dark | `themes/dark.json` |
| Light | `themes/light.json` |
| Nord | `themes/nord.json` |

---

## Project layout

```
gtk-launcher/
├── launcher.py        # Main application
├── run.sh             # Clean-environment launcher script
├── icon.svg           # App icon
├── locales/           # Language files (one JSON per language)
├── themes/            # Color theme files (one JSON per theme)
├── CHANGELOG.md       # Version history
├── config.json        # Generated on first run (gitignored)
├── apps.json          # Your apps (gitignored)
├── launcher_log.json  # Activity log (gitignored)
└── last_run.json      # Daily run tracking (gitignored)
```

---

## License

MIT

