"""Rank related journals by subject overlap and bibliometric proximity."""

import json
import math
import sqlite3
import zlib
from contextlib import closing
from functools import lru_cache
from itertools import batched
from pathlib import Path

import catalogue

PEER_LIMIT = 24
MINIMUM_SCORE = 0.32
MINIMUM_OVERLAP = 0.04


def overlap(first, second):
    common = sum(min(share, second[topic]) for topic, share in first.items() if topic in second)
    return common / (2 - common)


def field_proximity(reference_fields, fields):
    shared = [(reference_fields[field["id"]], field) for field in fields if field["id"] in reference_fields]
    if not shared:
        return 0.5, 0.5

    quartile_distance = sum(abs(first["quartile"] - second["quartile"]) for first, second in shared)
    rank_distance = sum(abs((first["rank"] - 1) / (first["total"] - 1)
                            - (second["rank"] - 1) / (second["total"] - 1))
                        for first, second in shared)
    return 1 - quartile_distance / (3 * len(shared)), 1 - rank_distance / len(shared)


def citation_proximity(reference_citedness, candidate_citedness):
    if reference_citedness is None:
        return 1.0
    if candidate_citedness is None:
        return 0.55

    log_gap = math.log2((1 + reference_citedness) / (1 + candidate_citedness))
    return 1 / (1 + (log_gap / 1.15)**2)


def recommend(reference):
    rows, notice = cached_peers(reference, str(catalogue.DATA))
    return [dict(row) for row in rows], notice


@lru_cache(maxsize=128)
def cached_peers(reference, source):
    try:
        with closing(sqlite3.connect((Path(source) / "journals.sqlite3").as_uri() + "?mode=ro&immutable=1", uri=True)) as connection:
            seed = connection.execute("SELECT score, profile, fields FROM peer_profiles WHERE id=?", (reference,)).fetchone()
            if seed is None:
                if not connection.execute("SELECT 1 FROM journals WHERE id=?", (reference,)).fetchone():
                    raise KeyError(reference)
                return [], "Topic profile unavailable for this journal."
            citedness, raw_profile, fields = seed
            profile = json.loads(zlib.decompress(raw_profile))
            reference_fields = {field["id"]: field for field in json.loads(fields)}
            records = peer_records(connection, reference, profile)
            rows = select_peers(citedness, reference_fields, profile, records)
            for row in rows:
                topic = row.pop("recommendation_topic")
                row["recommendation_reason"] = connection.execute("SELECT name FROM topic_names WHERE id=?", (topic,)).fetchone()[0]
            return rows, None
    except (sqlite3.Error, zlib.error) as error:
        raise ValueError("Related journal data unavailable") from error


@lru_cache(maxsize=32)
def reference_scope(reference, source):
    try:
        with closing(sqlite3.connect((Path(source) / "journals.sqlite3").as_uri() + "?mode=ro&immutable=1", uri=True)) as connection:
            seed = connection.execute("SELECT profile FROM peer_profiles WHERE id=?", (reference,)).fetchone()
            if seed is None:
                return {}
            profile = json.loads(zlib.decompress(seed[0]))
            scope = {}
            for key, _, _, packed, _ in peer_records(connection, reference, profile):
                similarity = overlap(profile, json.loads(zlib.decompress(packed)))
                if similarity >= MINIMUM_OVERLAP:
                    scope[key] = similarity
            return scope
    except (sqlite3.Error, zlib.error) as error:
        raise ValueError("Related journal data unavailable") from error


def peer_records(connection, reference, profile):
    columns = "SELECT id, level, score, profile, fields FROM peer_profiles"
    if not connection.execute("SELECT 1 FROM sqlite_schema WHERE type='table' AND name='peer_postings'").fetchone():
        yield from connection.execute(columns + " WHERE id<>?", (reference,))
        return

    candidates = set()
    for topics in batched(profile, 500):
        placeholders = ",".join("?" for _ in topics)
        query = f"SELECT journal_ids FROM peer_postings WHERE topic IN ({placeholders})"
        for (raw_ids,) in connection.execute(query, topics):
            candidates.update(json.loads(zlib.decompress(raw_ids)))

    candidates.discard(reference)
    for keys in batched(sorted(candidates), 500):
        placeholders = ",".join("?" for _ in keys)
        yield from connection.execute(f"{columns} WHERE id IN ({placeholders})", keys)


def select_peers(reference_citedness, reference_fields, profile, records):
    candidates = []
    for key, level, citedness, raw_profile, fields in records:
        citation_fit = citation_proximity(reference_citedness, citedness)
        penalty = 0.05 if level == 0 else 0
        # Topic and field factors cannot exceed one apart from rounding.
        if citation_fit - penalty < MINIMUM_SCORE - 1e-12:
            continue

        other = json.loads(zlib.decompress(raw_profile))
        similarity = overlap(profile, other)
        if similarity < MINIMUM_OVERLAP:
            continue
        topic_fit = math.sqrt(similarity)
        if topic_fit * citation_fit - penalty < MINIMUM_SCORE - 1e-12:
            continue

        quartile, field_rank = field_proximity(reference_fields, json.loads(fields))
        # shortcut: heuristic weights pending researcher relevance review
        score = topic_fit * (0.80 + 0.08 * quartile + 0.12 * field_rank) * citation_fit - penalty
        if score < MINIMUM_SCORE:
            continue

        shared_topic = min(profile.keys() & other.keys(), key=lambda topic: (-min(profile[topic], other[topic]), topic))
        candidates.append((-score, -similarity, key, shared_topic, level))

    candidates.sort()
    return [{"jufo_id": key, "level": level, "is_active": True, "recommendation_topic": topic}
            for _, _, key, topic, level in candidates[:PEER_LIMIT]]
