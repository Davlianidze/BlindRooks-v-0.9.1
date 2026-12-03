import os
import threading
import flet as ft
from config import RANKS_LIST, TRANSLATIONS, THEMES, AVAILABLE_LANGUAGES

try:
    import tkinter as tk
    from tkinter import filedialog
    HAS_TKINTER = True
except Exception:
    tk = None
    filedialog = None
    HAS_TKINTER = False


class ProfileSettingsMixin:
    def show_profile_screen(self, e=None):
        self._clear_overlays()
        self.current_screen = "profile"
        self.page.controls.clear()
        self.page.scroll = ft.ScrollMode.ADAPTIVE
        theme = self.t()
        overall_rank = RANKS_LIST[self.get_overall_rank_index()]
        peak_rank = RANKS_LIST[self.peak_rank_idx]
        top_bar = self._top_screen_header(self.tr("profile_title"), self.show_players_menu)
        title_card = ft.Container(
            bgcolor=theme["card"],
            padding=14,
            border_radius=14,
            border=ft.Border.all(1.5, theme["accent"]),
            content=ft.Column(
                [
                    ft.Text(f"👑 {overall_rank}", size=17, weight=ft.FontWeight.BOLD, color=theme["accent"]),
                    ft.Text(f"🏔️ {self.tr('peak_rank_label')}: {peak_rank}", size=13, weight=ft.FontWeight.BOLD, color=theme["text"]),
                    ft.Text(
                        f"🔥 {self.tr('daily_streak_label')}: {self.daily_streak} | 🛡️ {self.tr('freezes_label')}: {self.streak_freezes}",
                        size=12,
                        color=theme["subtext"],
                    ),
                ],
                spacing=5,
            ),
        )
        demotion_suffix = f" • ⚠️ {self.tr('demotion_match_label')}"
        cat_rows = [
            ft.Container(
                bgcolor=theme["key_bg"],
                padding=10,
                border_radius=10,
                content=ft.Row(
                    [
                        ft.Text(
                            f"{self.tr(f'cat_{cat}')}: {RANKS_LIST[st['idx']]}{demotion_suffix if st['demotion_pending'] else ''}",
                            size=12,
                            weight=ft.FontWeight.BOLD,
                            color=theme["text"],
                            expand=True,
                        ),
                        ft.Text(f"🛡️ {st['shield']}", size=12, weight=ft.FontWeight.BOLD, color=theme["accent"]),
                    ],
                    alignment=ft.MainAxisAlignment.SPACE_BETWEEN,
                ),
            )
            for cat, st in self.category_ranks.items()
        ]
        ranks_card = ft.Container(
            bgcolor=theme["card"],
            padding=14,
            border_radius=14,
            border=ft.Border.all(1, theme["key_bg"]),
            content=ft.Column(
                [
                    ft.Text(self.tr("category_ranks_title"), size=13, weight=ft.FontWeight.BOLD, color=theme["accent"]),
                    ft.Column(cat_rows, spacing=6),
                ],
                spacing=8,
            ),
        )
        medals_card = ft.Container(
            bgcolor=theme["card"],
            padding=14,
            border_radius=14,
            border=ft.Border.all(1, theme["key_bg"]),
            content=ft.Column(
                [
                    ft.Text(f"🏅 {self.tr('medals_title')}", size=13, weight=ft.FontWeight.BOLD, color=theme["accent"]),
                    ft.Text(", ".join(sorted(list(self.medals))) or self.tr("starter_medal_label"), size=12, color=theme["text"]),
                ],
                spacing=4,
            ),
        )
        radar_card = ft.Container(
            bgcolor=theme["card"],
            padding=14,
            border_radius=14,
            border=ft.Border.all(1, theme["key_bg"]),
            content=ft.Column(
                [
                    ft.Text(f"📡 {self.tr('weakness_radar_title')}", size=13, weight=ft.FontWeight.BOLD, color=theme["accent"]),
                    *[
                        ft.Text(f"• {self.tr(f'cat_{k}')}: {self.tr('mistakes_count_label', count=v)}", size=12, color=theme["text"])
                        for k, v in self.weakness.items()
                    ],
                ],
                spacing=4,
            ),
        )
        self.page.add(ft.Column([top_bar, title_card, ranks_card, medals_card, radar_card], spacing=10))
        self.page.update()

    def show_style_screen(self, e=None):
        self._clear_overlays()
        self.current_screen = "style"
        self.page.controls.clear()
        self.page.scroll = ft.ScrollMode.ADAPTIVE
        theme = self.t()
        top_bar = self._top_screen_header(self.tr("style_title"), self.show_players_menu)

        style_cards = []
        for t_key, t_data in THEMES.items():
            is_active = self.theme_key == t_key
            style_cards.append(
                ft.Container(
                    bgcolor=theme["card"],
                    padding=13,
                    border_radius=14,
                    border=ft.Border.all(1.5 if is_active else 1, theme["accent"] if is_active else theme["key_bg"]),
                    on_click=lambda ev, tk_val=t_key: self.set_theme_key(tk_val, return_to_screen="style"),
                    content=ft.Row(
                        [
                            ft.Row(
                                [
                                    ft.Container(
                                        width=28,
                                        height=28,
                                        border_radius=8,
                                        bgcolor=t_data["bg"],
                                        border=ft.Border.all(2, t_data["accent"]),
                                    ),
                                    ft.Column(
                                        [
                                            ft.Text(
                                                t_data.get("name", t_key.capitalize()),
                                                size=14,
                                                weight=ft.FontWeight.BOLD,
                                                color=theme["text"],
                                            ),
                                            ft.Text(
                                                self.tr("active_state") if is_active else self.tr("tap_to_apply"),
                                                size=11,
                                                color=theme["accent"] if is_active else theme["subtext"],
                                            ),
                                        ],
                                        spacing=1,
                                    ),
                                ],
                                spacing=10,
                            ),
                            ft.Icon(
                                ft.Icons.CHECK_CIRCLE if is_active else ft.Icons.RADIO_BUTTON_UNCHECKED,
                                color=theme["accent"] if is_active else theme["subtext"],
                                size=20,
                            ),
                        ],
                        alignment=ft.MainAxisAlignment.SPACE_BETWEEN,
                    ),
                )
            )

        self.page.add(ft.Column([top_bar, ft.Column(style_cards, spacing=8)], spacing=10))
        self.page.update()

    def show_language_screen(self, e=None):
        self._clear_overlays()
        self.current_screen = "languages"
        self.page.controls.clear()
        self.page.scroll = ft.ScrollMode.ADAPTIVE
        theme = self.t()
        top_bar = self._top_screen_header(self.tr("languages_title"), self.show_players_menu)

        lang_entries = []
        for item in AVAILABLE_LANGUAGES:
            code = item["code"]
            if code in TRANSLATIONS:
                lang_entries.append((code, item.get("name", code.upper()), item.get("native", ""), item.get("badge", code.upper())))
        for code in TRANSLATIONS:
            if all(c != code for c, _, _, _ in lang_entries):
                lang_entries.append((code, code.upper(), code.upper(), code.upper()))

        lang_cards = []
        for code, eng_name, native_name, badge in lang_entries:
            is_active = self.lang == code
            sub_txt = native_name if (native_name and native_name != eng_name) else eng_name
            lang_cards.append(
                ft.Container(
                    bgcolor=theme["card"],
                    padding=13,
                    border_radius=14,
                    border=ft.Border.all(1.5 if is_active else 1, theme["accent"] if is_active else theme["key_bg"]),
                    on_click=lambda ev, lc=code: self.set_language(lc, return_to_screen="languages"),
                    content=ft.Row(
                        [
                            ft.Row(
                                [
                                    ft.Container(
                                        width=34,
                                        height=34,
                                        border_radius=9,
                                        bgcolor=theme["key_bg"],
                                        border=ft.Border.all(1, theme["accent"] if is_active else theme["subtext"]),
                                        alignment=ft.Alignment.CENTER,
                                        content=ft.Text(badge, size=11, weight=ft.FontWeight.BOLD, color=theme["accent"]),
                                    ),
                                    ft.Column(
                                        [
                                            ft.Text(eng_name, size=14, weight=ft.FontWeight.BOLD, color=theme["text"]),
                                            ft.Text(sub_txt, size=11, color=theme["subtext"]),
                                        ],
                                        spacing=1,
                                    ),
                                ],
                                spacing=10,
                            ),
                            ft.Icon(
                                ft.Icons.CHECK_CIRCLE if is_active else ft.Icons.RADIO_BUTTON_UNCHECKED,
                                color=theme["accent"] if is_active else theme["subtext"],
                                size=20,
                            ),
                        ],
                        alignment=ft.MainAxisAlignment.SPACE_BETWEEN,
                    ),
                )
            )

        self.page.add(ft.Column([top_bar, ft.Column(lang_cards, spacing=8)], spacing=10))
        self.page.update()

    def show_about_screen(self, e=None, back_callback=None):
        self._clear_overlays()
        self.current_screen = "about"
        self.page.controls.clear()
        self.page.scroll = ft.ScrollMode.ADAPTIVE
        theme = self.t()

        back_fn = back_callback or self.show_players_menu
        top_bar = self._top_screen_header(self.tr("about_title"), back_fn)

        author_ka = "დავით დავლიანიძე"
        author_en = "Davit Davlianidze"
        copyright_line = "© 2026 Davit Davlianidze • დავით დავლიანიძე"

        about_card = ft.Container(
            bgcolor=theme["card"],
            padding=16,
            border_radius=14,
            border=ft.Border.all(1.5, theme["accent"]),
            content=ft.Column(
                [
                    ft.Row(
                        [
                            ft.Container(
                                width=42,
                                height=42,
                                border_radius=11,
                                bgcolor=theme["key_bg"],
                                border=ft.Border.all(1, theme["accent"]),
                                alignment=ft.Alignment.CENTER,
                                content=ft.Icon(ft.Icons.INFO_OUTLINE, color=theme["accent"], size=22),
                            ),
                            ft.Column(
                                [
                                    ft.Text("BlindRooks", size=18, weight=ft.FontWeight.BOLD, color=theme["text"]),
                                    ft.Text(
                                        self.tr("app_tagline"),
                                        size=12,
                                        color=theme["subtext"],
                                    ),
                                ],
                                spacing=2,
                            ),
                        ],
                        spacing=10,
                    ),
                    ft.Divider(color=theme["key_bg"], height=10),
                    ft.Text(
                        self.tr("creator_label"),
                        size=11,
                        weight=ft.FontWeight.BOLD,
                        color=theme["subtext"],
                    ),
                    ft.Text(author_ka, size=15, weight=ft.FontWeight.BOLD, color=theme["text"]),
                    ft.Text(author_en, size=14, weight=ft.FontWeight.BOLD, color=theme["accent"]),
                    ft.Divider(color=theme["key_bg"], height=10),
                    ft.Text(
                        self.tr("copyright_label"),
                        size=11,
                        weight=ft.FontWeight.BOLD,
                        color=theme["subtext"],
                    ),
                    ft.Text(copyright_line, size=12, weight=ft.FontWeight.W_500, color=theme["text"]),
                ],
                spacing=6,
            ),
        )

        self.page.add(ft.Column([top_bar, about_card], spacing=10))
        self.page.update()

    def show_guide_screen(self, e=None):
        self._clear_overlays()
        self.current_screen = "guide"
        self.page.controls.clear()
        self.page.scroll = ft.ScrollMode.ADAPTIVE
        theme = self.t()
        top_bar = self._top_screen_header(self.tr("guide_title"), self.show_players_menu)
        guide_items = (TRANSLATIONS.get(self.lang) or TRANSLATIONS["en"]).get("guide_items") or TRANSLATIONS["en"]["guide_items"]
        rows = [
            ft.Row(
                [
                    ft.Icon(ft.Icons.CHECK_CIRCLE_OUTLINE, color=theme["accent"], size=18),
                    ft.Text(item, size=13, color=theme["text"], expand=True),
                ],
                spacing=8,
                vertical_alignment=ft.CrossAxisAlignment.START,
            )
            for item in guide_items
        ]
        about_btn = ft.OutlinedButton(
            content=ft.Row(
                [
                    ft.Icon(ft.Icons.INFO_OUTLINE, size=17, color=theme["accent"]),
                    ft.Text(
                        self.tr("about_title"),
                        size=12,
                        weight=ft.FontWeight.BOLD,
                        color=theme["accent"],
                    ),
                ],
                alignment=ft.MainAxisAlignment.CENTER,
                spacing=6,
            ),
            on_click=lambda ev: self.show_about_screen(ev, self.show_guide_screen),
        )
        self.page.add(
            ft.Column(
                [
                    top_bar,
                    ft.Container(
                        bgcolor=theme["card"],
                        padding=14,
                        border_radius=14,
                        border=ft.Border.all(1, theme["key_bg"]),
                        content=ft.Column(rows, spacing=10),
                    ),
                    about_btn,
                ],
                spacing=10,
            )
        )
        self.page.update()

    def _themed_switch(self, label_text, value, on_toggle, theme):
        return ft.Switch(
            label=label_text,
            value=value,
            label_text_style=ft.TextStyle(
                color=theme["text"],
                size=13,
                weight=ft.FontWeight.W_500,
            ),
            active_color=theme["accent_text"],
            active_track_color=theme["accent"],
            inactive_thumb_color=theme["subtext"],
            inactive_track_color=theme["key_bg"],
            on_change=on_toggle,
        )

    def show_settings_screen(self, e=None, feedback_msg=""):
        self._clear_overlays()
        self.current_screen = "settings"
        self.page.controls.clear()
        self.page.scroll = ft.ScrollMode.ADAPTIVE
        theme = self.t()
        top_bar = self._top_screen_header(self.tr("settings_title"), self.show_players_menu)

        def _toggle_attr(attr_name, val):
            setattr(self, attr_name, val)
            self.page.update()

        controls = [
            self._themed_switch(
                self.tr("empty_board"),
                self.show_empty_board,
                lambda e: _toggle_attr("show_empty_board", bool(e.control.value)),
                theme,
            ),
            self._themed_switch(
                self.tr("checkers_stones"),
                self.checkers_stones_mode,
                lambda e: _toggle_attr("checkers_stones_mode", bool(e.control.value)),
                theme,
            ),
            self._themed_switch(
                self.tr("sound_fx"),
                self.sound_enabled,
                lambda e: _toggle_attr("sound_enabled", bool(e.control.value)),
                theme,
            ),
            self._themed_switch(
                self.tr("voice_moves"),
                self.voice_enabled,
                lambda e: _toggle_attr("voice_enabled", bool(e.control.value)),
                theme,
            ),
            ft.Divider(color=theme["key_bg"], height=8),
            ft.Button(
                content=ft.Text(self.tr("import_pgn"), color=theme["accent_text"], weight=ft.FontWeight.BOLD),
                bgcolor=theme["accent"],
                on_click=self.trigger_pgn_import,
            ),
            ft.OutlinedButton(
                content=ft.Text(self.tr("reset_progress"), color="#EF4444", weight=ft.FontWeight.BOLD),
                style=ft.ButtonStyle(side=ft.BorderSide(1, "#EF4444")),
                on_click=self.reset_all_progress,
            ),
        ]
        if feedback_msg:
            controls.append(ft.Text(feedback_msg, size=12, color=theme["accent"], weight=ft.FontWeight.BOLD))
        self.page.add(
            ft.Column(
                [
                    top_bar,
                    ft.Container(
                        bgcolor=theme["card"],
                        padding=14,
                        border_radius=14,
                        border=ft.Border.all(1, theme["key_bg"]),
                        content=ft.Column(controls, spacing=10),
                    ),
                ],
                spacing=10,
            )
        )
        self.page.update()

    def trigger_pgn_import(self, e):
        if not HAS_TKINTER or filedialog is None:
            self.show_settings_screen(feedback_msg=self.tr("file_picker_unavailable"))
            return

        def _pick():
            try:
                root = tk.Tk()
                root.withdraw()
                root.attributes("-topmost", True)
                picked = filedialog.askopenfilename(title=self.tr("select_pgn_dialog_title"), filetypes=[("PGN Files", "*.pgn"), ("All Files", "*.*")])
                root.destroy()
            except Exception:
                self.show_settings_screen(feedback_msg=self.tr("file_picker_unavailable"))
                return

            if picked and os.path.exists(picked):
                new_games = self._parse_pgn_file(picked, "custom_")
                if not new_games:
                    self.show_settings_screen(feedback_msg=self.tr("import_empty"))
                    return
                dst_path = os.path.join(self.get_base_dir(), "custom_games.pgn")
                with open(picked, "r", encoding="utf-8", errors="ignore") as src, open(dst_path, "a", encoding="utf-8") as dst:
                    dst.write("\n\n" + src.read().strip() + "\n")
                self.games = self.load_all_pgn_games()
                self.show_settings_screen(feedback_msg=self.tr("import_success", count=len(new_games)))

        threading.Thread(target=_pick, daemon=True).start()

    def reset_all_progress(self, e):
        self.completed_games.clear()
        self.best_streak = 0
        self.daily_streak = 0
        self.mistake_vault.clear()
        self.save_progress()
        self.show_settings_screen(feedback_msg=self.tr("reset_confirm"))