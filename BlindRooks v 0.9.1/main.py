import os
import json
import logging
from datetime import date, timedelta
import chess
import chess.pgn
import flet as ft

from config import (
    RANKS_LIST,
    THEMES,
    PIECE_DATA_URIS,
    CHECKERS_STONE_URIS,
    TRANSLATIONS,
    DIFF_MAP,
)
from engine import SimpleChessEngine, SoundEngine
from openings_mode import OpeningsMixin
from extra_modes import ExtraModesMixin
from puzzles_mode import PuzzlesModeMixin
from players_view import PlayersViewMixin
from bot_mode import BotModeMixin
from coord_trainer import CoordTrainerMixin
from profile_settings import ProfileSettingsMixin
from training_modes import TrainingModesMixin
from ui_design import UIDesignMixin

logging.getLogger("chess.pgn").setLevel(logging.CRITICAL)


class BlindRooksApp(
    OpeningsMixin,
    ExtraModesMixin,
    PuzzlesModeMixin,
    PlayersViewMixin,
    BotModeMixin,
    CoordTrainerMixin,
    ProfileSettingsMixin,
    TrainingModesMixin,
    UIDesignMixin,
):
    def __init__(self, page: ft.Page):
        self.page = page
        self.page.title = "BlindRooks"
        self.page.padding = 10
        try:
            self.page.window.width = 395
            self.page.window.height = 780
            self.page.window.min_width = 340
            self.page.window.min_height = 640
        except Exception:
            pass

        self.lang = "en"
        self.theme_key = "dark"
        self.show_empty_board = True
        self.checkers_stones_mode = False
        self.sound_enabled = True
        self.voice_enabled = True
        self.selected_player = None
        self.play_side = "both"
        self.current_screen = "menu"

        # Famous players & games filter/search state
        self.players_search_query = ""
        self.player_games_search_query = ""
        self.player_diff_filter = "all"
        self.player_opening_filter = "all"

        self.sound_engine = SoundEngine()
        self.bot_engine = SimpleChessEngine()

        self.load_all_state()
        self.sync_daily_streak_on_load()
        self.games = self.load_all_pgn_games()

        # Bot screen state
        self.bot_setup_step = 1
        self.bot_countdown_running = False
        self.bot_countdown_text = None
        self.bot_countdown_box = None
        self.bot_countdown_layer = None
        self.bot_difficulty = "easy"
        self.bot_player_color = chess.WHITE
        self.bot_blind_mode = True
        self.bot_board = chess.Board()
        self.bot_san_history = []
        self.bot_input_buffer = ""
        self.bot_selected_sq = None
        self.bot_status_msg = ""
        self.bot_status_color = "#10B981"
        self.bot_thinking = False
        self.bot_game_over = False
        self.bot_result_title = ""
        self.bot_result_sub = ""
        self.bot_result_color = "#10B981"
        self.bot_show_result_modal = False
        self.bot_last_move = None
        self.bot_anim_token = 0
        self.bot_cells = []
        self.bot_board_built = False
        self.bot_history_col = None
        self.bot_status_text_ctrl = None
        self.bot_input_text_ctrl = None

        # Coordinate trainer state
        self.coord_screen_step = "setup"
        self.coord_task_mode = "find"
        self.coord_game_mode = "1min"
        self.coord_target_sq = chess.E4
        self.coord_score = 0
        self.coord_streak = 0
        self.coord_time_left = 60.0
        self.coord_active = False
        self.coord_countdown_running = False
        self.coord_feedback = ""
        self.coord_feedback_color = "#10B981"
        self.coord_timer_token = 0
        self.coord_timer_label = None
        self.coord_anim_text = None
        self.coord_anim_container = None
        self.coord_anim_layer = None

        # Blind game & study state
        self.current_game_data = None
        self.board = chess.Board()
        self.target_moves = []
        self.move_comments = []
        self.move_index = 0
        self.lives = 3
        self.streak = 0
        self.move_input_buffer = ""
        self.start_time = 0
        self.study_index = 0
        self.study_flipped = False
        self.study_cells = []
        self.study_move_label = None
        self.study_step_label = None
        self.study_comment_text = None
        self.game_move_counter_text = None
        self.game_stats_text = None
        self.game_last_move_text = None
        self.game_status_text = None
        self.game_input_text = None

        self._ensure_tactical_state()
        self._ensure_puzzle_state()
        self._ensure_extra_modes_state()
        self._ensure_openings_state()
        self.page.on_keyboard_event = self.on_physical_keyboard
        self.apply_theme()
        self.show_players_menu()

    def _clear_overlays(self):
        self.page.overlay.clear()

    def get_base_dir(self):
        return os.path.dirname(os.path.abspath(__file__))

    def _parse_smart_san(self, board: chess.Board, raw_text: str):
        cleaned = raw_text.strip()
        if not cleaned:
            raise ValueError("Empty move")
        candidates = [cleaned]
        if cleaned in ("O-O", "0-0", "o-o"):
            candidates.extend(["O-O", "O-O+", "O-O#"])
        elif cleaned in ("O-O-O", "0-0-0", "o-o-o"):
            candidates.extend(["O-O-O", "O-O-O+", "O-O-O#"])
        else:
            no_sym = cleaned.replace("x", "").replace("+", "").replace("#", "")
            if len(no_sym) >= 3 and no_sym[-1] in ("Q", "R", "B", "N") and "=" not in no_sym and no_sym[-2] in "18":
                no_sym = no_sym[:-1] + "=" + no_sym[-1]
            if len(no_sym) >= 2:
                dest_str = no_sym[-2:]
                if "=" in no_sym:
                    dest_str = no_sym.split("=")[0][-2:]
                try:
                    dest_sq = chess.parse_square(dest_str)
                    if board.piece_at(dest_sq) is not None:
                        if "=" in no_sym:
                            base_part, promo_part = no_sym.split("=", 1)
                            candidates.append(f"{base_part[:-2]}x{base_part[-2:]}" if len(base_part) > 2 else f"ex{base_part}")
                            candidates.append((f"{base_part[:-2]}x{base_part[-2:]}" if len(base_part) > 2 else f"ex{base_part}") + "=" + promo_part)
                        elif len(no_sym) == 2:
                            candidates.append(f"ex{no_sym}")
                        else:
                            candidates.append(f"{no_sym[:-2]}x{no_sym[-2:]}")
                except Exception:
                    pass
            candidates.extend([no_sym, no_sym + "+", no_sym + "#"])

        for cand in candidates:
            try:
                mv = board.parse_san(cand)
                if mv in board.legal_moves:
                    return mv
            except Exception:
                continue
        raise ValueError(f"Invalid move: {raw_text}")

    def load_all_state(self):
        default_records = {f"{t}_{m}": 0 for t in ("find", "color") for m in ("1min", "survival", "countdown")}
        default_ranks = {
            "tactics": {"idx": 0, "shield": 1, "demotion_pending": False},
            "blindfold": {"idx": 0, "shield": 1, "demotion_pending": False},
            "endgame": {"idx": 0, "shield": 1, "demotion_pending": False},
            "coordinates": {"idx": 0, "shield": 1, "demotion_pending": False},
        }
        default_weakness = {"tactics": 0, "blindfold": 0, "endgame": 0, "coordinates": 0}
        today_str = date.today().isoformat()
        self.completed_games = set()
        self.best_streak = 0
        self.coord_records = dict(default_records)
        self.daily_streak = 0
        self.last_active_date = ""
        self.streak_freezes = 1
        self.daily_quest = {"date": today_str, "target": 2, "progress": 0, "claimed": False}
        self.category_ranks = json.loads(json.dumps(default_ranks))
        self.peak_rank_idx = 0
        self.medals = set()
        self.weakness = dict(default_weakness)
        self.mistake_vault = []
        self.theme_key = "dark"

        path = os.path.join(self.get_base_dir(), "progress.json")
        if not os.path.exists(path):
            return
        try:
            with open(path, "r", encoding="utf-8") as f:
                data = json.load(f)
            if isinstance(data, list):
                self.completed_games = set(data)
                return
            if isinstance(data, dict):
                saved_lang = data.get("lang")
                if isinstance(saved_lang, str) and saved_lang in TRANSLATIONS:
                    self.lang = saved_lang
                saved_theme = data.get("theme_key")
                if saved_theme in THEMES:
                    self.theme_key = saved_theme
                self.completed_games = set(data.get("completed", []))
                self.best_streak = int(data.get("best_streak", 0))
                saved_recs = data.get("coord_records", {})
                if isinstance(saved_recs, dict):
                    for k, v in saved_recs.items():
                        if k in self.coord_records:
                            self.coord_records[k] = max(0, int(v))
                self.daily_streak = int(data.get("daily_streak", 0))
                self.last_active_date = str(data.get("last_active_date", ""))
                self.streak_freezes = int(data.get("streak_freezes", 1))
                dq = data.get("daily_quest", {})
                if isinstance(dq, dict) and dq.get("date") == today_str:
                    self.daily_quest = {
                        "date": today_str,
                        "target": int(dq.get("target", 2)),
                        "progress": int(dq.get("progress", 0)),
                        "claimed": bool(dq.get("claimed", False)),
                    }
                cr = data.get("category_ranks", {})
                if isinstance(cr, dict):
                    for cat in self.category_ranks:
                        if cat in cr and isinstance(cr[cat], dict):
                            self.category_ranks[cat]["idx"] = max(0, min(len(RANKS_LIST) - 1, int(cr[cat].get("idx", 0))))
                            self.category_ranks[cat]["shield"] = max(0, int(cr[cat].get("shield", 1)))
                            self.category_ranks[cat]["demotion_pending"] = bool(cr[cat].get("demotion_pending", False))
                self.peak_rank_idx = max(0, min(len(RANKS_LIST) - 1, int(data.get("peak_rank_idx", 0))))
                self.medals = set(data.get("medals", []))
                wk = data.get("weakness", {})
                if isinstance(wk, dict):
                    for k in self.weakness:
                        self.weakness[k] = max(0, int(wk.get(k, 0)))
                mv = data.get("mistake_vault", [])
                if isinstance(mv, list):
                    self.mistake_vault = mv[-25:]
        except Exception:
            pass

    def save_progress(self):
        path = os.path.join(self.get_base_dir(), "progress.json")
        try:
            with open(path, "w", encoding="utf-8") as f:
                json.dump(
                    {
                        "lang": self.lang if self.lang in TRANSLATIONS else "en",
                        "theme_key": self.theme_key if self.theme_key in THEMES else "dark",
                        "completed": list(self.completed_games),
                        "best_streak": self.best_streak,
                        "coord_records": self.coord_records,
                        "daily_streak": self.daily_streak,
                        "last_active_date": self.last_active_date,
                        "streak_freezes": self.streak_freezes,
                        "daily_quest": self.daily_quest,
                        "category_ranks": self.category_ranks,
                        "peak_rank_idx": self.peak_rank_idx,
                        "medals": list(self.medals),
                        "weakness": self.weakness,
                        "mistake_vault": self.mistake_vault[-25:],
                    },
                    f,
                    ensure_ascii=False,
                    indent=2,
                )
        except Exception:
            pass

    def sync_daily_streak_on_load(self):
        today = date.today()
        if not self.last_active_date:
            return
        try:
            last_d = date.fromisoformat(self.last_active_date)
        except Exception:
            return
        gap = (today - last_d).days
        if gap <= 1:
            return
        missed_days = gap - 1
        if self.streak_freezes >= missed_days:
            self.streak_freezes -= missed_days
            self.last_active_date = (today - timedelta(days=1)).isoformat()
        else:
            self.daily_streak = 0
            self.streak_freezes = 0
        self.save_progress()

    def record_daily_activity(self, category="tactics", won=None, mistake_fen="", mistake_label="", win=True):
        is_win = won if won is not None else win
        today_str = date.today().isoformat()
        if self.last_active_date != today_str:
            self.daily_streak = max(1, self.daily_streak + 1)
            self.last_active_date = today_str
        if self.daily_quest.get("date") != today_str:
            self.daily_quest = {"date": today_str, "target": 2, "progress": 0, "claimed": False}
        if not self.daily_quest.get("claimed"):
            self.daily_quest["progress"] = min(self.daily_quest["target"], self.daily_quest["progress"] + 1)
        if is_win:
            self.update_category_rank(category, win=True)
        else:
            self.weakness[category] = self.weakness.get(category, 0) + 1
            if mistake_fen:
                self.mistake_vault.append({"fen": mistake_fen, "category": category, "label": mistake_label or category})
                self.mistake_vault = self.mistake_vault[-25:]
            self.update_category_rank(category, win=False)
        self.refresh_medals_and_peak()
        self.save_progress()

    def update_category_rank(self, category: str, win: bool):
        st = self.category_ranks.setdefault(category, {"idx": 0, "shield": 1, "demotion_pending": False})
        if win:
            if st["demotion_pending"]:
                st["demotion_pending"] = False
            else:
                st["idx"] = min(len(RANKS_LIST) - 1, st["idx"] + 1)
        else:
            if st["idx"] <= 0:
                st["demotion_pending"] = False
                return
            if st["shield"] > 0:
                st["shield"] -= 1
            elif not st["demotion_pending"]:
                st["demotion_pending"] = True
            else:
                st["demotion_pending"] = False
                st["idx"] = max(0, st["idx"] - 1)

    def get_overall_rank_index(self) -> int:
        if not self.category_ranks:
            return 0
        return int(round(sum(v["idx"] for v in self.category_ranks.values()) / len(self.category_ranks)))

    def refresh_medals_and_peak(self):
        curr_overall = self.get_overall_rank_index()
        if curr_overall > self.peak_rank_idx:
            self.peak_rank_idx = curr_overall
        if self.daily_streak >= 3:
            self.medals.add("3-Day Flame")
        if self.daily_streak >= 7:
            self.medals.add("Weekly Iron")
        if len(self.completed_games) >= 1:
            self.medals.add("First Legend")
        if any(v["idx"] >= 4 for v in self.category_ranks.values()):
            self.medals.add("Tactician Badge")
        if self.peak_rank_idx >= 6:
            self.medals.add("Blindfold Ace")

    def claim_daily_quest_reward(self, e=None):
        if self.daily_quest.get("progress", 0) >= self.daily_quest.get("target", 2) and not self.daily_quest.get("claimed"):
            self.daily_quest["claimed"] = True
            for cat in self.category_ranks:
                self.category_ranks[cat]["shield"] += 1
            self.save_progress()
            self.show_players_menu()

    def watch_ad_for_streak_freeze(self, e=None):
        self.streak_freezes += 1
        self.save_progress()
        self.show_players_menu()

    def _parse_pgn_file(self, pgn_path, prefix=""):
        games_list = []
        if not os.path.exists(pgn_path):
            return games_list
        with open(pgn_path, "r", encoding="utf-8", errors="ignore") as f:
            idx = 0
            while True:
                game = chess.pgn.read_game(f)
                if game is None:
                    break
                headers = game.headers
                moves, comments = [], []
                node = game
                while node.variations:
                    next_node = node.variation(0)
                    moves.append(next_node.move)
                    comments.append(next_node.comment or "")
                    node = next_node
                if not moves:
                    continue
                player_name = headers.get("Player") or headers.get("White", "Custom Games")
                games_list.append({
                    "id": f"{prefix}{player_name}_{headers.get('Event', idx)}_{idx}",
                    "event": headers.get("Event", f"Game #{idx + 1}"),
                    "player": player_name,
                    "opening": headers.get("Opening", "General"),
                    "diff_key": DIFF_MAP.get(headers.get("Difficulty", "Medium"), "diff_medium"),
                    "white": headers.get("White", "?"),
                    "black": headers.get("Black", "?"),
                    "moves": moves,
                    "comments": comments,
                })
                idx += 1
        return games_list

    def load_all_pgn_games(self):
        base = self.get_base_dir()
        return self._parse_pgn_file(os.path.join(base, "games.pgn"), "") + self._parse_pgn_file(
            os.path.join(base, "custom_games.pgn"), "custom_"
        )

    def t(self):
        if self.theme_key not in THEMES:
            self.theme_key = "dark"
        return THEMES[self.theme_key]

    def tr(self, key, **kwargs):
        lang_dict = TRANSLATIONS.get(self.lang) or TRANSLATIONS["en"]
        text = lang_dict.get(key, TRANSLATIONS["en"].get(key, key))
        return text.format(**kwargs) if kwargs else text

    def get_piece_uri(self, piece: chess.Piece):
        if self.checkers_stones_mode:
            return CHECKERS_STONE_URIS[piece.color == chess.WHITE]
        return PIECE_DATA_URIS[(piece.piece_type, piece.color == chess.WHITE)]

    def play_move_audio(self, san, speak=False):
        if self.sound_enabled:
            if "+" in san or "#" in san:
                self.sound_engine.play_fx("check")
            elif "x" in san:
                self.sound_engine.play_fx("capture")
            else:
                self.sound_engine.play_fx("move")
        if speak and self.voice_enabled:
            self.sound_engine.speak_san(san)

    def get_localized_comment(self, raw_comment, force_lang=None):
        if not raw_comment:
            return ""
        target_lang = force_lang if force_lang else self.lang
        text = raw_comment.strip()
        if "|" in text and ("EN:" in text or "KA:" in text or "FR:" in text):
            parts = {}
            for p in text.split("|"):
                pc = p.strip()
                if len(pc) >= 3 and pc[2] == ":" and pc[:2].isalpha():
                    parts[pc[:2].lower()] = pc[3:].strip()
            if target_lang in parts and parts[target_lang]:
                return parts[target_lang]
            return parts.get("en") or text
        return text

    def apply_theme(self):
        self.page.bgcolor = self.t()["bg"]

    # =========================================================================
    # DRAWER MENU (მარცხენა ზედა გამოსაშლელი მაღალი ბარათი)
    # =========================================================================

    def _drawer_menu_items(self):
        """
        ერთიანი სია მომავალში ახალი პუნქტების მარტივად დასამატებლად.
        თითოეული ჩანაწერი: (icon, label, subtitle, action_fn)
        """
        return [
            (
                ft.Icons.PERSON_OUTLINE,
                self.tr("profile_title"),
                self.tr("drawer_profile_sub"),
                self.show_profile_screen,
            ),
            (
                ft.Icons.PALETTE_OUTLINED,
                self.tr("style_title"),
                self.tr("drawer_style_sub"),
                self.show_style_screen,
            ),
            (
                ft.Icons.LANGUAGE,
                self.tr("languages_title"),
                self.tr("drawer_lang_sub"),
                self.show_language_screen,
            ),
            (
                ft.Icons.SETTINGS_OUTLINED,
                self.tr("settings_title"),
                self.tr("drawer_settings_sub"),
                self.show_settings_screen,
            ),
            (
                ft.Icons.INFO_OUTLINE,
                self.tr("about_title"),
                self.tr("drawer_about_sub"),
                lambda e=None: self.show_about_screen(e, self.show_players_menu),
            ),
        ]

    def _close_drawer_menu(self, e=None):
        self._clear_overlays()
        self.page.update()

    def _open_top_drawer_menu(self, e=None):
        self._clear_overlays()
        theme = self.t()

        def _make_item_row(icon, title, subtitle, callback):
            def _on_select(ev):
                self._clear_overlays()
                callback(ev)

            return ft.Container(
                bgcolor=theme["key_bg"],
                border_radius=11,
                padding=ft.Padding.symmetric(horizontal=12, vertical=10),
                on_click=_on_select,
                content=ft.Row(
                    [
                        ft.Icon(icon, color=theme["accent"], size=20),
                        ft.Column(
                            [
                                ft.Text(title, size=13, weight=ft.FontWeight.BOLD, color=theme["text"]),
                                ft.Text(subtitle, size=10.5, color=theme["subtext"]),
                            ],
                            spacing=1,
                            expand=True,
                        ),
                        ft.Icon(ft.Icons.CHEVRON_RIGHT, color=theme["subtext"], size=18),
                    ],
                    spacing=10,
                ),
            )

        item_rows = [
            _make_item_row(ic, lbl, sub, fn)
            for ic, lbl, sub, fn in self._drawer_menu_items()
        ]

        tall_card = ft.Container(
            width=265,
            bgcolor=theme["card"],
            border=ft.Border.all(1.5, theme["accent"]),
            border_radius=16,
            padding=14,
            margin=ft.Margin.only(left=10, top=48, bottom=18),
            on_click=lambda e: None,
            content=ft.Column(
                [
                    ft.Row(
                        [
                            ft.Row(
                                [
                                    ft.Icon(ft.Icons.MENU_OPEN, color=theme["accent"], size=20),
                                    ft.Text(
                                        self.tr("menu_label"),
                                        size=15,
                                        weight=ft.FontWeight.BOLD,
                                        color=theme["text"],
                                    ),
                                ],
                                spacing=8,
                            ),
                            ft.IconButton(
                                icon=ft.Icons.CLOSE,
                                icon_color=theme["subtext"],
                                icon_size=18,
                                on_click=self._close_drawer_menu,
                            ),
                        ],
                        alignment=ft.MainAxisAlignment.SPACE_BETWEEN,
                    ),
                    ft.Divider(color=theme["key_bg"], height=8),
                    ft.Column(item_rows, spacing=8, scroll=ft.ScrollMode.AUTO, expand=True),
                ],
                spacing=6,
                expand=True,
            ),
        )

        backdrop = ft.GestureDetector(
            on_tap=self._close_drawer_menu,
            content=ft.Container(
                expand=True,
                bgcolor="#66000000",
                alignment=ft.Alignment.TOP_LEFT,
                content=tall_card,
            ),
        )

        self.page.overlay.append(backdrop)
        self.page.update()

    def show_players_menu(self, e=None):
        self._clear_overlays()
        self.coord_timer_token += 1
        self.bot_anim_token += 1
        self.puzzle_token += 1
        self.c960_token += 1
        self.coord_active = False
        self.coord_countdown_running = False
        self.bot_countdown_running = False
        self.bot_thinking = False
        self.bot_board_built = False
        self.current_screen = "menu"
        self.page.controls.clear()
        self.page.scroll = ft.ScrollMode.ADAPTIVE
        theme = self.t()

        streak_badge = ft.Container(
            bgcolor="#EF4444",
            border_radius=10,
            padding=ft.Padding.symmetric(horizontal=8, vertical=4),
            on_click=self.show_profile_screen,
            content=ft.Row(
                [
                    ft.Icon(ft.Icons.LOCAL_FIRE_DEPARTMENT, color="#FFFFFF", size=15),
                    ft.Text(
                        str(self.daily_streak),
                        size=12,
                        weight=ft.FontWeight.BOLD,
                        color="#FFFFFF",
                    ),
                ],
                spacing=3,
                tight=True,
            ),
        )

        header = ft.Container(
            padding=ft.Padding.symmetric(horizontal=2, vertical=4),
            content=ft.Row(
                [
                    ft.Row(
                        [
                            ft.IconButton(
                                icon=ft.Icons.MENU,
                                icon_color=theme["text"],
                                icon_size=22,
                                on_click=self._open_top_drawer_menu,
                            ),
                            ft.Text("BlindRooks", size=19, weight=ft.FontWeight.BOLD, color=theme["text"]),
                        ],
                        spacing=4,
                    ),
                    streak_badge,
                ],
                alignment=ft.MainAxisAlignment.SPACE_BETWEEN,
            ),
        )

        total_games = len(self.games)
        done_games = sum(1 for g in self.games if g["id"] in self.completed_games)
        ratio = (done_games / total_games) if total_games > 0 else 0.0
        overall_rank_name = RANKS_LIST[self.get_overall_rank_index()]

        stats_card = ft.Container(
            bgcolor=theme["card"],
            padding=13,
            border_radius=14,
            border=ft.Border.all(1, theme["key_bg"]),
            on_click=self.show_profile_screen,
            content=ft.Column(
                [
                    ft.Row(
                        [
                            ft.Text(f"{self.tr('overall_progress')}: {done_games}/{total_games}", size=12, weight=ft.FontWeight.BOLD, color=theme["text"]),
                            ft.Container(
                                bgcolor=theme["key_bg"],
                                border_radius=8,
                                padding=ft.Padding.symmetric(horizontal=8, vertical=3),
                                content=ft.Text(f"🏆 {overall_rank_name}", size=11, weight=ft.FontWeight.BOLD, color=theme["accent"]),
                            ),
                        ],
                        alignment=ft.MainAxisAlignment.SPACE_BETWEEN,
                    ),
                    ft.ProgressBar(value=ratio, color=theme["accent"], bgcolor=theme["key_bg"], height=6, border_radius=6),
                    ft.Text(self.tr("best_streak", streak=self.best_streak), size=11, color=theme["subtext"]),
                ],
                spacing=7,
            ),
        )

        players_count = len(set(g["player"] for g in self.games))
        modes_col = ft.Column(
            [
                self._menu_hub_card(
                    ft.Icons.MILITARY_TECH,
                    self.tr("famous_players_hub"),
                    self.tr("famous_players_sub", players=players_count, done=done_games, total=total_games),
                    self.show_famous_players_screen,
                    featured=True,
                ),
                self._menu_hub_card(
                    ft.Icons.MENU_BOOK,
                    self.tr("openings_hub"),
                    self.tr("openings_sub"),
                    self.show_openings_screen,
                ),
                self._menu_hub_card(
                    ft.Icons.EXTENSION,
                    self.tr("puzzles_hub"),
                    self.tr("puzzles_sub"),
                    self.show_puzzles_screen,
                ),
                self._menu_hub_card(
                    ft.Icons.SMART_TOY,
                    self.tr("vs_computer_hub"),
                    self.tr("vs_computer_sub"),
                    self.show_bot_game_screen,
                ),
                self._menu_hub_card(
                    ft.Icons.GRID_ON,
                    self.tr("coord_trainer_hub"),
                    self.tr("coord_trainer_sub"),
                    self.show_coord_trainer_screen,
                ),
                self._menu_hub_card(
                    ft.Icons.CASINO,
                    self.tr("new_modes_hub"),
                    self.tr("new_modes_sub"),
                    self.show_new_modes_hub_screen,
                ),
            ],
            spacing=8,
        )

        self.page.add(ft.Column([header, stats_card, modes_col], spacing=10))
        self.page.update()

    def set_language(self, lang_code: str, return_to_screen: str = "menu"):
        if lang_code in TRANSLATIONS:
            self.lang = lang_code
            self.save_progress()
        if return_to_screen == "languages" and hasattr(self, "show_language_screen"):
            self.show_language_screen()
        else:
            self.show_players_menu()

    def toggle_language(self, e=None):
        codes = list(TRANSLATIONS.keys())
        if not codes:
            return
        idx = codes.index(self.lang) if self.lang in codes else 0
        self.set_language(codes[(idx + 1) % len(codes)], return_to_screen="menu")

    def set_theme_key(self, new_theme: str, return_to_screen: str = "menu"):
        if new_theme in THEMES:
            self.theme_key = new_theme
            self.apply_theme()
            self.save_progress()
        if return_to_screen == "style" and hasattr(self, "show_style_screen"):
            self.show_style_screen()
        else:
            self.show_players_menu()

    def toggle_theme(self, e=None):
        order = ["dark", "wood", "light"]
        cur = self.theme_key if self.theme_key in order else "dark"
        self.set_theme_key(order[(order.index(cur) + 1) % len(order)], return_to_screen="menu")

    def _extract_keyboard_char(self, e: ft.KeyboardEvent) -> str | None:
        raw_char = getattr(e, "char", None)
        if isinstance(raw_char, str) and len(raw_char) == 1 and raw_char in "nbrqkNBRQKa-h1-8O-":
            return raw_char.upper() if raw_char in "nbrqko" else raw_char
        if e.key and len(e.key) == 1 and e.key in "nbrqkNBRQKa-h1-8O-":
            return e.key.upper() if e.key in "nbrqko" else e.key
        return None

    def on_physical_keyboard(self, e: ft.KeyboardEvent):
        if self.current_screen == "study":
            if e.key == "Arrow Right":
                self.set_study_step(self.study_index + 1)
            elif e.key == "Arrow Left":
                self.set_study_step(self.study_index - 1)
            return

        ch = self._extract_keyboard_char(e)

        if self.current_screen == "puzzles":
            if e.key == "Enter":
                self._submit_puzzle_move(None)
            elif e.key == "Backspace":
                self._on_puzzle_backspace(None)
            elif ch:
                self._on_puzzle_key_press(ch)
            return
        if self.current_screen == "c960_mode":
            if e.key == "Enter":
                self._submit_c960_move(None)
            elif e.key == "Backspace":
                self._on_c960_backspace(None)
            elif ch:
                self._on_c960_key_press(ch)
            return
        if self.current_screen == "bot_game":
            if e.key == "Enter":
                self._submit_bot_text_move(None)
            elif e.key == "Backspace":
                self._on_bot_backspace(None)
            elif ch:
                self._on_bot_key_press(ch)
            return
        if self.current_screen == "game":
            if e.key == "Enter":
                self.submit_move(None)
            elif e.key == "Backspace":
                self.on_backspace(None)
            elif ch:
                self.on_key_press(ch)


def main(page: ft.Page):
    BlindRooksApp(page)


ft.run(main)