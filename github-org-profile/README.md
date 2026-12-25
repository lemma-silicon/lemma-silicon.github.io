<a href="https://lemmasilicon.dev/"><img src="https://raw.githubusercontent.com/lemma-silicon/.github/main/profile/banner.png" alt="Lemma Silicon: deterministic verification and open-PDK physical gating" width="100%"></a>

# Lemma Silicon

**Deterministic verification and open-PDK pre-silicon physical gating for modern silicon.**

[**Start your order**](https://lemmasilicon.dev/order.html) · [Services](https://lemmasilicon.dev/engagements.html) · [Evidence](https://lemmasilicon.dev/evidence.html) · [Security & BYOC](https://lemmasilicon.dev/security.html) · [About the founder](https://lemmasilicon.dev/about.html) · [Privacy and terms](https://lemmasilicon.dev/legal.html)

Lemma Silicon finds what a passing testbench misses, with formal proof, mutation analysis and reproducible cloud OpenROAD runs, built to run inside your own cloud perimeter. The work complements commercial EDA flows with open-toolchain infrastructure.

## lemma-gate v0.6.0

[**lemma-gate**](https://github.com/lemma-silicon/lemma-gate) is our open-source formal gate, MIT-licensed. It proves your SystemVerilog assertions, shows that each one can trigger, and grades them on injected faults that their author did not see.

```yaml
on: pull_request
jobs:
  gate:
    runs-on: ubuntu-24.04
    steps:
      - uses: actions/checkout@v7
      - uses: lemma-silicon/lemma-gate@v0.6.0
```

Add a [`lemma.yaml`](https://github.com/lemma-silicon/lemma-gate#configuration) that names your RTL and assertions.

Version 0.6.0 grades larger designs, and hands its results to the tools that you already use:

- **Scale:** mutants only in the logic that drives chosen outputs, a stratified sample, a 95% Wilson interval for each kill rate, and the cell count, memory and solver times of the run.
- **CI:** templates for [GitLab CI and Jenkins, and a script for machines without a network](https://github.com/lemma-silicon/lemma-gate/tree/v0.6.0/templates/ci).
- **Exports:** SARIF 2.1.0, JUnit XML and UCIS 1.0 XML. Read [how they fit beside Verdi, IMC and Visualizer](https://github.com/lemma-silicon/lemma-gate/blob/v0.6.0/docs/COMMERCIAL_BRIDGE.md).
- **Validation kit for VCS, Xcelium, Questa Formal and JasperGold:** ready for client-hosted verification; statically dual-parser verified. We have not run these four tools.

**Interactive waveform reports:** [OpenTitan `xbar_main`](https://lemmasilicon.dev/demos/opentitan-xbar-main-report.html) · [`secure_reg_alert_ctrl`](https://lemmasilicon.dev/demos/cleanroom-secure-ctrl-report.html) · [OpenTitan `rv_timer`](https://lemmasilicon.dev/demos/opentitan-rv-timer-report.html)

### Multi-module benchmark: the OpenTitan crossbar `xbar_main`

The main crossbar of OpenTitan Earlgrey, unmodified: 17 modules, 1,433 instances, 3,245 word-level Yosys cells and 4,553 flip-flop bits. One pinned model, `claude-opus-5-6`, started with no assertion and got the public documents, the port list with its type packages, and port-level traces of the faults that it had missed. The rules were [committed before round 1](https://github.com/lemma-silicon/lemma-gate/commit/ce7e94edd1ca810be7a423d0ceb0ae38f6bbb8d9). **The gate verdict is PASS**, with a threshold of 85% on the effective rate.

| Step | Assertions proven | Rejected by lemma-gate | Kill rate, raw | Kill rate, effective |
| --- | ---: | --- | ---: | ---: |
| Round 0 | 0 | - | 0 / 60 (0.0%) | 0 / 57 (0.0%) |
| Round 1 | 0 | all 156: the bounded check did not end in time | not graded | not graded |
| Round 2 | 64 | 4 false | 56 / 60 (93.3%) | 56 / 57 (98.2%) |
| Round 3 | 68 | 1 not proven in time | 57 / 60 (95.0%) | 57 / 57 (100.0%) |
| **Sealed suite, held-out** | 68 | - | 50 / 60 (83.3%) | **50 / 53 (94.3%)** |

**Two limits belong beside that verdict.** The raw held-out rate is 83.3%, below the threshold of 85%; the registered basis is the effective rate. And the sample is small: the 95% Wilson interval of the effective held-out rate is 84.6% to 98.1%. The faults are a stratified sample, 120 of 1,281. Peak memory of one tool process: 902 MB. [Waveform report](https://lemmasilicon.dev/demos/opentitan-xbar-main-report.html) · [Report](https://github.com/lemma-silicon/lemma-gate/blob/v0.6.0/benchmarks/opentitan_xbar_main/REPORT.md) · [Methodology](https://github.com/lemma-silicon/lemma-gate/blob/v0.6.0/benchmarks/opentitan_xbar_main/METHODOLOGY.md)

### Flagship benchmark: RTL that is in no training data

The RTL of `secure_reg_alert_ctrl` was written for this benchmark on the day of the run, so it cannot be in training data. One pinned model, `claude-opus-5-6`, started with no assertion and got a specification and the port list. The design, the bugs and the rules were [committed before round 1](https://github.com/lemma-silicon/lemma-gate/commit/c6c3412c8b407d46cc3aadafbb7a33edbf2e4b70). **The gate verdict is PASS**, with a threshold of 85% on the effective rate.

| Step | Assertions proven | Rejected by lemma-gate | Kill rate, raw | Kill rate, effective |
| --- | ---: | --- | ---: | ---: |
| Round 0 | 0 | - | 0 / 117 (0.0%) | 0 / 114 (0.0%) |
| Round 1 | 91 | none | 114 / 117 (97.4%) | 114 / 114 (100.0%) |
| **Sealed suite, held-out** | 91 | - | 75 / 77 (97.4%) | **75 / 75 (100.0%)** |

The faults are wrong operators, late or lost alerts, lock bypasses (CWE-1262), weakened access checks (CWE-1280) and wrong reset values (CWE-1271). The 2 held-out faults that the suite did not kill are proven equivalent to the design. The same suite, unchanged, then found **3 of 3 planted bugs**:

| Defective design | What is wrong | Found | First failing assertion | Cycle | Failing assertions |
| --- | --- | --- | --- | ---: | ---: |
| `bug_01_late_alert` | The fatal alert comes one cycle late | yes | `a_fatal_parity` | 2 | 30 |
| `bug_02_lock_bypass` | A locked register can still be written | yes | `a_rd_thresh_hi` | 4 | 18 |
| `bug_03_silent_error_drop` | The error of a refused access is lost | yes | `a_err_locked_ctrl` | 3 | 11 |

This is a favourable case: the specification is short, complete and exact, and the same model wrote it and the RTL in another session. Read the [methodology](https://github.com/lemma-silicon/lemma-gate/blob/v0.6.0/benchmarks/cleanroom_secure_ctrl/METHODOLOGY.md) with the [report](https://github.com/lemma-silicon/lemma-gate/blob/v0.6.0/benchmarks/cleanroom_secure_ctrl/REPORT.md). CI repeats the grade on x64 Linux, attestation SHA-256 `7f0ac165a186ac2039eeee8ad6d9b1689ab40aff76de58bbc2b5b4c7a9dba039`.

### Third-party RTL: a clean-room run on OpenTitan `rv_timer`

One pinned model, `claude-opus-5-6`, started with no assertion on unmodified third-party RTL. It got the public documents, the port list with its type packages and, for each fault that it had missed, a trace of the ports. It got no other RTL. The rules were [committed before round 1](https://github.com/lemma-silicon/lemma-gate/commit/356a3c728616c01032af584e510f42764faf2bbd). **The gate verdict is PASS**, with a threshold of 85% on the effective rate.

| Step | Assertions proven | Rejected by lemma-gate | Kill rate, raw | Kill rate, effective |
| --- | ---: | --- | ---: | ---: |
| Round 0 | 0 | - | 0 / 133 (0.0%) | 0 / 118 (0.0%) |
| Round 1 | 58 | 22 not proven in time | 102 / 133 (76.7%) | 102 / 118 (86.4%) |
| Round 2 | 82 | 6 false | 105 / 133 (78.9%) | 105 / 118 (89.0%) |
| Round 3 | 88 | none | 118 / 133 (88.7%) | 118 / 118 (100.0%) |
| **Sealed suite, held-out** | 88 | - | 78 / 88 (88.6%) | **78 / 80 (97.5%)** |

Rounds are graded on the tuning faults. The sealed suite was graded once on held-out faults that the model had never seen. The effective rate leaves out faults that are proven equivalent to the design. OpenTitan is public, so the model may have seen this RTL in training: read the [methodology](https://github.com/lemma-silicon/lemma-gate/blob/v0.6.0/benchmarks/opentitan_rv_timer/METHODOLOGY.md) with the [report](https://github.com/lemma-silicon/lemma-gate/blob/v0.6.0/benchmarks/opentitan_rv_timer/REPORT.md). CI repeats the grade on x64 Linux, attestation SHA-256 `cdb8a911a5b8535ed117a976dc0082cd5f70e8033c320696bc66697d08903148`.

### Earlier benchmark: OpenTitan `tlul_adapter_sram`

Unmodified third-party RTL, one sealed run, a secret held-out split. **The gate verdict is PASS on the effective kill rate. On the raw rate it would be FAIL**, as it was in v0.2.0, which judged the raw rate. The rule was changed after that result was known.

| Check | Result |
| --- | --- |
| Assertions proven without a bound | 65 / 65 |
| Covers and triggers reached | 94 / 94 |
| Tuning mutants killed, raw | 70 / 109 (64.2%) |
| Tuning mutants killed, effective | 70 / 76 (92.1%, threshold 80%) |
| Held-out mutants killed, raw | 45 / 72 (62.5%) |
| Held-out mutants killed, effective | 45 / 49 (91.8%, threshold 80%) |
| Survivors proven equivalent to the design | 56 of 66 |

The effective rate leaves out mutants that are proven equivalent to the design. Of the ten other survivors, four are a real gap in the assertions.

The assertions were written by language models, only the newer part was written blind, and this is not a clean blind result: read the [methodology](https://github.com/lemma-silicon/lemma-gate/blob/v0.6.0/benchmarks/opentitan_tlul_adapter_sram/METHODOLOGY.md) with the [report](https://github.com/lemma-silicon/lemma-gate/blob/v0.6.0/benchmarks/opentitan_tlul_adapter_sram/REPORT.md). CI repeats the grade on x64 Linux. OpenTitan is a third-party project, and no endorsement is implied.

## Services

| Track | Scope | Typical duration | Indicative fee (USD) |
| --- | --- | --- | --- |
| [01 · Verification effectiveness and mutation diagnostic](https://lemmasilicon.dev/engagements.html#diagnostic) | What a passing regression would miss | 1–2 weeks | $1,200 – $2,500 |
| [02 · Formal equivalence and CI/CD hardening](https://lemmasilicon.dev/engagements.html#formal-ci) | Proofs and fail-closed gates in CI | 2–4 weeks | $2,500 – $5,000 |
| [03 · Open-PDK pre-silicon physical gating and shuttle prep](https://lemmasilicon.dev/engagements.html#physical-gating) | SKY130, layer-by-layer L1–L5 report | 1–3 weeks | $1,500 – $3,500 |
| [04 · Zero-Trust BYOC infrastructure](https://lemmasilicon.dev/engagements.html#byoc) | The verification stack in your AWS, GCP or Modal account | 2–3 weeks | $3,000 – $6,000 |
| [05 · Agentic SVA synthesis and commercial-portable collateral](https://lemmasilicon.dev/engagements.html#agentic-sva) | Graded `bind` assertions beside your VCS, Xcelium or Questa regression | 1–2 weeks | $1,800 – $3,800 |

The compatibility screen is $0, with a written answer within 2 business days. A $600 single-module pilot is credited toward a full sprint. [Q1 2027 Founding Design Partner slots](https://lemmasilicon.dev/engagements.html#design-partner) carry a 40% reduction on Tracks 01–05. We reply within 1 business day, from a base in UTC+6, with scheduled overlap windows for EU, UK and US teams.

## Public work

Independent technical contributions. No endorsement by any project or maintainer is implied.

- **lemma-gate v0.6.0:** [record and limits](https://lemmasilicon.dev/evidence.html#lemma-gate), the [crossbar benchmark](https://lemmasilicon.dev/evidence.html#subsystem), the [zero-contamination benchmark](https://lemmasilicon.dev/evidence.html#zero-contamination), the [clean-room run on OpenTitan](https://lemmasilicon.dev/evidence.html#clean-room) and the [earlier OpenTitan record](https://lemmasilicon.dev/evidence.html#opentitan).
- **Machdyne open hardware:** [machdyne/angst #1](https://github.com/machdyne/angst/pull/1), a health-test fix in a random-number core. Merged.
- **OpenHW ecosystem:** [cv32e20-dv #80](https://github.com/openhwfoundation/cv32e20-dv/pull/80), bind-based SymbiYosys checks for the CV32E20 decoder and CSRs. Open and in review.
- **AXI-Lite verification sample:** [reports with their limits](https://github.com/lemma-silicon/rtl-verification-sample-axi), including the CV32E20 formal case study.

## Working principles

- Gates are commands that can fail.
- Negative results are reported, not dropped.
- Clients keep 100% of their IP. Client RTL is never used to train models.
- AI-assisted workflows are disclosed in advance and are opt-in only.

## Contact

- Scoping and orders: [engagements@lemmasilicon.dev](mailto:engagements@lemmasilicon.dev)
- Founder, direct correspondence: [founder@lemmasilicon.dev](mailto:founder@lemmasilicon.dev)
- IP security and responsible disclosure: [security@lemmasilicon.dev](mailto:security@lemmasilicon.dev)

Scoping starts with a non-confidential compatibility screen. No proprietary RTL is required.
