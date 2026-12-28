"""Durable, local score history for exact replay."""
from __future__ import annotations

from hashlib import sha256
import json
from pathlib import Path
import threading
import time


DEFAULT_HISTORY = Path.home() / "Library/Application Support/Piano Player/Pieces"


class PieceHistory:
    """Store generated scores without storing audio or instrument state."""

    def __init__(self, root=DEFAULT_HISTORY, recent_limit=25):
        self.root = Path(root)
        self.recent_limit = recent_limit
        self._lock = threading.RLock()

    def remember(self, piece, settings):
        payload = {"piece": piece, "settings": list(settings)}
        encoded = json.dumps(payload, sort_keys=True, separators=(",", ":")).encode()
        piece_id = sha256(encoded).hexdigest()[:24]
        with self._lock:
            self.root.mkdir(parents=True, exist_ok=True)
            path = self.root / f"{piece_id}.json"
            if not path.exists():
                path.write_bytes(encoded)
            index = self._read_index()
            old = next((item for item in index if item["id"] == piece_id), {})
            item = {
                "id": piece_id,
                "heard_at": time.time(),
                "rating": old.get("rating", "good" if old.get("resonated") else "unmarked"),
                "notes": old.get("notes", []),
            }
            index = [item] + [entry for entry in index if entry["id"] != piece_id]
            self._write_index(self._prune(index))
        return item

    def load(self, piece_id):
        piece_id = self.normalize_id(piece_id)
        path = self.root / f"{piece_id}.json"
        try:
            payload = json.loads(path.read_text())
            piece, settings = payload["piece"], tuple(payload["settings"])
        except (OSError, KeyError, TypeError, json.JSONDecodeError) as exc:
            raise ValueError("That piece is no longer available") from exc
        if not isinstance(piece, dict) or (len(settings) not in (5, 6, 7, 8) and settings[:1] != ('aria',)):
            raise ValueError("That piece could not be replayed")
        return piece, settings

    @staticmethod
    def normalize_id(piece_id):
        if isinstance(piece_id, str):
            piece_id = piece_id.strip().lower()
            if piece_id.startswith("pp-"):
                piece_id = piece_id[3:]
        if not isinstance(piece_id, str) or len(piece_id) != 24 or any(c not in "0123456789abcdef" for c in piece_id):
            raise ValueError("Invalid piece id")
        return piece_id

    def inspect(self, piece_id):
        """Resolve a pasted PP reference to its exact score, settings and feedback."""
        piece_id = self.normalize_id(piece_id)
        piece, settings = self.load(piece_id)
        feedback = next((item for item in self._read_index() if item.get("id") == piece_id), {})
        return {"reference": f"PP-{piece_id}", "piece": piece, "settings": list(settings),
                "feedback": feedback, "score_path": str(self.root / f"{piece_id}.json")}

    def set_feedback(self, piece_id, rating, notes=None):
        # Validate the score exists before retaining a stale or fabricated id.
        piece_id = self.normalize_id(piece_id)
        self.load(piece_id)
        if rating not in ("unmarked", "good", "bad"):
            raise ValueError("Feedback rating must be unmarked, good, or bad")
        if notes is not None:
            if not isinstance(notes, list) or len(notes) > 100:
                raise ValueError("Feedback notes must be a list of at most 100 items")
            cleaned = []
            for note in notes:
                if not isinstance(note, dict):
                    raise ValueError("Each feedback note must be an object")
                seconds, reason = note.get("seconds"), note.get("reason")
                if (isinstance(seconds, bool) or not isinstance(seconds, (int, float))
                        or seconds < 0 or seconds > 24 * 60 * 60):
                    raise ValueError("Feedback note time is invalid")
                if not isinstance(reason, str) or not reason.strip() or len(reason) > 1000:
                    raise ValueError("Feedback note reason must be 1–1000 characters")
                cleaned.append({"seconds": round(float(seconds), 3), "reason": reason.strip()})
            notes = cleaned
        with self._lock:
            index = self._read_index()
            found = False
            for item in index:
                if item["id"] == piece_id:
                    item["rating"] = rating
                    item.pop("resonated", None)
                    if notes is not None:
                        item["notes"] = notes
                    found = True
            if not found:
                raise ValueError("That piece is no longer in history")
            self._write_index(self._prune(index))

    def set_resonated(self, piece_id, value):
        """Compatibility wrapper for the original two-state feedback UI."""
        self.set_feedback(piece_id, "good" if value else "unmarked")

    def collect_feedback(self):
        """Return rated examples and their exact score paths for a later analysis pass."""
        with self._lock:
            return [dict(item, score_path=str(self.root / f"{item['id']}.json"))
                    for item in self._read_index()
                    if item.get("rating", "good" if item.get("resonated") else "unmarked") != "unmarked"
                    or item.get("notes")]

    def _read_index(self):
        try:
            value = json.loads((self.root / "index.json").read_text())
            return value if isinstance(value, list) else []
        except (OSError, json.JSONDecodeError):
            return []

    def _write_index(self, index):
        self.root.mkdir(parents=True, exist_ok=True)
        temporary = self.root / "index.json.tmp"
        temporary.write_text(json.dumps(index, separators=(",", ":")))
        temporary.replace(self.root / "index.json")

    def _prune(self, index):
        kept, recent = [], 0
        for item in index:
            retained = (item.get("rating", "good" if item.get("resonated") else "unmarked") != "unmarked"
                        or bool(item.get("notes")))
            if retained or recent < self.recent_limit:
                kept.append(item)
                if not retained:
                    recent += 1
            else:
                try:
                    (self.root / f"{item['id']}.json").unlink()
                except OSError:
                    pass
        return kept
