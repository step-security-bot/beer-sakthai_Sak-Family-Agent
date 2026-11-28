"""Tests for the MemoryStore public API and snapshot helpers."""

from __future__ import annotations

import json
import re
import sqlite3
from typing import Any

import pytest

from sakthai.memory.store import (
    SNAPSHOT_VERSION,
    Fact,
    MemoryStore,
    Observation,
    _tokenize,
    snapshot_to_csv,
    snapshot_to_jsonl,
)


def test_add_and_list_facts(store: MemoryStore) -> None:
    fid = store.add_fact("likes tea", kind="pref", key="drink")
    assert isinstance(fid, int)
    facts = store.list_facts()
    assert len(facts) == 1
    assert facts[0].value == "likes tea"
    assert facts[0].kind == "pref"
    assert facts[0].key == "drink"


def test_healthcheck_ok(store: MemoryStore) -> None:
    assert store.healthcheck() == "ok"


def test_get_and_delete_by_key(store: MemoryStore) -> None:
    store.add_fact("dark", kind="pref", key="theme")
    assert store.get_fact_by_key("pref", "theme").value == "dark"
    assert store.delete_facts_by_key("pref", "theme") == 1
    assert store.get_fact_by_key("pref", "theme") is None


def test_tags_round_trip_and_search(store: MemoryStore) -> None:
    store.add_fact("ticket work", tags=["work", "work", " "])
    facts = store.search_by_tag("work")
    assert len(facts) == 1
    assert facts[0].tags == ["work"]  # de-duplicated, blanks dropped


def test_update_fact_requires_value(store: MemoryStore) -> None:
    fid = store.add_fact("first")
    assert store.update_fact(fid, "second") is True
    assert store.list_facts()[0].value == "second"
    assert store.update_fact(999, "missing") is False
    with pytest.raises(ValueError):
        store.update_fact(fid, "   ")


def test_observation_validation_and_ordering(store: MemoryStore) -> None:
    store.add_observation("low", weight=0.1)
    store.add_observation("high", weight=5.0)
    top = store.top_observations()
    assert [o.summary for o in top] == ["high", "low"]
    with pytest.raises(ValueError):
        store.add_observation("  ")


def test_search_memory_escapes_wildcards(store: MemoryStore) -> None:
    store.add_fact("100% sure")
    store.add_fact("nope")
    facts, _ = store.search_memory("100%")
    assert len(facts) == 1
    assert facts[0].value == "100% sure"


def test_render_prompt_block(store: MemoryStore) -> None:
    assert store.render_prompt_block() == ""
    store.add_fact("uses vim", kind="pref")
    store.add_observation("works late")
    block = store.render_prompt_block()
    assert "SakThai personal memory" in block
    assert "uses vim" in block
    assert "works late" in block


def test_render_prompt_block_query_ranks_relevant_fact_over_recent_one(
    store: MemoryStore,
) -> None:
    """A fact relevant to the query beats a more recent irrelevant one."""
    store.add_fact("the user's dog is named Rex", kind="preference")
    store.add_fact("the user's favorite color is blue", kind="preference")
    block = store.render_prompt_block(fact_limit=1, query="what is the dog's name")
    assert "Rex" in block
    assert "blue" not in block


def test_render_prompt_block_query_is_case_insensitive(store: MemoryStore) -> None:
    store.add_fact("the user's dog is named Rex", kind="preference")
    block = store.render_prompt_block(fact_limit=1, query="REX")
    assert "Rex" in block


def test_render_prompt_block_blank_query_matches_no_query(store: MemoryStore) -> None:
    store.add_fact("the user's dog is named Rex", kind="preference")
    store.add_fact("the user's favorite color is blue", kind="preference")
    assert store.render_prompt_block(query="   ") == store.render_prompt_block()
    assert store.render_prompt_block(query=None) == store.render_prompt_block()


def test_render_prompt_block_nonmatching_query_falls_back_to_recency(
    store: MemoryStore,
) -> None:
    """A task unrelated to any stored fact (the common case) must match
    today's plain recency output exactly, not come back empty or reordered."""
    store.add_fact("the user's dog is named Rex", kind="preference")
    store.add_fact("the user's favorite color is blue", kind="preference")
    assert store.render_prompt_block(query="hi there") == store.render_prompt_block()


def test_render_prompt_block_query_on_empty_store_returns_empty(
    store: MemoryStore,
) -> None:
    assert store.render_prompt_block(query="anything") == ""


def test_render_prompt_block_tied_scores_preserve_recency_order(
    store: MemoryStore,
) -> None:
    """Two facts that score equally keep the newest-first order."""
    store.add_fact("project alpha status: green", kind="status")
    store.add_fact("project beta status: green", kind="status")
    block = store.render_prompt_block(fact_limit=1, query="status")
    assert "beta" in block
    assert "alpha" not in block


def test_render_prompt_block_stopword_only_overlap_falls_back_to_recency(
    store: MemoryStore,
) -> None:
    """A query like "what time is it" shares nothing but stopwords with a
    stored fact and must not rank it above the recency window — reproduces
    the bug where unfiltered stopwords ("is", "it") let an old, unrelated
    fact outscore and displace truly-unrelated, newer facts."""
    store.add_fact("the user is a vegetarian", kind="preference")
    for i in range(30):
        store.add_fact(f"note number {i} about something unrelated", kind="note")
    assert store.render_prompt_block(query="what time is it") == store.render_prompt_block()


def test_render_prompt_block_query_match_fills_remaining_slots_with_recency(
    store: MemoryStore,
) -> None:
    """One query match is ranked first; the rest of ``fact_limit`` is filled
    by the newest non-matching candidates rather than shrinking the block
    down to just the single match (see the comment on ``_rank_by_relevance``
    documenting this as a deliberate deviation from the design doc's literal
    "drop zero-score candidates" wording)."""
    store.add_fact("the user's favorite snack is pretzels", kind="preference")
    store.add_fact("note alpha about something else", kind="note")
    store.add_fact("note beta about something else", kind="note")
    store.add_fact("note gamma about something else", kind="note")
    store.add_fact("note delta about something else", kind="note")
    block = store.render_prompt_block(fact_limit=3, query="pretzels")
    lines = [ln for ln in block.splitlines() if ln.startswith("- [")]
    assert len(lines) == 3
    assert "pretzels" in lines[0]
    assert "delta" in lines[1]
    assert "gamma" in lines[2]


def test_render_prompt_block_query_ranks_relevant_observation_over_heavier_one(
    store: MemoryStore,
) -> None:
    """A query-relevant observation beats a higher-weight irrelevant one,
    proving the observation-side candidate-text extraction (``o.summary``)
    and ranking work with real ``add_observation`` data, not just the
    empty-pool fallback."""
    store.add_observation("user mentioned they are learning to juggle", weight=1.0)
    store.add_observation("user seems to work late most nights", weight=9.0)
    block = store.render_prompt_block(obs_limit=1, query="juggle")
    assert "juggle" in block
    assert "work late" not in block


def test_deduplicate_facts(store: MemoryStore) -> None:
    store.add_fact("dark", kind="pref", key="theme")
    store.add_fact("light", kind="pref", key="theme")  # newer wins
    store.add_fact("solo")
    store.add_fact("solo")  # keyless dup by value
    removed = store.deduplicate_facts()
    assert removed == 2
    remaining = sorted(f.value for f in store.list_facts())
    assert remaining == ["light", "solo"]


def test_deduplicate_observations(store: MemoryStore) -> None:
    store.add_observation("dup", weight=1.0)
    store.add_observation("dup", weight=2.0)  # higher weight kept
    removed = store.deduplicate_observations()
    assert removed == 1
    assert store.top_observations()[0].weight == 2.0


def test_consolidate_facts(store: MemoryStore) -> None:
    store.add_fact("old fact")
    moved = store.consolidate_facts(age_seconds=-1)  # everything is "older"
    assert moved == 1
    assert store.list_facts() == []
    assert any("Consolidated" in o.summary for o in store.top_observations())


def test_stats(store: MemoryStore) -> None:
    store.add_fact("a", kind="note", tags=["x"])
    store.add_fact("b", kind="pref")
    store.add_observation("obs", weight=1.0, confidence=0.5)
    stats = store.stats()
    assert stats["facts"]["total"] == 2
    assert stats["facts"]["by_kind"] == {"note": 1, "pref": 1}
    assert stats["tags"] == {"x": 1}
    assert stats["observations"]["total"] == 1


def test_export_import_round_trip(tmp_path, store: MemoryStore) -> None:
    store.add_fact("keep me", kind="pref", key="k", tags=["t"])
    store.add_observation("watch this", weight=2.0)
    snapshot = store.export_to_dict()
    assert snapshot["version"] == SNAPSHOT_VERSION

    other = MemoryStore(tmp_path / "other.db")
    try:
        n_facts, n_obs = other.import_from_dict(snapshot, mode="replace")
        assert (n_facts, n_obs) == (1, 1)
        fact = other.list_facts()[0]
        assert fact.value == "keep me"
        assert fact.tags == ["t"]
    finally:
        other.close()


def test_import_rejects_bad_version(store: MemoryStore) -> None:
    with pytest.raises(ValueError):
        store.import_from_dict({"version": 999, "facts": [], "observations": []})


def test_import_rejects_bad_mode(store: MemoryStore) -> None:
    with pytest.raises(ValueError):
        store.import_from_dict(store.export_to_dict(), mode="nonsense")


def test_snapshot_to_jsonl_and_csv(store: MemoryStore) -> None:
    store.add_fact("f", tags=["a", "b"])
    store.add_observation("o")
    snap = store.export_to_dict()
    jsonl = snapshot_to_jsonl(snap)
    assert jsonl.count("\n") == 2
    assert '"type": "fact"' in jsonl

    csv_text = snapshot_to_csv(snap)
    assert csv_text.startswith("type,id,kind")
    assert "a,b" in csv_text  # tags flattened


def test_snapshot_to_csv_neutralizes_formula_injection(store: MemoryStore) -> None:
    # Values are attacker-influenceable; a leading =/+/-/@ must be neutralized
    # so a spreadsheet does not execute the cell as a formula (CSV/DDE injection).
    store.add_fact('=cmd|"/c calc"!A1', kind="note", key="danger")
    store.add_observation("@SUM(1+1)")
    csv_text = snapshot_to_csv(store.export_to_dict())

    assert "'=cmd" in csv_text  # fact value quoted
    assert "'@SUM(1+1)" in csv_text  # observation summary quoted
    # The raw formula must not appear unescaped at the start of a cell.
    for line in csv_text.splitlines():
        for cell in line.split(","):
            assert not cell.startswith(("=", "+", "@")), cell


def test_dataclasses_positional_construction() -> None:
    fact = Fact(1, "note", None, "v", None, 0, 0)
    assert fact.tags == []
    obs = Observation(1, "s", None, 1.0, 0.5, 0)
    assert obs.weight == 1.0


# -- forget_observation --------------------------------------------------


def test_forget_observation(store: MemoryStore) -> None:
    obs_id = store.add_observation("to be forgotten")
    assert store.forget_observation(obs_id) is True
    assert store.forget_observation(obs_id) is False  # already gone
    assert store.top_observations() == []


# -- import_from_dict merge mode -----------------------------------------


def test_import_merge_mode(tmp_path, store: MemoryStore) -> None:
    store.add_fact("original")
    snapshot = store.export_to_dict()

    other = MemoryStore(tmp_path / "other.db")
    try:
        other.add_fact("pre-existing")
        n_facts, n_obs = other.import_from_dict(snapshot, mode="merge")
        assert n_facts == 1
        assert n_obs == 0
        # Both the pre-existing fact and the imported one must survive.
        values = {f.value for f in other.list_facts()}
        assert "pre-existing" in values
        assert "original" in values
    finally:
        other.close()


# -- deduplicate dry_run / detailed flags --------------------------------


def test_deduplicate_facts_dry_run_does_not_delete(store: MemoryStore) -> None:
    store.add_fact("v1", kind="pref", key="color")
    store.add_fact("v2", kind="pref", key="color")
    count = store.deduplicate_facts(dry_run=True)
    assert count == 1
    assert len(store.list_facts()) == 2  # nothing actually deleted


def test_deduplicate_facts_detailed_returns_list(store: MemoryStore) -> None:
    fid1 = store.add_fact("old", kind="pref", key="theme")
    store.add_fact("new", kind="pref", key="theme")  # higher id wins
    result = store.deduplicate_facts(detailed=True)
    assert isinstance(result, list)
    assert len(result) == 1
    assert result[0].id == fid1  # older row is the one removed
    remaining = store.list_facts()
    assert len(remaining) == 1
    assert remaining[0].value == "new"


def test_deduplicate_observations_dry_run_does_not_delete(store: MemoryStore) -> None:
    store.add_observation("same text", weight=1.0)
    store.add_observation("same text", weight=2.0)
    count = store.deduplicate_observations(dry_run=True)
    assert count == 1
    assert len(store.top_observations()) == 2  # nothing deleted


def test_deduplicate_observations_detailed_returns_list(store: MemoryStore) -> None:
    store.add_observation("dup", weight=0.5)
    store.add_observation("dup", weight=1.5)  # higher weight kept
    result = store.deduplicate_observations(detailed=True)
    assert isinstance(result, list)
    assert len(result) == 1
    remaining = store.top_observations()
    assert len(remaining) == 1
    assert remaining[0].weight == 1.5


# -- update_fact tag paths -----------------------------------------------


def test_update_fact_sets_new_tags(store: MemoryStore) -> None:
    fid = store.add_fact("hello", tags=["old"])
    store.update_fact(fid, "hello", tags=["new"])
    assert store.list_facts()[0].tags == ["new"]


def test_update_fact_clears_tags_with_empty_list(store: MemoryStore) -> None:
    fid = store.add_fact("hello", tags=["a", "b"])
    store.update_fact(fid, "hello", tags=[])
    assert store.list_facts()[0].tags == []


def test_update_fact_key_and_kind(store: MemoryStore) -> None:
    fid = store.add_fact("original", key="k1", kind="note")
    updated = store.update_fact(fid, "modified", key="k2", kind="fact")
    assert updated is True
    fact = store.get_fact(fid)
    assert fact is not None
    assert fact.value == "modified"
    assert fact.key == "k2"
    assert fact.kind == "fact"


def test_update_fact_clear_key(store: MemoryStore) -> None:
    fid = store.add_fact("has key", key="will_clear")
    assert store.get_fact(fid).key == "will_clear"
    updated = store.update_fact(fid, "cleared key", clear_key=True)
    assert updated is True
    assert store.get_fact(fid).key is None


# -- list_facts date range filtering ------------------------------------


def test_list_facts_date_range(store: MemoryStore) -> None:
    import time

    t0 = int(time.time()) - 100
    fid_old = store.add_fact("old fact")
    # Manually backdate created_at so we have a fact clearly before `t_mid`.
    store._conn.execute("UPDATE facts SET created_at = ? WHERE id = ?", (t0, fid_old))
    store._conn.commit()

    t_mid = int(time.time()) - 50
    fid_new = store.add_fact("new fact")

    # after_ts: only the new fact falls at or after t_mid
    recent = store.list_facts(after_ts=t_mid)
    assert len(recent) == 1
    assert recent[0].id == fid_new

    # before_ts: only the old fact falls at or before t_mid
    old_only = store.list_facts(before_ts=t_mid)
    assert len(old_only) == 1
    assert old_only[0].id == fid_old

    # both bounds: no fact falls in a 1-second window between the two
    empty = store.list_facts(after_ts=t_mid - 1, before_ts=t_mid - 1)
    assert empty == []

    # no bounds: both facts returned
    all_facts = store.list_facts()
    assert len(all_facts) == 2


# -- _encode_tags / _decode_tags edge cases ------------------------------


def test_encode_tags_invalid_type_raises() -> None:
    from sakthai.memory.store import _encode_tags

    with pytest.raises(ValueError, match="list of strings"):
        _encode_tags({"a": 1})  # type: ignore[arg-type]


def test_decode_tags_tolerates_junk() -> None:
    from sakthai.memory.store import _decode_tags

    assert _decode_tags("{not valid}") == []  # invalid JSON
    assert _decode_tags('{"k": "v"}') == []  # JSON object, not list
    assert _decode_tags(None) == []  # None input


# -- forget_fact ---------------------------------------------------------


def test_forget_fact_returns_true_and_removes_row(store: MemoryStore) -> None:
    fid = store.add_fact("to be deleted")
    assert store.forget_fact(fid) is True
    assert store.list_facts() == []


def test_forget_fact_missing_id_returns_false(store: MemoryStore) -> None:
    assert store.forget_fact(999) is False


def test_forget_fact_does_not_affect_siblings(store: MemoryStore) -> None:
    fid_keep = store.add_fact("survivor")
    fid_del = store.add_fact("doomed")
    store.forget_fact(fid_del)
    remaining = store.list_facts()
    assert len(remaining) == 1
    assert remaining[0].id == fid_keep


def test_forget_fact_is_idempotent(store: MemoryStore) -> None:
    fid = store.add_fact("ephemeral")
    assert store.forget_fact(fid) is True
    assert store.forget_fact(fid) is False  # already gone


# -- _encode_tags edge cases ---------------------------------------------


def test_encode_tags_all_whitespace_returns_none() -> None:
    from sakthai.memory.store import _encode_tags

    assert _encode_tags(["  ", "\t", ""]) is None


def test_encode_tags_none_input_returns_none() -> None:
    from sakthai.memory.store import _encode_tags

    assert _encode_tags(None) is None


# -- _validate_row error paths -------------------------------------------


def test_validate_row_non_dict_raises() -> None:
    from sakthai.memory.store import _validate_row

    with pytest.raises(ValueError, match="must be a dict"):
        _validate_row(["not", "a", "dict"], {"value"}, "fact")


def test_validate_row_missing_fields_raises() -> None:
    from sakthai.memory.store import _validate_row

    with pytest.raises(ValueError, match="missing fields"):
        _validate_row({"id": 1}, {"id", "value", "kind"}, "fact")


# -- import_from_dict validation paths -----------------------------------


def test_import_rejects_non_list_facts(store: MemoryStore) -> None:
    from sakthai.memory.store import SNAPSHOT_VERSION

    with pytest.raises(ValueError, match="list"):
        store.import_from_dict(
            {"version": SNAPSHOT_VERSION, "facts": "not a list", "observations": []}
        )


def test_import_rejects_fact_missing_required_field(store: MemoryStore) -> None:
    from sakthai.memory.store import SNAPSHOT_VERSION

    with pytest.raises(ValueError, match="missing fields"):
        store.import_from_dict(
            {
                "version": SNAPSHOT_VERSION,
                "facts": [{"id": 1}],  # missing kind, value, etc.
                "observations": [],
            }
        )


# -- rollback paths (injected SQLite failures) ---------------------------
#
# sqlite3.Connection methods are C-level and cannot be monkeypatched directly.
# Instead we verify the rollback contract behaviourally: an exception inside a
# transaction must leave the DB unchanged.


def test_update_fact_rolls_back_on_error(tmp_path: pytest.TempPathFactory) -> None:
    import sqlite3
    from pathlib import Path

    db = Path(str(tmp_path)) / "rollback.db"
    store = MemoryStore(db)
    try:
        fid = store.add_fact("original")
        # Corrupt the connection by closing it before the update to force an error.
        store._conn.close()
        with pytest.raises(sqlite3.ProgrammingError):
            store.update_fact(fid, "new value")
    finally:
        # Re-open to confirm the value was not changed.
        store2 = MemoryStore(db)
        try:
            facts = store2.list_facts()
            assert any(f.value == "original" for f in facts)
        finally:
            store2.close()


def test_consolidate_facts_rolls_back_on_error(tmp_path: pytest.TempPathFactory) -> None:
    from pathlib import Path

    db = Path(str(tmp_path)) / "rollback2.db"
    store = MemoryStore(db)
    try:
        store.add_fact("old fact")
        store._conn.close()
        with pytest.raises(sqlite3.ProgrammingError):
            store.consolidate_facts(age_seconds=-1)
    finally:
        store2 = MemoryStore(db)
        try:
            assert len(store2.list_facts()) == 1  # fact still present
        finally:
            store2.close()


# ---------------------------------------------------------------------------
# Exception / rollback branches (uncovered by normal happy-path tests)
# ---------------------------------------------------------------------------


class _RaisingOnCommit:
    """Thin proxy for sqlite3.Connection that raises OperationalError on commit().

    sqlite3.Connection is a C extension whose methods are read-only, so
    patch.object cannot replace them directly. This proxy is swapped in for
    store._conn in tests that need to exercise exception-handling branches.
    """

    def __init__(self, real: sqlite3.Connection) -> None:
        object.__setattr__(self, "_real", real)

    def __getattr__(self, name: str) -> object:
        return getattr(object.__getattribute__(self, "_real"), name)

    def commit(self) -> None:
        raise sqlite3.OperationalError("simulated disk full")


class _RaisingOnExecute:
    """Proxy that replaces execute() return value with a configurable fetchall."""

    def __init__(self, real: sqlite3.Connection, fetchall_result: list) -> None:
        object.__setattr__(self, "_real", real)
        object.__setattr__(self, "_fetchall_result", fetchall_result)

    def __getattr__(self, name: str) -> object:
        return getattr(object.__getattribute__(self, "_real"), name)

    def execute(self, *args: object, **kwargs: object) -> object:
        result = object.__getattribute__(self, "_fetchall_result")

        class _FakeResult:
            def fetchall(self) -> list:
                return result

        return _FakeResult()


def test_render_prompt_block_includes_keyed_facts(store: MemoryStore) -> None:
    store.add_fact("dark", kind="pref", key="theme")
    block = store.render_prompt_block()
    assert "theme: dark" in block


def test_healthcheck_unknown_on_empty_result(store: MemoryStore) -> None:
    real_conn = store._conn
    store._conn = _RaisingOnExecute(real_conn, [])  # type: ignore[assignment]
    try:
        assert store.healthcheck() == "unknown"
    finally:
        store._conn = real_conn


def test_healthcheck_reports_integrity_errors(store: MemoryStore) -> None:
    real_conn = store._conn
    store._conn = _RaisingOnExecute(real_conn, [("corruption on page 3",)])  # type: ignore[assignment]
    try:
        result = store.healthcheck()
        assert "corruption on page 3" in result
    finally:
        store._conn = real_conn


def test_migrate_schema_rollback_on_exception(store: MemoryStore) -> None:
    real_conn = store._conn
    store._conn = _RaisingOnCommit(real_conn)  # type: ignore[assignment]
    try:
        with pytest.raises(sqlite3.OperationalError, match="simulated disk full"):
            store._migrate_schema()
    finally:
        store._conn = real_conn


def test_update_fact_rollback_on_exception(store: MemoryStore) -> None:
    fid = store.add_fact("original")
    real_conn = store._conn
    store._conn = _RaisingOnCommit(real_conn)  # type: ignore[assignment]
    try:
        with pytest.raises(sqlite3.OperationalError):
            store.update_fact(fid, "new value")
    finally:
        store._conn = real_conn


def test_consolidate_facts_rollback_on_exception(store: MemoryStore) -> None:
    store.add_fact("old fact")
    # age_seconds < 0 sets threshold in the future, so the just-added fact qualifies
    real_conn = store._conn
    store._conn = _RaisingOnCommit(real_conn)  # type: ignore[assignment]
    try:
        with pytest.raises(sqlite3.OperationalError):
            store.consolidate_facts(age_seconds=-86400)
    finally:
        store._conn = real_conn


def test_deduplicate_facts_rollback_on_exception(store: MemoryStore) -> None:
    store.add_fact("val1", kind="pref", key="color")
    store.add_fact("val2", kind="pref", key="color")
    real_conn = store._conn
    store._conn = _RaisingOnCommit(real_conn)  # type: ignore[assignment]
    try:
        with pytest.raises(sqlite3.OperationalError):
            store.deduplicate_facts()
    finally:
        store._conn = real_conn


def test_deduplicate_observations_rollback_on_exception(store: MemoryStore) -> None:
    store.add_observation("same summary")
    store.add_observation("same summary")
    real_conn = store._conn
    store._conn = _RaisingOnCommit(real_conn)  # type: ignore[assignment]
    try:
        with pytest.raises(sqlite3.OperationalError):
            store.deduplicate_observations()
    finally:
        store._conn = real_conn


def test_import_snapshot_requires_dict(store: MemoryStore) -> None:
    with pytest.raises(ValueError, match="snapshot must be a dict"):
        store.import_from_dict("not a dict")  # type: ignore[arg-type]


def test_import_snapshot_rollback_on_exception(store: MemoryStore) -> None:
    store.add_fact("a fact")
    snapshot = store.export_to_dict()
    real_conn = store._conn
    store._conn = _RaisingOnCommit(real_conn)  # type: ignore[assignment]
    try:
        with pytest.raises(sqlite3.OperationalError):
            store.import_from_dict(snapshot, mode="merge")
    finally:
        store._conn = real_conn


# -- dashboard aggregates --------------------------------------------------


def test_dashboard_aggregates_rejects_unknown_table(store: MemoryStore) -> None:
    with pytest.raises(ValueError, match="Invalid table"):
        store.get_dashboard_aggregates("users; DROP TABLE facts", 100, 0, 0)


def test_dashboard_aggregates_empty_table(store: MemoryStore) -> None:
    res = store.get_dashboard_aggregates("facts", 100, 0, 0)
    assert res["total"] == 0
    assert res["this_week"] == 0
    assert res["before_start"] == 0
    assert res["bins"] == [0] * 30


def test_dashboard_aggregates_counts_facts(store: MemoryStore) -> None:
    import time as _time

    store.add_fact("one")
    store.add_fact("two")
    now = int(_time.time())
    week_ago = now - 7 * 86400
    start = now - 86400  # window starting yesterday

    res = store.get_dashboard_aggregates("facts", 100, start, week_ago)
    assert res["total"] == 2
    assert res["this_week"] == 2  # both created just now, after week_ago
    assert res["before_start"] == 0  # nothing predates yesterday
    # Both rows land in the first daily bin of the 30-day window.
    assert res["bins"][0] == 2
    assert sum(res["bins"]) == 2


def test_dashboard_aggregates_respects_limit(store: MemoryStore) -> None:
    for i in range(5):
        store.add_fact(f"fact {i}")
    res = store.get_dashboard_aggregates("facts", 3, 0, 0)
    assert res["total"] == 3


def test_dashboard_aggregates_observations_table(store: MemoryStore) -> None:
    store.add_observation("obs one")
    res = store.get_dashboard_aggregates("observations", 100, 0, 0)
    assert res["total"] == 1


def test_fact_kind_counts_groups_and_orders(store: MemoryStore) -> None:
    store.add_fact("a", kind="note")
    store.add_fact("b", kind="note")
    store.add_fact("c", kind="lead")
    counts = store.get_fact_kind_counts(limit=100)
    assert counts == {"note": 2, "lead": 1}
    assert list(counts)[0] == "note"  # highest count first


def test_fact_kind_counts_respects_limit(store: MemoryStore) -> None:
    for _ in range(4):
        store.add_fact("x", kind="note")
    counts = store.get_fact_kind_counts(limit=2)
    assert counts == {"note": 2}


# -- snapshot v2: fact tags -------------------------------------------------


def _snapshot_fact(fact_id: int = 1, value: str = "tea", **extra: Any) -> dict[str, Any]:
    row: dict[str, Any] = {
        "id": fact_id,
        "kind": "note",
        "key": None,
        "value": value,
        "source_session": None,
        "created_at": 100,
        "updated_at": 100,
    }
    row.update(extra)
    return row


def _snapshot(
    version: Any, *facts: dict[str, Any], observations: tuple[dict[str, Any], ...] = ()
) -> dict[str, Any]:
    return {"version": version, "facts": list(facts), "observations": list(observations)}


def _without_ids(rows: list[dict[str, Any]]) -> list[dict[str, Any]]:
    return [{k: v for k, v in row.items() if k != "id"} for row in rows]


def test_snapshot_version_is_2() -> None:
    assert SNAPSHOT_VERSION == 2


def test_export_writes_v2_with_a_tags_list_on_every_fact(store: MemoryStore) -> None:
    store.add_fact("tagged", tags=["a", "b"])
    store.add_fact("untagged")
    snapshot = store.export_to_dict()
    assert snapshot["version"] == 2
    assert sorted((f["value"], f["tags"]) for f in snapshot["facts"]) == [
        ("tagged", ["a", "b"]),
        ("untagged", []),
    ]


@pytest.mark.parametrize("mode", ["merge", "replace"])
def test_v1_fact_without_tags_imports_with_no_tags(store: MemoryStore, mode: str) -> None:
    store.import_from_dict(_snapshot(1, _snapshot_fact()), mode=mode)
    [fact] = store.list_facts()
    assert (fact.value, fact.tags) == ("tea", [])


def test_v1_fact_with_tags_keeps_them(store: MemoryStore) -> None:
    # Exports made before v2 already carried tags, labelled version 1.
    store.import_from_dict(_snapshot(1, _snapshot_fact(tags=["ui", "work"])))
    assert store.list_facts()[0].tags == ["ui", "work"]


@pytest.mark.parametrize("mode", ["merge", "replace"])
def test_v2_fact_tags_are_imported(store: MemoryStore, mode: str) -> None:
    snapshot = _snapshot(
        2, _snapshot_fact(tags=["ui", "work"]), _snapshot_fact(2, "coffee", tags=[])
    )
    store.import_from_dict(snapshot, mode=mode)
    assert {f.value: f.tags for f in store.list_facts()} == {
        "tea": ["ui", "work"],
        "coffee": [],
    }


def test_v2_fact_without_tags_is_rejected(store: MemoryStore) -> None:
    with pytest.raises(ValueError, match=re.escape("fact row missing fields: ['tags']")):
        store.import_from_dict(_snapshot(2, _snapshot_fact()))
    assert store.list_facts() == []


@pytest.mark.parametrize("version", [1, 2])
@pytest.mark.parametrize(
    ("tags", "got"),
    [
        ("work", "str"),
        (None, "NoneType"),
        ({"work": True}, "dict"),
        ([1], "a list containing int"),
        (["ok", None], "a list containing NoneType"),
        ([["nested"]], "a list containing list"),
        ([True], "a list containing bool"),
    ],
)
def test_malformed_tags_are_rejected(store: MemoryStore, version: int, tags: Any, got: str) -> None:
    # Before v2 these were dropped or str()-coerced into tags without a word.
    expected = f"fact row 0: tags must be a list of strings, got {got}"
    with pytest.raises(ValueError, match=re.escape(expected)):
        store.import_from_dict(_snapshot(version, _snapshot_fact(tags=tags)))
    assert store.list_facts() == []


@pytest.mark.parametrize("version", [None, 0, 3, 999, "2", 2.0, True])
def test_unsupported_snapshot_version_is_rejected(store: MemoryStore, version: Any) -> None:
    # True and 2.0 compare equal to 1 and 2; only the ints themselves are versions.
    with pytest.raises(ValueError, match="unsupported snapshot version"):
        store.import_from_dict(_snapshot(version, _snapshot_fact(tags=[])))
    assert store.list_facts() == []


def test_snapshot_without_a_version_is_rejected(store: MemoryStore) -> None:
    with pytest.raises(ValueError, match="unsupported snapshot version: None"):
        store.import_from_dict({"facts": [], "observations": []})


@pytest.mark.parametrize("mode", ["merge", "replace"])
def test_v2_round_trip_through_json_keeps_tags(tmp_path, store: MemoryStore, mode: str) -> None:
    store.add_fact("tagged", kind="pref", key="k", tags=["ui", "work"])
    store.add_fact("untagged")
    store.add_observation("watch", weight=2.0)
    snapshot = json.loads(json.dumps(store.export_to_dict()))

    with MemoryStore(tmp_path / "other.db") as other:
        other.import_from_dict(snapshot, mode=mode)
        again = other.export_to_dict()

    assert again["version"] == 2
    assert _without_ids(again["facts"]) == _without_ids(snapshot["facts"])
    assert _without_ids(again["observations"]) == _without_ids(snapshot["observations"])


def test_v1_snapshot_re_exports_as_v2(tmp_path, store: MemoryStore) -> None:
    store.import_from_dict(_snapshot(1, _snapshot_fact(), _snapshot_fact(2, "coffee", tags=["x"])))
    again = store.export_to_dict()
    assert again["version"] == 2
    assert {f["value"]: f["tags"] for f in again["facts"]} == {"tea": [], "coffee": ["x"]}


def test_invalid_row_late_in_snapshot_leaves_store_untouched(store: MemoryStore) -> None:
    # Validation runs before the transaction: a bad last row must neither let
    # the earlier rows in nor let replace mode wipe what was there.
    store.add_fact("existing")
    bad = _snapshot(2, _snapshot_fact(tags=[]), _snapshot_fact(2, "coffee", tags="work"))
    with pytest.raises(ValueError, match="fact row 1: tags"):
        store.import_from_dict(bad, mode="replace")
    assert [f.value for f in store.list_facts()] == ["existing"]


def test_replace_rolls_back_when_an_insert_fails(store: MemoryStore) -> None:
    store.add_fact("existing", tags=["keep"])
    store.add_observation("kept")
    duplicate_ids = _snapshot(2, _snapshot_fact(1, "a", tags=[]), _snapshot_fact(1, "b", tags=[]))
    with pytest.raises(sqlite3.IntegrityError):
        store.import_from_dict(duplicate_ids, mode="replace")
    assert [(f.value, f.tags) for f in store.list_facts()] == [("existing", ["keep"])]
    assert [o.summary for o in store.top_observations()] == ["kept"]


def test_merge_rolls_back_facts_when_an_observation_insert_fails(store: MemoryStore) -> None:
    store.add_fact("existing")
    null_weight = {
        "id": 1,
        "summary": "s",
        "evidence_session_id": None,
        "weight": None,
        "confidence": 0.5,
        "created_at": 100,
    }
    snapshot = _snapshot(2, _snapshot_fact(tags=["new"]), observations=(null_weight,))
    with pytest.raises(sqlite3.IntegrityError):
        store.import_from_dict(snapshot, mode="merge")
    assert [f.value for f in store.list_facts()] == ["existing"]
    assert store.top_observations() == []


def test_tokenize_ascii_is_unchanged_by_thai_support() -> None:
    assert _tokenize("The dog is named Rex, 42!") == {"dog", "named", "rex", "42"}


def test_tokenize_thai_run_yields_overlapping_bigrams() -> None:
    assert _tokenize("สวัสดี") == {"สว", "วั", "ัส", "สด", "ดี"}


def test_tokenize_thai_lone_character_stays_a_unigram() -> None:
    assert _tokenize("a ก b") == {"ก"}


def test_tokenize_mixes_thai_and_ascii_tokens() -> None:
    assert _tokenize("ชอบ coffee") == {"ชอ", "อบ", "coffee"}


def test_render_prompt_block_thai_query_ranks_thai_fact_over_newer_unrelated(
    store: MemoryStore,
) -> None:
    """Thai has no ASCII tokens, so before bigrams a Thai query matched nothing
    and ranking silently fell back to recency."""
    store.add_fact("ผู้ใช้ชอบกาแฟดำ", kind="preference")
    store.add_fact("the user's favorite color is blue", kind="preference")
    block = store.render_prompt_block(fact_limit=1, query="ชอบกาแฟอะไร")
    assert "กาแฟ" in block
    assert "blue" not in block


def test_tokenize_thai_punctuation_is_not_a_token() -> None:
    """The repetition mark ๆ is punctuation inside the Thai block; an isolated one
    must not become a token that matches every other fact containing it."""
    assert _tokenize("ผู้ใช้เดินเล่นบ่อย ๆ") == _tokenize("ผู้ใช้เดินเล่นบ่อย")
    assert "ๆ" not in _tokenize("สั้น ๆ")


def test_render_prompt_block_thai_repetition_mark_alone_does_not_displace_recency(
    store: MemoryStore,
) -> None:
    store.add_fact("ผู้ใช้เดินเล่นบ่อย ๆ", kind="note")
    store.add_fact("the user's favorite color is blue", kind="note")
    block = store.render_prompt_block(fact_limit=1, query="ขอคำตอบสั้น ๆ")
    assert "blue" in block
    assert "เดินเล่น" not in block
