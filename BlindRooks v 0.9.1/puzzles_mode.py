import asyncio
import chess
import flet as ft
from config import PIECE_DATA_URIS


MIXED_PUZZLES = [
    {
        "id": "puz_1",
        "title_en": "Back Rank Mate in 1",
        "title_ka": "შამათი ბოლო ჰორიზონტალზე (1 სვლა)",
        "title_fr": "Mat du couloir en 1 coup",
        "theme_en": "Checkmate",
        "theme_ka": "შამათი",
        "theme_fr": "Échec et mat",
        "fen": "6k1/5ppp/8/8/8/8/8/4R1K1 w - - 0 1",
        "moves": ["Re8#"],
    },
    {
        "id": "puz_2",
        "title_en": "Queen Fork on King & Rook",
        "title_ka": "ლაზიერის ჩანგალი მეფესა და ეტლზე",
        "title_fr": "Fourchette de dame sur Roi et Tour",
        "theme_en": "Fork",
        "theme_ka": "ჩანგალი",
        "theme_fr": "Fourchette",
        "fen": "4r2k/8/8/3q4/8/8/5R2/6K1 w - - 0 1",
        "moves": ["Rf8+", "Rxf8"],
    },
    {
        "id": "puz_3",
        "title_en": "Knight Fork Attack",
        "title_ka": "მხედრის ჩანგალი",
        "title_fr": "Attaque en fourchette du cavalier",
        "theme_en": "Fork",
        "theme_ka": "ჩანგალი",
        "theme_fr": "Fourchette",
        "fen": "4r1k1/5ppp/8/4N3/8/8/8/6K1 w - - 0 1",
        "moves": ["Nf7", "Kf8"],
    },
    {
        "id": "puz_4",
        "title_en": "Smothered / Corner Finish",
        "title_ka": "შამათი კუთხეში",
        "title_fr": "Mat dans le coin",
        "theme_en": "Checkmate",
        "theme_ka": "შამათი",
        "theme_fr": "Échec et mat",
        "fen": "7k/5Q2/6K1/8/8/8/8/8 w - - 0 1",
        "moves": ["Qg7#"],
    },
    {
        "id": "puz_5",
        "title_en": "Pin & Win Piece",
        "title_ka": "შებოჭვა და ფიგურის მოგება",
        "title_fr": "Clouage et gain de pièce",
        "theme_en": "Pin",
        "theme_ka": "შებოჭვა",
        "theme_fr": "Clouage",
        "fen": "4k3/4n3/8/8/8/8/8/4R1K1 w - - 0 1",
        "moves": ["Rxe7+", "Kxe7"],
    },
    {
        "id": "puz_6",
        "title_en": "Mate in 2 Ladder",
        "title_ka": "შამათი 2 სვლაში",
        "title_fr": "Mat en 2 coups",
        "theme_en": "Mate in 2",
        "theme_ka": "შამათი 2 სვლაში",
        "theme_fr": "Mat en 2",
        "fen": "6k1/8/5K2/8/8/8/8/6R1 w - - 0 1",
        "moves": ["Kg6", "Kf8", "Rh8#"],
    },
    {
        "id": "puz_7",
        "title_en": "Discovered Attack Win",
        "title_ka": "გახსნილი შეტევა",
        "title_fr": "Attaque à la découverte",
        "theme_en": "Discovered Attack",
        "theme_ka": "გახსნილი შეტევა",
        "theme_fr": "Découverte",
        "fen": "3q2k1/8/4B3/8/8/4R3/8/6K1 w - - 0 1",
        "moves": ["Bf7+", "Kxf7"],
    },
    {
        "id": "puz_8",
        "title_en": "Deflection Finish",
        "title_ka": "მცველის გადახრა და შამათი",
        "title_fr": "Déviation et mat",
        "theme_en": "Deflection",
        "theme_ka": "გადახრა",
        "theme_fr": "Déviation",
        "fen": "6k1/5ppp/8/8/8/8/1Q6/4R1K1 w - - 0 1",
        "moves": ["Re8#"],
    },
]


class PuzzlesModeMixin:
    def _pick_puzzle_field(self, puz: dict, prefix: str):
        key_lang = f"{prefix}_{self.lang}"
        if puz.get(key_lang):
            return puz[key_lang]
        if self.lang == "ka" and puz.get(f"{prefix}_ka"):
            return puz[f"{prefix}_ka"]
        return puz.get(f"{prefix}_en") or puz.get(f"{prefix}_ka") or ""

    def _ensure_puzzle_state(self):
        if not hasattr(self, "puzzle_idx"):
            self.puzzle_idx = 0
        if not hasattr(self, "puzzle_board"):
            self.puzzle_board = chess.Board()
        if not hasattr(self, "puzzle_expected_moves"):
            self.puzzle_expected_moves = []
        if not hasattr(self, "puzzle_step"):
            self.puzzle_step = 0
        if not hasattr(self, "puzzle_peek_left"):
            self.puzzle_peek_left = 5
        if not hasattr(self, "puzzle_board_visible"):
            self.puzzle_board_visible = True
        if not hasattr(self, "puzzle_input"):
            self.puzzle_input = ""
        if not hasattr(self, "puzzle_status"):
            self.puzzle_status = ""
        if not hasattr(self, "puzzle_status_color"):
            self.puzzle_status_color = "#10B981"
        if not hasattr(self, "puzzle_solved_ids"):
            self.puzzle_solved_ids = set()
        if not hasattr(self, "puzzle_token"):
            self.puzzle_token = 0

    def _load_puzzle_and_peek_5s(self, idx: int):
        self._ensure_puzzle_state()
        self.puzzle_token += 1
        token = self.puzzle_token

        self.puzzle_idx = idx % len(MIXED_PUZZLES)
        puz = MIXED_PUZZLES[self.puzzle_idx]
        self.puzzle_board = chess.Board(puz["fen"])
        self.puzzle_expected_moves = list(puz["moves"])
        self.puzzle_step = 0
        self.puzzle_input = ""
        self.puzzle_peek_left = 5
        self.puzzle_board_visible = True
        self.puzzle_status = self.tr("puzzle_memorize_5s")
        self.puzzle_status_color = self.t()["accent"]
        self.render_puzzles_screen()

        async def _peek_timer():
            for sec in range(5, 0, -1):
                if self.current_screen != "puzzles" or self.puzzle_token != token:
                    return
                self.puzzle_peek_left = sec
                self.puzzle_board_visible = True
                self.puzzle_status = self.tr("puzzle_memorize_sec", sec=sec)
                self.puzzle_status_color = self.t()["accent"]
                self.render_puzzles_screen()
                await asyncio.sleep(1.0)

            if self.current_screen != "puzzles" or self.puzzle_token != token:
                return
            self.puzzle_peek_left = 0
            self.puzzle_board_visible = False
            turn_side = self.tr("white") if self.puzzle_board.turn == chess.WHITE else self.tr("black")
            self.puzzle_status = self.tr("puzzle_blind_turn", side=turn_side)
            self.puzzle_status_color = "#10B981"
            self.render_puzzles_screen()

        self.page.run_task(_peek_timer)

    def show_puzzles_screen(self, e=None):
        self._clear_overlays()
        self._ensure_puzzle_state()
        self.current_screen = "puzzles"
        self._load_puzzle_and_peek_5s(self.puzzle_idx)

    def _next_puzzle(self, e=None):
        self._load_puzzle_and_peek_5s(self.puzzle_idx + 1)

    def _replay_current_puzzle_peek(self, e=None):
        self._load_puzzle_and_peek_5s(self.puzzle_idx)

    def _on_puzzle_key_press(self, ch: str):
        if self.puzzle_board_visible:
            return
        if len(self.puzzle_input) < 8:
            self.puzzle_input += ch
            self.render_puzzles_screen()

    def _on_puzzle_backspace(self, e=None):
        if self.puzzle_board_visible:
            return
        self.puzzle_input = self.puzzle_input[:-1]
        self.render_puzzles_screen()

    def _submit_puzzle_move(self, e=None):
        if self.puzzle_board_visible:
            return
        raw = self.puzzle_input.strip()
        if not raw or self.puzzle_step >= len(self.puzzle_expected_moves):
            return

        expected_san = self.puzzle_expected_moves[self.puzzle_step]
        try:
            expected_move = self.puzzle_board.parse_san(expected_san)
        except Exception:
            expected_move = None

        try:
            parsed_move = self._parse_smart_san(self.puzzle_board, raw)
        except Exception:
            parsed_move = None

        is_correct = (parsed_move is not None and expected_move is not None and parsed_move == expected_move) or (
            raw.replace("+", "").replace("#", "").lower() == expected_san.replace("+", "").replace("#", "").lower()
        )

        self.puzzle_input = ""
        if not is_correct:
            self.weakness["tactics"] = self.weakness.get("tactics", 0) + 1
            self.save_progress()
            if self.sound_enabled:
                self.sound_engine.play_fx("error")
            self.puzzle_status = self.tr("puzzle_wrong_move", move=raw)
            self.puzzle_status_color = "#EF4444"
            self.render_puzzles_screen()
            return

        # Apply player's move
        if expected_move is not None:
            applied_san = self.puzzle_board.san(expected_move)
            self.puzzle_board.push(expected_move)
        else:
            applied_san = expected_san

        self.play_move_audio(applied_san, speak=False)
        self.puzzle_step += 1

        # Check if puzzle completed
        if self.puzzle_step >= len(self.puzzle_expected_moves):
            puz = MIXED_PUZZLES[self.puzzle_idx]
            self.puzzle_solved_ids.add(puz["id"])
            self.record_daily_activity("tactics", won=True)
            if self.sound_enabled:
                self.sound_engine.play_fx("victory")
            self.puzzle_status = self.tr("puzzle_solved", move=applied_san)
            self.puzzle_status_color = "#10B981"
            self.render_puzzles_screen()
            return

        # Apply opponent's reply move automatically if present
        reply_san = self.puzzle_expected_moves[self.puzzle_step]
        try:
            reply_move = self.puzzle_board.parse_san(reply_san)
            applied_reply = self.puzzle_board.san(reply_move)
            self.puzzle_board.push(reply_move)
        except Exception:
            applied_reply = reply_san
        self.play_move_audio(applied_reply, speak=True)
        self.puzzle_step += 1

        if self.puzzle_step >= len(self.puzzle_expected_moves):
            puz = MIXED_PUZZLES[self.puzzle_idx]
            self.puzzle_solved_ids.add(puz["id"])
            self.record_daily_activity("tactics", won=True)
            if self.sound_enabled:
                self.sound_engine.play_fx("victory")
            self.puzzle_status = self.tr("puzzle_solved_reply", reply=applied_reply)
            self.puzzle_status_color = "#10B981"
        else:
            self.puzzle_status = self.tr("puzzle_good_next", move=applied_san, reply=applied_reply)
            self.puzzle_status_color = "#10B981"

        self.render_puzzles_screen()

    def _build_puzzle_board_widget(self):
        theme = self.t()
        rows = []
        for r in range(8, 0, -1):
            row_cells = []
            for f in range(8):
                sq = chess.square(f, r - 1)
                is_light = (r + f) % 2 == 1
                piece = self.puzzle_board.piece_at(sq) if self.puzzle_board_visible else None
                if piece is not None:
                    content = ft.Image(src=self.get_piece_uri(piece), width=28, height=28)
                else:
                    content = ft.Container()
                row_cells.append(
                    ft.Container(
                        width=34,
                        height=34,
                        bgcolor=theme["board_light"] if is_light else theme["board_dark"],
                        alignment=ft.Alignment.CENTER,
                        content=content,
                    )
                )
            rows.append(ft.Row(row_cells, spacing=0, alignment=ft.MainAxisAlignment.CENTER))

        return ft.Row(
            [
                ft.Container(
                    padding=5,
                    bgcolor=theme["card"],
                    border=ft.Border.all(2, theme["accent"] if self.puzzle_board_visible else theme["key_bg"]),
                    border_radius=12,
                    content=ft.Column(rows, spacing=0),
                )
            ],
            alignment=ft.MainAxisAlignment.CENTER,
        )

    def render_puzzles_screen(self):
        self.page.controls.clear()
        self.page.scroll = ft.ScrollMode.ADAPTIVE
        theme = self.t()
        puz = MIXED_PUZZLES[self.puzzle_idx]
        puz_title = self._pick_puzzle_field(puz, "title")
        puz_theme = self._pick_puzzle_field(puz, "theme")
        solved_cnt = len(self.puzzle_solved_ids)
        total_cnt = len(MIXED_PUZZLES)

        top_bar = self._top_screen_header(
            self.tr("puzzles_hub"),
            self.show_players_menu,
            ft.Container(
                bgcolor=theme["key_bg"],
                border_radius=8,
                padding=ft.Padding.symmetric(horizontal=8, vertical=4),
                content=ft.Text(
                    f"#{self.puzzle_idx + 1}/{total_cnt} • ✔ {solved_cnt}",
                    size=11,
                    weight=ft.FontWeight.BOLD,
                    color=theme["accent"],
                ),
            ),
        )

        info_card = ft.Container(
            bgcolor=theme["card"],
            border=ft.Border.all(1, theme["key_bg"]),
            border_radius=14,
            padding=12,
            content=ft.Column(
                [
                    ft.Row(
                        [
                            ft.Text(puz_title, size=14, weight=ft.FontWeight.BOLD, color=theme["text"], expand=True),
                            ft.Container(
                                bgcolor=theme["key_bg"],
                                border_radius=7,
                                padding=ft.Padding.symmetric(horizontal=8, vertical=3),
                                content=ft.Text(puz_theme, size=10, weight=ft.FontWeight.BOLD, color=theme["accent"]),
                            ),
                        ],
                        alignment=ft.MainAxisAlignment.SPACE_BETWEEN,
                    ),
                    ft.Text(self.puzzle_status or " ", size=12, weight=ft.FontWeight.BOLD, color=self.puzzle_status_color),
                ],
                spacing=5,
            ),
        )

        input_bar = ft.Container(
            bgcolor=theme["card"],
            border=ft.Border.all(1.5, theme["accent"]),
            border_radius=12,
            padding=ft.Padding.symmetric(horizontal=14, vertical=8),
            content=ft.Row(
                [
                    ft.Text(
                        self.puzzle_input or (
                            self.tr("puzzle_5s_preview") if self.puzzle_board_visible else self.tr("select_move")
                        ),
                        size=17,
                        weight=ft.FontWeight.BOLD,
                        color=theme["text"] if self.puzzle_input else theme["subtext"],
                    ),
                    ft.Icon(ft.Icons.KEYBOARD, color=theme["accent"], size=18),
                ],
                alignment=ft.MainAxisAlignment.SPACE_BETWEEN,
            ),
        )

        kb = self._build_clean_chess_keyboard(
            self._on_puzzle_key_press,
            self._on_puzzle_backspace,
            self._submit_puzzle_move,
        )

        actions_row = ft.Row(
            [
                ft.OutlinedButton(
                    content=ft.Text(
                        self.tr("puzzle_peek_5s_btn"),
                        size=12,
                        weight=ft.FontWeight.BOLD,
                        color=theme["text"],
                    ),
                    expand=True,
                    on_click=self._replay_current_puzzle_peek,
                ),
                ft.Button(
                    content=ft.Text(
                        self.tr("puzzle_next_btn"),
                        size=12,
                        weight=ft.FontWeight.BOLD,
                        color=theme["accent_text"],
                    ),
                    bgcolor=theme["accent"],
                    expand=True,
                    on_click=self._next_puzzle,
                ),
            ],
            spacing=8,
        )

        self.page.add(
            ft.Column(
                [
                    top_bar,
                    info_card,
                    self._build_puzzle_board_widget(),
                    input_bar,
                    kb,
                    actions_row,
                ],
                spacing=8,
            )
        )
        self.page.update()