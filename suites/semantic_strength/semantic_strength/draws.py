"""The five planned draws per item and the completed-draw JSONL format."""

import json
from dataclasses import dataclass

METHOD_DRAWS = {
    "single_pass": ((1, 1),),
    "same_wording": ((1, 1), (1, 2), (1, 3)),
    "varied_wording": ((1, 1), (2, 1), (3, 1)),
}
SLOTS = tuple(dict.fromkeys(slot for slots in METHOD_DRAWS.values() for slot in slots))


@dataclass(frozen=True)
class Draw:
    item_id: str
    model: str
    config_id: str
    wording: int
    replicate: int

    def __post_init__(self):
        for field in (self.item_id, self.model, self.config_id):
            if not isinstance(field, str) or not field.strip() or "|" in field:
                raise ValueError(f"invalid component of draw identifier: {field!r}")
        if (type(self.wording) is not int or type(self.replicate) is not int
                or (self.wording, self.replicate) not in SLOTS):
            raise ValueError(f"unknown draw slot: {(self.wording, self.replicate)}")

    @property
    def draw_id(self):
        return f"{self.item_id}|{self.model}|{self.config_id}|w{self.wording}|r{self.replicate}"


def planned_draws(item_ids, model, config_id):
    return [Draw(item, model, config_id, wording, replicate)
            for item in item_ids for wording, replicate in SLOTS]


def validate_record(record):
    """Return the draw described by one completed record, including invalid model text."""
    draw = Draw(*(record[field] for field in ("item_id", "model", "config_id", "wording", "replicate")))
    if record["draw_id"] != draw.draw_id:
        raise ValueError(f"draw identifier disagrees with its fields: {record['draw_id']}")
    if not isinstance(record["raw_text"], str):
        raise ValueError(f"{draw.draw_id}: raw_text must be a string")
    if not isinstance(record["completed_at"], str) or not record["completed_at"].strip():
        raise ValueError(f"{draw.draw_id}: missing completion timestamp")
    attempt_count(record)
    return draw


def attempt_count(record):
    attempts = record["attempts"]
    if isinstance(attempts, list):
        attempts = len(attempts)
    if type(attempts) is not int or attempts < 1:
        raise ValueError(f"{record['draw_id']}: expected at least one recorded attempt")
    return attempts


def read_jsonl(stream):
    rows = []
    for line_number, line in enumerate(stream, 1):
        try:
            row = json.loads(line)
            if not isinstance(row, dict):
                raise ValueError("expected a JSON object")
        except ValueError as error:
            raise ValueError(f"line {line_number}: {error}") from error
        rows.append(row)
    return rows


def index_draws(records):
    indexed = {}
    for record in records:
        draw = validate_record(record)
        if draw in indexed:
            raise ValueError(f"duplicate draw: {draw.draw_id}")
        indexed[draw] = record
    return indexed
