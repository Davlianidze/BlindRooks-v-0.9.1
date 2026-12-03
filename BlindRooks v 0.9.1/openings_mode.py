import os
import chess
import flet as ft
from translations import AVAILABLE_LANGUAGES, TRANSLATIONS


# ==============================================================================
# შაბლონი: მომავალში ახალი დაწყების დასამატებლად დააკოპირე ერთი ასეთი ბლოკი
# ==============================================================================
OPENINGS_TEMPLATE_LIST = [
    {
        "id": "sicilian",
        "name_en": "Sicilian Defense",
        "name_ka": "სიცილიური დაცვა",
        "name_fr": "Défense sicilienne",
        "eco": "B20–B99",
        "intro": {
            "title_en": "Introduction & Core Idea",
            "title_ka": "შესავალი და მთავარი იდეა",
            "title_fr": "Introduction et idée principale",
            "desc_en": "1.e4 c5 creates immediate asymmetry. Black contests d4 from the flank and fights for c-file counterplay.",
            "desc_ka": "1.e4 c5 თავიდანვე არასიმეტრიულ ბრძოლას ქმნის. შავები ფლანგიდან უტევენ d4 უჯრას და კონტრშეტევას c-ხაზზე ეძებენ.",
            "desc_fr": "1.e4 c5 crée une asymétrie immédiate. Les Noirs contestent d4 depuis l'aile et cherchent le contre-jeu sur la colonne c.",
            "moves": ["e4", "c5", "Nf3", "d6", "d4", "cxd4", "Nxd4", "Nf6", "Nc3"],
        },
        "variations": [
            {
                "id": "sic_najdorf",
                "title_en": "Najdorf Variation (5...a6)",
                "title_ka": "ნაიდორფის ვარიაცია (5...a6)",
                "title_fr": "Variante Najdorf (5...a6)",
                "desc_en": "Flexible flank move controlling b5 and preparing ...e5 or ...b5.",
                "desc_ka": "მოქნილი სვლა, რომელიც აკონტროლებს b5 უჯრას და ამზადებს ...e5-ს ან ...b5-ს.",
                "desc_fr": "Un coup d'aile souple qui contrôle b5 et prépare ...e5 ou ...b5.",
                "moves": ["e4", "c5", "Nf3", "d6", "d4", "cxd4", "Nxd4", "Nf6", "Nc3", "a6", "Be3", "e5"],
            },
            {
                "id": "sic_dragon",
                "title_en": "Dragon Variation (5...g6)",
                "title_ka": "დრაკონის ვარიაცია (5...g6)",
                "title_fr": "Variante du Dragon (5...g6)",
                "desc_en": "Fianchettoing on g7 activates the dark-squared bishop along the long diagonal.",
                "desc_ka": "g7-ზე გაყვანა ააქტიურებს მუქუჯროვან კუთხოვანს გრძელ დიაგონალზე.",
                "desc_fr": "Le fianchetto en g7 active le fou de cases noires sur la grande diagonale.",
                "moves": ["e4", "c5", "Nf3", "d6", "d4", "cxd4", "Nxd4", "Nf6", "Nc3", "g6", "Be3", "Bg7"],
            },
        ],
    },
]


def make_opening_entry(
    opening_id: str,
    name_en: str,
    name_ka: str,
    eco: str,
    intro_moves: list,
    variations: list,
    intro_desc_en: str = "",
    intro_desc_ka: str = "",
    name_fr: str = "",
    intro_desc_fr: str = "",
):
    return {
        "id": opening_id,
        "name_en": name_en,
        "name_ka": name_ka,
        "name_fr": name_fr,
        "eco": eco,
        "intro": {
            "title_en": "Introduction & Core Idea",
            "title_ka": "შესავალი და მთავარი იდეა",
            "title_fr": "Introduction et idée principale",
            "desc_en": intro_desc_en or f"{name_en} main setup and key ideas.",
            "desc_ka": intro_desc_ka or f"{name_ka} — ძირითადი პოზიცია და იდეები.",
            "desc_fr": intro_desc_fr or f"Configuration principale et idées clés de {name_fr or name_en}.",
            "moves": intro_moves,
        },
        "variations": variations,
    }


class OpeningsMixin:
    def _pick_lang_text(self, item: dict, prefix: str):
        key_lang = f"{prefix}_{self.lang}"
        if item.get(key_lang):
            return item[key_lang]
        if self.lang == "ka" and item.get(f"{prefix}_ka"):
            return item[f"{prefix}_ka"]
        return item.get(f"{prefix}_en") or item.get(f"{prefix}_ka") or ""

    def _ensure_openings_state(self):
        if not hasattr(self, "selected_opening_id"):
            self.selected_opening_id = OPENINGS_TEMPLATE_LIST[0]["id"]
        if not hasattr(self, "blind_return_to_opening_id"):
            self.blind_return_to_opening_id = None
        if not hasattr(self, "opening_study_game"):
            self.opening_study_game = None
        if not hasattr(self, "opening_study_step"):
            self.opening_study_step = 0
        if not hasattr(self, "opening_study_flipped"):
            self.opening_study_flipped = False
        if not hasattr(self, "_op_study_built_key"):
            self._op_study_built_key = None
        if not hasattr(self, "_op_study_sq_containers"):
            self._op_study_sq_containers = {}
        if not hasattr(self, "_op_study_history_col"):
            self._op_study_history_col = None
        if not hasattr(self, "_op_study_move_txt"):
            self._op_study_move_txt = None
        if not hasattr(self, "_op_study_step_txt"):
            self._op_study_step_txt = None
        if not hasattr(self, "_op_study_comment_txt"):
            self._op_study_comment_txt = None

    def _get_opening_by_id(self, opening_id: str):
        for op in OPENINGS_TEMPLATE_LIST:
            if op["id"] == opening_id:
                return op
        return OPENINGS_TEMPLATE_LIST[0]

    def _study_btn_label(self):
        return self.tr("study_btn")

    def _blind_play_btn_label(self):
        return self.tr("blind_btn")

    def _sanitize_legal_moves_from_start(self, raw_moves: list) -> list:
        board = chess.Board()
        valid_moves = []
        for item in raw_moves or []:
            mv = None
            if isinstance(item, chess.Move):
                mv = chess.Move(item.from_square, item.to_square, promotion=item.promotion)
            elif isinstance(item, str):
                txt = item.strip()
                if not txt:
                    continue
                try:
                    mv = board.parse_san(txt)
                except Exception:
                    try:
                        uci_mv = chess.Move.from_uci(txt.lower())
                        if uci_mv in board.legal_moves:
                            mv = uci_mv
                    except Exception:
                        mv = None
            if mv is not None and mv in board.legal_moves:
                valid_moves.append(mv)
                board.push(mv)
            else:
                break
        return valid_moves

    def _build_game_from_san_list(self, game_id: str, title: str, player: str, opening_name: str, san_moves: list):
        parsed_moves = self._sanitize_legal_moves_from_start(san_moves)
        return {
            "id": game_id,
            "event": title,
            "player": player,
            "opening": opening_name,
            "diff_key": "diff_medium",
            "white": player,
            "black": "Master",
            "moves": parsed_moves,
            "comments": ["" for _ in parsed_moves],
        }

    def _launch_opening_blind_play(self, game_data: dict, return_opening_id: str = None):
        self._clear_overlays()
        self._ensure_openings_state()
        target_opening = return_opening_id or getattr(self, "selected_opening_id", None)
        self.blind_return_to_opening_id = target_opening
        if not getattr(self, "selected_player", None):
            self.selected_player = game_data.get("player") or "Openings"

        clean_moves = self._sanitize_legal_moves_from_start(game_data.get("moves", []))
        clean_game = dict(game_data)
        clean_game["moves"] = clean_moves
        clean_game["comments"] = list(game_data.get("comments", ["" for _ in clean_moves]))[: len(clean_moves)]

        self.board = chess.Board()
        self.target_moves = clean_moves
        self.move_index = 0
        self.move_input_buffer = ""
        self.start_game(clean_game)

    def _exit_blind_game_to_source(self, e=None):
        self._ensure_openings_state()
        opening_id = getattr(self, "blind_return_to_opening_id", None)
        self.blind_return_to_opening_id = None
        if opening_id:
            self.open_opening_detail(opening_id)
        else:
            self.open_player_games(self.selected_player)

    def _games_for_opening(self, opening: dict):
        op_en = opening["name_en"].lower()
        op_ka = opening["name_ka"].lower()
        op_fr = opening.get("name_fr", "").lower()
        tokens = [w for w in op_en.replace("-", " ").split() if len(w) > 3]
        matched = []
        for g in getattr(self, "games", []):
            g_op = str(g.get("opening", "")).lower()
            g_ev = str(g.get("event", "")).lower()
            if (
                op_en in g_op
                or (op_ka and op_ka in g_op)
                or (op_fr and op_fr in g_op)
                or any(t in g_op or t in g_ev for t in tokens)
            ):
                matched.append(g)
        return matched

    def add_master_game_to_opening_and_legends(
        self,
        opening_id: str,
        player_name: str,
        event_title: str,
        san_moves_str: str,
    ):
        opening = self._get_opening_by_id(opening_id)
        op_disp = self._pick_lang_text(opening, "name")
        cleaned_sans = []
        for tok in san_moves_str.replace("\n", " ").split():
            t = tok.strip()
            if not t:
                continue
            if "." in t:
                t = t.split(".")[-1]
            if t:
                cleaned_sans.append(t)

        test_board = chess.Board()
        valid_moves = []
        valid_sans = []
        for san in cleaned_sans:
            try:
                mv = test_board.parse_san(san)
                if mv in test_board.legal_moves:
                    valid_sans.append(test_board.san(mv))
                    valid_moves.append(mv)
                    test_board.push(mv)
            except Exception:
                continue

        if not valid_moves:
            return False, self.tr("invalid_san_moves")

        p_name = (player_name or "Top Master").strip()
        ev_name = (event_title or f"{opening['name_en']} Game").strip()
        game_id = f"custom_{p_name}_{ev_name}_{len(getattr(self, 'games', []))}"

        game_obj = {
            "id": game_id,
            "event": ev_name,
            "player": p_name,
            "opening": opening["name_en"],
            "diff_key": "diff_medium",
            "white": p_name,
            "black": "Grandmaster",
            "moves": valid_moves,
            "comments": ["" for _ in valid_moves],
        }

        if not hasattr(self, "games"):
            self.games = []
        self.games.append(game_obj)

        try:
            pgn_path = os.path.join(self.get_base_dir(), "custom_games.pgn")
            san_line = " ".join(
                f"{i // 2 + 1}.{valid_sans[i]}" + (f" {valid_sans[i + 1]}" if i + 1 < len(valid_sans) else "")
                for i in range(0, len(valid_sans), 2)
            )
            pgn_entry = (
                f'\n[Event "{ev_name}"]\n'
                f'[Player "{p_name}"]\n'
                f'[White "{p_name}"]\n'
                f'[Black "Master"]\n'
                f'[Opening "{opening["name_en"]}"]\n'
                f'[Difficulty "Medium"]\n\n'
                f"{san_line} *\n"
            )
            with open(pgn_path, "a", encoding="utf-8") as f:
                f.write(pgn_entry)
        except Exception:
            pass

        return True, self.tr("added_master_game_msg", player=p_name, opening=op_disp)

    # =========================================================================
    # STUDY MODE
    # =========================================================================

    def start_study_game(self, game_data, e=None):
        self._clear_overlays()
        self._ensure_openings_state()
        self.current_screen = "opening_study"
        safe_game = dict(game_data or {})
        safe_game["moves"] = self._sanitize_legal_moves_from_start(safe_game.get("moves", []))
        self.opening_study_game = safe_game
        self.opening_study_step = 0
        self.opening_study_flipped = False
        self._op_study_built_key = None
        self.render_opening_study_screen()

    def _scroll_history_to_current_step(self, step: int):
        if self._op_study_history_col is None or step <= 0:
            return
        pair_idx = (step - 1) // 2
        try:
            self._op_study_history_col.scroll_to(key=f"op_hist_pair_{pair_idx}", duration=180)
        except Exception:
            try:
                self._op_study_history_col.scroll_to(offset=-1, duration=180)
            except Exception:
                pass

    def _set_opening_study_step(self, step: int):
        if not self.opening_study_game:
            return
        moves = self.opening_study_game.get("moves", [])
        new_step = max(0, min(len(moves), step))
        prev_step = self.opening_study_step
        self.opening_study_step = new_step

        if new_step > prev_step and new_step > 0:
            b = chess.Board()
            for mv in moves[: new_step - 1]:
                if mv in b.legal_moves:
                    b.push(mv)
            cur_mv = moves[new_step - 1]
            if cur_mv in b.legal_moves:
                san = b.san(cur_mv)
                self.play_move_audio(san, speak=True)

        if self._op_study_built_key is not None and self.current_screen == "opening_study":
            self._update_study_dynamic_parts()
            self.page.update()
            self._scroll_history_to_current_step(new_step)
        else:
            self.render_opening_study_screen()

    def _toggle_opening_study_flip(self, e=None):
        self.opening_study_flipped = not self.opening_study_flipped
        self._op_study_built_key = None
        self.render_opening_study_screen()

    def _compute_played_history(self, moves: list, step: int):
        board = chess.Board()
        played_items = []
        last_mv = None
        limit = max(0, min(len(moves), step))

        for idx in range(limit):
            mv = moves[idx]
            if mv not in board.legal_moves:
                break
            san = board.san(mv)
            lbl = f"{idx // 2 + 1}. {san}" if idx % 2 == 0 else f"{idx // 2 + 1}... {san}"
            played_items.append((idx + 1, san, lbl))
            board.push(mv)
            last_mv = mv

        return board, played_items, last_mv

    def _build_played_history_rows(self, played_items: list, step: int, theme: dict):
        pair_rows = []
        total_pairs = (len(played_items) + 1) // 2

        for pair_idx in range(total_pairs):
            w_pos = pair_idx * 2
            b_pos = w_pos + 1

            w_step_num, w_san, _ = played_items[w_pos]
            w_is_current = step == w_step_num

            if b_pos < len(played_items):
                b_step_num, b_san, _ = played_items[b_pos]
                b_is_current = step == b_step_num
            else:
                b_step_num, b_san, b_is_current = None, "", False

            white_cell = ft.Container(
                expand=1,
                padding=ft.Padding.symmetric(horizontal=4, vertical=2),
                border_radius=4,
                bgcolor=theme["accent"] if w_is_current else ft.Colors.TRANSPARENT,
                on_click=lambda e, s=w_step_num: self._set_opening_study_step(s),
                content=ft.Text(
                    w_san,
                    size=10.5,
                    weight=ft.FontWeight.BOLD if w_is_current else ft.FontWeight.W_500,
                    color=theme["accent_text"] if w_is_current else theme["text"],
                    max_lines=1,
                    overflow=ft.TextOverflow.ELLIPSIS,
                ),
            )

            if b_step_num is not None:
                black_cell = ft.Container(
                    expand=1,
                    padding=ft.Padding.symmetric(horizontal=4, vertical=2),
                    border_radius=4,
                    bgcolor=theme["accent"] if b_is_current else ft.Colors.TRANSPARENT,
                    on_click=lambda e, s=b_step_num: self._set_opening_study_step(s),
                    content=ft.Text(
                        b_san,
                        size=10.5,
                        weight=ft.FontWeight.BOLD if b_is_current else ft.FontWeight.W_500,
                        color=theme["accent_text"] if b_is_current else theme["text"],
                        max_lines=1,
                        overflow=ft.TextOverflow.ELLIPSIS,
                    ),
                )
            else:
                black_cell = ft.Container(expand=1)

            pair_rows.append(
                ft.Container(
                    key=f"op_hist_pair_{pair_idx}",
                    content=ft.Row(
                        [
                            ft.Text(
                                f"{pair_idx + 1}.",
                                size=10.5,
                                weight=ft.FontWeight.BOLD,
                                color=theme["subtext"],
                                width=22,
                            ),
                            white_cell,
                            black_cell,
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

    def _build_square_content(self, sq: int, is_light: bool, piece, coord_label: str, theme: dict):
        stack_items = []
        if coord_label:
            stack_items.append(
                ft.Container(
                    alignment=ft.Alignment.TOP_LEFT,
                    padding=ft.Padding.only(left=2, top=1),
                    content=ft.Text(
                        coord_label,
                        size=8,
                        weight=ft.FontWeight.BOLD,
                        color="#222222" if is_light else "#D1D5DB",
                    ),
                )
            )
        if piece is not None:
            stack_items.append(
                ft.Container(
                    alignment=ft.Alignment.CENTER,
                    content=ft.Image(
                        src=self.get_piece_uri(piece),
                        width=26,
                        height=26,
                        gapless_playback=True,
                    ),
                )
            )
        return ft.Stack(stack_items, expand=True) if stack_items else None

    def _update_study_dynamic_parts(self):
        theme = self.t()
        game = self.opening_study_game or {}
        moves = game.get("moves", [])
        comments = game.get("comments", [])
        step = max(0, min(len(moves), self.opening_study_step))

        board, played_items, last_mv = self._compute_played_history(moves, step)
        hl = {last_mv.from_square, last_mv.to_square} if last_mv else set()
        files_letters = "abcdefgh"

        for r in range(1, 9):
            for f in range(8):
                sq = chess.square(f, r - 1)
                sq_box = self._op_study_sq_containers.get(sq)
                if not sq_box:
                    continue
                is_light = (r + f) % 2 == 1
                piece = board.piece_at(sq)
                sq_box.bgcolor = (
                    theme.get("highlight_sq", "#8FA876")
                    if sq in hl
                    else (theme["board_light"] if is_light else theme["board_dark"])
                )
                coord_label = ""
                if f == (0 if not self.opening_study_flipped else 7):
                    coord_label = str(r)
                elif r == (1 if not self.opening_study_flipped else 8):
                    coord_label = files_letters[f]
                sq_box.content = self._build_square_content(sq, is_light, piece, coord_label, theme)

        if self._op_study_history_col is not None:
            self._op_study_history_col.controls = self._build_played_history_rows(played_items, step, theme)

        if step == 0:
            move_highlight_txt = self.tr("start_label")
            comment_txt = game.get("event") or self.tr("step_forward_hint")
        else:
            _, _, lbl = played_items[-1]
            move_highlight_txt = lbl
            raw_c = comments[step - 1] if (0 < step <= len(comments)) else ""
            loc_c = self.get_localized_comment(raw_c)
            comment_txt = loc_c if loc_c else game.get("event", "")

        if self._op_study_move_txt is not None:
            self._op_study_move_txt.value = move_highlight_txt
        if self._op_study_step_txt is not None:
            self._op_study_step_txt.value = f"{step} / {len(moves)}"
        if self._op_study_comment_txt is not None:
            self._op_study_comment_txt.value = comment_txt

    def render_opening_study_screen(self):
        self.page.controls.clear()
        self.page.scroll = None
        theme = self.t()
        game = self.opening_study_game or {}
        moves = game.get("moves", [])
        comments = game.get("comments", [])
        step = max(0, min(len(moves), self.opening_study_step))

        top_bar = self._top_screen_header(
            self.tr("study_title"),
            lambda e: self.open_opening_detail(self.selected_opening_id),
            ft.IconButton(
                icon=ft.Icons.SWAP_VERT,
                icon_color=theme["accent"],
                icon_size=22,
                on_click=self._toggle_opening_study_flip,
            ),
        )

        board, played_items, last_mv = self._compute_played_history(moves, step)

        cell_size = 32
        board_padding = 4
        board_border = 2

        hl = {last_mv.from_square, last_mv.to_square} if last_mv else set()
        ranks_iter = range(1, 9) if self.opening_study_flipped else range(8, 0, -1)
        files_iter = range(7, -1, -1) if self.opening_study_flipped else range(8)
        files_letters = "abcdefgh"

        self._op_study_sq_containers = {}
        board_rows = []
        for r in ranks_iter:
            cells = []
            for f in files_iter:
                sq = chess.square(f, r - 1)
                is_light = (r + f) % 2 == 1
                piece = board.piece_at(sq)
                bg = (
                    theme.get("highlight_sq", "#8FA876")
                    if sq in hl
                    else (theme["board_light"] if is_light else theme["board_dark"])
                )

                coord_label = ""
                if f == (0 if not self.opening_study_flipped else 7):
                    coord_label = str(r)
                elif r == (1 if not self.opening_study_flipped else 8):
                    coord_label = files_letters[f]

                sq_container = ft.Container(
                    width=cell_size,
                    height=cell_size,
                    bgcolor=bg,
                    content=self._build_square_content(sq, is_light, piece, coord_label, theme),
                )
                self._op_study_sq_containers[sq] = sq_container
                cells.append(sq_container)
            board_rows.append(ft.Row(cells, spacing=0))

        board_box = ft.Container(
            padding=board_padding,
            bgcolor=theme["card"],
            border=ft.Border.all(board_border, theme["accent"]),
            border_radius=12,
            content=ft.Column(board_rows, spacing=0),
        )

        centered_board_row = ft.Row(
            [board_box],
            alignment=ft.MainAxisAlignment.CENTER,
        )

        self._op_study_history_col = ft.Column(
            self._build_played_history_rows(played_items, step, theme),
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
                    self._op_study_history_col,
                ],
                spacing=2,
                expand=True,
            ),
        )

        if step == 0:
            move_highlight_txt = self.tr("start_label")
            comment_txt = game.get("event") or self.tr("step_forward_hint")
        else:
            _, _, lbl = played_items[-1]
            move_highlight_txt = lbl
            raw_c = comments[step - 1] if (0 < step <= len(comments)) else ""
            loc_c = self.get_localized_comment(raw_c)
            comment_txt = loc_c if loc_c else game.get("event", "")

        self._op_study_move_txt = ft.Text(
            move_highlight_txt,
            size=14,
            weight=ft.FontWeight.BOLD,
            color=theme["accent"],
        )
        self._op_study_step_txt = ft.Text(
            f"{step} / {len(moves)}",
            size=11.5,
            weight=ft.FontWeight.W_500,
            color=theme["subtext"],
        )
        self._op_study_comment_txt = ft.Text(
            comment_txt,
            size=12,
            color=theme["text"],
        )

        move_info_card = ft.Container(
            bgcolor=theme["card"],
            border=ft.Border.all(1, theme["key_bg"]),
            border_radius=14,
            padding=9,
            margin=ft.Margin.only(top=0),
            content=ft.Column(
                [
                    ft.Row(
                        [self._op_study_move_txt, self._op_study_step_txt],
                        alignment=ft.MainAxisAlignment.SPACE_BETWEEN,
                    ),
                    self._op_study_comment_txt,
                ],
                spacing=3,
            ),
        )

        nav_card = ft.Container(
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
                        on_click=lambda e: self._set_opening_study_step(self.opening_study_step - 1),
                        content=ft.Icon(ft.Icons.CHEVRON_LEFT, color=theme["accent"], size=24),
                    ),
                    ft.Container(
                        expand=True,
                        height=38,
                        alignment=ft.Alignment.CENTER,
                        on_click=lambda e: self._set_opening_study_step(self.opening_study_step + 1),
                        content=ft.Icon(ft.Icons.CHEVRON_RIGHT, color=theme["accent"], size=24),
                    ),
                ],
                alignment=ft.MainAxisAlignment.SPACE_EVENLY,
            ),
        )

        main_col = ft.Column(
            [top_bar, centered_board_row, history_card, move_info_card, nav_card],
            spacing=4,
            expand=True,
        )

        self._op_study_built_key = (game.get("id"), self.opening_study_flipped, self.theme_key, self.lang)
        self.page.add(ft.SafeArea(expand=True, content=main_col))
        self.page.update()
        self._scroll_history_to_current_step(step)

    # =========================================================================
    # OPENINGS LIST & DETAIL
    # =========================================================================

    def _opening_action_card(self, title: str, subtitle: str, badge_text: str, game_data: dict, opening_id: str = None):
        theme = self.t()
        oid = opening_id or getattr(self, "selected_opening_id", None)
        return ft.Container(
            bgcolor=theme["card"],
            border=ft.Border.all(1, theme["key_bg"]),
            border_radius=14,
            padding=13,
            content=ft.Column(
                [
                    ft.Row(
                        [
                            ft.Text(
                                title,
                                size=14,
                                weight=ft.FontWeight.BOLD,
                                color=theme["text"],
                                expand=True,
                            ),
                            ft.Container(
                                bgcolor=theme["key_bg"],
                                border_radius=8,
                                padding=ft.Padding.symmetric(horizontal=8, vertical=3),
                                content=ft.Text(
                                    badge_text,
                                    size=10,
                                    weight=ft.FontWeight.BOLD,
                                    color=theme["accent"],
                                ),
                            ),
                        ],
                        alignment=ft.MainAxisAlignment.SPACE_BETWEEN,
                    ),
                    ft.Text(subtitle, size=12, color=theme["subtext"]),
                    ft.Row(
                        [
                            ft.OutlinedButton(
                                expand=True,
                                content=ft.Row(
                                    [
                                        ft.Icon(ft.Icons.VISIBILITY, size=15, color=theme["text"]),
                                        ft.Text(
                                            self._study_btn_label(),
                                            size=12,
                                            weight=ft.FontWeight.BOLD,
                                            color=theme["text"],
                                        ),
                                    ],
                                    alignment=ft.MainAxisAlignment.CENTER,
                                    spacing=5,
                                ),
                                on_click=lambda e, g=game_data: self.start_study_game(g),
                            ),
                            ft.Button(
                                expand=True,
                                bgcolor=theme["accent"],
                                content=ft.Row(
                                    [
                                        ft.Icon(ft.Icons.VISIBILITY_OFF, size=15, color=theme["accent_text"]),
                                        ft.Text(
                                            self._blind_play_btn_label(),
                                            size=12,
                                            weight=ft.FontWeight.BOLD,
                                            color=theme["accent_text"],
                                        ),
                                    ],
                                    alignment=ft.MainAxisAlignment.CENTER,
                                    spacing=5,
                                ),
                                on_click=lambda e, g=game_data, target_oid=oid: self._launch_opening_blind_play(g, target_oid),
                            ),
                        ],
                        spacing=8,
                    ),
                ],
                spacing=7,
            ),
        )

    def show_openings_screen(self, e=None):
        self._clear_overlays()
        self._ensure_openings_state()
        self._op_study_built_key = None
        self.blind_return_to_opening_id = None
        self.current_screen = "openings_list"
        self.page.controls.clear()
        self.page.scroll = ft.ScrollMode.ADAPTIVE

        top_bar = self._top_screen_header(
            self.tr("openings_hub"),
            self.show_players_menu,
        )

        cards = []
        for op in OPENINGS_TEMPLATE_LIST:
            title = self._pick_lang_text(op, "name")
            games_cnt = len(self._games_for_opening(op))
            sub = self.tr(
                "opening_item_sub",
                eco=op["eco"],
                variations=len(op["variations"]),
                games=games_cnt,
            )
            cards.append(
                self._menu_hub_card(
                    ft.Icons.MENU_BOOK,
                    title,
                    sub,
                    lambda e, oid=op["id"]: self.open_opening_detail(oid),
                )
            )

        self.page.add(ft.Column([top_bar, ft.Column(cards, spacing=8)], spacing=10))
        self.page.update()

    def open_opening_detail(self, opening_id: str, e=None):
        self._clear_overlays()
        self._ensure_openings_state()
        self._op_study_built_key = None
        self.blind_return_to_opening_id = None
        self.selected_opening_id = opening_id
        self.current_screen = "opening_detail"
        self.page.controls.clear()
        self.page.scroll = ft.ScrollMode.ADAPTIVE
        theme = self.t()

        op = self._get_opening_by_id(opening_id)
        op_title = self._pick_lang_text(op, "name")
        top_bar = self._top_screen_header(op_title, self.show_openings_screen)

        intro = op["intro"]
        intro_title = self._pick_lang_text(intro, "title")
        intro_desc = self._pick_lang_text(intro, "desc")
        intro_game = self._build_game_from_san_list(
            f"op_intro_{op['id']}",
            intro_title,
            op_title,
            op["name_en"],
            intro["moves"],
        )
        intro_card = self._opening_action_card(
            intro_title,
            intro_desc,
            op["eco"],
            intro_game,
            op["id"],
        )

        var_cards = []
        for idx, var in enumerate(op["variations"], 1):
            v_title = self._pick_lang_text(var, "title")
            v_desc = self._pick_lang_text(var, "desc")
            v_game = self._build_game_from_san_list(
                f"op_var_{var['id']}",
                v_title,
                op_title,
                op["name_en"],
                var["moves"],
            )
            var_cards.append(
                self._opening_action_card(
                    f"{idx}. {v_title}",
                    v_desc,
                    self.tr("moves_count_badge", count=len(v_game["moves"]) // 2),
                    v_game,
                    op["id"],
                )
            )

        matched_games = self._games_for_opening(op)
        master_cards = []
        if not matched_games:
            master_cards.append(
                ft.Container(
                    bgcolor=theme["card"],
                    border=ft.Border.all(1, theme["key_bg"]),
                    border_radius=12,
                    padding=12,
                    content=ft.Text(
                        self.tr("no_master_games_yet"),
                        size=12,
                        color=theme["subtext"],
                    ),
                )
            )
        else:
            for g in matched_games[:10]:
                master_cards.append(
                    self._opening_action_card(
                        g["event"],
                        f"{g['white']} vs {g['black']}",
                        g["player"],
                        g,
                        op["id"],
                    )
                )

        add_game_btn = ft.OutlinedButton(
            content=ft.Row(
                [
                    ft.Icon(ft.Icons.ADD, size=17, color=theme["accent"]),
                    ft.Text(
                        self.tr("add_master_game_btn"),
                        size=12,
                        weight=ft.FontWeight.BOLD,
                        color=theme["accent"],
                    ),
                ],
                alignment=ft.MainAxisAlignment.CENTER,
                spacing=6,
            ),
            on_click=lambda e, oid=op["id"]: self.open_add_opening_master_game_screen(oid),
        )

        self.page.add(
            ft.Column(
                [
                    top_bar,
                    intro_card,
                    ft.Text(
                        self.tr("variations_title"),
                        size=14,
                        weight=ft.FontWeight.BOLD,
                        color=theme["accent"],
                    ),
                    ft.Column(var_cards, spacing=8),
                    ft.Text(
                        self.tr("top_masters_games_title"),
                        size=14,
                        weight=ft.FontWeight.BOLD,
                        color=theme["accent"],
                    ),
                    ft.Column(master_cards, spacing=8),
                    add_game_btn,
                ],
                spacing=9,
            )
        )
        self.page.update()

    def open_add_opening_master_game_screen(self, opening_id: str, e=None):
        self._clear_overlays()
        self._op_study_built_key = None
        self.current_screen = "add_opening_game"
        self.page.controls.clear()
        self.page.scroll = ft.ScrollMode.ADAPTIVE
        theme = self.t()

        op = self._get_opening_by_id(opening_id)
        op_title = self._pick_lang_text(op, "name")
        top_bar = self._top_screen_header(
            self.tr("add_master_game_title"),
            lambda e, oid=opening_id: self.open_opening_detail(oid),
        )

        player_field = ft.TextField(
            label=self.tr("master_name_label"),
            bgcolor=theme["key_bg"],
            color=theme["text"],
        )
        event_field = ft.TextField(
            label=self.tr("event_title_label"),
            value=f"{op['name_en']} Classic",
            bgcolor=theme["key_bg"],
            color=theme["text"],
        )
        moves_field = ft.TextField(
            label=self.tr("moves_san_label"),
            multiline=True,
            min_lines=3,
            max_lines=5,
            bgcolor=theme["key_bg"],
            color=theme["text"],
        )
        msg_txt = ft.Text("", size=12, weight=ft.FontWeight.BOLD, color="#10B981")

        def _on_save_click(ev):
            ok, info = self.add_master_game_to_opening_and_legends(
                opening_id,
                player_field.value or "",
                event_field.value or "",
                moves_field.value or "",
            )
            msg_txt.value = info
            msg_txt.color = "#10B981" if ok else "#EF4444"
            self.page.update()
            if ok:
                self.open_opening_detail(opening_id)

        form_card = ft.Container(
            bgcolor=theme["card"],
            border=ft.Border.all(1, theme["key_bg"]),
            border_radius=14,
            padding=13,
            content=ft.Column(
                [
                    ft.Text(
                        self.tr("auto_sync_legends_hint", opening=op_title),
                        size=12,
                        weight=ft.FontWeight.BOLD,
                        color=theme["accent"],
                    ),
                    player_field,
                    event_field,
                    moves_field,
                    msg_txt,
                    ft.Button(
                        height=44,
                        bgcolor=theme["accent"],
                        content=ft.Text(
                            self.tr("save_game_btn"),
                            size=13,
                            weight=ft.FontWeight.BOLD,
                            color=theme["accent_text"],
                        ),
                        on_click=_on_save_click,
                    ),
                ],
                spacing=9,
            ),
        )

        self.page.add(ft.Column([top_bar, form_card], spacing=10))
        self.page.update()