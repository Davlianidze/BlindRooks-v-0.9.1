import time
import chess
import flet as ft
from config import PIECE_DATA_URIS
from translations import AVAILABLE_LANGUAGES, TRANSLATIONS


class PlayersViewMixin:
    def _moves_count_label(self, moves_list):
        full_moves = (len(moves_list) + 1) // 2
        return self.tr("moves_count_badge", count=full_moves)

    def _diff_badge_info(self, diff_key):
        if diff_key == "diff_easy":
            return (self.tr("bot_easy"), "#10B981", 1)
        if diff_key == "diff_hard":
            return (self.tr("bot_hard"), "#EF4444", 3)
        return (self.tr("bot_medium"), "#F59E0B", 2)

    def _player_meta_summary(self, p_games):
        easy_cnt = sum(1 for g in p_games if g.get("diff_key") == "diff_easy")
        med_cnt = sum(1 for g in p_games if g.get("diff_key", "diff_medium") == "diff_medium")
        hard_cnt = sum(1 for g in p_games if g.get("diff_key") == "diff_hard")
        diff_parts = []
        if easy_cnt:
            diff_parts.append(f"{self.tr('bot_easy')} {easy_cnt}")
        if med_cnt:
            diff_parts.append(f"{self.tr('bot_medium')} {med_cnt}")
        if hard_cnt:
            diff_parts.append(f"{self.tr('bot_hard')} {hard_cnt}")

        seen_openings = []
        for g in p_games:
            op = (g.get("opening") or self.tr("general_label")).strip()
            if op and op not in seen_openings:
                seen_openings.append(op)
        op_preview = ", ".join(seen_openings[:2]) + (f" +{len(seen_openings) - 2}" if len(seen_openings) > 2 else "")
        return " • ".join(diff_parts), op_preview

    def show_famous_players_screen(self, e=None):
        self._clear_overlays()
        self.current_screen = "players"
        self.page.controls.clear()
        self.page.scroll = ft.ScrollMode.ADAPTIVE
        theme = self.t()
        top_bar = self._top_screen_header(self.tr("famous_players_hub"), self.show_players_menu)

        search_box = ft.Container(
            bgcolor=theme["card"],
            border=ft.Border.all(1, theme["key_bg"]),
            border_radius=12,
            padding=ft.Padding.symmetric(horizontal=10, vertical=2),
            content=ft.TextField(
                value=self.players_search_query,
                hint_text=self.tr("search_player_hint"),
                text_size=13,
                color=theme["text"],
                hint_style=ft.TextStyle(color=theme["subtext"], size=12),
                border=ft.InputBorder.NONE,
                prefix_icon=ft.Icons.SEARCH,
                on_change=lambda e: (setattr(self, "players_search_query", e.control.value or ""), self.show_famous_players_screen()),
            ),
        )

        all_games_card = ft.Container(
            bgcolor=theme["card"],
            border=ft.Border.all(1.5, theme["accent"]),
            border_radius=14,
            padding=12,
            on_click=lambda e: self.open_player_games("__ALL__"),
            content=ft.Row(
                [
                    ft.Row(
                        [
                            ft.Container(
                                width=36,
                                height=36,
                                border_radius=10,
                                bgcolor=theme["key_bg"],
                                alignment=ft.Alignment.CENTER,
                                content=ft.Icon(ft.Icons.LIBRARY_BOOKS, color=theme["accent"], size=19),
                            ),
                            ft.Column(
                                [
                                    ft.Text(
                                        self.tr("all_games_together"),
                                        size=14,
                                        weight=ft.FontWeight.BOLD,
                                        color=theme["text"],
                                    ),
                                    ft.Text(
                                        self.tr("all_games_sub", count=len(self.games)),
                                        size=11,
                                        color=theme["subtext"],
                                    ),
                                ],
                                spacing=2,
                            ),
                        ],
                        spacing=10,
                    ),
                    ft.Icon(ft.Icons.CHEVRON_RIGHT, color=theme["accent"], size=20),
                ],
                alignment=ft.MainAxisAlignment.SPACE_BETWEEN,
            ),
        )

        players = {}
        for g in self.games:
            players.setdefault(g["player"], []).append(g)

        q = self.players_search_query.strip().lower()
        filtered_players = [
            (p_name, p_games)
            for p_name, p_games in players.items()
            if not q or q in p_name.lower() or any(q in (g.get("opening") or "").lower() for g in p_games)
        ]

        cards = []
        for p_name, p_games in filtered_players:
            done_cnt = sum(1 for g in p_games if g["id"] in self.completed_games)
            tot_cnt = len(p_games)
            p_ratio = (done_cnt / tot_cnt) if tot_cnt > 0 else 0.0
            initials = "".join(part[0].upper() for part in p_name.split()[:2]) or "GM"
            diff_summary, op_preview = self._player_meta_summary(p_games)

            cards.append(
                ft.Container(
                    bgcolor=theme["card"],
                    border=ft.Border.all(
                        1.5 if done_cnt == tot_cnt and tot_cnt > 0 else 1,
                        theme["completed_border"] if done_cnt == tot_cnt and tot_cnt > 0 else theme["key_bg"],
                    ),
                    border_radius=14,
                    padding=13,
                    on_click=lambda e, name=p_name: self.open_player_games(name),
                    content=ft.Column(
                        [
                            ft.Row(
                                [
                                    ft.Row(
                                        [
                                            ft.Container(
                                                width=40,
                                                height=40,
                                                border_radius=11,
                                                bgcolor=theme["key_bg"],
                                                border=ft.Border.all(1, theme["accent"]),
                                                alignment=ft.Alignment.CENTER,
                                                content=ft.Text(initials, size=13, weight=ft.FontWeight.BOLD, color=theme["accent"]),
                                            ),
                                            ft.Column(
                                                [
                                                    ft.Text(p_name, size=15, weight=ft.FontWeight.BOLD, color=theme["text"]),
                                                    ft.Text(self.tr("completed_count", done=done_cnt, total=tot_cnt), size=11, color=theme["subtext"]),
                                                ],
                                                spacing=2,
                                            ),
                                        ],
                                        spacing=11,
                                    ),
                                    ft.Container(
                                        bgcolor=theme["key_bg"],
                                        border_radius=8,
                                        padding=ft.Padding.symmetric(horizontal=8, vertical=4),
                                        content=ft.Text(f"{int(p_ratio * 100)}%", size=11, weight=ft.FontWeight.BOLD, color=theme["accent"]),
                                    ),
                                ],
                                alignment=ft.MainAxisAlignment.SPACE_BETWEEN,
                            ),
                            ft.Text(diff_summary, size=11, weight=ft.FontWeight.BOLD, color=theme["accent"]),
                            ft.Text(
                                f"{self.tr('openings_label')}: {op_preview or self.tr('general_label')}",
                                size=11,
                                color=theme["subtext"],
                                max_lines=1,
                                overflow=ft.TextOverflow.ELLIPSIS,
                            ),
                            ft.ProgressBar(value=p_ratio, color=theme["accent"], bgcolor=theme["key_bg"], height=5, border_radius=5),
                        ],
                        spacing=6,
                    ),
                )
            )

        self.page.add(ft.Column([top_bar, search_box, all_games_card, ft.Column(cards, spacing=8)], spacing=10))
        self.page.update()

    def open_player_games(self, player_name):
        self.current_screen = "games"
        self.selected_player = player_name
        self.player_games_search_query = ""
        self.player_diff_filter = "all"
        self.player_opening_filter = "all"
        self.render_player_games()

    def render_player_games(self):
        self._clear_overlays()
        self.page.controls.clear()
        self.page.scroll = ft.ScrollMode.ADAPTIVE
        theme = self.t()

        is_all_mode = self.selected_player == "__ALL__"
        header_title = self.tr("all_games_label") if is_all_mode else self.selected_player
        base_games = self.games if is_all_mode else [g for g in self.games if g["player"] == self.selected_player]
        top_bar = self._top_screen_header(header_title, self.show_famous_players_screen)

        openings = []
        for g in base_games:
            op_name = (g.get("opening") or self.tr("general_label")).strip() or self.tr("general_label")
            if op_name not in openings:
                openings.append(op_name)
        if self.player_opening_filter != "all" and self.player_opening_filter not in openings:
            self.player_opening_filter = "all"

        q = self.player_games_search_query.strip().lower()
        filtered_games = []
        for g in base_games:
            g_diff = g.get("diff_key", "diff_medium")
            g_opening = (g.get("opening") or self.tr("general_label")).strip() or self.tr("general_label")
            if self.player_diff_filter != "all" and g_diff != self.player_diff_filter:
                continue
            if self.player_opening_filter != "all" and g_opening != self.player_opening_filter:
                continue
            if q:
                hay = f"{g['event']} {g['player']} {g['white']} {g['black']} {g_opening}".lower()
                if q not in hay:
                    continue
            filtered_games.append(g)

        search_input = ft.TextField(
            value=self.player_games_search_query,
            hint_text=self.tr("search_game_hint"),
            text_size=12,
            color=theme["text"],
            hint_style=ft.TextStyle(color=theme["subtext"], size=11),
            border=ft.InputBorder.NONE,
            prefix_icon=ft.Icons.SEARCH,
            on_change=lambda e: (setattr(self, "player_games_search_query", e.control.value or ""), self.render_player_games()),
        )

        def _diff_chip(key, label):
            active = self.player_diff_filter == key
            return ft.Container(
                bgcolor=theme["accent"] if active else theme["key_bg"],
                border=ft.Border.all(1, theme["accent"] if active else theme["card"]),
                border_radius=8,
                padding=ft.Padding.symmetric(horizontal=9, vertical=5),
                on_click=lambda e, k=key: (setattr(self, "player_diff_filter", k), self.render_player_games()),
                content=ft.Text(label, size=11, weight=ft.FontWeight.BOLD, color=theme["accent_text"] if active else theme["text"]),
            )

        opening_chips = [
            ft.Container(
                bgcolor=theme["accent"] if self.player_opening_filter == "all" else theme["key_bg"],
                border=ft.Border.all(1, theme["accent"] if self.player_opening_filter == "all" else theme["card"]),
                border_radius=8,
                padding=ft.Padding.symmetric(horizontal=9, vertical=5),
                on_click=lambda e: (setattr(self, "player_opening_filter", "all"), self.render_player_games()),
                content=ft.Text(
                    self.tr("all_openings_label"),
                    size=11,
                    weight=ft.FontWeight.BOLD,
                    color=theme["accent_text"] if self.player_opening_filter == "all" else theme["text"],
                ),
            )
        ]
        for op_name in openings:
            is_op_active = self.player_opening_filter == op_name
            opening_chips.append(
                ft.Container(
                    bgcolor=theme["accent"] if is_op_active else theme["key_bg"],
                    border=ft.Border.all(1, theme["accent"] if is_op_active else theme["card"]),
                    border_radius=8,
                    padding=ft.Padding.symmetric(horizontal=9, vertical=5),
                    on_click=lambda e, name=op_name: (setattr(self, "player_opening_filter", name), self.render_player_games()),
                    content=ft.Text(op_name, size=11, weight=ft.FontWeight.BOLD, color=theme["accent_text"] if is_op_active else theme["text"]),
                )
            )

        filter_panel = ft.Container(
            bgcolor=theme["card"],
            border=ft.Border.all(1, theme["key_bg"]),
            border_radius=14,
            padding=11,
            content=ft.Column(
                [
                    search_input,
                    ft.Text(self.tr("difficulty_label"), size=11, weight=ft.FontWeight.BOLD, color=theme["subtext"]),
                    ft.Row(
                        [
                            _diff_chip("all", self.tr("all_label")),
                            _diff_chip("diff_easy", self.tr("bot_easy")),
                            _diff_chip("diff_medium", self.tr("bot_medium")),
                            _diff_chip("diff_hard", self.tr("bot_hard")),
                        ],
                        spacing=6,
                        wrap=True,
                    ),
                    ft.Text(self.tr("openings_label"), size=11, weight=ft.FontWeight.BOLD, color=theme["subtext"]),
                    ft.Row(opening_chips, spacing=6, wrap=True),
                ],
                spacing=6,
            ),
        )

        items = []
        if not filtered_games:
            items.append(
                ft.Container(
                    bgcolor=theme["card"],
                    border=ft.Border.all(1, theme["key_bg"]),
                    border_radius=14,
                    padding=16,
                    alignment=ft.Alignment.CENTER,
                    content=ft.Text(
                        self.tr("no_games_filter_match"),
                        size=12,
                        color=theme["subtext"],
                    ),
                )
            )
        else:
            for idx, g in enumerate(filtered_games, start=1):
                is_done = g["id"] in self.completed_games
                diff_label, diff_color, _ = self._diff_badge_info(g.get("diff_key", "diff_medium"))
                g_opening = (g.get("opening") or self.tr("general_label")).strip() or self.tr("general_label")
                meta_line = (
                    f"{g['player']} • {g['white']} vs {g['black']} • ♟ {g_opening}"
                    if is_all_mode
                    else f"{g['white']} vs {g['black']} • ♟ {g_opening}"
                )
                items.append(
                    ft.Container(
                        bgcolor=theme["card"],
                        border=ft.Border.all(1.5 if is_done else 1, theme["completed_border"] if is_done else theme["key_bg"]),
                        border_radius=14,
                        padding=13,
                        content=ft.Column(
                            [
                                ft.Row(
                                    [
                                        ft.Text(f"#{idx} • {g['event']}", size=14, weight=ft.FontWeight.BOLD, color=theme["text"], expand=True),
                                        ft.Container(
                                            bgcolor=theme["key_bg"],
                                            border=ft.Border.all(1, diff_color),
                                            border_radius=7,
                                            padding=ft.Padding.symmetric(horizontal=7, vertical=3),
                                            content=ft.Text(diff_label, size=10, weight=ft.FontWeight.BOLD, color=diff_color),
                                        ),
                                        ft.Container(
                                            bgcolor=theme["completed"] if is_done else theme["key_bg"],
                                            border_radius=7,
                                            padding=ft.Padding.symmetric(horizontal=8, vertical=3),
                                            content=ft.Text(
                                                "✔" if is_done else self._moves_count_label(g["moves"]),
                                                size=11,
                                                weight=ft.FontWeight.BOLD,
                                                color=theme["completed_border"] if is_done else theme["subtext"],
                                            ),
                                        ),
                                    ],
                                    spacing=6,
                                    alignment=ft.MainAxisAlignment.SPACE_BETWEEN,
                                ),
                                ft.Text(meta_line, size=11, color=theme["subtext"]),
                                ft.Row(
                                    [
                                        ft.OutlinedButton(
                                            content=ft.Text(self.tr("study_btn"), size=12, weight=ft.FontWeight.BOLD, color=theme["text"]),
                                            expand=True,
                                            on_click=lambda e, game=g: self.start_study(game),
                                        ),
                                        ft.Button(
                                            content=ft.Text(self.tr("blind_btn"), size=12, weight=ft.FontWeight.BOLD, color=theme["accent_text"]),
                                            bgcolor=theme["accent"],
                                            expand=True,
                                            on_click=lambda e, game=g: self.start_game(game),
                                        ),
                                    ],
                                    spacing=8,
                                ),
                            ],
                            spacing=7,
                        ),
                    )
                )

        self.page.add(ft.Column([top_bar, filter_panel, ft.Column(items, spacing=8)], spacing=10))
        self.page.update()

    def start_study(self, game_data):
        self._clear_overlays()
        self.current_screen = "study"
        self.current_game_data = game_data
        self.study_index = 0
        self.study_flipped = (self.play_side == "black")
        self.build_study_screen()
        self.update_study_screen(play_sound=False, speak_comment=False)

    def _build_players_history_rows(self, moves, step, theme):
        pair_rows = []
        limit = max(0, min(len(moves), step))
        temp_board = chess.Board()
        played_sans = []
        for i in range(limit):
            mv = moves[i]
            if mv not in temp_board.legal_moves:
                break
            played_sans.append((i + 1, temp_board.san(mv)))
            temp_board.push(mv)

        total_pairs = (len(played_sans) + 1) // 2
        for pair_idx in range(total_pairs):
            w_pos = pair_idx * 2
            b_pos = w_pos + 1
            w_num, w_san = played_sans[w_pos]
            w_cur = step == w_num

            if b_pos < len(played_sans):
                b_num, b_san = played_sans[b_pos]
                b_cur = step == b_num
            else:
                b_num, b_san, b_cur = None, "", False

            w_cell = ft.Container(
                expand=1,
                padding=ft.Padding.symmetric(horizontal=4, vertical=2),
                border_radius=4,
                bgcolor=theme["accent"] if w_cur else ft.Colors.TRANSPARENT,
                on_click=lambda e, s=w_num: self.set_study_step(s),
                content=ft.Text(
                    w_san,
                    size=10.5,
                    weight=ft.FontWeight.BOLD if w_cur else ft.FontWeight.W_500,
                    color=theme["accent_text"] if w_cur else theme["text"],
                    max_lines=1,
                    overflow=ft.TextOverflow.ELLIPSIS,
                ),
            )
            if b_num is not None:
                b_cell = ft.Container(
                    expand=1,
                    padding=ft.Padding.symmetric(horizontal=4, vertical=2),
                    border_radius=4,
                    bgcolor=theme["accent"] if b_cur else ft.Colors.TRANSPARENT,
                    on_click=lambda e, s=b_num: self.set_study_step(s),
                    content=ft.Text(
                        b_san,
                        size=10.5,
                        weight=ft.FontWeight.BOLD if b_cur else ft.FontWeight.W_500,
                        color=theme["accent_text"] if b_cur else theme["text"],
                        max_lines=1,
                        overflow=ft.TextOverflow.ELLIPSIS,
                    ),
                )
            else:
                b_cell = ft.Container(expand=1)

            pair_rows.append(
                ft.Container(
                    key=f"p_hist_pair_{pair_idx}",
                    content=ft.Row(
                        [
                            ft.Text(f"{pair_idx + 1}.", size=10.5, weight=ft.FontWeight.BOLD, color=theme["subtext"], width=22),
                            w_cell,
                            b_cell,
                        ],
                        spacing=4,
                    ),
                )
            )

        if not pair_rows:
            pair_rows.append(
                ft.Container(
                    width=float("inf"),
                    content=ft.Text("—", size=11, color=theme["subtext"]),
                )
            )
        return pair_rows

    def build_study_screen(self):
        self.page.controls.clear()
        self.page.scroll = None
        theme = self.t()
        self.study_cells = []
        rows = []
        for _ in range(8):
            cells, row_refs = [], []
            for _ in range(8):
                coord_text = ft.Text("", size=8, weight=ft.FontWeight.BOLD, color="#333333")
                piece_img = ft.Image(src=PIECE_DATA_URIS[(chess.PAWN, True)], width=26, height=26, visible=False)
                cell_box = ft.Container(
                    width=32,
                    height=32,
                    content=ft.Stack([ft.Container(alignment=ft.Alignment.TOP_LEFT, padding=1, content=coord_text), ft.Container(alignment=ft.Alignment.CENTER, content=piece_img)]),
                )
                cells.append(cell_box)
                row_refs.append((cell_box, coord_text, piece_img))
            self.study_cells.append(row_refs)
            rows.append(ft.Row(cells, spacing=0, alignment=ft.MainAxisAlignment.CENTER))

        moves = (self.current_game_data or {}).get("moves", [])
        self.study_history_col = ft.Column(
            self._build_players_history_rows(moves, self.study_index, theme),
            spacing=2,
            scroll=ft.ScrollMode.AUTO,
            auto_scroll=True,
            expand=True,
        )
        history_card = ft.Container(
            width=float("inf"),
            expand=True,
            bgcolor=theme["card"],
            border=ft.Border.all(1, theme["key_bg"]),
            border_radius=12,
            padding=7,
            content=ft.Column(
                [
                    ft.Text(
                        self.tr("moves_log_title"),
                        size=11,
                        weight=ft.FontWeight.BOLD,
                        color=theme["accent"],
                    ),
                    self.study_history_col,
                ],
                spacing=2,
                expand=True,
            ),
        )

        self.study_move_label = ft.Text(self.tr("start_pos"), size=14, weight=ft.FontWeight.BOLD, color=theme["accent"])
        self.study_step_label = ft.Text("0 / 0", size=11.5, color=theme["subtext"])
        self.study_comment_text = ft.Text("", size=12, color=theme["text"])
        comment_card = ft.Container(
            bgcolor=theme["card"],
            border=ft.Border.all(1, theme["key_bg"]),
            padding=9,
            border_radius=14,
            margin=ft.Margin.only(top=0),
            content=ft.Column(
                [
                    ft.Row([self.study_move_label, self.study_step_label], alignment=ft.MainAxisAlignment.SPACE_BETWEEN),
                    self.study_comment_text,
                ],
                spacing=3,
            ),
        )

        nav_controls = ft.Container(
            bgcolor=theme["card"],
            border=ft.Border.all(1, theme["key_bg"]),
            border_radius=14,
            padding=ft.Padding.symmetric(vertical=2),
            margin=ft.Margin.only(top=0),
            content=ft.Row(
                [
                    ft.Container(
                        expand=True,
                        height=38,
                        alignment=ft.Alignment.CENTER,
                        on_click=lambda e: self.set_study_step(self.study_index - 1),
                        content=ft.Icon(ft.Icons.CHEVRON_LEFT, color=theme["accent"], size=24),
                    ),
                    ft.Container(
                        expand=True,
                        height=38,
                        alignment=ft.Alignment.CENTER,
                        on_click=lambda e: self.set_study_step(self.study_index + 1),
                        content=ft.Icon(ft.Icons.CHEVRON_RIGHT, color=theme["accent"], size=24),
                    ),
                ],
                alignment=ft.MainAxisAlignment.SPACE_EVENLY,
            ),
        )

        main_col = ft.Column(
            [
                self._top_screen_header(
                    self.tr("study_title"),
                    lambda e: self.open_player_games(self.selected_player),
                    ft.IconButton(
                        ft.Icons.SWAP_VERT,
                        icon_color=theme["accent"],
                        icon_size=22,
                        on_click=lambda e: setattr(self, "study_flipped", not self.study_flipped) or self.update_study_screen(False, False),
                    ),
                ),
                ft.Row([ft.Container(padding=4, bgcolor=theme["card"], border=ft.Border.all(2, theme["accent"]), border_radius=12, content=ft.Column(rows, spacing=0))], alignment=ft.MainAxisAlignment.CENTER),
                history_card,
                comment_card,
                nav_controls,
            ],
            spacing=4,
            expand=True,
        )

        self.page.add(ft.SafeArea(expand=True, content=main_col))

    def update_study_screen(self, play_sound=True, speak_comment=False):
        theme = self.t()
        moves = self.current_game_data["moves"]
        comments = self.current_game_data["comments"]
        temp_board = chess.Board()
        last_move, last_san_raw, last_san_label = None, "", self.tr("start_pos")
        for i in range(self.study_index):
            if i == self.study_index - 1:
                last_san_raw = temp_board.san(moves[i])
                last_san_label = f"{i//2 + 1}. {last_san_raw}" if i % 2 == 0 else f"{i//2 + 1}... {last_san_raw}"
                last_move = moves[i]
            temp_board.push(moves[i])
        if play_sound and last_san_raw:
            self.play_move_audio(last_san_raw, speak=False)
        raw_comment = comments[self.study_index - 1] if self.study_index > 0 else ""
        if speak_comment and self.voice_enabled:
            self.sound_engine.speak_text(self.get_localized_comment(raw_comment, force_lang="en"))
        files = "abcdefgh"
        ranks = list(range(8, 0, -1) if not self.study_flipped else range(1, 9))
        file_list = list(range(8) if not self.study_flipped else range(7, -1, -1))
        hl = {last_move.from_square, last_move.to_square} if last_move else set()
        for r_idx, r in enumerate(ranks):
            for f_idx, f in enumerate(file_list):
                cell_box, coord_text, piece_img = self.study_cells[r_idx][f_idx]
                sq = chess.square(f, r - 1)
                is_light = (r + f) % 2 == 1
                cell_box.bgcolor = theme["highlight_sq"] if sq in hl else (theme["study_light"] if is_light else theme["study_dark"])
                coord_text.value = str(r) if f == 0 else (files[f] if r == 1 else "")
                piece = temp_board.piece_at(sq)
                if piece:
                    new_uri = self.get_piece_uri(piece)
                    if piece_img.src != new_uri:
                        piece_img.src = new_uri
                    piece_img.visible = True
                else:
                    piece_img.visible = False
        if hasattr(self, "study_history_col") and self.study_history_col is not None:
            self.study_history_col.controls = self._build_players_history_rows(moves, self.study_index, theme)
        self.study_move_label.value = last_san_label
        self.study_step_label.value = f"{self.study_index} / {len(moves)}"
        self.study_comment_text.value = self.get_localized_comment(raw_comment) or self.tr("no_comment")
        self.page.update()
        if hasattr(self, "study_history_col") and self.study_history_col is not None and self.study_index > 0:
            pair_idx = (self.study_index - 1) // 2
            try:
                self.study_history_col.scroll_to(key=f"p_hist_pair_{pair_idx}", duration=180)
            except Exception:
                pass

    def set_study_step(self, new_idx):
        clamped = max(0, min(len(self.current_game_data["moves"]), new_idx))
        if clamped != self.study_index:
            is_fwd = clamped > self.study_index
            self.study_index = clamped
            self.update_study_screen(play_sound=True, speak_comment=is_fwd)

    def start_game(self, game_data):
        self._clear_overlays()
        self.current_screen = "game"
        self.current_game_data = game_data
        self.board = chess.Board()
        self.target_moves = game_data["moves"]
        self.move_comments = game_data["comments"]
        self.move_index = 0
        self.lives = 3
        self.streak = 0
        self.move_input_buffer = ""
        self.start_time = time.time()
        self.build_game_screen()
        self.update_game_screen()

    def build_game_screen(self):
        self.page.controls.clear()
        theme = self.t()
        self.game_move_counter_text = ft.Text("", size=14, weight=ft.FontWeight.BOLD, color=theme["text"])
        self.game_stats_text = ft.Text("", size=13, weight=ft.FontWeight.BOLD, color=theme["accent"])
        self.game_last_move_text = ft.Text("", size=14, weight=ft.FontWeight.BOLD, color=theme["text"])
        self.game_status_text = ft.Text("", size=12, weight=ft.FontWeight.BOLD, color=theme["accent"])
        self.game_input_text = ft.Text(self.tr("select_move"), size=18, weight=ft.FontWeight.BOLD, color=theme["subtext"])
        top_bar = ft.Row(
            [
                ft.Container(
                    width=34,
                    height=34,
                    border_radius=10,
                    bgcolor=theme["card"],
                    border=ft.Border.all(1, theme["key_bg"]),
                    alignment=ft.Alignment.CENTER,
                    content=ft.IconButton(ft.Icons.ARROW_BACK, icon_color=theme["text"], icon_size=18, on_click=self._exit_blind_game_to_source),
                ),
                self.game_move_counter_text,
                ft.Container(
                    bgcolor=theme["card"],
                    border=ft.Border.all(1, theme["key_bg"]),
                    border_radius=9,
                    padding=ft.Padding.symmetric(horizontal=9, vertical=5),
                    content=self.game_stats_text,
                ),
            ],
            alignment=ft.MainAxisAlignment.SPACE_BETWEEN,
        )
        kb = self._build_clean_chess_keyboard(self.on_key_press, self.on_backspace, self.submit_move)
        self.page.add(
            ft.Column(
                [
                    top_bar,
                    ft.Container(bgcolor=theme["card"], border=ft.Border.all(1, theme["key_bg"]), padding=12, border_radius=14, content=ft.Column([self.game_last_move_text, self.game_status_text], spacing=4)),
                    ft.Container(bgcolor=theme["card"], border=ft.Border.all(1.5, theme["accent"]), border_radius=12, padding=ft.Padding.symmetric(horizontal=14, vertical=9), content=ft.Row([self.game_input_text, ft.Icon(ft.Icons.KEYBOARD, color=theme["accent"], size=18)], alignment=ft.MainAxisAlignment.SPACE_BETWEEN)),
                    kb,
                ],
                spacing=9,
            )
        )

    def update_game_screen(self, status_msg="", status_color=None):
        theme = self.t()
        self.game_move_counter_text.value = self.tr("move_counter", curr=self.move_index // 2 + 1, total=(len(self.target_moves) + 1) // 2)
        self.game_stats_text.value = f"❤️ {self.lives}  🔥 {self.streak}"
        self.game_last_move_text.value = self.tr("game_started") if self.move_index == 0 else self.tr("move_number_label", num=self.move_index)
        self.game_status_text.value = status_msg
        self.game_status_text.color = status_color if status_color else theme["accent"]
        self.game_input_text.value = self.move_input_buffer or self.tr("select_move")
        self.game_input_text.color = theme["text"] if self.move_input_buffer else theme["subtext"]
        self.page.update()

    def on_key_press(self, char):
        if len(self.move_input_buffer) < 8:
            self.move_input_buffer += char
            self.update_game_screen()

    def on_backspace(self, e):
        self.move_input_buffer = self.move_input_buffer[:-1]
        self.update_game_screen()

    def submit_move(self, e):
        if not self.move_input_buffer or self.move_index >= len(self.target_moves):
            return
        expected_move = self.target_moves[self.move_index]
        expected_san = self.board.san(expected_move)
        user_text = self.move_input_buffer.strip()
        try:
            parsed = self._parse_smart_san(self.board, user_text)
        except Exception:
            self.move_input_buffer = ""
            if self.sound_enabled:
                self.sound_engine.play_fx("error")
            self.update_game_screen(self.tr("invalid_move", move=user_text), "#EF4444")
            return
        if parsed == expected_move:
            self.board.push(expected_move)
            self.move_index += 1
            self.streak += 1
            self.best_streak = max(self.best_streak, self.streak)
            self.move_input_buffer = ""
            if self.move_index >= len(self.target_moves):
                self.completed_games.add(self.current_game_data["id"])
                self.record_daily_activity("blindfold", won=True)
                if self.sound_enabled:
                    self.sound_engine.play_fx("victory")
                self.show_victory_screen()
            else:
                self.play_move_audio(expected_san, speak=False)
                self.update_game_screen(self.tr("correct", move=expected_san), "#10B981")
        else:
            self.lives -= 1
            self.streak = 0
            self.move_input_buffer = ""
            self.record_daily_activity("blindfold", won=False, mistake_fen=self.board.fen(), mistake_label=f"Game: {expected_san}")
            if self.sound_enabled:
                self.sound_engine.play_fx("error")
            self.update_game_screen(self.tr("out_of_lives", move=expected_san) if self.lives <= 0 else self.tr("wrong_move", lives=self.lives), "#EF4444" if self.lives <= 0 else "#F59E0B")

    def show_victory_screen(self):
        self._clear_overlays()
        self.current_screen = "victory"
        self.page.controls.clear()
        theme = self.t()
        elapsed = int(time.time() - self.start_time)
        self.page.add(
            ft.Container(
                bgcolor=theme["card"],
                border=ft.Border.all(1.5, theme["accent"]),
                padding=24,
                border_radius=16,
                alignment=ft.Alignment.CENTER,
                content=ft.Column(
                    [
                        ft.Icon(ft.Icons.EMOJI_EVENTS, color=theme["accent"], size=56),
                        ft.Text(self.tr("victory_title"), size=20, weight=ft.FontWeight.BOLD, color=theme["text"]),
                        ft.Text(self.tr("victory_stats", sec=elapsed, streak=self.streak), size=13, color=theme["accent"]),
                        ft.Button(content=ft.Text(self.tr("back_to_games"), color=theme["accent_text"], weight=ft.FontWeight.BOLD), bgcolor=theme["accent"], on_click=self._exit_blind_game_to_source),
                    ],
                    horizontal_alignment=ft.CrossAxisAlignment.CENTER,
                    spacing=12,
                ),
            )
        )
        self.page.update()