import asyncio
import random
import chess
import flet as ft
from engine import ELO_LEVELS


class BotModeMixin:
    def _ensure_bot_unified_style(self):
        if not hasattr(self, "unified_play_style"):
            if getattr(self, "checkers_stones_mode", False):
                self.unified_play_style = "stones"
            elif getattr(self, "bot_blind_mode", True):
                self.unified_play_style = "blind"
            else:
                self.unified_play_style = "visible"
        if not hasattr(self, "bot_elo") or self.bot_elo not in ELO_LEVELS:
            self.bot_elo = 1000

    def set_unified_play_style(self, style_key: str):
        self.unified_play_style = style_key
        if style_key == "blind":
            self.bot_blind_mode = True
            self.checkers_stones_mode = False
            self.show_empty_board = True
        elif style_key == "stones":
            self.bot_blind_mode = False
            self.checkers_stones_mode = True
            self.show_empty_board = True
        else:
            self.bot_blind_mode = False
            self.checkers_stones_mode = False
            self.show_empty_board = True

    def _elo_title_label(self, elo: int) -> str:
        if elo <= 400:
            tier = self.tr("elo_tier_beginner")
        elif elo <= 1000:
            tier = self.tr("elo_tier_casual")
        elif elo <= 1600:
            tier = self.tr("elo_tier_club")
        elif elo <= 2200:
            tier = self.tr("elo_tier_master")
        elif elo <= 2800:
            tier = self.tr("elo_tier_grandmaster")
        else:
            tier = self.tr("elo_tier_max")
        return f"{elo} Elo • {tier}"

    def show_bot_game_screen(self, e=None):
        self._clear_overlays()
        self._ensure_bot_unified_style()
        self.bot_anim_token += 1
        self.bot_countdown_running = False
        self.bot_thinking = False
        self.bot_board_built = False
        self._bot_ui_key = None
        self.current_screen = "bot_setup"
        self.page.controls.clear()
        self.page.scroll = ft.ScrollMode.ADAPTIVE
        theme = self.t()

        top_bar = self._top_screen_header(
            self.tr("vs_computer_hub"),
            self.show_players_menu,
        )

        sf_ready = self.bot_engine.is_stockfish_available()
        engine_badge = ft.Container(
            bgcolor=theme["key_bg"],
            border=ft.Border.all(1, "#10B981" if sf_ready else "#F59E0B"),
            border_radius=8,
            padding=ft.Padding.symmetric(horizontal=10, vertical=5),
            content=ft.Row(
                [
                    ft.Icon(
                        ft.Icons.BOLT if sf_ready else ft.Icons.MEMORY,
                        size=15,
                        color="#10B981" if sf_ready else "#F59E0B",
                    ),
                    ft.Text(
                        self.tr("stockfish_active") if sf_ready else self.tr("builtin_engine_hint"),
                        size=11,
                        weight=ft.FontWeight.BOLD,
                        color="#10B981" if sf_ready else "#F59E0B",
                    ),
                ],
                spacing=6,
            ),
        )

        idx = ELO_LEVELS.index(self.bot_elo)
        can_dec = idx > 0
        can_inc = idx < len(ELO_LEVELS) - 1

        elo_selector = ft.Row(
            [
                ft.Container(
                    width=54,
                    height=44,
                    bgcolor=theme["accent"] if can_dec else theme["key_bg"],
                    border_radius=10,
                    alignment=ft.Alignment.CENTER,
                    on_click=(lambda e: self._step_bot_elo(-1)) if can_dec else None,
                    content=ft.Text(
                        "-200",
                        size=12,
                        weight=ft.FontWeight.BOLD,
                        color=theme["accent_text"] if can_dec else theme["subtext"],
                    ),
                ),
                ft.Container(
                    expand=True,
                    height=44,
                    bgcolor=theme["key_bg"],
                    border=ft.Border.all(1.5, theme["accent"]),
                    border_radius=10,
                    alignment=ft.Alignment.CENTER,
                    content=ft.Text(
                        self._elo_title_label(self.bot_elo),
                        size=13,
                        weight=ft.FontWeight.BOLD,
                        color=theme["text"],
                    ),
                ),
                ft.Container(
                    width=54,
                    height=44,
                    bgcolor=theme["accent"] if can_inc else theme["key_bg"],
                    border_radius=10,
                    alignment=ft.Alignment.CENTER,
                    on_click=(lambda e: self._step_bot_elo(1)) if can_inc else None,
                    content=ft.Text(
                        "+200",
                        size=12,
                        weight=ft.FontWeight.BOLD,
                        color=theme["accent_text"] if can_inc else theme["subtext"],
                    ),
                ),
            ],
            spacing=8,
        )

        quick_elos = [200, 800, 1400, 2000, 2600, 3200]
        quick_row = ft.Row(
            [
                ft.Container(
                    expand=True,
                    height=30,
                    bgcolor=theme["accent"] if self.bot_elo == qe else theme["key_bg"],
                    border_radius=7,
                    alignment=ft.Alignment.CENTER,
                    on_click=lambda e, v=qe: self._set_bot_elo(v),
                    content=ft.Text(
                        str(qe),
                        size=11,
                        weight=ft.FontWeight.BOLD,
                        color=theme["accent_text"] if self.bot_elo == qe else theme["subtext"],
                    ),
                )
                for qe in quick_elos
            ],
            spacing=5,
        )

        color_options = [
            (chess.WHITE, self.tr("white")),
            (chess.BLACK, self.tr("black")),
            (None, self.tr("random_color")),
        ]
        if not hasattr(self, "bot_color_choice"):
            self.bot_color_choice = chess.WHITE

        color_btns = []
        for val, lbl in color_options:
            sel = self.bot_color_choice == val
            color_btns.append(
                ft.Container(
                    expand=True,
                    height=40,
                    bgcolor=theme["accent"] if sel else theme["key_bg"],
                    border_radius=10,
                    alignment=ft.Alignment.CENTER,
                    on_click=lambda e, v=val: self._select_bot_color(v),
                    content=ft.Text(
                        lbl,
                        size=12,
                        weight=ft.FontWeight.BOLD,
                        color=theme["accent_text"] if sel else theme["text"],
                    ),
                )
            )

        style_options = [
            ("blind", self.tr("style_blindfold")),
            ("stones", self.tr("style_stones")),
            ("visible", self.tr("style_pieces")),
        ]
        style_btns = []
        for val, lbl in style_options:
            sel = self.unified_play_style == val
            style_btns.append(
                ft.Container(
                    expand=True,
                    height=40,
                    bgcolor=theme["accent"] if sel else theme["key_bg"],
                    border_radius=10,
                    alignment=ft.Alignment.CENTER,
                    on_click=lambda e, v=val: self._select_bot_style(v),
                    content=ft.Text(
                        lbl,
                        size=12,
                        weight=ft.FontWeight.BOLD,
                        color=theme["accent_text"] if sel else theme["text"],
                    ),
                )
            )

        setup_card = ft.Container(
            bgcolor=theme["card"],
            border=ft.Border.all(1, theme["key_bg"]),
            border_radius=14,
            padding=14,
            content=ft.Column(
                [
                    engine_badge,
                    ft.Text(
                        self.tr("bot_rating_label"),
                        size=13,
                        weight=ft.FontWeight.BOLD,
                        color=theme["accent"],
                    ),
                    elo_selector,
                    quick_row,
                    ft.Text(
                        self.tr("bot_play_as_label"),
                        size=13,
                        weight=ft.FontWeight.BOLD,
                        color=theme["accent"],
                    ),
                    ft.Row(color_btns, spacing=8),
                    ft.Text(
                        self.tr("bot_game_style_label"),
                        size=13,
                        weight=ft.FontWeight.BOLD,
                        color=theme["accent"],
                    ),
                    ft.Row(style_btns, spacing=8),
                    ft.Container(height=4),
                    ft.Button(
                        height=46,
                        bgcolor=theme["accent"],
                        content=ft.Text(
                            self.tr("start_match_btn"),
                            size=14,
                            weight=ft.FontWeight.BOLD,
                            color=theme["accent_text"],
                        ),
                        on_click=self._start_bot_match,
                    ),
                ],
                spacing=9,
            ),
        )

        self.page.add(ft.Column([top_bar, setup_card], spacing=10))
        self.page.update()

    def _step_bot_elo(self, delta: int):
        self._ensure_bot_unified_style()
        idx = ELO_LEVELS.index(self.bot_elo)
        new_idx = max(0, min(len(ELO_LEVELS) - 1, idx + delta))
        self.bot_elo = ELO_LEVELS[new_idx]
        self.show_bot_game_screen()

    def _set_bot_elo(self, val: int):
        if val in ELO_LEVELS:
            self.bot_elo = val
            self.show_bot_game_screen()

    def _select_bot_color(self, val):
        self.bot_color_choice = val
        self.show_bot_game_screen()

    def _select_bot_style(self, val):
        self.set_unified_play_style(val)
        self.show_bot_game_screen()

    def _start_bot_match(self, e=None):
        self._ensure_bot_unified_style()
        self.set_unified_play_style(self.unified_play_style)
        self.bot_anim_token += 1

        if getattr(self, "bot_color_choice", chess.WHITE) is None:
            self.bot_player_color = random.choice([chess.WHITE, chess.BLACK])
        else:
            self.bot_player_color = self.bot_color_choice

        self.bot_board = chess.Board()
        self.bot_san_history = []
        self.bot_input_buffer = ""
        self.bot_selected_sq = None
        self.bot_status_msg = ""
        self.bot_game_over = False
        self.bot_show_result_modal = False
        self.bot_last_move = None
        self.bot_thinking = False
        self.bot_board_built = False
        self._bot_ui_key = None
        self.current_screen = "bot_game"

        if self.bot_player_color == chess.BLACK:
            self._trigger_bot_reply()
        else:
            self.render_bot_game_screen()

    def _update_bot_input_only(self):
        theme = self.t()
        if getattr(self, "bot_input_text_ctrl", None) is not None:
            self.bot_input_text_ctrl.value = (
                self.bot_input_buffer if self.bot_input_buffer else self.tr("select_move")
            )
            self.bot_input_text_ctrl.color = theme["text"] if self.bot_input_buffer else theme["subtext"]
        self.page.update()

    def _refresh_bot_board_squares(self):
        theme = self.t()
        hl = {self.bot_last_move.from_square, self.bot_last_move.to_square} if self.bot_last_move else set()
        for r in range(8):
            for f in range(8):
                sq = chess.square(f, r)
                sq_refs = self._bot_sq_map.get(sq) if hasattr(self, "_bot_sq_map") else None
                if not sq_refs:
                    continue
                cell_box, piece_img = sq_refs
                is_light = (r + 1 + f) % 2 == 1
                if self.unified_play_style == "blind":
                    bg = theme["board_light"] if is_light else theme["board_dark"]
                else:
                    bg = (
                        theme["highlight_sq"]
                        if (sq in hl and "highlight_sq" in theme)
                        else (theme["board_light"] if is_light else theme["board_dark"])
                    )
                if self.bot_selected_sq == sq:
                    bg = theme["accent"]
                cell_box.bgcolor = bg

                piece = self.bot_board.piece_at(sq)
                if self.unified_play_style != "blind" and piece is not None:
                    new_uri = self.get_piece_uri(piece)
                    if piece_img.src != new_uri:
                        piece_img.src = new_uri
                    piece_img.visible = True
                else:
                    piece_img.visible = False

    def _refresh_bot_dynamic_state(self):
        theme = self.t()
        last_txt = self.tr("your_turn_short")
        if self.bot_san_history:
            last_txt = self.tr("last_move_label", move=self.bot_san_history[-1])
        if getattr(self, "_bot_last_move_ctrl", None) is not None:
            self._bot_last_move_ctrl.value = last_txt
        if getattr(self, "_bot_thinking_ctrl", None) is not None:
            self._bot_thinking_ctrl.value = self.tr("thinking_short") if self.bot_thinking else ""
        if getattr(self, "_bot_status_ctrl", None) is not None:
            self._bot_status_ctrl.value = self.bot_status_msg
            self._bot_status_ctrl.color = self.bot_status_color
            self._bot_status_ctrl.visible = bool(self.bot_status_msg)
        if getattr(self, "bot_input_text_ctrl", None) is not None:
            self.bot_input_text_ctrl.value = (
                self.bot_input_buffer if self.bot_input_buffer else self.tr("select_move")
            )
            self.bot_input_text_ctrl.color = theme["text"] if self.bot_input_buffer else theme["subtext"]
        if getattr(self, "_bot_result_box", None) is not None:
            self._bot_result_box.visible = bool(self.bot_show_result_modal)
            if self.bot_show_result_modal:
                self._bot_result_box.border = ft.Border.all(2, self.bot_result_color)
                if getattr(self, "_bot_result_title_ctrl", None) is not None:
                    self._bot_result_title_ctrl.value = self.bot_result_title
                    self._bot_result_title_ctrl.color = self.bot_result_color
                if getattr(self, "_bot_result_sub_ctrl", None) is not None:
                    self._bot_result_sub_ctrl.value = self.bot_result_sub

        self._refresh_bot_board_squares()
        self.page.update()

    def render_bot_game_screen(self):
        self._ensure_bot_unified_style()
        desired_key = (
            self.unified_play_style,
            self.bot_player_color,
            self.bot_elo,
            self.theme_key,
            self.lang,
        )
        if (
            self.current_screen == "bot_game"
            and getattr(self, "bot_board_built", False)
            and getattr(self, "_bot_ui_key", None) == desired_key
            and len(self.page.controls) > 0
        ):
            self._refresh_bot_dynamic_state()
            return

        self._clear_overlays()
        self.page.controls.clear()
        self.page.scroll = ft.ScrollMode.ADAPTIVE
        theme = self.t()

        style_badge_map = {
            "blind": self.tr("style_blindfold"),
            "stones": self.tr("style_stones"),
            "visible": self.tr("style_pieces"),
        }

        def _cycle_style_in_game(ev):
            order = ["blind", "stones", "visible"]
            nxt = order[(order.index(self.unified_play_style) + 1) % len(order)]
            self.set_unified_play_style(nxt)
            self.render_bot_game_screen()

        style_chip = ft.Container(
            bgcolor=theme["card"],
            border=ft.Border.all(1, theme["accent"]),
            border_radius=8,
            padding=ft.Padding.symmetric(horizontal=8, vertical=4),
            on_click=_cycle_style_in_game,
            content=ft.Text(
                style_badge_map.get(self.unified_play_style, self.tr("style_blindfold")),
                size=11,
                weight=ft.FontWeight.BOLD,
                color=theme["accent"],
            ),
        )

        top_bar = self._top_screen_header(
            self.tr("bot_header_elo", elo=self.bot_elo),
            self.show_bot_game_screen,
            style_chip,
        )

        last_txt = self.tr("your_turn_short")
        if self.bot_san_history:
            last_txt = self.tr("last_move_label", move=self.bot_san_history[-1])

        self._bot_last_move_ctrl = ft.Text(last_txt, size=14, weight=ft.FontWeight.BOLD, color=theme["text"])
        self._bot_thinking_ctrl = ft.Text(
            self.tr("thinking_short") if self.bot_thinking else "",
            size=12,
            color=theme["accent"],
        )
        self._bot_status_ctrl = ft.Text(
            self.bot_status_msg,
            size=12,
            color=self.bot_status_color,
            visible=bool(self.bot_status_msg),
        )

        status_card = ft.Container(
            bgcolor=theme["card"],
            border=ft.Border.all(1, theme["key_bg"]),
            border_radius=12,
            padding=10,
            content=ft.Column(
                [
                    ft.Row(
                        [self._bot_last_move_ctrl, self._bot_thinking_ctrl],
                        alignment=ft.MainAxisAlignment.SPACE_BETWEEN,
                    ),
                    self._bot_status_ctrl,
                ],
                spacing=4,
            ),
        )

        ranks_iter = range(8, 0, -1) if self.bot_player_color == chess.WHITE else range(1, 9)
        files_iter = range(8) if self.bot_player_color == chess.WHITE else range(7, -1, -1)
        hl = {self.bot_last_move.from_square, self.bot_last_move.to_square} if self.bot_last_move else set()

        self._bot_sq_map = {}
        board_rows = []
        for r in ranks_iter:
            cells = []
            for f in files_iter:
                sq = chess.square(f, r - 1)
                is_light = (r + f) % 2 == 1
                piece = self.bot_board.piece_at(sq)

                if self.unified_play_style == "blind":
                    bg = theme["board_light"] if is_light else theme["board_dark"]
                else:
                    bg = (
                        theme["highlight_sq"]
                        if (sq in hl and "highlight_sq" in theme)
                        else (theme["board_light"] if is_light else theme["board_dark"])
                    )

                if self.bot_selected_sq == sq:
                    bg = theme["accent"]

                initial_uri = self.get_piece_uri(piece) if piece is not None else self.get_piece_uri(chess.Piece(chess.PAWN, chess.WHITE))
                piece_img = ft.Image(
                    src=initial_uri,
                    width=28,
                    height=28,
                    gapless_playback=True,
                    visible=(self.unified_play_style != "blind" and piece is not None),
                )
                cell_box = ft.Container(
                    width=34,
                    height=34,
                    bgcolor=bg,
                    alignment=ft.Alignment.CENTER,
                    on_click=lambda e, s=sq: self._on_bot_square_click(s),
                    content=piece_img,
                )
                self._bot_sq_map[sq] = (cell_box, piece_img)
                cells.append(cell_box)
            board_rows.append(ft.Row(cells, spacing=0, alignment=ft.MainAxisAlignment.CENTER))

        board_widget = ft.Row(
            [
                ft.Container(
                    padding=5,
                    bgcolor=theme["card"],
                    border=ft.Border.all(2, theme["accent"]),
                    border_radius=12,
                    content=ft.Column(board_rows, spacing=0),
                )
            ],
            alignment=ft.MainAxisAlignment.CENTER,
        )

        self._bot_result_title_ctrl = ft.Text(
            self.bot_result_title,
            size=16,
            weight=ft.FontWeight.BOLD,
            color=self.bot_result_color,
        )
        self._bot_result_sub_ctrl = ft.Text(
            self.bot_result_sub,
            size=12,
            color=theme["text"],
        )
        self._bot_result_box = ft.Container(
            visible=bool(self.bot_show_result_modal),
            bgcolor=theme["card"],
            border=ft.Border.all(2, self.bot_result_color),
            border_radius=12,
            padding=12,
            content=ft.Column(
                [
                    self._bot_result_title_ctrl,
                    self._bot_result_sub_ctrl,
                    ft.Button(
                        bgcolor=theme["accent"],
                        content=ft.Text(
                            self.tr("play_again_btn"),
                            color=theme["accent_text"],
                            weight=ft.FontWeight.BOLD,
                        ),
                        on_click=self._start_bot_match,
                    ),
                ],
                spacing=6,
            ),
        )

        self.bot_input_text_ctrl = ft.Text(
            self.bot_input_buffer if self.bot_input_buffer else self.tr("select_move"),
            size=18,
            weight=ft.FontWeight.BOLD,
            color=theme["text"] if self.bot_input_buffer else theme["subtext"],
        )

        input_box = ft.Container(
            bgcolor=theme["card"],
            border=ft.Border.all(1.5, theme["accent"]),
            border_radius=10,
            padding=10,
            content=ft.Row(
                [
                    self.bot_input_text_ctrl,
                    ft.IconButton(
                        icon=ft.Icons.REFRESH,
                        icon_color=theme["accent"],
                        icon_size=20,
                        on_click=self._start_bot_match,
                    ),
                ],
                alignment=ft.MainAxisAlignment.SPACE_BETWEEN,
            ),
        )

        keyboard = self._build_bot_keyboard()
        self.bot_board_built = True
        self._bot_ui_key = desired_key

        self.page.add(
            ft.Column(
                [top_bar, status_card, self._bot_result_box, board_widget, input_box, keyboard],
                spacing=8,
            )
        )
        self.page.update()

    def _build_bot_keyboard(self):
        theme = self.t()

        def kbtn(label, val=None, bg=None, txt_color=None, expand=1, on_click=None):
            v = val if val is not None else label
            return ft.Container(
                bgcolor=bg if bg else theme["key_bg"],
                border_radius=8,
                height=38,
                expand=expand,
                alignment=ft.Alignment.CENTER,
                on_click=on_click if on_click else (lambda e, ch=v: self._on_bot_key_press(ch)),
                content=ft.Text(label, size=14, weight=ft.FontWeight.BOLD, color=txt_color if txt_color else theme["text"]),
            )

        r1 = ft.Row([kbtn("N"), kbtn("B"), kbtn("R"), kbtn("Q"), kbtn("K"), kbtn("O-O"), kbtn("O-O-O")], spacing=4)
        r2 = ft.Row([kbtn(c) for c in "abcdefgh"], spacing=4)
        r3 = ft.Row([kbtn(str(n)) for n in range(1, 9)], spacing=4)
        r4 = ft.Row(
            [
                kbtn("x", "x"),
                kbtn("+", "+"),
                kbtn("⌫", on_click=self._on_bot_backspace),
                kbtn("OK ✔", bg=theme["accent"], txt_color=theme["accent_text"], expand=2, on_click=self._submit_bot_text_move),
            ],
            spacing=4,
        )
        return ft.Column([r1, r2, r3, r4], spacing=5)

    def _on_bot_key_press(self, ch: str):
        if self.bot_game_over or self.bot_thinking:
            return
        if len(self.bot_input_buffer) < 8:
            self.bot_input_buffer += ch
            self._update_bot_input_only()

    def _on_bot_backspace(self, e=None):
        if self.bot_game_over or self.bot_thinking:
            return
        self.bot_input_buffer = self.bot_input_buffer[:-1]
        self._update_bot_input_only()

    def _on_bot_square_click(self, sq: int):
        if self.bot_game_over or self.bot_thinking or self.bot_board.turn != self.bot_player_color:
            return
        if self.unified_play_style == "blind":
            return

        piece = self.bot_board.piece_at(sq)
        if self.bot_selected_sq is None:
            if piece and piece.color == self.bot_player_color:
                self.bot_selected_sq = sq
                self._refresh_bot_board_squares()
                self.page.update()
            return

        if self.bot_selected_sq == sq:
            self.bot_selected_sq = None
            self._refresh_bot_board_squares()
            self.page.update()
            return

        mv = chess.Move(self.bot_selected_sq, sq)
        if chess.Move(self.bot_selected_sq, sq, promotion=chess.QUEEN) in self.bot_board.legal_moves:
            mv = chess.Move(self.bot_selected_sq, sq, promotion=chess.QUEEN)

        if mv in self.bot_board.legal_moves:
            self.bot_selected_sq = None
            self._apply_player_bot_move(mv)
        elif piece and piece.color == self.bot_player_color:
            self.bot_selected_sq = sq
            self._refresh_bot_board_squares()
            self.page.update()
        else:
            self.bot_selected_sq = None
            self._refresh_bot_board_squares()
            self.page.update()

    def _submit_bot_text_move(self, e=None):
        if self.bot_game_over or self.bot_thinking or not self.bot_input_buffer:
            return
        if self.bot_board.turn != self.bot_player_color:
            return
        try:
            mv = self._parse_smart_san(self.bot_board, self.bot_input_buffer)
        except Exception:
            self.bot_status_msg = self.tr("bot_invalid", move=self.bot_input_buffer)
            self.bot_status_color = "#EF4444"
            self.bot_input_buffer = ""
            self._refresh_bot_dynamic_state()
            return

        self.bot_input_buffer = ""
        self._apply_player_bot_move(mv)

    def _apply_player_bot_move(self, mv: chess.Move):
        san = self.bot_board.san(mv)
        self.bot_board.push(mv)
        self.bot_last_move = mv
        self.bot_san_history.append(san)
        self.bot_status_msg = ""
        self.play_move_audio(san, speak=False)

        if self._check_bot_game_end():
            self._refresh_bot_dynamic_state()
            return

        self._trigger_bot_reply()

    def _trigger_bot_reply(self):
        self.bot_thinking = True
        self._refresh_bot_dynamic_state()
        token = self.bot_anim_token
        current_elo = self.bot_elo

        async def _compute():
            await asyncio.sleep(0.18)
            if token != self.bot_anim_token or self.current_screen != "bot_game":
                return
            mv = await asyncio.to_thread(self.bot_engine.choose_move, self.bot_board.copy(), current_elo)
            if token != self.bot_anim_token or self.current_screen != "bot_game":
                return
            self.bot_thinking = False
            if mv and mv in self.bot_board.legal_moves:
                san = self.bot_board.san(mv)
                self.bot_board.push(mv)
                self.bot_last_move = mv
                self.bot_san_history.append(san)
                self.play_move_audio(san, speak=True)
            self._check_bot_game_end()
            self._refresh_bot_dynamic_state()

        self.page.run_task(_compute)

    def _check_bot_game_end(self) -> bool:
        if not self.bot_board.is_game_over():
            return False
        self.bot_game_over = True
        self.bot_show_result_modal = True
        outcome = self.bot_board.outcome()
        if outcome and outcome.winner == self.bot_player_color:
            self.bot_result_title = self.tr("bot_win_title")
            self.bot_result_sub = self.tr("bot_win_sub", elo=self.bot_elo)
            self.bot_result_color = "#10B981"
            self.record_daily_activity(category="blindfold", won=True)
        elif outcome and outcome.winner is not None:
            self.bot_result_title = self.tr("bot_loss_title")
            self.bot_result_sub = self.tr("bot_loss_sub", elo=self.bot_elo)
            self.bot_result_color = "#EF4444"
            self.record_daily_activity(category="blindfold", won=False)
        else:
            self.bot_result_title = self.tr("bot_draw_title")
            self.bot_result_sub = self.tr("bot_draw_sub")
            self.bot_result_color = "#F59E0B"
        return True