import base64
import chess
from translations import AVAILABLE_LANGUAGES, TRANSLATIONS

APP_VERSION = "0.9.1"

RANKS_LIST = [
    "Novice I",
    "Novice II",
    "Apprentice I",
    "Apprentice II",
    "Tactician I",
    "Tactician II",
    "Blindfold Master",
    "Grandmaster",
]

THEMES = {
    "dark": {
        "name": "Dark",
        "bg": "#12151C",
        "card": "#1E2330",
        "accent": "#E5A93C",
        "accent_text": "#111111",
        "text": "#F3F4F6",
        "subtext": "#9CA3AF",
        "completed": "#1B4332",
        "completed_border": "#40916C",
        "board_light": "#2E3440",
        "board_dark": "#1B1F27",
        "study_light": "#D8DEE9",
        "study_dark": "#5E81AC",
        "highlight_sq": "#A3BE8C",
        "key_bg": "#282E3E",
        "notebook_bg": "#1A1F2B",
        "notebook_line": "#3B4252",
    },
    "wood": {
        "name": "Wood",
        "bg": "#2C1E16",
        "card": "#3E2B20",
        "accent": "#D4A373",
        "accent_text": "#111111",
        "text": "#FAF0CA",
        "subtext": "#D5C3B3",
        "completed": "#2D4A22",
        "completed_border": "#6A994E",
        "board_light": "#E8D0AA",
        "board_dark": "#A67B5B",
        "study_light": "#F0D9B5",
        "study_dark": "#B58863",
        "highlight_sq": "#CDD26A",
        "key_bg": "#4F3729",
        "notebook_bg": "#36251B",
        "notebook_line": "#7F5539",
    },
    "light": {
        "name": "Light",
        "bg": "#F3F4F6",
        "card": "#FFFFFF",
        "accent": "#2563EB",
        "accent_text": "#FFFFFF",
        "text": "#111827",
        "subtext": "#6B7280",
        "completed": "#DCFCE7",
        "completed_border": "#22C55E",
        "board_light": "#E5E7EB",
        "board_dark": "#9CA3AF",
        "study_light": "#EBECD0",
        "study_dark": "#779556",
        "highlight_sq": "#F6F669",
        "key_bg": "#E5E7EB",
        "notebook_bg": "#F8FAFC",
        "notebook_line": "#94A3B8",
    },
}

PIECE_SVG_PATHS = {
    chess.PAWN: """
        <path d="M 22.5,11 C 19.8,11 17.6,13.2 17.6,15.9 C 17.6,17.7 18.6,19.3 20.1,20.1 C 18.2,21.2 17,23.2 17,25.5 C 17,27.3 17.8,28.9 19,30 L 14,35.5 L 14,38.5 L 31,38.5 L 31,35.5 L 26,30 C 27.2,28.9 28,27.3 28,25.5 C 28,23.2 26.8,21.2 24.9,20.1 C 26.4,19.3 27.4,17.7 27.4,15.9 C 27.4,13.2 25.2,11 22.5,11 z"/>
    """,
    chess.ROOK: """
        <path d="M 12,38.5 L 33,38.5 L 33,35.5 L 12,35.5 L 12,38.5 z M 14.5,35.5 L 14.5,32 L 30.5,32 L 30.5,35.5 L 14.5,35.5 z M 16.5,32 L 16.5,18.5 L 28.5,18.5 L 28.5,32 L 16.5,32 z M 13.5,18.5 L 31.5,18.5 L 31.5,14.5 L 13.5,14.5 L 13.5,18.5 z M 13.5,14.5 L 13.5,9.5 L 17.5,9.5 L 17.5,12 L 20.5,12 L 20.5,9.5 L 24.5,9.5 L 24.5,12 L 27.5,12 L 27.5,9.5 L 31.5,9.5 L 31.5,14.5 L 13.5,14.5 z"/>
    """,
    chess.KNIGHT: """
        <path d="M 13,38.5 L 32,38.5 L 32,35 L 13,35 L 13,38.5 z M 15.5,35 C 15.5,28 19.5,24.5 23.5,22.5 C 21.5,22 18.5,23 16,24.5 C 14.5,25.3 13,24.2 13,22.5 C 13,18.5 16.5,13 21.5,11 L 22.5,8.5 L 25,10.5 C 29.5,11.5 32.5,16 32.5,23 C 32.5,28.5 30,32.5 29.5,35 L 15.5,35 z"/>
        <circle cx="20.5" cy="15.5" r="1.3" fill="{detail}"/>
    """,
    chess.BISHOP: """
        <path d="M 12.5,38.5 L 32.5,38.5 L 32.5,35.5 L 12.5,35.5 L 12.5,38.5 z M 16,35.5 L 16,32.5 L 29,32.5 L 29,35.5 L 16,35.5 z M 17,32.5 C 15,29 14.5,24 16.5,19.5 C 18,16 20.5,13.5 22.5,12 C 24.5,13.5 27,16 28.5,19.5 C 30.5,24 30,29 28,32.5 L 17,32.5 z"/>
        <circle cx="22.5" cy="9.2" r="2.2"/>
        <path d="M 22.5,18 L 22.5,25 M 19.5,21.5 L 25.5,21.5" stroke="{detail}" stroke-width="2" stroke-linecap="round"/>
    """,
    chess.QUEEN: """
        <path d="M 12.5,38.5 L 32.5,38.5 L 32.5,35.5 L 12.5,35.5 L 12.5,38.5 z M 15,35.5 L 12,16.5 L 18,24.5 L 22.5,13.5 L 27,24.5 L 33,16.5 L 30,35.5 L 15,35.5 z"/>
        <circle cx="11.5" cy="14" r="2"/>
        <circle cx="22.5" cy="11" r="2"/>
        <circle cx="33.5" cy="14" r="2"/>
    """,
    chess.KING: """
        <path d="M 12.5,38.5 L 32.5,38.5 L 32.5,35.5 L 12.5,35.5 L 12.5,38.5 z M 15.5,35.5 L 14,22 C 14,18.5 18,16.5 22.5,16.5 C 27,16.5 31,18.5 31,22 L 29.5,35.5 L 15.5,35.5 z"/>
        <path d="M 22.5,6.5 L 22.5,14.5 M 18.5,10.5 L 26.5,10.5" stroke="{stroke}" stroke-width="2.6" stroke-linecap="round"/>
        <path d="M 17.5,25.5 L 27.5,25.5" stroke="{detail}" stroke-width="1.8" stroke-linecap="round"/>
    """,
}

PIECE_DATA_URIS = {}
for _ptype, _svg_body in PIECE_SVG_PATHS.items():
    for _is_white in (True, False):
        _fill = "#FFFFFF" if _is_white else "#1E2430"
        _stroke = "#111827" if _is_white else "#0B0F17"
        _detail = "#111827" if _is_white else "#E5E7EB"
        _body = _svg_body.format(stroke=_stroke, detail=_detail)
        _svg = (
            f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 45 45" width="45" height="45">'
            f'<g fill="{_fill}" stroke="{_stroke}" stroke-width="1.8" stroke-linejoin="round">'
            f"{_body}</g></svg>"
        )
        _b64 = base64.b64encode(_svg.encode("utf-8")).decode("ascii")
        PIECE_DATA_URIS[(_ptype, _is_white)] = f"data:image/svg+xml;base64,{_b64}"

CHECKERS_STONE_URIS = {}
for _is_white in (True, False):
    _fill = "#F9FAFB" if _is_white else "#1F2937"
    _ring = "#9CA3AF" if _is_white else "#4B5563"
    _svg = (
        '<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 45 45" width="45" height="45">'
        f'<circle cx="22.5" cy="22.5" r="16" fill="{_fill}" stroke="#111827" stroke-width="2.2"/>'
        f'<circle cx="22.5" cy="22.5" r="10.5" fill="none" stroke="{_ring}" stroke-width="1.8"/>'
        "</svg>"
    )
    _b64 = base64.b64encode(_svg.encode("utf-8")).decode("ascii")
    CHECKERS_STONE_URIS[_is_white] = f"data:image/svg+xml;base64,{_b64}"

PIECE_VALUES = {
    chess.PAWN: 100,
    chess.KNIGHT: 320,
    chess.BISHOP: 335,
    chess.ROOK: 500,
    chess.QUEEN: 900,
    chess.KING: 0,
}

CENTER_SQUARES = {chess.D4, chess.E4, chess.D5, chess.E5}
EXTENDED_CENTER = {
    chess.C3, chess.D3, chess.E3, chess.F3,
    chess.C4, chess.D4, chess.E4, chess.F4,
    chess.C5, chess.D5, chess.E5, chess.F5,
    chess.C6, chess.D6, chess.E6, chess.F6,
}

PUZZLE_LADDER_BANK = [
    {
        "fen": "r1bqkb1r/pppp1ppp/2n2n2/4p2Q/2B1P3/8/PPPP1PPP/RNB1K1NR w KQkq - 4 4",
        "solution": "Qxf7#",
        "hint": "Scholar's mate finish",
        "hint_ka": "სასკოლო შამათის დასასრული",
        "hint_fr": "Mat du berger final",
    },
    {
        "fen": "6k1/5ppp/8/8/8/8/5PPP/4R1K1 w - - 0 1",
        "solution": "Re8#",
        "hint": "Back rank checkmate",
        "hint_ka": "შამათი ბოლო ჰორიზონტალზე",
        "hint_fr": "Mat du couloir",
    },
    {
        "fen": "r1b1k2r/pppp1ppp/2n2n2/4p3/2B1P3/5N2/PPPP1PPP/RNBQ1RK1 w kq - 6 5",
        "solution": "Ng5",
        "hint": "Attack f7 with Knight & Bishop",
        "hint_ka": "შეუტიეთ f7-ს მხედრითა და კუთხით",
        "hint_fr": "Attaquez f7 avec le cavalier et le fou",
    },
    {
        "fen": "3r1rk1/ppp2ppp/8/8/3q4/8/PPP2PPP/3R1RK1 w - - 0 1",
        "solution": "Rxd4",
        "hint": "Win the queen",
        "hint_ka": "მოიგეთ ლაზიერი",
        "hint_fr": "Gagnez la dame",
    },
    {
        "fen": "r2qkb1r/ppp2ppp/2n5/3p1b2/3P4/2N2N2/PPP2PPP/R1BQKB1R w KQkq - 0 6",
        "solution": "Bb5",
        "hint": "Pin the knight on c6",
        "hint_ka": "გააკავეთ მხედარი c6-ზე",
        "hint_fr": "Clouez le cavalier en c6",
    },
]

ENDGAME_BANK = [
    {
        "title": "K+R vs K",
        "fen": "4k3/8/8/8/8/8/8/4K2R w - - 0 1",
        "desc": "Corner the enemy king with King & Rook.",
        "desc_ka": "შეავიწროვეთ მოწინააღმდეგის მეფე კუთხეში მეფით და ეტლით.",
        "desc_fr": "Acculez le roi adverse au bord avec le roi et la tour.",
    },
    {
        "title": "K+Q vs K",
        "fen": "8/8/8/3k4/8/8/3Q4/3K4 w - - 0 1",
        "desc": "Deliver checkmate cleanly without stalemate.",
        "desc_ka": "გასვით შამათი სუფთად, პატის გარეშე.",
        "desc_fr": "Donnez échec et mat proprement sans pat.",
    },
    {
        "title": "K+P vs K (Opposition)",
        "fen": "8/8/4k3/8/4P3/4K3/8/8 w - - 0 1",
        "desc": "Promote the pawn using opposition.",
        "desc_ka": "გაიყვანეთ პაიკი ოპოზიციის გამოყენებით.",
        "desc_fr": "Promeuvez le pion en utilisant l'opposition.",
    },
    {
        "title": "K+R vs K+P",
        "fen": "8/4p3/4k3/8/8/8/4R3/4K3 w - - 0 1",
        "desc": "Stop the pawn and win with the rook.",
        "desc_ka": "შეაჩერეთ პაიკი და მოიგეთ ეტლით.",
        "desc_fr": "Arrêtez le pion et gagnez avec la tour.",
    },
]

GUESS_MASTER_BANK = [
    {
        "master": "Paul Morphy",
        "event": "Opera Game (1858)",
        "moves": ["e4", "e5", "Nf3", "d6", "d4", "Bg4", "dxe5", "Bxf3", "Qxf3", "dxe5", "Qb3", "Qe7"],
        "style_en": "Rapid development, open center, and punishing early queen/bishop sorties.",
        "style_ka": "სწრაფი განვითარება, ღია ცენტრი და ადრეული უზუსტობების დასჯა.",
        "style_fr": "Développement rapide, centre ouvert et sanction des sorties précoces.",
    },
    {
        "master": "Mikhail Tal",
        "event": "Riga Attack Style",
        "moves": ["e4", "c5", "Nf3", "d6", "d4", "cxd4", "Nxd4", "Nf6", "Nc3", "a6", "Bg5", "e6"],
        "style_en": "Sharp Sicilian imbalances, initiative, and dynamic kingside complications.",
        "style_ka": "მწვავე სიცილიური დისბალანსი, ინიციატივა და დინამიკური შეტევები.",
        "style_fr": "Déséquilibres siciliens tranchants, initiative et complications dynamiques.",
    },
    {
        "master": "Tigran Petrosian",
        "event": "Prophylaxis Masterpiece",
        "moves": ["c4", "e6", "Nc3", "d5", "d4", "Nf6", "cxd5", "exd5", "Bg5", "Be7", "e3", "O-O"],
        "style_en": "Iron Petrosian prophylaxis, solid pawn structure, and neutralizing counterplay.",
        "style_ka": "„რკინის ტიგრანის“ პროფილაქტიკა, მყარი პაიკების სტრუქტურა და კონტრშეტევების ჩახშობა.",
        "style_fr": "Prophylaxie de fer, structure solide et neutralisation du contre-jeu.",
    },
    {
        "master": "Bobby Fischer",
        "event": "Najdorf Precision",
        "moves": ["e4", "c5", "Nf3", "d6", "d4", "cxd4", "Nxd4", "Nf6", "Nc3", "a6", "Bc4", "e6"],
        "style_en": "Razor-sharp concrete calculation, active pieces, and endgame accuracy.",
        "style_ka": "ზუსტი კონკრეტული გათვლა, აქტიური ფიგურები და ენდშპილის სიზუსტე.",
        "style_fr": "Calcul concret précis, pièces actives et exactitude en finale.",
    },
]

DIFF_MAP = {
    "ძალიან მარტივი": "diff_very_easy",
    "Very Easy": "diff_very_easy",
    "მარტივი": "diff_easy",
    "Easy": "diff_easy",
    "საშუალო": "diff_medium",
    "Medium": "diff_medium",
    "რთული": "diff_hard",
    "Hard": "diff_hard",
}


def get_localized_bank_text(item: dict, field_prefix: str, lang: str) -> str:
    localized_key = f"{field_prefix}_{lang}"
    if localized_key in item and item[localized_key]:
        return item[localized_key]
    return item.get(field_prefix, "")