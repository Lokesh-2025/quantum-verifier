from providers import ibm


def test_region_is_connected_and_avoids_a_cheap_isolated_qubit():
    # 0-1-2-3 chain with cheap links; qubit 9 has the best readout but no usable link
    readout = {0: 0.02, 1: 0.01, 2: 0.01, 3: 0.03, 9: 0.001}
    links = {(0, 1): 0.01, (1, 2): 0.01, (2, 3): 0.01}
    score, members, tree, inside = ibm._grow_connected_region(readout, links, 3)
    assert members == {0, 1, 2} or members == {1, 2, 3}
    assert len(tree) == 2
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
        return [(0, 1, 1.0, "t"), (1, 2, 0.01, "t"), (0, 2, 0.02, "t")]  # 0-1 is dead (error 1.0)
    monkeypatch.setattr(ibm, "_run_query", fake)
    monkeypatch.delenv("IBM_QUANTUM_TOKEN", raising=False)
    out = ibm.best_connected_qubits("fake", 3)
    assert out["qubits"] == [0, 1, 2]
    assert [0, 1] not in out["all_links_inside_group"]
    assert out["calibration"]["source"] == "snapshot"


def test_beam_search_prefers_a_connected_group_over_cheap_scattered_qubits():
    # Qubits 0,5,9 have the best readout but are not linked; 1-2-3 are linked with slightly worse readout.
    readout = {0: 0.001, 5: 0.001, 9: 0.001, 1: 0.01, 2: 0.01, 3: 0.01}
    links = {(1, 2): 0.01, (2, 3): 0.01}
    score, members, tree, inside = ibm._grow_connected_region(readout, links, 3)
    assert members == {1, 2, 3}
    assert abs(score - (0.03 + 0.02)) < 1e-9


def test_best_qubits_warning_checks_real_connectivity(monkeypatch):
    """Four top qubits with enough directed links to pass a simple count, but split into two separate pairs."""
    from types import SimpleNamespace as NS

    class Gate:
        def __init__(self, q, err):
            self.gate, self.qubits, self.parameters = "cz", q, [NS(value=err)]

    class Props:
        gates = [Gate([0, 1], 0.01), Gate([1, 0], 0.01), Gate([2, 3], 0.01), Gate([3, 2], 0.01)]
        last_update_date = None

        def readout_error(self, q): return 0.01

        def t1(self, q): return 1e-4

        def t2(self, q): return 1e-4

    class CMap:
        def get_edges(self): return [(0, 1), (1, 0), (2, 3), (3, 2)]

    backend = NS(num_qubits=4, properties=lambda: Props(), coupling_map=CMap())
    monkeypatch.setattr(ibm, "_get_service", lambda: NS(backend=lambda name: backend))
    out = ibm.best_qubits("fake", 4)
    assert out["connectivity"]["warning"] and "NOT all connected" in out["connectivity"]["warning"]
