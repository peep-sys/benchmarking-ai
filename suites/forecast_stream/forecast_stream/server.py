"""Evaluator-side interactive server and durable, first-answer transcripts."""

import fcntl
import hashlib
import json
import sqlite3
from collections import defaultdict
from contextlib import contextmanager
from datetime import datetime, timezone
from pathlib import Path

from .generator import generate
from .renderer import frame_bank, question_text, render

WORLD = Path(__file__).resolve().parents[1] / "spec" / "world.md"


def draft_briefing():
    section = WORLD.read_text().split("## 9. Draft briefing for the agent\n", 1)[1].split("\n## ", 1)[0]
    return "\n".join(line[2:].replace("`", "") for line in section.splitlines() if line.startswith("> "))


def from_mapping(mapping, episode_id):
    mapping = Path(mapping)
    entries = json.loads(mapping.read_text())
    row = entries[episode_id]
    if row.get("counterpart"):
        base = entries.get(row.get("base_episode_id"))
        if (not base or base.get("counterpart") or (base["level"], base["seed"]) != (row["level"], row["seed"])
                or base.get("private_frames") != row.get("private_frames")):
            raise ValueError("a counterpart needs its matching mapped base, seed, level and frame bank")
    episode = generate(row["level"], row["seed"], row.get("counterpart"),
                       episode_id=episode_id, base_episode_id=row.get("base_episode_id"))
    frames = row.get("private_frames")
    return episode, frame_bank(mapping.parent / frames if frames else None)


class EpisodeSession:
    """One visible window at a time. An invalid probability still consumes the question."""

    def __init__(self, episode, bank=None, briefing=None):
        self.episode_id = episode["episode_id"]
        self.briefing = draft_briefing() if briefing is None else briefing
        self.windows = []
        sources = {s["source_id"]: s for s in episode["sources"]}
        events = {e["event_id"]: e for e in episode["events"]}
        questions = defaultdict(list)
        for q in episode["questions"]:
            questions[q["after_message_index"]].append(q)
        lines = []
        for m in render(episode, bank):
            lines.append(f'[{m["index"]:04}] {m["text"]}')
            for q in questions[m["index"]]:
                lines.append(question_text(q, sources, events))
                self.windows.append((q["question_id"], lines))
                lines = []
        self.windows.append((None, lines))
        self.position = 0
        self.fingerprint = hashlib.sha256(json.dumps(
            [episode, self.briefing, self.windows], ensure_ascii=False, sort_keys=True
        ).encode()).hexdigest()

    def window(self):
        return self.windows[self.position]

    def accept(self, line):
        expected, _ = self.window()
        parts = line.split(maxsplit=1)
        if expected is None or not parts or parts[0] != expected:
            raise ValueError(f"expected {expected}")
        self.position += 1
        return parts[1] if len(parts) == 2 else ""


def now():
    return datetime.now(timezone.utc).isoformat(timespec="microseconds")


@contextmanager
def writer(path, session):
    path = Path(path).resolve()
    # On macOS, flock on the database interferes with SQLite's own locks.
    # Keep the sidecar in place so every server locks the same inode.
    with open(f"{path}.server.lock", "a+b") as lock:
        try:
            fcntl.flock(lock, fcntl.LOCK_EX | fcntl.LOCK_NB)
        except BlockingIOError as exc:
            raise ValueError("this transcript already has a running server") from exc
        db = sqlite3.connect(path)
        try:
            db.executescript("""
                CREATE TABLE IF NOT EXISTS run (singleton INTEGER PRIMARY KEY CHECK(singleton=1),
                    episode_id TEXT NOT NULL, fingerprint TEXT NOT NULL);
                CREATE TABLE IF NOT EXISTS io (seq INTEGER PRIMARY KEY, at TEXT NOT NULL,
                    kind TEXT NOT NULL, question_id TEXT, text TEXT NOT NULL, raw_text TEXT);
                CREATE UNIQUE INDEX IF NOT EXISTS first_answer ON io(question_id) WHERE kind='answer';
            """)
            with db:
                db.execute("INSERT OR IGNORE INTO run VALUES (1,?,?)", (session.episode_id, session.fingerprint))
            if db.execute("SELECT episode_id, fingerprint FROM run").fetchone() != (session.episode_id, session.fingerprint):
                raise ValueError("transcript belongs to a different episode, briefing or rendering")
            for (line,) in db.execute("SELECT text FROM io WHERE kind='answer' ORDER BY seq"):
                session.accept(line)
            yield db
        finally:
            db.close()


def log(db, kind, text, qid=None, raw=None):
    db.execute("INSERT INTO io(at,kind,question_id,text,raw_text) VALUES (?,?,?,?,?)",
               (now(), kind, qid, text, raw))


def serve(session, transcript, incoming, outgoing):
    """Commit each visible batch before writing it, and each answer before releasing its successor."""
    with writer(transcript, session) as db:
        def send(lines, qid):
            with db:
                for line in lines:
                    log(db, "sent", line, qid)
            for line in lines:
                print(line, file=outgoing)
            outgoing.flush()

        if db.execute("SELECT 1 FROM io WHERE kind='complete'").fetchone():
            return
        send(["BRIEFING", *session.briefing.splitlines(), "END BRIEFING"], None)
        while True:
            qid, lines = session.window()
            send(lines, qid)
            if qid is None:
                with db:
                    log(db, "complete", "")
                return
            for line in incoming:
                line = line.removesuffix("\n").removesuffix("\r")
                try:
                    raw = session.accept(line)
                except ValueError:
                    with db:
                        log(db, "rejected", line, qid)
                    send([f"EXPECTED {qid}"], qid)
                    continue
                with db:
                    log(db, "answer", line, qid, raw)
                break
            else:
                return


def transcript_answers(path, session):
    uri = Path(path).resolve().as_uri() + "?mode=ro"
    db = sqlite3.connect(uri, uri=True)
    try:
        with db:
            if db.execute("SELECT episode_id, fingerprint FROM run").fetchone() != (session.episode_id, session.fingerprint):
                raise ValueError("transcript does not match regenerated episode, briefing or rendering")
            return [dict(question_id=qid, raw_text=text) for qid, text in db.execute(
                "SELECT question_id, raw_text FROM io WHERE kind='answer' ORDER BY seq")]
    finally:
        db.close()
