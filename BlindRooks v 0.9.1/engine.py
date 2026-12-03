import io
import os
import math
import wave
import random
import struct
import subprocess
import threading
import chess
import chess.engine

try:
    import winsound
except ImportError:
    winsound = None

from config import PIECE_VALUES, CENTER_SQUARES, EXTENDED_CENTER

ELO_LEVELS = [200, 400, 600, 800, 1000, 1200, 1400, 1600, 1800, 2000, 2200, 2400, 2600, 2800, 3000, 3200]


class SimpleChessEngine:
    def __init__(self):
        self._sf_engine = None
        self._sf_lock = threading.Lock()
        self._sf_path = self._find_stockfish_binary()

    def _find_stockfish_binary(self):
        base_dir = os.path.dirname(os.path.abspath(__file__))
        candidates = [
            os.path.join(base_dir, "stockfish.exe"),
            os.path.join(base_dir, "stockfish", "stockfish.exe"),
            os.path.join(base_dir, "stockfish"),
        ]
        for path in candidates:
            if os.path.isfile(path):
                return path
        for fname in os.listdir(base_dir):
            low = fname.lower()
            if low.startswith("stockfish") and low.endswith(".exe"):
                return os.path.join(base_dir, fname)
        return None

    def is_stockfish_available(self) -> bool:
        if not self._sf_path or not os.path.isfile(self._sf_path):
            self._sf_path = self._find_stockfish_binary()
        return bool(self._sf_path)

    def _get_stockfish(self):
        if not self.is_stockfish_available():
            return None
        if self._sf_engine is None:
            try:
                eng = chess.engine.SimpleEngine.popen_uci(self._sf_path)
                # სუსტი კომპიუტერისთვის მსუბუქი რესურსების დაყენება
                cfg = {}
                if "Threads" in eng.options:
                    cfg["Threads"] = 1
                if "Hash" in eng.options:
                    cfg["Hash"] = 16
                if cfg:
                    eng.configure(cfg)
                self._sf_engine = eng
            except Exception:
                self._sf_engine = None
        return self._sf_engine

    def evaluate(self, board: chess.Board, detailed: bool = False) -> int:
        if board.is_checkmate():
            return -99999 if board.turn == chess.WHITE else 99999
        if board.is_stalemate() or board.is_insufficient_material() or board.can_claim_threefold_repetition():
            return 0
        score = 0
        for sq, piece in board.piece_map().items():
            val = PIECE_VALUES.get(piece.piece_type, 0)
            if detailed:
                if piece.piece_type == chess.PAWN:
                    rank = chess.square_rank(sq)
                    adv = rank if piece.color == chess.WHITE else (7 - rank)
                    val += adv * 12
                if sq in CENTER_SQUARES:
                    val += 28
                elif sq in EXTENDED_CENTER:
                    val += 12
            score += val if piece.color == chess.WHITE else -val
        if detailed:
            turn_sign = 1 if board.turn == chess.WHITE else -1
            score += turn_sign * board.legal_moves.count() * 4
        return score

    def _order_moves(self, board: chess.Board, moves):
        def _priority(m: chess.Move):
            p = 0
            if board.is_capture(m):
                victim = board.piece_at(m.to_square)
                attacker = board.piece_at(m.from_square)
                v_val = PIECE_VALUES.get(victim.piece_type, 100) if victim else 100
                a_val = PIECE_VALUES.get(attacker.piece_type, 100) if attacker else 100
                p += 1000 + v_val * 10 - a_val
            if m.promotion:
                p += 800
            if board.gives_check(m):
                p += 250
            if m.to_square in CENTER_SQUARES:
                p += 40
            return p
        return sorted(moves, key=_priority, reverse=True)

    def _minimax(self, board: chess.Board, depth: int, alpha: int, beta: int, maximizing: bool, detailed: bool):
        if depth == 0 or board.is_game_over():
            return self.evaluate(board, detailed=detailed)
        ordered = self._order_moves(board, list(board.legal_moves))
        if maximizing:
            best = -1000000
            for move in ordered:
                board.push(move)
                val = self._minimax(board, depth - 1, alpha, beta, False, detailed)
                board.pop()
                best = max(best, val)
                alpha = max(alpha, best)
                if beta <= alpha:
                    break
            return best
        best = 1000000
        for move in ordered:
            board.push(move)
            val = self._minimax(board, depth - 1, alpha, beta, True, detailed)
            board.pop()
            best = min(best, val)
            beta = min(beta, best)
            if beta <= alpha:
                break
        return best

    def _fallback_choose_move(self, board: chess.Board, elo: int) -> chess.Move | None:
        legal = list(board.legal_moves)
        if not legal:
            return None
        if elo <= 400:
            if random.random() < 0.75:
                return random.choice(legal)
            depth, detailed = 1, False
        elif elo <= 800:
            if random.random() < 0.45:
                return random.choice(legal)
            depth, detailed = 1, False
        elif elo <= 1400:
            depth, detailed = 2, False
        else:
            depth, detailed = 3, True

        maximizing = board.turn == chess.WHITE
        scored = []
        for move in self._order_moves(board, legal):
            board.push(move)
            val = self._minimax(board, depth - 1, -1000000, 1000000, not maximizing, detailed)
            board.pop()
            scored.append((val, move))
        scored.sort(key=lambda item: item[0], reverse=maximizing)
        if elo <= 1000 and len(scored) > 1 and random.random() < 0.35:
            return scored[1][1]
        return scored[0][1]

    def choose_move(self, board: chess.Board, elo_or_diff=1200) -> chess.Move | None:
        legal = list(board.legal_moves)
        if not legal:
            return None

        if isinstance(elo_or_diff, str):
            legacy_map = {"easy": 600, "medium": 1400, "hard": 2400}
            elo = legacy_map.get(elo_or_diff.lower(), 1200)
        else:
            elo = max(200, min(3200, int(elo_or_diff)))

        with self._sf_lock:
            sf = self._get_stockfish()
            if sf is not None:
                try:
                    # 200-1200 Elo: Stockfish მინიმალურ სიძლიერეზე + კონტროლირებადი შემთხვევითი შეცდომები
                    if elo < 1350:
                        blunder_chance = max(0.08, (1350 - elo) / 1350.0 * 0.72)
                        if random.random() < blunder_chance:
                            return random.choice(legal)
                        cfg = {}
                        if "UCI_LimitStrength" in sf.options:
                            cfg["UCI_LimitStrength"] = True
                        if "UCI_Elo" in sf.options:
                            min_elo = sf.options["UCI_Elo"].min or 1320
                            cfg["UCI_Elo"] = min_elo
                        if cfg:
                            sf.configure(cfg)
                        res = sf.play(board, chess.engine.Limit(time=0.06, depth=4))
                        if res.move in board.legal_moves:
                            return res.move

                    # 1400-3000 Elo: ზუსტი UCI_Elo რეიტინგი
                    elif elo <= 3000:
                        cfg = {}
                        if "UCI_LimitStrength" in sf.options:
                            cfg["UCI_LimitStrength"] = True
                        if "UCI_Elo" in sf.options:
                            opt = sf.options["UCI_Elo"]
                            clamped_elo = max(opt.min or 1320, min(opt.max or 3190, elo))
                            cfg["UCI_Elo"] = clamped_elo
                        if cfg:
                            sf.configure(cfg)
                        think_time = 0.08 + ((elo - 1400) / 1600.0) * 0.22
                        res = sf.play(board, chess.engine.Limit(time=think_time))
                        if res.move in board.legal_moves:
                            return res.move

                    # 3200 (Max): სრული ძალა შეზღუდული დროით (სუსტი კომპიუტერისთვის უსაფრთხო)
                    else:
                        cfg = {}
                        if "UCI_LimitStrength" in sf.options:
                            cfg["UCI_LimitStrength"] = False
                        if "Skill Level" in sf.options:
                            cfg["Skill Level"] = 20
                        if cfg:
                            sf.configure(cfg)
                        res = sf.play(board, chess.engine.Limit(time=0.40))
                        if res.move in board.legal_moves:
                            return res.move
                except Exception:
                    try:
                        self._sf_engine.quit()
                    except Exception:
                        pass
                    self._sf_engine = None

        return self._fallback_choose_move(board, elo)


class SoundEngine:
    def __init__(self):
        self._tts_proc = None
        self._tts_lock = threading.Lock()
        self.sounds = {
            "move": self._build_tone([(280, 0.055, 0.45)]),
            "capture": self._build_tone([(190, 0.045, 0.55), (340, 0.06, 0.5)]),
            "check": self._build_tone([(580, 0.07, 0.5), (760, 0.09, 0.5)]),
            "error": self._build_tone([(160, 0.11, 0.55), (125, 0.14, 0.55)]),
            "victory": self._build_tone([(523, 0.09, 0.45), (659, 0.09, 0.45), (784, 0.18, 0.5)]),
        }

    def _build_tone(self, notes):
        sample_rate = 22050
        buf = io.BytesIO()
        with wave.open(buf, "wb") as wf:
            wf.setnchannels(1)
            wf.setsampwidth(2)
            wf.setframerate(sample_rate)
            frames = bytearray()
            for freq, duration, volume in notes:
                total_samples = int(sample_rate * duration)
                for i in range(total_samples):
                    env = min(1.0, i / 120.0) * max(0.0, 1.0 - (i / total_samples))
                    val = int(32767 * volume * env * math.sin(2.0 * math.pi * freq * i / sample_rate))
                    frames.extend(struct.pack("<h", val))
            wf.writeframes(bytes(frames))
        return buf.getvalue()

    def play_fx(self, kind):
        if not winsound or kind not in self.sounds:
            return
        wav_bytes = self.sounds[kind]
        threading.Thread(
            target=lambda: winsound.PlaySound(wav_bytes, winsound.SND_MEMORY),
            daemon=True,
        ).start()

    def san_to_spoken(self, san):
        clean = san.replace("+", "").replace("#", "")
        suffix = ", checkmate" if "#" in san else (", check" if "+" in san else "")
        if clean == "O-O":
            return "Castles kingside" + suffix
        if clean == "O-O-O":
            return "Castles queenside" + suffix
        piece_names = {"N": "Knight", "B": "Bishop", "R": "Rook", "Q": "Queen", "K": "King"}
        promo = ""
        if "=" in clean:
            clean, p_char = clean.split("=")
            promo = f", promotes to {piece_names.get(p_char, p_char)}"
        takes = " takes " if "x" in clean else " to "
        if clean[0] in piece_names:
            piece = piece_names[clean[0]]
            rest = clean[1:].replace("x", "")
            phrase = f"{piece} {rest[0]}{takes}{rest[1:]}" if len(rest) == 3 else f"{piece}{takes}{rest}"
        elif "x" in clean:
            sf, ds = clean.split("x")
            phrase = f"{sf} takes {ds}"
        else:
            phrase = clean
        return phrase + promo + suffix

    def speak_text(self, text):
        if not text or os.name != "nt":
            return
        safe_phrase = text.replace("'", "").replace("\n", " ").strip()
        if not safe_phrase:
            return
        ps_cmd = (
            "Add-Type -AssemblyName System.Speech; "
            "$s = New-Object System.Speech.Synthesis.SpeechSynthesizer; "
            "$s.Rate = 1; "
            f"$s.Speak('{safe_phrase}');"
        )

        def _run():
            with self._tts_lock:
                if self._tts_proc and self._tts_proc.poll() is None:
                    try:
                        self._tts_proc.kill()
                    except Exception:
                        pass
                try:
                    self._tts_proc = subprocess.Popen(
                        ["powershell", "-NoProfile", "-Command", ps_cmd],
                        stdout=subprocess.DEVNULL,
                        stderr=subprocess.DEVNULL,
                        creationflags=0x08000000,
                    )
                except Exception:
                    pass

        threading.Thread(target=_run, daemon=True).start()

    def speak_san(self, san):
        if san:
            self.speak_text(self.san_to_spoken(san))