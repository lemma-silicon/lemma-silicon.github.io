<a href="https://lemmasilicon.dev/"><img src="https://raw.githubusercontent.com/lemma-silicon/.github/main/profile/banner.png" alt="Lemma Silicon, Independent Verification Assurance: your assertions pass. Would they catch a bug?" width="100%"></a>

# Lemma Silicon

**Independent Verification Assurance.** Verification confidence. Independently measured.

We measure the effectiveness of human- and AI-generated RTL assertions. You get reproducible grading, an engineering action plan and evidence that your team can review, and your RTL stays in your environment.

[**Grade One Module**](https://lemmasilicon.dev/engagements.html#request) · [Sample report](https://lemmasilicon.dev/demos/opentitan-rv-timer-executive.html) · [Methodology](https://lemmasilicon.dev/methodology.html) · [Results](https://lemmasilicon.dev/evidence.html) · [Compatibility](https://lemmasilicon.dev/compatibility.html) · [Trust](https://lemmasilicon.dev/security.html)

## The product family

| | What it is | Fee (USD) |
| --- | --- | --- |
| **[Lemma Gate](https://github.com/lemma-silicon/lemma-gate)** | Free Local Evaluation. The command line tool and engine, MIT-licensed | $0 |
| **[Lemma Audit](https://lemmasilicon.dev/engagements.html#lemma-audit)** | Independent Module & Multi-Block Assessment | From $2,500 for one module. $6,500 – $12,000 for 3–5 blocks that share one build environment |
| **[Lemma Assurance](https://lemmasilicon.dev/engagements.html#lemma-assurance)** | Continuous Enterprise Verification Assurance | From $18,000 per year for a team. $36,000 – $50,000 per year for an enterprise |

All three follow **[LVEF v1.0](https://lemmasilicon.dev/methodology.html)**, the Lemma Verification Effectiveness Framework. It is our own documented methodology and not an industry standard. It reports six dimensions separately, gives an engineering disposition in place of a letter grade, and is open for technical review.

**Assessment Delivery Guarantee.** We confirm technical eligibility and agree on scope before kickoff. If Lemma Silicon cannot deliver the agreed assessment package due to an issue within our supported configuration, you are not charged.

**90-Day Evaluation-to-Enterprise Credit.** 100% of your qualifying Lemma Audit fee applies toward an annual Lemma Assurance subscription started within 90 days.

Does your block qualify for a fixed price? The [eligibility worksheet](https://lemmasilicon.dev/engagements.html#eligibility) has six questions and sends nothing.

## Try Lemma Gate on your own assertions

```sh
pip install git+https://github.com/lemma-silicon/lemma-gate@v0.9.0
lemma-gate mirror rtl/ --sva sva/ --top my_block --out-dir grade/
```

It proves your assertions, plants faults in a copy of the design, reviews the assertions that pass, and writes a 2-page report and a full one with waveforms. It writes no assertion, changes no file of yours and calls no language model.

Since v0.9.0 each record states its LVEF 1.0 disposition with every criterion behind it, `lemma-gate compare` says whether two results may be compared, and `lemma-gate portfolio` puts all modules on one page.

You need Python 3.12 and [OSS CAD Suite](https://github.com/YosysHQ/oss-cad-suite-build/releases/tag/2026-12-09). It also runs as a [GitHub Action](https://github.com/lemma-silicon/lemma-gate#github-action) and as an [offline container](https://github.com/lemma-silicon/lemma-gate/blob/v0.9.0/docs/APPLIANCE_SUPPORT.md), and there are [templates for GitLab CI and Jenkins](https://github.com/lemma-silicon/lemma-gate/tree/v0.9.0/templates/ci). The container also holds third-party tools under [their own licences](https://lemmasilicon.dev/security.html#licences), some of them GPL. A [CycloneDX 1.6 SBOM](https://github.com/lemma-silicon/lemma-gate/blob/v0.9.0/appliance/sbom.cdx.json) and a [licence inventory](https://github.com/lemma-silicon/lemma-gate/blob/v0.9.0/appliance/THIRD_PARTY_LICENSES.md) describe the x64 image.

## Results on third-party RTL

| Block | Assertions from | Mode | Raw | Effective | Disposition, our reading | Recorded verdict |
| --- | --- | --- | --- | --- | --- | --- |
| OpenTitan `rv_timer` | An AI model | Predeclared holdout | 78 of 88, **88.6%** | 78 of 80, **97.5%** | Conditional | PASS at 85% effective |
| OpenTitan `xbar_main` | An AI model | Predeclared holdout, sampled | 50 of 60, **83.3%** | 50 of 53, **94.3%** | Conditional | PASS at 85% effective |
| OpenTitan `alert_handler_esc_timer` | Its own upstream authors | Development | Held-out 24 of 42, **57.1%**<br>Tuning 35 of 65, **53.8%** | Held-out 24 of 39, **61.5%**<br>Tuning 35 of 56, **62.5%** | Review required | FAIL at 90% effective, required in each half |
| pulp-platform `cc_cdc_fifo_gray`, two clocks | Lemma Silicon | Development | Held-out 14 of 17, **82.4%**<br>Tuning 24 of 28, **85.7%** | Held-out 14 of 17, **82.4%**<br>Tuning 24 of 25, **96.0%** | Review required | FAIL at 90% effective, required in each half |

Raw counts every fault. Effective leaves out the faults that are proven to change no output. The two halves of a fault set are never added up.

**These records hold no LVEF disposition.** They come from releases before v0.9.0. The disposition and the mode are [our reading](https://lemmasilicon.dev/methodology.html#status) of each one, and the recorded verdict stands beside it. The rows differ in fault set, threshold and engine version and are not eligible for comparison with one another.

On the raw rate `xbar_main` would miss its threshold, and the lower end of its effective interval (84.6%) is below it too. OpenTitan is public, so an AI model may have seen this RTL in training. The faults are planted, and no defect in OpenTitan or pulp-platform is claimed. [All records, with earlier and failed grades](https://lemmasilicon.dev/evidence.html)

## Scope

Best suited today for control, bus, register and security-critical blocks up to 10,000 word-level cells, with one clock or with a crossing between two. The structure of a crossing, metastability and timing stay with your CDC and sign-off tools. The files for Synopsys VCS, Cadence Xcelium, Siemens Questa Formal and Cadence JasperGold are a preview: statically dual-parser verified; awaiting licensed partner execution. The [compatibility matrix](https://lemmasilicon.dev/compatibility.html) says what each label rests on.

Do you run a DV or formal consultancy? See the [partner page](https://lemmasilicon.dev/partners.html).

## Public work

- **Machdyne open hardware:** [machdyne/angst #1](https://github.com/machdyne/angst/pull/1), a health-test fix in a random number core. Merged.
- **OpenHW CV32E20:** [cv32e20-dv #80](https://github.com/openhwfoundation/cv32e20-dv/pull/80), bind-based formal checks for the decoder and CSRs. Open and in review.

Contributions are independent. No endorsement by any project or maintainer is implied.

## Contact

Assessments: [engagements@lemmasilicon.dev](mailto:engagements@lemmasilicon.dev) · Founder: [founder@lemmasilicon.dev](mailto:founder@lemmasilicon.dev) · Security: [security@lemmasilicon.dev](mailto:security@lemmasilicon.dev)

You keep 100% of your IP. Client RTL is never used to train models. Nothing confidential moves before an NDA.
