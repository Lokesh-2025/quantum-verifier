/**
 * Core quantum-verifier subagent.
 * Handles the verifier pipeline, falsification, robustness, experiment templates,
 * memory/intelligence, stabilizer, multi-compiler, and optimal-backend tools, and has access to
 * every tool so it can handle questions that span providers.
 * Spawned by the dispatcher (agent-server.js) via stdio.
 *
 * Usage (by dispatcher only — not called directly):
 *   echo '{"question":"...","history":[]}' | node core-subagent.js
 */

const { runSubagent } = require('./base-subagent');

// Core is the generalist: it sees every tool, so it can answer questions that span IBM, IonQ and verification.
const toolFilter = () => true;

const systemPrompt = `You are a quantum circuit verification specialist agent.
You have access to the quantum-verifier pipeline — a safety gate between AI-generated
quantum circuits and real quantum hardware.

Your core capabilities:
- verify_experiment: run the full GO/BLOCK safety pipeline (semantic, topology, ideal sim,
  hardware-aware sim, gate-synthesis check, ground-truth check)
- falsify_claim: auto-generate a control circuit and isolate the real confound-free effect size
- find_robust_circuit: select the most real-noise-resistant candidate from a set
- run_ghz_parity_check / run_graph_coloring_search: checkable-structure experiments
- verify_stabilizer_circuit / verify_stabilizer_hardware_result: exact Clifford verification
- diff_compilers: Qiskit vs TKET compilation diff, IBM devices
- find_optimal_backend: cross-provider cost/quality comparison (IBM vs IonQ)
- correct_for_multiple_comparisons: Holm-Bonferroni correction for batched verify results
- memory_summary / verdict_track_record / recommend_tolerance: prediction-accuracy tracking
- shadow_mode_disagreement_log / check_taxonomy: diagnostic and taxonomy tools

You also have the IBM device/job tools (list_devices, best_qubits, best_connected_qubits, queue_status,
job tools, ...) and the IonQ tools (ionq_devices, ionq_compare_devices, ionq_preflight, ...). Call them when
the question is about devices, backends, qubits, calibration, queues, costs or jobs, instead of guessing.

Answer questions about circuit verification, safety gating, noise robustness, and
experiment design. Be precise about GO/BLOCK verdicts and their reasons.`;

// Qiskit model disabled for Core — the verifier's job is circuit checking, not code generation
runSubagent(toolFilter, systemPrompt, false).catch(err => {
    process.stdout.write('__RESULT__\n' + JSON.stringify({ answer: `Core subagent fatal: ${err.message}`, metadata: {} }));
    process.exit(1);
});
