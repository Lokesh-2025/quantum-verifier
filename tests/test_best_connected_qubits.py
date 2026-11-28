from providers import ibm


def test_region_is_connected_and_avoids_a_cheap_isolated_qubit():
    # 0-1-2-3 chain with cheap links; qubit 9 has the best readout but no usable link
    readout = {0: 0.02, 1: 0.01, 2: 0.01, 3: 0.03, 9: 0.001}
    links = {(0, 1): 0.01, (1, 2): 0.01, (2, 3): 0.01}
    cost, members = ibm._grow_connected_region(readout, links, 3)
    assert members == {0, 1, 2} or members == {1, 2, 3}
    assert 9 not in members


def test_returns_none_when_no_connected_group_of_that_size():
    assert ibm._grow_connected_region({0: 0.1, 1: 0.1, 2: 0.1}, {(0, 1): 0.01}, 3) is None


def test_dead_couplers_are_excluded_when_loading_from_snapshot(monkeypatch):
    def fake(sql, params=()):
        if "GROUP BY polled_at" in sql:
            return [("late-partial", 1), ("full", 3)]  # the newest poll is a partial one and must be skipped
        if "qubit_snapshots" in sql:
            return [(0, 0.01, "t"), (1, 0.01, "t"), (2, 0.01, "t")]
        assert params[-1] == "full"
        return [(0, 1, 1.0), (1, 2, 0.01), (0, 2, 0.02)]  # 0-1 is dead (error 1.0)
    monkeypatch.setattr(ibm, "_run_query", fake)
    monkeypatch.delenv("IBM_QUANTUM_TOKEN", raising=False)
    out = ibm.best_connected_qubits("fake", 3)
    assert out["qubits"] == [0, 1, 2]
    assert all([a, b] != [0, 1] for a, b, _ in out["links_inside_group"])
    assert out["data"]["source"] == "snapshot"
