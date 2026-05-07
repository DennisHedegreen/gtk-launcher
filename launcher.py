#!/usr/bin/env python3
import gi
gi.require_version("Gtk", "3.0")
gi.require_version("Vte", "2.91")
from gi.repository import Gtk, Vte, GLib, Gdk, Pango
import subprocess
import threading
import time
import urllib.request
import urllib.error
import webbrowser
import socket
import json
import os
import random
import shutil
from datetime import datetime, timedelta

LAUNCHER_DIR  = os.path.dirname(os.path.abspath(__file__))
CONFIG_FILE   = os.path.join(LAUNCHER_DIR, "config.json")
APPS_FILE     = os.path.join(LAUNCHER_DIR, "apps.json")
LOG_FILE      = os.path.join(LAUNCHER_DIR, "launcher_log.json")
LAST_RUN_FILE = os.path.join(LAUNCHER_DIR, "last_run.json")
LOCALES_DIR   = os.path.join(LAUNCHER_DIR, "locales")
THEMES_DIR    = os.path.join(LAUNCHER_DIR, "themes")

DEFAULT_CONFIG = {
    "app_name":          "My Launcher",
    "root":              os.path.expanduser("~"),
    "browser":           "firefox",
    "firefox_profile":   "",
    "firefox_profile_2": "",
    "ping_interval":     21600,
    "ping_on_startup":   True,
    "terminal_fontsize": 12,
    "browser_delay":     3,
    "setup_done":        False,
    "lang":              "en",
    "theme":             "dark",
}

# ── config ────────────────────────────────────────────────────────────────────

def load_config():
    if os.path.exists(CONFIG_FILE):
        try:
            with open(CONFIG_FILE) as f:
                return {**DEFAULT_CONFIG, **json.load(f)}
        except Exception:
            pass
    return dict(DEFAULT_CONFIG)

def save_config(c):
    with open(CONFIG_FILE, "w") as f:
        json.dump(c, f, indent=2)

cfg = load_config()

# ── i18n ──────────────────────────────────────────────────────────────────────

_locale_cache = {}

def _load_locale(lang):
    if lang in _locale_cache:
        return _locale_cache[lang]
    path = os.path.join(LOCALES_DIR, f"{lang}.json")
    try:
        with open(path, encoding="utf-8") as f:
            data = json.load(f)
        _locale_cache[lang] = data
        return data
    except Exception:
        return {}

def T(key, **kwargs):
    lang = cfg.get("lang", "en")
    strings = _load_locale(lang)
    if key not in strings:
        strings = _load_locale("en")
    val = strings.get(key, key)
    if kwargs:
        try:
            val = val.format(**kwargs)
        except Exception:
            pass
    return val

def available_locales():
    result = {}
    if os.path.isdir(LOCALES_DIR):
        for f in sorted(os.listdir(LOCALES_DIR)):
            if f.endswith(".json"):
                lang = f[:-5]
                try:
                    with open(os.path.join(LOCALES_DIR, f), encoding="utf-8") as fh:
                        meta = json.load(fh).get("_meta", {})
                    result[lang] = meta.get("name", lang)
                except Exception:
                    result[lang] = lang
    return result

# ── themes ────────────────────────────────────────────────────────────────────

def load_theme(name):
    path = os.path.join(THEMES_DIR, f"{name}.json")
    try:
        with open(path) as f:
            return json.load(f)
    except Exception:
        pass
    path = os.path.join(THEMES_DIR, "dark.json")
    try:
        with open(path) as f:
            return json.load(f)
    except Exception:
        return {}

def available_themes():
    result = {}
    if os.path.isdir(THEMES_DIR):
        for f in sorted(os.listdir(THEMES_DIR)):
            if f.endswith(".json"):
                name = f[:-5]
                try:
                    with open(os.path.join(THEMES_DIR, f)) as fh:
                        meta = json.load(fh).get("_meta", {})
                    result[name] = meta.get("name", name)
                except Exception:
                    result[name] = name
    return result

# ── apps ──────────────────────────────────────────────────────────────────────

DEFAULT_APPS = [
    {
        "name":      "Claude",
        "cmd":       "claude",
        "type":      "terminal",
        "category":  "CLI",
        "daily":     False,
        "ping":      False,
        "track_run": False,
    },
    {
        "name":      "Codex",
        "cmd":       "codex",
        "type":      "terminal",
        "category":  "CLI",
        "daily":     False,
        "ping":      False,
        "track_run": False,
    },
]

def _builtin_names():
    return {a["name"] for a in DEFAULT_APPS}

def _is_protected(app):
    return app["name"] in _builtin_names() or app.get("protected")

def load_user_apps():
    if os.path.exists(APPS_FILE):
        try:
            with open(APPS_FILE) as f:
                return json.load(f)
        except Exception:
            pass
    return []

def load_apps():
    user = load_user_apps()
    removed = {a["name"] for a in user if a.get("_removed_builtin")}
    builtins = [a for a in DEFAULT_APPS if a["name"] not in removed]
    user_real = [a for a in user if not a.get("_removed_builtin")]
    return builtins + user_real

def save_apps(apps):
    user_only = [a for a in apps if a["name"] not in _builtin_names()]
    with open(APPS_FILE, "w") as f:
        json.dump(user_only, f, indent=2, ensure_ascii=False)

# ── log ───────────────────────────────────────────────────────────────────────

def log_launch(name, category=""):
    entry = {"ts": datetime.now().strftime("%Y-%m-%d %H:%M:%S"), "name": name, "category": category}
    entries = []
    if os.path.exists(LOG_FILE):
        try:
            with open(LOG_FILE) as f:
                entries = json.load(f)
        except Exception:
            pass
    entries.append(entry)
    with open(LOG_FILE, "w") as f:
        json.dump(entries[-500:], f, indent=2, ensure_ascii=False)

def load_log():
    if os.path.exists(LOG_FILE):
        try:
            with open(LOG_FILE) as f:
                return json.load(f)
        except Exception:
            pass
    return []

# ── last run ──────────────────────────────────────────────────────────────────

def load_last_run():
    if os.path.exists(LAST_RUN_FILE):
        try:
            with open(LAST_RUN_FILE) as f:
                return json.load(f)
        except Exception:
            pass
    return {}

def save_last_run(data):
    with open(LAST_RUN_FILE, "w") as f:
        json.dump(data, f, indent=2)

def mark_run(key):
    data = load_last_run()
    data[key] = datetime.now().strftime("%Y-%m-%d")
    save_last_run(data)

# ── colors ────────────────────────────────────────────────────────────────────

def rgba(hex_color, alpha=1.0):
    h = hex_color.lstrip("#")
    r, g, b = [int(h[i:i+2], 16)/255 for i in (0, 2, 4)]
    return Gdk.RGBA(r, g, b, alpha)

def _t():
    return load_theme(cfg.get("theme", "dark"))

def BG():     return _t().get("BG",     "#08080b")
def BG2():    return _t().get("BG2",    "#131318")
def BG3():    return _t().get("BG3",    "#0e0e13")
def FG():     return _t().get("FG",     "#b0b0be")
def BRIGHT(): return _t().get("BRIGHT", "#e0e0ec")
def GREEN():  return _t().get("GREEN",  "#22d966")
def DIM():    return _t().get("DIM",    "#5a5a6e")
def BORDER(): return _t().get("BORDER", "#1e1e2a")
def SIGNAL(): return _t().get("SIGNAL", "#58d1ff")
def RED():    return _t().get("RED",    "#e8364f")
def ORANGE(): return _t().get("ORANGE", "#f0a830")
def PURPLE(): return _t().get("PURPLE", "#9b6dff")
def WHITE():  return _t().get("WHITE",  "#f0f0f8")

# ── CSS ───────────────────────────────────────────────────────────────────────

def build_css():
    bg, bg2, bg3 = BG(), BG2(), BG3()
    fg, bright   = FG(), BRIGHT()
    green, dim   = GREEN(), DIM()
    border       = BORDER()
    signal, red  = SIGNAL(), RED()
    orange, purple, white = ORANGE(), PURPLE(), WHITE()
    return f"""
* {{ font-family: 'JetBrains Mono', monospace; }}
window {{ background-color: {bg}; }}
scrolledwindow, viewport, box {{ background-color: {bg}; }}
.hr-header {{ background-color: {bg}; border-bottom: 1px solid {border}; padding: 10px 12px 8px 12px; }}
.hr-sitename {{ color: {dim}; font-size: 9pt; font-weight: bold; }}
.hr-dot {{ color: {green}; font-size: 9pt; font-weight: bold; }}
.hr-sub {{ color: {dim}; font-size: 7pt; }}
.hr-clock {{ color: {dim}; font-size: 7pt; }}
.hr-ping {{ color: {dim}; font-size: 7pt; }}
.hr-ping-on {{ color: {green}; font-size: 7pt; }}
.section-label {{ color: {green}; font-size: 8pt; font-weight: bold; padding: 14px 10px 4px 10px; }}
.section-label-purple {{ color: {purple}; font-size: 8pt; font-weight: bold; padding: 14px 10px 4px 10px; }}
.section-label-orange {{ color: {orange}; font-size: 8pt; font-weight: bold; padding: 14px 10px 4px 10px; }}
.section-label-signal {{ color: {signal}; font-size: 8pt; font-weight: bold; padding: 14px 10px 4px 10px; }}
.hr-separator {{ background-color: {green}; min-height: 1px; margin: 0 10px; }}
.hr-separator-purple {{ background-color: {purple}; min-height: 1px; margin: 0 10px; }}
.hr-separator-orange {{ background-color: {orange}; min-height: 1px; margin: 0 10px; }}
.hr-separator-signal {{ background-color: {signal}; min-height: 1px; margin: 0 10px; }}
.app-btn-row {{ background-color: {bg}; border-bottom: 1px solid {border}; padding: 8px 12px; min-height: 36px; }}
.app-btn-row.app-btn-hover {{ background-color: {bg3}; }}
.app-btn-label {{ color: {fg}; font-size: 10pt; background-color: transparent; }}
.app-btn-label.app-btn-hover {{ color: {white}; }}
.cloud-dot {{ color: {dim}; font-size: 8pt; padding: 0 8px 0 0; }}
.cloud-ok  {{ color: {green}; font-size: 8pt; padding: 0 8px 0 0; }}
.cloud-err {{ color: {red};   font-size: 8pt; padding: 0 8px 0 0; }}
.mode-btn {{ background-color: transparent; color: {dim}; border: 1px solid {border}; border-radius: 2px;
             font-size: 7pt; font-weight: bold; padding: 1px 4px; min-width: 0; min-height: 0; }}
.mode-btn:hover {{ color: {green}; border-color: {green}; }}
notebook tab {{ background-color: {bg3}; color: {dim}; font-size: 8pt; padding: 5px 12px; }}
notebook tab:checked {{ background-color: {bg}; color: {green}; }}
notebook > header {{ background-color: {bg}; border-bottom: 1px solid {border}; }}
.settings-label {{ color: {dim}; font-size: 8pt; padding: 2px 0; }}
.settings-entry {{ background-color: {bg2}; color: {bright}; border: 1px solid {border};
                   border-radius: 2px; font-size: 8pt; padding: 3px 6px; }}
.save-btn {{ background-color: {bg2}; color: {bright}; border: 1px solid {green}; border-radius: 2px;
             font-size: 9pt; font-weight: bold; padding: 8px 16px; margin: 12px; }}
.save-btn:hover {{ background-color: {bg3}; color: {white}; }}
.ping-now-btn {{ background-color: {bg2}; color: {green}; border: none; border-radius: 2px;
                 font-size: 8pt; padding: 4px 10px; margin-top: 6px; }}
.hint-label {{ color: {dim}; font-size: 10pt; }}
.term-close {{ background: transparent; color: {dim}; border: none; padding: 0 4px;
               font-size: 9pt; min-width: 0; min-height: 0; }}
.term-close:hover {{ color: {red}; }}
.setup-title {{ color: {green}; font-size: 14pt; font-weight: bold; }}
.setup-sub   {{ color: {dim};   font-size: 9pt; }}
.setup-entry {{ background-color: {bg2}; color: {bright}; border: 1px solid {border};
                border-radius: 2px; font-size: 10pt; padding: 6px 10px; }}
.setup-btn   {{ background-color: {bg2}; color: {green}; border: 1px solid {green};
                border-radius: 2px; font-size: 10pt; font-weight: bold; padding: 10px 20px; }}
"""

# ── state ─────────────────────────────────────────────────────────────────────

cloud_status   = {}
cloud_dots     = {}
run_dots       = {}
daily_dots     = {}
daily_time_labels = {}
ping_enabled   = [True]
ping_lbl       = [None]
clock_lbl      = [None]
term_notebook  = [None]
main_window    = [None]
main_notebook  = [None]
launch_box     = [None]
daily_box      = [None]
css_provider   = [None]

# ── helpers ───────────────────────────────────────────────────────────────────

def ROOT():
    return cfg.get("root", os.path.expanduser("~"))

def get_local_ip():
    try:
        s = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
        s.connect(("8.8.8.8", 80))
        ip = s.getsockname()[0]
        s.close()
        return ip
    except Exception:
        return "—"

# ── clock ─────────────────────────────────────────────────────────────────────

_ip_cache = [""]
_ip_tick  = [0]

def tick():
    _ip_tick[0] += 1
    if _ip_tick[0] % 30 == 1:
        _ip_cache[0] = get_local_ip()
    if clock_lbl[0]:
        clock_lbl[0].set_text(f"{_ip_cache[0]}   {datetime.now().strftime('%H:%M:%S')}")
    return True

# ── ping ──────────────────────────────────────────────────────────────────────

def _apply_dot(name, status):
    if name not in cloud_dots:
        return
    lbl = cloud_dots[name]
    css = "cloud-ok" if status == "ok" else ("cloud-dot" if status == "?" else "cloud-err")
    def update():
        ctx = lbl.get_style_context()
        for c in ["cloud-dot", "cloud-ok", "cloud-err"]:
            ctx.remove_class(c)
        ctx.add_class(css)
        return False
    GLib.idle_add(update)

def ping_one(name, url):
    try:
        req = urllib.request.Request(url, headers={"User-Agent": "Mozilla/5.0"})
        urllib.request.urlopen(req, timeout=10)
        cloud_status[name] = "ok"
    except urllib.error.HTTPError:
        cloud_status[name] = "ok"
    except Exception:
        cloud_status[name] = "err"
    _apply_dot(name, cloud_status[name])

def ping_all():
    for a in load_apps():
        if a.get("ping") and a.get("ping_url"):
            ping_one(a["name"], a["ping_url"])

def ping_loop():
    while True:
        if ping_enabled[0]:
            ping_all()
        time.sleep(cfg["ping_interval"])

def toggle_ping():
    ping_enabled[0] = not ping_enabled[0]
    lbl = ping_lbl[0]
    if lbl is None:
        return
    ctx = lbl.get_style_context()
    if ping_enabled[0]:
        ctx.remove_class("hr-ping")
        ctx.add_class("hr-ping-on")
        lbl.set_text(T("ping_on"))
        threading.Thread(target=ping_all, daemon=True).start()
    else:
        ctx.remove_class("hr-ping-on")
        ctx.add_class("hr-ping")
        lbl.set_text(T("ping_off"))

# ── browser ───────────────────────────────────────────────────────────────────

def open_browser(url, mode="1"):
    log_launch(url, f"browser:{mode}")
    ff = shutil.which("firefox") or "firefox"
    ch = shutil.which("google-chrome") or shutil.which("chromium-browser") or "chromium-browser"
    p1 = cfg.get("firefox_profile", "")
    p2 = cfg.get("firefox_profile_2", "")
    if mode == "1" and p1:
        subprocess.Popen([ff, "--profile", p1, "--no-remote", url])
    elif mode == "2" and p2:
        subprocess.Popen([ff, "--profile", p2, "--no-remote", url])
    elif mode == "fi":
        subprocess.Popen([ff, "--private-window", url])
    elif mode == "ci":
        subprocess.Popen([ch, "--incognito", url])
    else:
        webbrowser.open(url)

# ── terminal ──────────────────────────────────────────────────────────────────

def open_terminal_tab(name, cmd):
    log_launch(name, "terminal")
    nb = term_notebook[0]
    if nb is None:
        return

    main_nb = main_notebook[0]
    if main_nb:
        for i in range(main_nb.get_n_pages()):
            child = main_nb.get_nth_page(i)
            lbl   = main_nb.get_tab_label(child)
            if lbl and "TERMINAL" in lbl.get_text():
                main_nb.set_current_page(i)
                break

    term = Vte.Terminal()
    term.set_color_background(rgba(BG()))
    term.set_color_foreground(rgba(BRIGHT()))
    term.set_colors(rgba(BRIGHT()), rgba(BG()), [
        rgba(BORDER()), rgba(RED()),    rgba(GREEN()),  rgba(ORANGE()),
        rgba(SIGNAL()), rgba(PURPLE()), rgba(SIGNAL()), rgba(BRIGHT()),
        rgba(DIM()),    rgba(RED()),    rgba(GREEN()),  rgba(ORANGE()),
        rgba(SIGNAL()), rgba(PURPLE()), rgba(SIGNAL()), rgba(WHITE()),
    ])
    font_size = max(10, cfg.get("terminal_fontsize", 12))
    term.set_font(Pango.FontDescription(f"JetBrains Mono {font_size}"))
    term.set_scrollback_lines(10000)

    def on_term_click(w, e):
        if e.button == 3:
            menu = Gtk.Menu()
            copy_item  = Gtk.MenuItem(label="Copy  (Ctrl+Shift+C)")
            paste_item = Gtk.MenuItem(label="Paste (Ctrl+Shift+V)")
            copy_item.connect("activate",  lambda _: term.copy_clipboard_format(Vte.Format.TEXT))
            paste_item.connect("activate", lambda _: term.paste_clipboard())
            menu.append(copy_item)
            menu.append(paste_item)
            menu.show_all()
            menu.popup_at_pointer(e)
    term.connect("button-press-event", on_term_click)

    term.spawn_async(
        Vte.PtyFlags.DEFAULT, ROOT(),
        ["/bin/bash", "-c", f"{cmd}; exec bash"],
        None, GLib.SpawnFlags.DEFAULT,
        None, None, -1, None, None
    )

    tab_box = Gtk.Box(orientation=Gtk.Orientation.HORIZONTAL, spacing=4)
    tab_lbl = Gtk.Label(label=name)
    tab_lbl.get_style_context().add_class("hr-sub")
    close_btn = Gtk.Button(label="✕")
    close_btn.get_style_context().add_class("term-close")
    close_btn.set_relief(Gtk.ReliefStyle.NONE)
    tab_box.pack_start(tab_lbl, True, True, 0)
    tab_box.pack_start(close_btn, False, False, 0)
    tab_box.show_all()

    scroll = Gtk.ScrolledWindow()
    scroll.set_policy(Gtk.PolicyType.AUTOMATIC, Gtk.PolicyType.AUTOMATIC)
    scroll.add(term)

    nb.append_page(scroll, tab_box)
    nb.set_tab_reorderable(scroll, True)
    nb.show_all()
    nb.set_current_page(nb.get_n_pages() - 1)

    def on_close(_btn):
        page = nb.page_num(scroll)
        if page >= 0:
            nb.remove_page(page)
        try:
            term.get_pty().close()
        except Exception:
            pass

    close_btn.connect("clicked", on_close)

# ── streamlit ─────────────────────────────────────────────────────────────────

def launch_streamlit(name, path, port, mode="1"):
    log_launch(name, "streamlit")
    full = path if os.path.isabs(path) else os.path.join(ROOT(), path)
    cmd  = (f'cd "{full}" && '
            f'([ -f .venv/bin/streamlit ] && .venv/bin/streamlit run app.py '
            f'--server.port {port} --server.headless true'
            f' || streamlit run app.py --server.port {port} --server.headless true)')
    open_terminal_tab(name, cmd)
    threading.Timer(cfg["browser_delay"], open_browser,
                    args=[f"http://localhost:{port}"], kwargs={"mode": mode}).start()

# ── daily runner ──────────────────────────────────────────────────────────────

def _daily_last_run(app):
    today = datetime.now().strftime("%Y-%m-%d")
    data  = load_last_run()
    last  = data.get(app["name"], "—")
    return last, last == today

def run_daily_app(app, silent=False):
    mark_run(app["name"])
    cmd = app.get("cmd", "")
    if not silent:
        open_terminal_tab(app["name"], cmd)
    else:
        threading.Thread(
            target=lambda: subprocess.run(["/bin/bash", "-c", cmd], capture_output=True),
            daemon=True
        ).start()
    GLib.idle_add(lambda: _refresh_daily_dot(app["name"]) or False)

def _refresh_daily_dot(key):
    app = next((a for a in load_apps() if a.get("daily") and a["name"] == key), None)
    if not app:
        return
    _, ok = _daily_last_run(app)
    if key in daily_dots:
        dot = daily_dots[key]
        def update():
            ctx = dot.get_style_context()
            for c in ["cloud-dot", "cloud-ok", "cloud-err"]:
                ctx.remove_class(c)
            ctx.add_class("cloud-ok" if ok else "cloud-err")
            return False
        GLib.idle_add(update)
    if key in daily_time_labels:
        last, _ = _daily_last_run(app)
        GLib.idle_add(lambda: daily_time_labels[key].set_text(last) or False)

def run_all_daily(silent=True):
    for app in load_apps():
        if app.get("daily"):
            _, ok = _daily_last_run(app)
            if not ok:
                run_daily_app(app, silent=silent)

def _schedule_daily():
    now    = datetime.now()
    target = now.replace(hour=13, minute=0, second=0, microsecond=0)
    target += timedelta(minutes=random.randint(-30, 30))
    if target <= now:
        target += timedelta(days=1)
    delay_ms = int((target - now).total_seconds() * 1000)
    def fire():
        run_all_daily(silent=False)
        _schedule_daily()
        return False
    GLib.timeout_add(delay_ms, fire)

# ── UI builders ───────────────────────────────────────────────────────────────

def make_section(box, title):
    color_map = {
        "APPS":     ("section-label",        "hr-separator"),
        "DAILY":    ("section-label-purple",  "hr-separator-purple"),
        "BROWSER":  ("section-label-orange",  "hr-separator-orange"),
        "TERMINAL": ("section-label-signal",  "hr-separator-signal"),
        "CUSTOM":   ("section-label",         "hr-separator"),
    }
    lbl_cls, sep_cls = color_map.get(title, ("section-label", "hr-separator"))
    lbl = Gtk.Label(label=title, xalign=0)
    lbl.get_style_context().add_class(lbl_cls)
    box.pack_start(lbl, False, False, 0)
    sep = Gtk.Separator()
    sep.get_style_context().add_class(sep_cls)
    box.pack_start(sep, False, False, 0)


def _make_row(box, label, callback, cloud_key=None, run_key=None, mode_buttons=False, url_fn=None, cloud_url=None):
    eb = Gtk.EventBox()
    eb.get_style_context().add_class("app-btn-row")
    inner = Gtk.Box(orientation=Gtk.Orientation.HORIZONTAL, spacing=4)
    inner.get_style_context().add_class("app-btn-row")
    inner.set_margin_start(6)

    if mode_buttons and url_fn:
        p1_label = cfg.get("profile_1_name", "P1")[:4].upper()
        p2_label = cfg.get("profile_2_name", "P2")[:4].upper()
        for sym, mode in [(p1_label, "1"), (p2_label, "2"), ("FF", "fi"), ("CH", "ci")]:
            mb = Gtk.Button(label=sym)
            mb.get_style_context().add_class("mode-btn")
            mb.set_relief(Gtk.ReliefStyle.NONE)
            mb.set_can_focus(False)
            mb.connect("clicked", lambda _, m=mode, uf=url_fn: open_browser(uf(), m))
            inner.pack_start(mb, False, False, 0)

    lbl_widget = Gtk.Label(label=label, xalign=0)
    lbl_widget.get_style_context().add_class("app-btn-label")
    lbl_widget.set_hexpand(True)
    lbl_widget.set_margin_start(6 if mode_buttons else 0)
    inner.pack_start(lbl_widget, True, True, 0)

    if cloud_url:
        cloud_btn = Gtk.Button(label="↗")
        cloud_btn.get_style_context().add_class("mode-btn")
        cloud_btn.set_relief(Gtk.ReliefStyle.NONE)
        cloud_btn.set_can_focus(False)
        cloud_btn.set_tooltip_text(cloud_url)
        cloud_btn.connect("clicked", lambda _, u=cloud_url: open_browser(u, "1"))
        inner.pack_end(cloud_btn, False, False, 0)

    if cloud_key:
        cloud_status[cloud_key] = "?"
        dot = Gtk.Label(label="●")
        dot.get_style_context().add_class("cloud-dot")
        inner.pack_end(dot, False, False, 0)
        cloud_dots[cloud_key] = dot

    if run_key:
        dot = Gtk.Label(label="●")
        dot.get_style_context().add_class("cloud-err")
        inner.pack_end(dot, False, False, 0)
        run_dots[run_key] = dot

    def on_click(*_):
        if run_key:
            mark_run(run_key)
        callback()

    eb.add(inner)
    eb.connect("button-press-event", lambda *_: on_click())

    def on_enter(w, e):
        w.get_style_context().add_class("app-btn-hover")
        inner.get_style_context().add_class("app-btn-hover")
        lbl_widget.get_style_context().add_class("app-btn-hover")
    def on_leave(w, e):
        w.get_style_context().remove_class("app-btn-hover")
        inner.get_style_context().remove_class("app-btn-hover")
        lbl_widget.get_style_context().remove_class("app-btn-hover")

    eb.connect("enter-notify-event", on_enter)
    eb.connect("leave-notify-event", on_leave)
    box.pack_start(eb, False, False, 0)


def _populate_launch_box(box):
    for ch in box.get_children():
        box.remove(ch)
    for k in list(cloud_dots.keys()):
        del cloud_dots[k]
    for k in list(cloud_status.keys()):
        del cloud_status[k]

    categories = {}
    for app in load_apps():
        if not app.get("daily") and not app.get("_removed_builtin"):
            cat = app.get("category", "CUSTOM")
            categories.setdefault(cat, []).append(app)

    for cat, cat_apps in categories.items():
        make_section(box, cat)
        for app in cat_apps:
            typ  = app.get("type", "terminal")
            name = app["name"]
            if typ == "browser":
                url = app.get("cmd", "")
                _make_row(box, name,
                          lambda u=url: open_browser(u, "1"),
                          cloud_key=name if app.get("ping") else None,
                          mode_buttons=True, url_fn=lambda u=url: u)
            elif typ == "streamlit":
                port      = int(app.get("port", 8080))
                path      = app.get("cmd", "")
                cloud_url = app.get("cloud_url", "")
                _make_row(box, name,
                          lambda n=name, p=path, po=port: launch_streamlit(n, p, po),
                          cloud_key=name if app.get("ping") else None,
                          mode_buttons=True, url_fn=lambda po=port: f"http://localhost:{po}",
                          cloud_url=cloud_url)
            elif typ == "terminal":
                cmd     = app.get("cmd", "")
                run_key = name if app.get("track_run") else None
                _make_row(box, name,
                          lambda c=cmd, n=name: open_terminal_tab(n, c),
                          run_key=run_key)
    box.show_all()


def refresh_launch_tab():
    if launch_box[0]:
        GLib.idle_add(lambda: _populate_launch_box(launch_box[0]) or False)


def build_launch_tab():
    outer = Gtk.ScrolledWindow()
    outer.set_policy(Gtk.PolicyType.NEVER, Gtk.PolicyType.AUTOMATIC)
    box = Gtk.Box(orientation=Gtk.Orientation.VERTICAL)
    box.set_margin_bottom(16)
    outer.add(box)
    launch_box[0] = box
    _populate_launch_box(box)
    return outer


def _populate_daily_box(box):
    for ch in box.get_children():
        box.remove(ch)
    daily_dots.clear()
    daily_time_labels.clear()

    make_section(box, "DAILY")

    daily_apps = [a for a in load_apps() if a.get("daily")]

    if not daily_apps:
        hint = Gtk.Label(label=T("daily_empty"))
        hint.get_style_context().add_class("hint-label")
        hint.set_margin_top(20)
        hint.set_margin_start(12)
        box.pack_start(hint, False, False, 0)
    else:
        for app in daily_apps:
            key = app["name"]
            last, ok = _daily_last_run(app)

            row = Gtk.Box(orientation=Gtk.Orientation.HORIZONTAL, spacing=0)
            row.get_style_context().add_class("app-btn-row")

            name_lbl = Gtk.Label(label=key, xalign=0)
            name_lbl.get_style_context().add_class("app-btn-label")
            name_lbl.set_hexpand(True)
            row.pack_start(name_lbl, True, True, 0)

            last_lbl = Gtk.Label(label=last)
            last_lbl.get_style_context().add_class("cloud-dot")
            last_lbl.set_margin_end(8)
            row.pack_end(last_lbl, False, False, 0)
            daily_time_labels[key] = last_lbl

            dot = Gtk.Label(label="●")
            dot.get_style_context().add_class("cloud-ok" if ok else "cloud-err")
            row.pack_end(dot, False, False, 0)
            daily_dots[key] = dot
            box.pack_start(row, False, False, 0)

            run_eb = Gtk.EventBox()
            run_lbl = Gtk.Label(label=T("daily_run_now"), xalign=0)
            run_lbl.get_style_context().add_class("ping-now-btn")
            run_lbl.set_margin_start(12)
            run_lbl.set_margin_bottom(6)
            run_eb.add(run_lbl)
            run_eb.connect("button-press-event", lambda *_, sc=app: run_daily_app(sc, silent=False))
            box.pack_start(run_eb, False, False, 0)

    next_lbl = Gtk.Label(label=T("daily_next"), xalign=0)
    next_lbl.get_style_context().add_class("hr-sub")
    next_lbl.set_margin_start(12)
    next_lbl.set_margin_top(12)
    box.pack_start(next_lbl, False, False, 0)
    box.show_all()


def refresh_daily_tab():
    if daily_box[0]:
        GLib.idle_add(lambda: _populate_daily_box(daily_box[0]) or False)


def build_daily_tab():
    outer = Gtk.ScrolledWindow()
    outer.set_policy(Gtk.PolicyType.NEVER, Gtk.PolicyType.AUTOMATIC)
    box = Gtk.Box(orientation=Gtk.Orientation.VERTICAL)
    box.set_margin_bottom(16)
    outer.add(box)
    daily_box[0] = box
    _populate_daily_box(box)
    return outer


def build_terminal_tab():
    box = Gtk.Box(orientation=Gtk.Orientation.VERTICAL)

    hint = Gtk.Label(label=T("terminal_hint"))
    hint.get_style_context().add_class("hint-label")
    hint.set_valign(Gtk.Align.CENTER)
    hint.set_halign(Gtk.Align.CENTER)
    hint.set_vexpand(True)
    box.pack_start(hint, True, True, 0)

    nb = Gtk.Notebook()
    nb.set_show_border(False)
    nb.set_vexpand(True)
    nb.set_hexpand(True)
    term_notebook[0] = nb
    box.pack_start(nb, True, True, 0)

    nb.connect("page-added",   lambda nb, c, n: hint.hide())
    nb.connect("page-removed", lambda nb, c, n: hint.show() if nb.get_n_pages() == 0 else None)

    return box


def build_log_tab():
    box = Gtk.Box(orientation=Gtk.Orientation.VERTICAL)

    hdr = Gtk.Box(orientation=Gtk.Orientation.HORIZONTAL)
    hdr.set_margin_start(10)
    hdr.set_margin_top(10)
    hdr.set_margin_bottom(4)
    title = Gtk.Label(label=T("log_title"), xalign=0)
    title.get_style_context().add_class("section-label")
    title.set_hexpand(True)
    hdr.pack_start(title, True, True, 0)

    clear_eb = Gtk.EventBox()
    clear_lbl = Gtk.Label(label=T("log_clear"))
    clear_lbl.get_style_context().add_class("hr-sub")
    clear_lbl.set_margin_end(12)
    clear_eb.add(clear_lbl)
    hdr.pack_end(clear_eb, False, False, 0)
    box.pack_start(hdr, False, False, 0)

    sep = Gtk.Separator()
    sep.get_style_context().add_class("hr-separator")
    box.pack_start(sep, False, False, 0)

    scroll = Gtk.ScrolledWindow()
    scroll.set_vexpand(True)
    list_box = Gtk.Box(orientation=Gtk.Orientation.VERTICAL)
    scroll.add(list_box)
    box.pack_start(scroll, True, True, 0)

    def refresh_log():
        for ch in list_box.get_children():
            list_box.remove(ch)
        for e in list(reversed(load_log()))[:100]:
            row = Gtk.Box(orientation=Gtk.Orientation.HORIZONTAL)
            row.get_style_context().add_class("app-btn-row")
            ts  = Gtk.Label(label=e.get("ts", "")[-8:])
            ts.get_style_context().add_class("cloud-dot")
            ts.set_margin_start(10)
            ts.set_margin_end(8)
            nm  = Gtk.Label(label=e.get("name", ""), xalign=0)
            nm.get_style_context().add_class("app-btn-label")
            nm.set_hexpand(True)
            cat = Gtk.Label(label=e.get("category", ""))
            cat.get_style_context().add_class("cloud-dot")
            cat.set_margin_end(10)
            row.pack_start(ts, False, False, 0)
            row.pack_start(nm, True, True, 0)
            row.pack_end(cat, False, False, 0)
            list_box.pack_start(row, False, False, 0)
        list_box.show_all()

    clear_eb.connect("button-press-event", lambda *_: (
        os.remove(LOG_FILE) if os.path.exists(LOG_FILE) else None,
        refresh_log()
    ))

    GLib.timeout_add(5000, lambda: refresh_log() or True)
    GLib.idle_add(refresh_log)
    return box


def build_settings_tab():
    outer = Gtk.ScrolledWindow()
    outer.set_policy(Gtk.PolicyType.NEVER, Gtk.PolicyType.AUTOMATIC)
    box = Gtk.Box(orientation=Gtk.Orientation.VERTICAL)
    box.set_margin_start(16)
    box.set_margin_end(16)
    outer.add(box)

    def section_hdr(title):
        lbl = Gtk.Label(label=title, xalign=0)
        lbl.get_style_context().add_class("section-label")
        box.pack_start(lbl, False, False, 0)
        sep = Gtk.Separator()
        sep.get_style_context().add_class("hr-separator")
        box.pack_start(sep, False, False, 0)

    def field(label_text, value, width=30, pick_folder=False):
        row = Gtk.Box(orientation=Gtk.Orientation.HORIZONTAL, spacing=8)
        row.set_margin_top(4)
        lbl = Gtk.Label(label=label_text, xalign=0, width_chars=20)
        lbl.get_style_context().add_class("settings-label")
        entry = Gtk.Entry()
        entry.set_text(str(value))
        entry.get_style_context().add_class("settings-entry")
        entry.set_width_chars(width)
        entry.set_hexpand(True)
        row.pack_start(lbl, False, False, 0)
        row.pack_start(entry, True, True, 0)
        if pick_folder:
            btn = Gtk.Button(label="📁")
            btn.get_style_context().add_class("mode-btn")
            btn.set_relief(Gtk.ReliefStyle.NONE)
            def on_pick(_, e=entry):
                dlg = Gtk.FileChooserDialog(
                    title="Select folder", parent=outer,
                    action=Gtk.FileChooserAction.SELECT_FOLDER)
                dlg.add_buttons(Gtk.STOCK_CANCEL, Gtk.ResponseType.CANCEL,
                                Gtk.STOCK_OPEN,   Gtk.ResponseType.OK)
                current = e.get_text().strip()
                if current and os.path.isdir(current):
                    dlg.set_current_folder(current)
                if dlg.run() == Gtk.ResponseType.OK:
                    e.set_text(dlg.get_filename())
                dlg.destroy()
            btn.connect("clicked", on_pick)
            row.pack_start(btn, False, False, 0)
        box.pack_start(row, False, False, 0)
        return entry

    section_hdr(T("section_general"))
    e_name = field(T("settings_launcher_name"), cfg.get("app_name", "My Launcher"))
    e_root = field(T("settings_root_dir"), cfg.get("root", os.path.expanduser("~")), pick_folder=True)

    # language + theme dropdowns
    def combo_row(label_text, options_dict, current_key):
        row = Gtk.Box(orientation=Gtk.Orientation.HORIZONTAL, spacing=8)
        row.set_margin_top(4)
        lbl = Gtk.Label(label=label_text, xalign=0, width_chars=20)
        lbl.get_style_context().add_class("settings-label")
        combo = Gtk.ComboBoxText()
        keys = list(options_dict.keys())
        for k in keys:
            combo.append_text(options_dict[k])
        if current_key in keys:
            combo.set_active(keys.index(current_key))
        else:
            combo.set_active(0)
        row.pack_start(lbl, False, False, 0)
        row.pack_start(combo, False, False, 0)
        box.pack_start(row, False, False, 0)
        return combo, keys

    locales = available_locales()
    themes  = available_themes()
    lang_combo, lang_keys   = combo_row(T("settings_language"), locales, cfg.get("lang", "en"))
    theme_combo, theme_keys = combo_row(T("settings_theme"),    themes,  cfg.get("theme", "dark"))

    section_hdr(T("section_browser"))
    e_p1      = field(T("settings_ff_profile_1"),   cfg.get("firefox_profile", ""),   pick_folder=True)
    e_p1_name = field(T("settings_profile_1_label"),cfg.get("profile_1_name", "P1"),  width=8)
    e_p2      = field(T("settings_ff_profile_2"),   cfg.get("firefox_profile_2", ""), pick_folder=True)
    e_p2_name = field(T("settings_profile_2_label"),cfg.get("profile_2_name", "P2"),  width=8)
    e_delay   = field(T("settings_open_delay"),     cfg.get("browser_delay", 3),      width=6)

    section_hdr(T("section_ping"))
    e_interval = field(T("settings_ping_interval"), cfg.get("ping_interval", 21600), width=6)

    section_hdr(T("section_terminal"))
    e_fontsize = field(T("settings_font_size"), cfg.get("terminal_fontsize", 12), width=6)

    section_hdr(T("section_apps"))

    apps_list_box = Gtk.Box(orientation=Gtk.Orientation.VERTICAL)
    box.pack_start(apps_list_box, False, False, 0)

    def refresh_apps_list():
        for ch in apps_list_box.get_children():
            apps_list_box.remove(ch)
        for app in load_apps():
            if app.get("_removed_builtin"):
                continue
            protected = _is_protected(app)
            row = Gtk.Box(orientation=Gtk.Orientation.HORIZONTAL, spacing=6)
            row.set_margin_top(2)
            prefix = "🔒 " if protected else ""
            info = f'{prefix}{app["name"]}  [{app.get("type","terminal")}]'
            if app.get("daily"):
                info += "  [daily]"
            lbl_eb = Gtk.EventBox()
            lbl = Gtk.Label(label=info, xalign=0)
            lbl.get_style_context().add_class("settings-label")
            lbl.set_hexpand(True)
            lbl_eb.add(lbl)
            lbl_eb.set_hexpand(True)
            def load_for_edit(a):
                editing_name[0] = a["name"]
                e_app_name.set_text(a.get("name", ""))
                e_app_cmd.set_text(a.get("cmd", ""))
                e_app_cat.set_text(a.get("category", "APPS"))
                e_app_port.set_text(str(a.get("port", "")))
                types = ["terminal", "browser", "streamlit"]
                typ = a.get("type", "terminal")
                type_combo.set_active(types.index(typ) if typ in types else 0)
                daily_check.set_active(bool(a.get("daily")))
                ping_check.set_active(bool(a.get("ping")))
                track_check.set_active(bool(a.get("track_run")))
                protect_check.set_active(bool(a.get("protected")))
                add_btn.set_label(T("btn_update_app"))
                add_status.set_text(T("status_editing", name=a["name"]))
            lbl_eb.connect("button-press-event", lambda w, e, a=app: load_for_edit(a))
            row.pack_start(lbl_eb, True, True, 0)

            del_btn = Gtk.Button(label="✕")
            del_btn.get_style_context().add_class("term-close")
            del_btn.set_relief(Gtk.ReliefStyle.NONE)

            def on_del(_, name=app["name"], prot=protected, is_builtin=app["name"] in _builtin_names()):
                if prot:
                    dlg = Gtk.MessageDialog(
                        transient_for=main_window[0],
                        modal=True,
                        message_type=Gtk.MessageType.WARNING,
                        buttons=Gtk.ButtonsType.OK_CANCEL,
                        text=T("confirm_remove_title", name=name),
                    )
                    dlg.format_secondary_text(
                        T("confirm_remove_body")
                    )
                    resp = dlg.run()
                    dlg.destroy()
                    if resp != Gtk.ResponseType.OK:
                        return
                user = load_user_apps()
                if is_builtin:
                    tombstones = [a for a in user if a.get("_removed_builtin")]
                    tombstones.append({"name": name, "_removed_builtin": True})
                    other = [a for a in user if not a.get("_removed_builtin")]
                    save_apps(other + tombstones)
                else:
                    save_apps([a for a in user if a["name"] != name])
                refresh_apps_list()
                refresh_launch_tab()
                refresh_daily_tab()

            del_btn.connect("clicked", on_del)
            row.pack_end(del_btn, False, False, 0)
            apps_list_box.pack_start(row, False, False, 0)
        apps_list_box.show_all()

    editing_name = [None]  # None = add mode, str = edit mode

    refresh_apps_list()

    e_app_name = field("name", "", width=20)
    e_app_cmd  = field("url / command", "", width=30)
    e_app_cat  = field("category", "APPS", width=14)
    e_app_port = field("port (streamlit only)", "", width=8)

    type_row = Gtk.Box(orientation=Gtk.Orientation.HORIZONTAL, spacing=8)
    type_row.set_margin_top(4)
    t_lbl = Gtk.Label(label="type", xalign=0, width_chars=20)
    t_lbl.get_style_context().add_class("settings-label")
    type_combo = Gtk.ComboBoxText()
    for t in ["terminal", "browser", "streamlit"]:
        type_combo.append_text(t)
    type_combo.set_active(0)
    type_row.pack_start(t_lbl, False, False, 0)
    type_row.pack_start(type_combo, False, False, 0)
    box.pack_start(type_row, False, False, 0)

    checks_row = Gtk.Box(orientation=Gtk.Orientation.HORIZONTAL, spacing=16)
    checks_row.set_margin_top(4)
    daily_check    = Gtk.CheckButton(label="daily")
    ping_check     = Gtk.CheckButton(label="ping")
    track_check    = Gtk.CheckButton(label="track run")
    protect_check  = Gtk.CheckButton(label="🔒 protected")
    for cb in [daily_check, ping_check, track_check, protect_check]:
        cb.get_style_context().add_class("settings-label")
        checks_row.pack_start(cb, False, False, 0)
    box.pack_start(checks_row, False, False, 0)

    add_btn = Gtk.Button(label=T("btn_add_app"))
    add_btn.get_style_context().add_class("ping-now-btn")
    add_btn.set_margin_top(6)
    add_status = Gtk.Label(label="", xalign=0)
    add_status.get_style_context().add_class("settings-label")

    def on_add_app(_):
        name = e_app_name.get_text().strip()
        cmd  = e_app_cmd.get_text().strip()
        if not name or not cmd:
            add_status.set_text(T("status_name_required"))
            return
        entry = {
            "name":      name,
            "cmd":       cmd,
            "type":      type_combo.get_active_text(),
            "category":  e_app_cat.get_text().strip() or "APPS",
            "daily":     daily_check.get_active(),
            "ping":      ping_check.get_active(),
            "track_run": track_check.get_active(),
            "protected": protect_check.get_active(),
        }
        if e_app_port.get_text().strip():
            entry["port"] = e_app_port.get_text().strip()

        old_name = editing_name[0]
        if old_name:
            # UPDATE — replace existing entry (builtin or user)
            user = load_user_apps()
            if old_name in _builtin_names():
                # store as override: tombstone old + add new
                tombstones = [a for a in user if a.get("_removed_builtin")]
                existing = [t for t in tombstones if t["name"] != old_name]
                existing.append({"name": old_name, "_removed_builtin": True})
                other = [a for a in user if not a.get("_removed_builtin") and a["name"] != old_name]
                save_apps(other + existing + [entry])
            else:
                updated = [entry if a["name"] == old_name else a for a in user]
                save_apps(updated)
            msg = T("status_updated", name=name)
            editing_name[0] = None
            add_btn.set_label(T("btn_add_app"))
        else:
            user = load_user_apps()
            user.append(entry)
            save_apps(user)
            msg = T("status_added", name=name)

        for e in [e_app_name, e_app_cmd, e_app_port]:
            e.set_text("")
        e_app_cat.set_text("APPS")
        for cb in [daily_check, ping_check, track_check, protect_check]:
            cb.set_active(False)
        type_combo.set_active(0)
        add_status.set_text(msg)
        GLib.timeout_add(3000, lambda: add_status.set_text("") or False)
        refresh_apps_list()
        refresh_launch_tab()
        refresh_daily_tab()

    def on_cancel(_):
        editing_name[0] = None
        add_btn.set_label(T("btn_add_app"))
        for e in [e_app_name, e_app_cmd, e_app_port]:
            e.set_text("")
        e_app_cat.set_text("APPS")
        for cb in [daily_check, ping_check, track_check, protect_check]:
            cb.set_active(False)
        type_combo.set_active(0)
        add_status.set_text("")

    btn_row = Gtk.Box(orientation=Gtk.Orientation.HORIZONTAL, spacing=8)
    btn_row.set_margin_top(6)
    add_btn.set_margin_top(0)
    cancel_btn = Gtk.Button(label=T("btn_cancel"))
    cancel_btn.get_style_context().add_class("term-close")
    cancel_btn.set_relief(Gtk.ReliefStyle.NONE)
    add_btn.connect("clicked", on_add_app)
    cancel_btn.connect("clicked", on_cancel)
    btn_row.pack_start(add_btn, False, False, 0)
    btn_row.pack_start(cancel_btn, False, False, 0)
    box.pack_start(btn_row, False, False, 0)
    box.pack_start(add_status, False, False, 0)

    # SAVE
    save_lbl = Gtk.Label(label="", xalign=0.5)
    save_lbl.get_style_context().add_class("settings-label")

    def do_save(_):
        cfg["app_name"]          = e_name.get_text()
        cfg["root"]              = e_root.get_text()
        cfg["firefox_profile"]   = e_p1.get_text()
        cfg["profile_1_name"]    = e_p1_name.get_text() or "P1"
        cfg["firefox_profile_2"] = e_p2.get_text()
        cfg["profile_2_name"]    = e_p2_name.get_text() or "P2"
        try: cfg["browser_delay"]     = float(e_delay.get_text())
        except ValueError: pass
        try: cfg["ping_interval"]     = int(e_interval.get_text())
        except ValueError: pass
        try: cfg["terminal_fontsize"] = int(e_fontsize.get_text())
        except ValueError: pass
        lang_changed = False
        li = lang_combo.get_active()
        if li >= 0 and lang_keys[li] != cfg.get("lang"):
            cfg["lang"] = lang_keys[li]
            _locale_cache.clear()
            lang_changed = True
        ti = theme_combo.get_active()
        if ti >= 0:
            cfg["theme"] = theme_keys[ti]
        save_config(cfg)
        if css_provider[0]:
            css_provider[0].load_from_data(build_css().encode())
        msg = T("status_saved")
        if lang_changed:
            msg += "  (restart to apply language)"
        save_lbl.set_text(msg)
        GLib.timeout_add(3000, lambda: save_lbl.set_text("") or False)

    save_btn = Gtk.Button(label=T("btn_save"))
    save_btn.get_style_context().add_class("save-btn")
    save_btn.connect("clicked", do_save)
    box.pack_start(save_btn, False, False, 0)
    box.pack_start(save_lbl, False, False, 0)

    section_hdr(T("section_help"))

    HELP_TEXT = [
        (T("help_launch_title"),   T("help_launch_body")),
        (T("help_daily_title"),    T("help_daily_body")),
        (T("help_terminal_title"), T("help_terminal_body")),
        (T("help_log_title"),      T("help_log_body")),
        ("", ""),
        (T("help_types_title"),    T("help_types_body")),
        (T("help_daily_flag"),     T("help_daily_flag_body")),
        (T("help_ping_title"),     T("help_ping_body")),
        (T("help_track_title"),    T("help_track_body")),
        (T("help_protected_title"),T("help_protected_body")),
        ("", ""),
        (T("help_ff_title"),       T("help_ff_body")),
        (T("help_root_title"),     T("help_root_body")),
        (T("help_ping_int_title"), T("help_ping_int_body")),
        (T("help_delay_title"),    T("help_delay_body")),
    ]

    for title, body in HELP_TEXT:
        if not title and not body:
            box.pack_start(Gtk.Separator(), False, False, 4)
            continue
        row = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=1)
        row.set_margin_start(4)
        row.set_margin_top(6)
        if title:
            t = Gtk.Label(label=title, xalign=0)
            t.get_style_context().add_class("section-label")
            t.set_margin_bottom(0)
            row.pack_start(t, False, False, 0)
        if body:
            b = Gtk.Label(label=body, xalign=0)
            b.get_style_context().add_class("hr-sub")
            b.set_line_wrap(True)
            b.set_max_width_chars(48)
            row.pack_start(b, False, False, 0)
        box.pack_start(row, False, False, 0)

    return outer

# ── setup wizard ──────────────────────────────────────────────────────────────

def run_setup(on_done):
    win = Gtk.Window(title="Setup")
    win.set_decorated(False)
    win.set_default_size(540, 560)
    win.set_position(Gtk.WindowPosition.CENTER)

    screen = win.get_screen()
    provider = Gtk.CssProvider()
    provider.load_from_data(build_css().encode())
    Gtk.StyleContext.add_provider_for_screen(
        screen, provider, Gtk.STYLE_PROVIDER_PRIORITY_APPLICATION
    )
    css_provider[0] = provider

    outer = Gtk.Box(orientation=Gtk.Orientation.VERTICAL)
    win.add(outer)

    hdr_eb = Gtk.EventBox()
    hdr_box = Gtk.Box(orientation=Gtk.Orientation.VERTICAL)
    hdr_box.set_margin_start(24)
    hdr_box.set_margin_top(20)
    hdr_box.set_margin_bottom(10)
    hdr_eb.add(hdr_box)
    hdr_eb.connect("button-press-event",
                   lambda w, e: win.begin_move_drag(e.button, int(e.x_root), int(e.y_root), e.time) if e.button == 1 else None)
    outer.pack_start(hdr_eb, False, False, 0)

    title = Gtk.Label(label=T("setup_title"), xalign=0)
    title.get_style_context().add_class("setup-title")
    sub   = Gtk.Label(label=T("setup_sub"), xalign=0)
    sub.get_style_context().add_class("setup-sub")
    sub.set_line_wrap(True)
    hdr_box.pack_start(title, False, False, 0)
    hdr_box.pack_start(sub,   False, False, 4)

    form = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=10)
    form.set_margin_start(24)
    form.set_margin_end(24)
    outer.pack_start(form, True, True, 0)

    def row(label_text, placeholder, value="", pick_folder=False):
        vbox = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=2)
        lbl = Gtk.Label(label=label_text, xalign=0)
        lbl.get_style_context().add_class("settings-label")
        hbox = Gtk.Box(orientation=Gtk.Orientation.HORIZONTAL, spacing=4)
        entry = Gtk.Entry()
        entry.set_placeholder_text(placeholder)
        entry.set_text(value)
        entry.get_style_context().add_class("setup-entry")
        entry.set_hexpand(True)
        hbox.pack_start(entry, True, True, 0)
        if pick_folder:
            btn = Gtk.Button(label="📁")
            btn.get_style_context().add_class("mode-btn")
            btn.set_relief(Gtk.ReliefStyle.NONE)
            def on_pick(_, e=entry):
                dlg = Gtk.FileChooserDialog(
                    title="Select folder", parent=win,
                    action=Gtk.FileChooserAction.SELECT_FOLDER)
                dlg.add_buttons(Gtk.STOCK_CANCEL, Gtk.ResponseType.CANCEL,
                                Gtk.STOCK_OPEN,   Gtk.ResponseType.OK)
                current = e.get_text().strip()
                if current and os.path.isdir(current):
                    dlg.set_current_folder(current)
                if dlg.run() == Gtk.ResponseType.OK:
                    e.set_text(dlg.get_filename())
                dlg.destroy()
            btn.connect("clicked", on_pick)
            hbox.pack_start(btn, False, False, 0)
        vbox.pack_start(lbl, False, False, 0)
        vbox.pack_start(hbox, False, False, 0)
        form.pack_start(vbox, False, False, 0)
        return entry

    e_name  = row("Launcher name", "My Launcher", "My Launcher")
    e_root  = row("Root directory", os.path.expanduser("~"), os.path.expanduser("~"), pick_folder=True)
    e_p1    = row("Firefox profile 1 path (optional)", "~/.mozilla/firefox/xxxxx.default", pick_folder=True)
    e_p1n   = row("Profile 1 label (shown on buttons)", "HR", "HR")
    e_p2    = row("Firefox profile 2 path (optional)", "~/.mozilla/firefox/xxxxx.profile2", pick_folder=True)
    e_p2n   = row("Profile 2 label", "DH", "DH")

    status_lbl = Gtk.Label(label="", xalign=0)
    status_lbl.get_style_context().add_class("settings-label")
    form.pack_start(status_lbl, False, False, 0)

    btn_row = Gtk.Box(orientation=Gtk.Orientation.HORIZONTAL)
    btn_row.set_margin_bottom(20)
    btn_row.set_halign(Gtk.Align.CENTER)
    form.pack_start(btn_row, False, False, 0)

    start_btn = Gtk.Button(label=T("btn_start"))
    start_btn.get_style_context().add_class("setup-btn")

    def on_start(_):
        name = e_name.get_text().strip() or "My Launcher"
        root = e_root.get_text().strip() or os.path.expanduser("~")
        if not os.path.isdir(root):
            status_lbl.set_text(T("status_dir_not_found", path=root))
            return
        cfg["app_name"]          = name
        cfg["root"]              = root
        cfg["firefox_profile"]   = e_p1.get_text().strip()
        cfg["profile_1_name"]    = e_p1n.get_text().strip() or "P1"
        cfg["firefox_profile_2"] = e_p2.get_text().strip()
        cfg["profile_2_name"]    = e_p2n.get_text().strip() or "P2"
        cfg["setup_done"]        = True
        save_config(cfg)
        win.destroy()
        on_done()

    start_btn.connect("clicked", on_start)
    btn_row.pack_start(start_btn, False, False, 0)

    win.show_all()

# ── main window ───────────────────────────────────────────────────────────────

def build_window():
    win = Gtk.Window(title=cfg.get("app_name", "Launcher"))
    win.set_decorated(False)
    win.connect("destroy", Gtk.main_quit)
    main_window[0] = win

    screen  = win.get_screen()
    display = Gdk.Display.get_default()
    monitor = display.get_primary_monitor() or display.get_monitor(0)
    if monitor:
        geom   = monitor.get_geometry()
        sw, sh = geom.width, geom.height
    else:
        sw, sh = 1920, 1080

    w = max(320, int(sw * 0.15))
    h = int(sh * 0.90)
    win.set_default_size(w, h)
    win.resize(w, h)
    win.move(30, int(sh * 0.05))

    provider = Gtk.CssProvider()
    provider.load_from_data(build_css().encode())
    Gtk.StyleContext.add_provider_for_screen(
        screen, provider, Gtk.STYLE_PROVIDER_PRIORITY_APPLICATION
    )
    css_provider[0] = provider

    root_box = Gtk.Box(orientation=Gtk.Orientation.VERTICAL)
    win.add(root_box)

    # header
    hdr_eb = Gtk.EventBox()
    hdr    = Gtk.Box(orientation=Gtk.Orientation.VERTICAL)
    hdr.get_style_context().add_class("hr-header")
    hdr_eb.add(hdr)
    root_box.pack_start(hdr_eb, False, False, 0)

    hdr_eb.connect("button-press-event",
                   lambda w, e: win.begin_move_drag(e.button, int(e.x_root), int(e.y_root), e.time) if e.button == 1 else win.destroy() if e.button == 3 else None)
    hdr_eb.add_events(Gdk.EventMask.BUTTON_PRESS_MASK)

    name_row = Gtk.Box(orientation=Gtk.Orientation.HORIZONTAL, spacing=0)
    hdr.pack_start(name_row, False, False, 0)

    def lbl(text, css):
        l = Gtk.Label(label=text)
        l.get_style_context().add_class(css)
        return l

    integral = Gtk.Label()
    integral.set_markup('<span font="14" weight="bold" color="#22d966">∫</span> ')
    name_row.pack_start(integral, False, False, 0)

    app_name = cfg.get("app_name", "Launcher")
    parts = app_name.split(" ", 1)
    name_row.pack_start(lbl(parts[0], "hr-sitename"), False, False, 0)
    if len(parts) > 1:
        name_row.pack_start(lbl(".", "hr-dot"), False, False, 0)
        name_row.pack_start(lbl(parts[1], "hr-sitename"), False, False, 0)

    pl = Gtk.Label(label=T("ping_on"))
    pl.get_style_context().add_class("hr-ping-on")
    pl.set_xalign(1.0)
    pl_eb = Gtk.EventBox()
    pl_eb.add(pl)
    pl_eb.connect("button-press-event", lambda *_: toggle_ping())
    pl_eb.set_hexpand(True)
    name_row.pack_end(pl_eb, True, True, 0)
    ping_lbl[0] = pl

    sub_row = Gtk.Box(orientation=Gtk.Orientation.HORIZONTAL)
    hdr.pack_start(sub_row, False, False, 0)
    sub_row.pack_start(lbl(T("header_sub"), "hr-sub"), False, False, 0)

    clock = Gtk.Label(label="")
    clock.get_style_context().add_class("hr-clock")
    clock.set_xalign(1.0)
    clock.set_hexpand(True)
    sub_row.pack_end(clock, True, True, 0)
    clock_lbl[0] = clock

    # notebook
    nb = Gtk.Notebook()
    nb.set_show_border(False)
    root_box.pack_start(nb, True, True, 0)

    main_notebook[0] = nb
    nb.append_page(build_launch_tab(),   Gtk.Label(label=T("tab_launch")))
    nb.append_page(build_daily_tab(),    Gtk.Label(label=T("tab_daily")))
    nb.append_page(build_terminal_tab(), Gtk.Label(label=T("tab_terminal")))
    nb.append_page(build_log_tab(),      Gtk.Label(label=T("tab_log")))
    nb.append_page(build_settings_tab(), Gtk.Label(label=T("tab_settings")))

    win.show_all()
    return win


def start_app():
    GLib.timeout_add(1000, tick)
    tick()
    threading.Thread(target=ping_loop, daemon=True).start()
    if cfg.get("ping_on_startup"):
        threading.Timer(2.0, ping_all).start()
    threading.Timer(10.0, lambda: run_all_daily(silent=True)).start()
    _schedule_daily()
    build_window()
    Gtk.main()


def main():
    if not cfg.get("setup_done"):
        run_setup(on_done=start_app)
    else:
        start_app()
    Gtk.main()


if __name__ == "__main__":
    main()
