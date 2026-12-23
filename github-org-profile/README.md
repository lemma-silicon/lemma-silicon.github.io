<a href="https://lemma-silicon.github.io/"><img src="https://lemma-silicon.github.io/assets/og-card.png" alt="Lemma Silicon: deterministic verification and physical sign-off" width="100%"></a>

# Lemma Silicon

**Deterministic verification and physical sign-off infrastructure for modern silicon.**

[**Start your order**](https://lemma-silicon.github.io/order.html) · [Services](https://lemma-silicon.github.io/engagements.html) · [Evidence](https://lemma-silicon.github.io/evidence.html) · [Security & BYOC](https://lemma-silicon.github.io/security.html)

Lemma Silicon finds what a passing testbench misses, with formal proof, mutation analysis and reproducible cloud OpenROAD runs, built to run inside your own cloud perimeter. The work complements commercial EDA flows with open-toolchain infrastructure.

## Services

| Track | Scope | Typical duration |
| --- | --- | --- |
| [01 · Verification effectiveness and mutation diagnostic](https://lemma-silicon.github.io/engagements.html#diagnostic) | What a passing regression would miss | 1–2 weeks |
| [02 · Formal equivalence and CI/CD hardening](https://lemma-silicon.github.io/engagements.html#formal-ci) | Proofs and fail-closed gates in CI | 2–4 weeks |
| [03 · Open-PDK physical sign-off and shuttle prep](https://lemma-silicon.github.io/engagements.html#physical-signoff) | SKY130, layer-by-layer L1–L5 report | 1–3 weeks |
| [04 · Zero-Trust BYOC infrastructure](https://lemma-silicon.github.io/engagements.html#byoc) | The verification stack in your AWS, GCP or Modal account | 2–3 weeks |

## Public work

Independent technical contributions. No endorsement by any project or maintainer is implied.

- **Machdyne open hardware:** [machdyne/angst #1](https://github.com/machdyne/angst/pull/1), a health-test fix in a random-number core. Merged.
- **OpenHW ecosystem:** [cv32e20-dv #80](https://github.com/openhwfoundation/cv32e20-dv/pull/80), bind-based SymbiYosys checks for the CV32E20 decoder and CSRs. Open and in review.
- **AXI-Lite verification sample:** [regression, mutation and formal results with their limits](https://lemma-silicon.github.io/evidence.html#axi-lite).

## Working principles

- Gates are commands that can fail.
- Negative results are reported, not dropped.
- Clients keep 100% of their IP. Client RTL is never used to train models.
- AI-assisted workflows are disclosed in advance and are opt-in only.

## Contact

- Scoping and partnerships: [founder@lemmasilicon.dev](mailto:founder@lemmasilicon.dev)
- IP security and responsible disclosure: [security@lemmasilicon.dev](mailto:security@lemmasilicon.dev)

Scoping starts with a non-confidential compatibility screen. No proprietary RTL is required.
