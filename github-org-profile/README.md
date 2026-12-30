<a href="https://lemmasilicon.dev/"><img src="https://raw.githubusercontent.com/lemma-silicon/.github/main/profile/banner.png" alt="Lemma Silicon, Independent Verification Assurance: your assertions pass. Would they catch a bug?" width="100%"></a>

# Lemma Silicon

**Independent Verification Assurance.** Verification confidence. Independently measured.

We measure the effectiveness of human- and AI-generated RTL assertions. You get reproducible grading, an engineering action plan and evidence that your team can review, and your RTL stays in your environment.

[**Grade One Module**](https://lemmasilicon.dev/engagements.html#request) · [Sample report](https://lemmasilicon.dev/demos/opentitan-esc-timer-lvef2-executive.html) · [Methodology](https://lemmasilicon.dev/methodology.html) · [Results](https://lemmasilicon.dev/evidence.html) · [Compatibility](https://lemmasilicon.dev/compatibility.html) · [Trust](https://lemmasilicon.dev/security.html)

## The product family

| | What it is | Fee (USD) |
| --- | --- | --- |
| **[Lemma Gate](https://github.com/lemma-silicon/lemma-gate)** | Free Local Evaluation. The command line tool and engine, MIT-licensed | $0 |
| **[Lemma Audit](https://lemmasilicon.dev/engagements.html#lemma-audit)** | Independent Assessment, 50% at kickoff and 50% on verified handoff | Single module from $2,500. Subsystem / Multi-Block Pilot $7,500 – $15,000 |
| **[Lemma Assurance](https://lemmasilicon.dev/engagements.html#lemma-assurance)** | Continuous Enterprise Verification Assurance | Team from $18,000 per year. Enterprise $60,000+ per year. Priced by assessed scope and service level, not per seat |

All three follow **[LVEF v2.0](https://lemmasilicon.dev/methodology.html)**, the Lemma Verification Effectiveness Framework. It is our own documented methodology and not an industry standard. It reports each dimension separately, gives an engineering disposition in place of a letter grade, and is open for technical review.

**Assessment Delivery Guarantee.** We confirm technical eligibility and agree on scope before kickoff. If Lemma Silicon cannot deliver the agreed assessment package due to an issue within our supported configuration, you are not charged.

**90-Day Evaluation-to-Enterprise Credit.** 100% of your qualifying Lemma Audit fee applies toward an annual Lemma Assurance subscription started within 90 days.

Does your block qualify for a fixed price? The [eligibility worksheet](https://lemmasilicon.dev/engagements.html#eligibility) has six questions and sends nothing.

## Try Lemma Gate on your own assertions

```sh
pip install git+https://github.com/lemma-silicon/lemma-gate@v1.1.1
lemma-gate mirror rtl/ --sva sva/ --top my_block --out-dir grade/
```

It proves your assertions, plants faults in a copy of the design, proves which of them no assertion can see, reviews the assertions that pass, and writes a 2-page report and a full one with waveforms. It writes no assertion, changes no file of yours and calls no language model.

X and Z values are out of scope and fail-closed: each record says `semantic_model: two_state_formal_only`. Since v1.1.0 it reads sequences over several cycles, and liveness with `s_eventually`. Each record states its LVEF 2.0 disposition with every criterion behind it, `lemma-gate compare` says whether two results may be compared, and `lemma-gate portfolio` puts all modules on one page.

You need Python 3.12 and [OSS CAD Suite](https://github.com/YosysHQ/oss-cad-suite-build/releases/tag/2026-12-09). It also runs as a [GitHub Action](https://github.com/lemma-silicon/lemma-gate#github-action) and as an [offline container](https://github.com/lemma-silicon/lemma-gate/blob/v1.1.1/docs/APPLIANCE_SUPPORT.md), and there are [templates for GitLab CI and Jenkins](https://github.com/lemma-silicon/lemma-gate/tree/v1.1.1/templates/ci). The container also holds third-party tools under [their own licences](https://lemmasilicon.dev/security.html#licences), some of them GPL. Our CI signs the x64 archive and its manifest, and `gh attestation verify` checks them. A [CycloneDX 1.6 SBOM](https://github.com/lemma-silicon/lemma-gate/blob/v1.1.1/appliance/sbom.cdx.json) and a [licence inventory](https://github.com/lemma-silicon/lemma-gate/blob/v1.1.1/appliance/THIRD_PARTY_LICENSES.md) describe the x64 image.

## Results on third-party RTL

| Block | Assertions from | Faults | Raw | Certified | Proven to escape | Disposition |
| --- | --- | --- | --- | --- | --- | --- |
| OpenTitan `xbar_main` | An AI model | 951, full census | Held-out 353 of 380, **92.9%**<br>Tuning 539 of 571, **94.4%** | Held-out 353 of 361, **97.8%**<br>Tuning 539 of 545, **98.9%** | 14 | Conditional (1 blocking, 2 advisory) |
| OpenTitan `alert_handler_esc_timer` | Its own upstream authors | 174, full census | Held-out 44 of 69, **63.8%**<br>Tuning 65 of 105, **61.9%** | Held-out 44 of 66, **66.7%**<br>Tuning 65 of 97, **67.0%** | 45, and 8 hidden by an assumption | Review required (2 blocking, 5 advisory) |
| OpenTitan `rv_timer` | An AI model | 297, full census | Held-out 98 of 118, **83.1%**<br>Tuning 148 of 179, **82.7%** | Held-out 98 of 100, **98.0%**<br>Tuning 148 of 151, **98.0%** | 5 | Conditional (1 blocking, 2 advisory) |
| pulp-platform `cc_cdc_fifo_gray`, two clocks | Lemma Silicon | 52, full census | Held-out 19 of 20, **95.0%**<br>Tuning 25 of 32, **78.1%** | Held-out 19 of 19, **100%**<br>Tuning 25 of 29, **86.2%** | 4 | Review required (0 blocking, 2 advisory) |

Each record holds its own LVEF v2.0 disposition, under the policy profile “milestone”: at least 90% certified in each half. Raw counts every fault. Certified leaves out only the faults that are proven to change no output. The two halves of a fault set are never added up. A full census is a count, so it has no interval.

The hash of each hidden half was public before the first run, and no assertion was changed after a result. The record of `xbar_main` is from its second complete run, which was not blind; the first one had the same class for every fault. Our public CI repeats each grade on x64 Linux and signs its record:

```sh
gh release download v1.1.1 --repo lemma-silicon/lemma-gate --pattern '*.attestation.json'
gh attestation verify xbar_main.attestation.json --repo lemma-silicon/lemma-gate
```

**Real bugs, blind.** A script chose seven historical bugs from open-source projects, and an AI model wrote the assertions without seeing them. The suites [found four of the seven](https://github.com/lemma-silicon/lemma-gate/tree/v1.1.1/benchmarks/blind_defects), and the kill rate did not say which. Seven small modules are no sample.

OpenTitan is public, so an AI model may have seen this RTL in training. The faults are planted, and no defect in OpenTitan or pulp-platform is claimed. The table is no ranking, because some blocks are easier to check than others. [All records, with earlier and failed grades](https://lemmasilicon.dev/evidence.html)

## Scope

Best suited today for control, bus, register and security-critical blocks up to 10,000 word-level cells, with one clock or with a crossing between two. The structure of a crossing, metastability and timing stay with your CDC and sign-off tools. The files for Synopsys VCS, Cadence Xcelium, Siemens Questa Formal and Cadence JasperGold are a preview: untested on commercial tools, statically dual-parser verified. The [compatibility matrix](https://lemmasilicon.dev/compatibility.html) says what each label rests on.

Do you run a DV or formal consultancy? See the [partner page](https://lemmasilicon.dev/partners.html).

## Public work

- **Machdyne open hardware:** [machdyne/angst #1](https://github.com/machdyne/angst/pull/1), a health-test fix in a random number core. Merged.
- **OpenHW CV32E20:** [cv32e20-dv #80](https://github.com/openhwfoundation/cv32e20-dv/pull/80), bind-based formal checks for the decoder and CSRs. Open and in review.

Contributions are independent. No endorsement by any project or maintainer is implied.

## Contact

Assessments: [engagements@lemmasilicon.dev](mailto:engagements@lemmasilicon.dev) · Founder: [founder@lemmasilicon.dev](mailto:founder@lemmasilicon.dev) · Security: [security@lemmasilicon.dev](mailto:security@lemmasilicon.dev)

You keep 100% of your IP. Client RTL is never used to train models. Nothing confidential moves before an NDA.
