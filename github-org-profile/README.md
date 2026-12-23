<a href="https://lemmasilicon.dev/"><img src="https://raw.githubusercontent.com/lemma-silicon/.github/main/profile/banner.png" alt="Lemma Silicon: deterministic verification and physical sign-off" width="100%"></a>

# Lemma Silicon

**Deterministic verification and physical sign-off infrastructure for modern silicon.**

[**Start your order**](https://lemmasilicon.dev/order.html) · [Services](https://lemmasilicon.dev/engagements.html) · [Evidence](https://lemmasilicon.dev/evidence.html) · [Security & BYOC](https://lemmasilicon.dev/security.html) · [About the founder](https://lemmasilicon.dev/about.html) · [Privacy and terms](https://lemmasilicon.dev/legal.html)

Lemma Silicon finds what a passing testbench misses, with formal proof, mutation analysis and reproducible cloud OpenROAD runs, built to run inside your own cloud perimeter. The work complements commercial EDA flows with open-toolchain infrastructure.

## Services

| Track | Scope | Typical duration | Indicative fee (USD) |
| --- | --- | --- | --- |
| [01 · Verification effectiveness and mutation diagnostic](https://lemmasilicon.dev/engagements.html#diagnostic) | What a passing regression would miss | 1–2 weeks | $1,200 – $2,500 |
| [02 · Formal equivalence and CI/CD hardening](https://lemmasilicon.dev/engagements.html#formal-ci) | Proofs and fail-closed gates in CI | 2–4 weeks | $2,500 – $5,000 |
| [03 · Open-PDK physical sign-off and shuttle prep](https://lemmasilicon.dev/engagements.html#physical-signoff) | SKY130, layer-by-layer L1–L5 report | 1–3 weeks | $1,500 – $3,500 |
| [04 · Zero-Trust BYOC infrastructure](https://lemmasilicon.dev/engagements.html#byoc) | The verification stack in your AWS, GCP or Modal account | 2–3 weeks | $3,000 – $6,000 |

The compatibility screen is $0, with a written answer within 48 business hours. A $600 single-module pilot is credited toward a full sprint. [Q1 2027 Founding Design Partner slots](https://lemmasilicon.dev/engagements.html#design-partner) carry a 40% reduction.

## Public work

Independent technical contributions. No endorsement by any project or maintainer is implied.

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
