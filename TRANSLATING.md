# Adding a translation

Translations live in the `locales/` folder as plain JSON files.  
The launcher picks them up automatically — no code changes needed.

---

## How to create a new language file

1. Copy an existing file as your starting point:

```bash
cp locales/en.json locales/fr.json
```

2. Edit the `_meta` block at the top:

```json
"_meta": { "name": "Français", "author": "your name or GitHub handle" }
```

The `"name"` value is what appears in the language dropdown in SETTINGS.

3. Translate every value in the file. Keys must stay exactly as they are — only translate the values.

**Example:**
```json
"btn_save": "SAVE SETTINGS"   ← original
"btn_save": "ENREGISTRER"     ← translated
```

4. Save the file, restart the launcher, and your language appears in **SETTINGS → language**.

---

## Template variables

Some strings contain `{placeholders}` that get filled in at runtime. Keep them exactly as-is — only translate the surrounding text.

```json
"status_added":     "✓ {name} added"        ← keep {name}
"confirm_remove_title": "Remove '{name}'?"  ← keep {name}
"status_dir_not_found": "Directory not found: {path}"  ← keep {path}
```

---

## Fallback behaviour

If a key is missing from your translation file, the launcher falls back to English automatically. You can translate incrementally — untranslated strings will appear in English until you fill them in.

---

## All translation keys

| Key | Where it appears |
|---|---|
| `tab_launch` | LAUNCH tab label |
| `tab_daily` | DAILY tab label |
| `tab_terminal` | TERMINAL tab label |
| `tab_log` | LOG tab label |
| `tab_settings` | SETTINGS tab label |
| `header_sub` | Small text under the app name in the header |
| `ping_on` | Ping toggle — on state |
| `ping_off` | Ping toggle — off state |
| `section_daily` | Section header in DAILY tab |
| `section_apps` | Section header in SETTINGS |
| `section_browser` | Section header in SETTINGS |
| `section_terminal` | Section header in SETTINGS |
| `section_custom` | Default category name for apps |
| `section_general` | Section header in SETTINGS |
| `section_ping` | Section header in SETTINGS |
| `section_help` | Section header in SETTINGS |
| `daily_run_now` | Button label in DAILY tab |
| `daily_next` | Auto-run schedule hint in DAILY tab |
| `daily_empty` | Shown when no daily apps are configured |
| `terminal_hint` | Shown in TERMINAL tab when no tabs are open |
| `log_title` | Header in LOG tab |
| `log_clear` | Clear button in LOG tab |
| `settings_launcher_name` | Field label in SETTINGS |
| `settings_root_dir` | Field label in SETTINGS |
| `settings_ff_profile_1` | Field label in SETTINGS |
| `settings_profile_1_label` | Field label in SETTINGS |
| `settings_ff_profile_2` | Field label in SETTINGS |
| `settings_profile_2_label` | Field label in SETTINGS |
| `settings_open_delay` | Field label in SETTINGS |
| `settings_ping_interval` | Field label in SETTINGS |
| `settings_font_size` | Field label in SETTINGS |
| `settings_language` | Field label in SETTINGS |
| `settings_theme` | Field label in SETTINGS |
| `app_field_name` | Add app form field label |
| `app_field_cmd` | Add app form field label |
| `app_field_category` | Add app form field label |
| `app_field_port` | Add app form field label |
| `app_field_type` | Add app form field label |
| `app_check_daily` | Checkbox label in add app form |
| `app_check_ping` | Checkbox label in add app form |
| `app_check_track` | Checkbox label in add app form |
| `app_check_protected` | Checkbox label in add app form |
| `btn_add_app` | Add app button |
| `btn_update_app` | Update app button (edit mode) |
| `btn_cancel` | Cancel button (edit mode) |
| `btn_save` | Save settings button |
| `btn_start` | Setup wizard start button |
| `status_added` | Status message after adding an app — use `{name}` |
| `status_updated` | Status message after updating an app — use `{name}` |
| `status_saved` | Status message after saving settings |
| `status_editing` | Status message while editing an app — use `{name}` |
| `status_name_required` | Validation error in add app form |
| `status_dir_not_found` | Validation error in setup wizard — use `{path}` |
| `confirm_remove_title` | Confirmation dialog title — use `{name}` |
| `confirm_remove_body` | Confirmation dialog body text |
| `setup_title` | Setup wizard window title |
| `setup_sub` | Setup wizard subtitle |
| `setup_name` | Setup wizard field label |
| `setup_root` | Setup wizard field label |
| `setup_p1` | Setup wizard field label |
| `setup_p1n` | Setup wizard field label |
| `setup_p2` | Setup wizard field label |
| `setup_p2n` | Setup wizard field label |
| `help_*_title` | Help section entry titles |
| `help_*_body` | Help section entry descriptions |
| `no_matches` | Shown when a filter returns no results |

---

## Submitting a translation

Open a pull request against the `dev` branch with your new `locales/xx.json` file.  
Please include your name or handle in the `_meta.author` field.
