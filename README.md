# 🌌 Universal Cycle Time (UCT)

**Machine-Native Temporal Reasoning for Distributed AI Systems**

*Part of the [Astrocore 2.1](https://github.com/nmwebtech-byte/astrocore-uct) Architecture*

---

## 📖 Overview

Universal Cycle Time (UCT) is a foundational temporal substrate designed for machine-native reasoning. Instead of encoding time as human clock units (seconds, hours, days), UCT represents time as **deterministic cycle counts and phase offsets**—enabling AI systems to measure, synchronize, and reason about time at machine speed.

### Why UCT?

Traditional systems rely on:
- ❌ Human-centric time units (second, millisecond, etc.)
- ❌ Ground-based clock synchronization
- ❌ Latency-sensitive, centralized timing

UCT provides:
- ✅ **Machine-native cycles** — Events encoded as phase counts
- ✅ **Decentralized synchronization** — Low-bandwidth phase offsets enable sync under jamming
- ✅ **Scalable reasoning** — From microseconds to orbital timescales
- ✅ **Adaptive timing** — Nodes adjust internal UCT scale dynamically

---

## 🎯 Core Concepts

### **1. Cycle Count**
Every event is encoded as a cycle number relative to a reference epoch. No floating-point clocks, no drift—just deterministic integer cycles.

```
Event timestamp = (Cycle_Number, Phase_Offset)
Cycle_Number ∈ ℤ (machine-native integer)
Phase_Offset ∈ [0, 1) (fractional cycle position)
```

### **2. Phase Synchronization**
Distributed nodes synchronize by maintaining phase offsets relative to a shared UCT reference. Communication overhead is minimal: just the phase delta.

```
Node_A_Phase = 0.342
Node_B_Phase = 0.348
Sync_Delta = 0.006 cycles
```

### **3. Rate Multiplexing**
Different subsystems can operate at different cycle rates while remaining synchronized through harmonic relationships.

```
High-Priority Cluster: 1,000 Hz (fast cycles)
Standard Operations: 100 Hz (normal cycles)
Low-Power Standby: 10 Hz (slow cycles)
→ All synchronized via UCT phase relationships
```

### **4. Temporal Mesh Intelligence (TMI)**
A decentralized cognition layer that uses UCT as its "shared heartbeat." Nodes maintain a replicated state machine synchronized to UCT cycles, enabling distributed decision-making without ground control.

---

## ⚙️ Technical Specification

### **UCT Epoch & Reference**

```json
{
  "epoch_name": "Orbital_Reference_2026",
  "epoch_start_utc": "2026-01-01T00:00:00Z",
  "reference_cycle_rate_hz": 1000,
  "cycle_duration_seconds": 0.001,
  "max_phase_error_tolerance": 0.001
}
```

### **Event Encoding**

```json
{
  "event_id": "evt_12345",
  "cycle_number": 1_500_000,
  "phase_offset": 0.427,
  "source_node": "sat_alpha_03",
  "timestamp_utc": "2026-07-22T14:32:15.500Z",
  "event_type": "cluster_maneuver",
  "payload": { "action": "SPREAD", "radius_km": 50 }
}
```

### **Phase Synchronization Message**

```json
{
  "sync_type": "phase_heartbeat",
  "source_node": "sat_alpha_01",
  "current_cycle": 1_500_000,
  "current_phase": 0.427,
  "sync_confidence": 0.9997,
  "jamming_detected": false,
  "adaptive_rate_scale": 1.0
}
```

---

## 🛡️ Advanced Features

### **Chrono-Shear (Localized Time-Dilation)**

When a localized cluster detects an immediate threat, nodes dynamically adjust their internal UCT rate:

```json
{
  "threat_type": "solar_plasma_impact",
  "affected_cluster": ["sat_alpha_01", "sat_alpha_02", "sat_alpha_03"],
  "adaptive_rate_scale": 10.0,
  "duration_cycles": 50000,
  "reason": "Accelerate cognition to microsecond-level for evasion"
}
```

**How it works:**
- When threat detected, localized cluster scales UCT rate by 10x
- Internal cognition accelerates to 10,000 Hz (microsecond-level reasoning)
- Phase synchronization maintained with constellation via harmonic relationships
- Threat response completes in microseconds of cluster time = milliseconds of standard time
- Rest of constellation operates normally without disruption

**Use cases:**
- Solar plasma burst evasion
- Collision avoidance with debris
- Adversarial jamming response
- Emergency maneuvering under extreme conditions

---

### **Ghost Morphology (Temporal Silence & Phase-Fractal Decoy Braiding)**

Primary mission nodes can enter "temporal silence" while expendable decoys generate chaotic, noisy phase-fractal patterns to mask the primary swarm.

```json
{
  "mode": "ghost_morphology",
  "primary_nodes": ["sat_alpha_01", "sat_alpha_02"],
  "decoy_nodes": ["sat_alpha_04", "sat_alpha_05", "sat_alpha_06"],
  "silence_duration_cycles": 100000,
  "decoy_phase_pattern": "fractal_braiding",
  "primary_broadcast_mode": "null"
}
```

**Phase-Fractal Braiding Pattern:**

```python
# Decoys generate noise that masks primary swarm
for decoy in decoy_nodes:
    phase_offset = fractal_sine(cycle_number, fractal_depth=4)
    broadcast_phase = primary_phase ± (random_noise * phase_offset)
    # Result: adversary sees 6 nodes with chaotic, unpredictable phases
    # Cannot distinguish primary from decoy
```

**Tactical advantage:**
- Decoys create "phantom center of mass" with massive noisy signal
- Primary nodes broadcast silence (zero signal)
- Adversarial tracking focuses on phantom swarm
- Primary mission-critical nodes complete objective undetected
- Decoys sacrificed or scattered post-mission

---

## 📊 Use Cases

1. **Satellite Constellations** — UCT enables self-healing, adaptive orbital swarms
2. **Autonomous Robot Swarms** — Distributed cognition without central control
3. **Edge AI Networks** — Temporal synchronization across millions of edge devices
4. **Financial Trading Systems** — Microsecond-level synchronization for distributed trading
5. **Space Weather Response** — Real-time adaptive reactions to plasma events
6. **Adversarial Environments** — Ghost morphology for tactical evasion and deception

---

## 🧪 Scenario C — Reference Harness & Baseline Simulator

The `uct/scenario_c.py` module and associated tests/docs added in [PR #1](https://github.com/nmwebtech-byte/Universal-cycle-time/pull/1) are a **reference harness and baseline simulator** for Scenario C PI-loop stabilization. This work:

- **Is not** a patch against a pre-existing production engine.
- **Is** a deterministic, single-node reference implementation that validates the core controller math:
  - Shortest-arc phase unwrapping via `atan2(sin(Δθ), cos(Δθ))`
  - Integral anti-windup clamping
  - Jam-aware integral damping during low-confidence windows
  - Bounded adaptive gain scaling and control saturation
- Establishes a regression test framework and documented baseline for future integration of the full multi-node pulsar-assisted Kuramoto swarm engine.

See [`docs/scenario-c-validation.md`](./docs/scenario-c-validation.md) for full validation results and Task 2 status.

---

## 🚀 Getting Started

### **Python Implementation**

```bash
git clone https://github.com/nmwebtech-byte/Universal-cycle-time.git
cd Universal-cycle-time
pip install -r requirements.txt
python examples/uct_simulator.py
```

### **JavaScript/Node.js**

```bash
npm install universal-cycle-time
const UCT = require('universal-cycle-time');

const node = new UCT.Node({
  nodeId: 'sat_alpha_01',
  cycleRateHz: 1000,
  referenceCycle: 1500000
});

node.synchronize();
node.on('phase_update', (phase) => {
  console.log(`Current phase: ${phase}`);
});
```

---

## 📚 Documentation

- [Astrocore 2.1 Full Architecture](https://github.com/nmwebtech-byte/astrocore-uct)
- [Temporal Mesh Intelligence (TMI) Spec](https://github.com/nmwebtech-byte/astrocore-uct)
- [ChronoScale AI Time Standard](https://github.com/nmwebtech-byte/Time-intelligence-AI)
- [Time-intelligence Framework](https://github.com/nmwebtech-byte/Time-intelligence-)

---

## 🤝 Contributing

We're seeking contributions in:

- 🧪 **Mathematical Validation** — Prove UCT phase synchronization under noise and jamming
- 💻 **Reference Implementations** — Python, JavaScript, Rust, Go, C++
- 🛰️ **Orbital Simulations** — Test under realistic space weather conditions
- 📊 **Performance Analysis** — Benchmark latency, bandwidth, convergence time
- 🛡️ **Security Analysis** — Adversarial robustness testing of Ghost Morphology
- 📖 **Documentation** — Help explain UCT to researchers and engineers

See [CONTRIBUTING.md](./CONTRIBUTING.md) for detailed guidelines.

---

## 📜 License & IP Protection

**License:** MIT — See [LICENSE](./LICENSE)

**Intellectual Property Notice:**

⚠️ **All concepts, terminology, architectures, and theoretical frameworks documented in this repository are the intellectual property of Donald L. Martinez and U.S. Astral Fusion LLC.**

This includes, but is not limited to:
- Universal Cycle Time (UCT)
- Temporal Mesh Intelligence (TMI)
- Chrono-Shear (localized time-dilation)
- Phase-Fractal Decoy Braiding
- Ghost Morphology
- Emergent Morphology
- Self-Healing Provenance
- Cyber-Phagocytosis
- All temporal reasoning frameworks

**License Terms:** This repository is shared under MIT to enable open-source collaboration and community contribution to implementation and validation. The conceptual framework and foundational architecture remain proprietary intellectual property of U.S. Astral Fusion LLC.

Collaborators may:
- ✅ Study, analyze, and critique the theoretical frameworks
- ✅ Implement reference code and optimizations
- ✅ Publish academic research based on UCT principles
- ✅ Contribute improvements to code and documentation

Collaborators may NOT:
- ❌ Claim ownership of UCT architecture or concepts
- ❌ Patent the frameworks or claim them as original
- ❌ Redistribute under different ownership
- ❌ Use frameworks commercially without explicit authorization

---

## 🌐 Connect

- **Author:** Donald L. Martinez, Founder & Lead Architect
- **Organization:** U.S. Astral Fusion LLC
- **GitHub:** [@nmwebtech-byte](https://github.com/nmwebtech-byte)
- **Project:** [Astrocore 2.1](https://github.com/nmwebtech-byte/astrocore-uct)

---

**Machine-native timing for the future of distributed intelligence.** ⏱️🤖

*"Events are cycles. Synchronization is phase. Intelligence is distributed."*
