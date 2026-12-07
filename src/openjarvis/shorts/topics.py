"""Topic bank for Shorts: a queue of subjects plus a record of what was used.

The channel performs best on famous myth and literature subjects told
"twist first" (the surprising fact in the first line). Seed topics follow
that pattern: a well-known subject plus the angle that makes it surprising.
"""

from __future__ import annotations

import json
from dataclasses import dataclass
from datetime import datetime, timezone
from pathlib import Path
from typing import List, Optional

SEED_TOPICS: List[str] = [
    "Pinocchio: in the original he kills the talking cricket",
    "The Little Mermaid: Andersen's ending has no prince and no wedding",
    "Cinderella: in the Grimm version the stepsisters cut off their toes",
    "Sleeping Beauty: the oldest version has no true love's kiss",
    "Medusa: she was punished for something done to her",
    "Pandora: it was a jar, not a box",
    "Icarus: his father warned him about flying too low as well",
    "Achilles: the heel story is not in the Iliad",
    "Frankenstein: the creature has no name and reads Milton",
    "Dracula: he walks around in daylight in the novel",
    "Sherlock Holmes: he never says 'Elementary, my dear Watson'",
    "Peter Pan: he 'thins out' the Lost Boys when they grow up",
    "Snow White: the Grimm queen is made to dance in red-hot iron shoes",
    "King Midas: he also got donkey ears",
    "Hercules: his labours were penance for killing his own family",
    "Thor: in the myths his hammer has a short handle because of Loki",
    "Robin Hood: the earliest ballads never mention giving to the poor",
    "Alice in Wonderland: the book never calls him the Mad Hatter",
    "Romeo and Juliet: the whole story takes about four days",
    "The Odyssey: Odysseus is gone 20 years, only 10 are the war",
]


@dataclass
class TopicBank:
    """A file-backed topic queue.

    ``path`` is a JSON file ``{"queue": [...], "used": [{"topic", "at"}]}``.
    A missing file starts from :data:`SEED_TOPICS`.
    """

    path: Path

    def _load(self) -> dict:
        if self.path.exists():
            return json.loads(self.path.read_text(encoding="utf-8"))
        return {"queue": list(SEED_TOPICS), "used": []}

    def _save(self, data: dict) -> None:
        self.path.parent.mkdir(parents=True, exist_ok=True)
        self.path.write_text(
            json.dumps(data, indent=2, ensure_ascii=False), encoding="utf-8"
        )

    def queue(self) -> List[str]:
        return list(self._load()["queue"])

    def used(self) -> List[str]:
        return [u["topic"] for u in self._load()["used"]]

    def add(self, topic: str) -> None:
        data = self._load()
        topic = topic.strip()
        if topic and topic not in data["queue"]:
            data["queue"].append(topic)
        self._save(data)

    def peek(self) -> Optional[str]:
        q = self._load()["queue"]
        return q[0] if q else None

    def mark_used(self, topic: str) -> None:
        """Remove *topic* from the queue (if present) and record it as used."""
        data = self._load()
        data["queue"] = [t for t in data["queue"] if t != topic]
        data["used"].append(
            {"topic": topic, "at": datetime.now(timezone.utc).isoformat()}
        )
        self._save(data)
