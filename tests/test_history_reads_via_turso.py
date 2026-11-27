"""History tools must read through _run_query (Turso first), not straight from the local db."""
import providers.ibm as ibm


def test_history_tools_go_through_run_query(monkeypatch):
    calls = []

    def fake_run_query(sql, params=()):
        calls.append(sql)
        if "PRAGMA" in sql:
            return [(0, "name"), (1, "ts")]
        if "FROM device_snapshots" in sql:
            return [("ibm_x", "2026-01-01T00:00:00")] if "SELECT *" in sql else []
        return []

    monkeypatch.setattr(ibm, "_run_query", fake_run_query)
    monkeypatch.setattr(ibm, "DB_PATH", "/nonexistent/never-read.db")

    assert ibm.device_history("ibm_x", 3)["snapshots"] == []
    assert ibm.device_profile("ibm_x")["name"] == "ibm_x"
    assert ibm.device_on_date("ibm_x", "2026-01-01")["found"] is False
    assert any("device_snapshots" in c for c in calls)
