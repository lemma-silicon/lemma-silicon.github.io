<a href="https://lemmasilicon.dev/"><img src="https://raw.githubusercontent.com/lemma-silicon/.github/main/profile/banner.png" alt="Lemma Silicon: your assertions pass. Would they catch a bug?" width="100%"></a>

# Lemma Silicon

**Your assertions pass. Would they catch a bug?**

We grade RTL assertions, written by people or by AI. We plant faults in the design, prove which of them no test could notice, and show you the ones that your assertions miss, each with a waveform and a fix. It runs inside your network, with no language model and no API key.

[**Grade one module**](https://lemmasilicon.dev/engagements.html#audit-request) · [2-page sample report](https://lemmasilicon.dev/demos/opentitan-esc-timer-upstream-executive.html) · [Evidence](https://lemmasilicon.dev/evidence.html) · [Security](https://lemmasilicon.dev/security.html) · [About](https://lemmasilicon.dev/about.html)

## Try it on your own assertions

[**lemma-gate v0.8.0**](https://github.com/lemma-silicon/lemma-gate) is open source under the MIT licence.

```sh
pip install git+https://github.com/lemma-silicon/lemma-gate@v0.8.0
lemma-gate mirror rtl/ --sva sva/ --top my_block --out-dir grade/
```

It proves your assertions, plants faults, audits the assertions that pass, and writes a 2-page report and a full one with waveforms. It writes no assertion, changes no file of yours and calls no model.

You need Python 3.12 and [OSS CAD Suite](https://github.com/YosysHQ/oss-cad-suite-build/releases/tag/2026-12-09). It also runs as a [GitHub Action](https://github.com/lemma-silicon/lemma-gate#github-action), in [GitLab CI and Jenkins](https://github.com/lemma-silicon/lemma-gate/tree/v0.8.0/templates/ci), and as an [offline appliance](https://github.com/lemma-silicon/lemma-gate/blob/v0.8.0/docs/APPLIANCE_SUPPORT.md) with no network at all.

New in v0.8.0:

- **`mirror`** grades the suite that you already have, in one command.
- **An audit of the assertions that pass.** It names the ones that notice no fault, the clauses that do nothing, and the assumptions that hide a case. A solver answers each question.
- **Several clocks:** with `multiclock: true`, a proof covers every ratio and phase of the clocks. Metastability and the structure of a crossing stay with your CDC tool.

## An upstream suite that passes, and what escaped

OpenTitan's `alert_handler_esc_timer`, unmodified, graded with the assertions of its own authors. We added none.

| | |
| --- | ---: |
| Upstream assertions, written / checked / proven | 40 / 38 / 38 |
| Faults graded, noticed, proven to change nothing | 107, 59, 12 |
| **Escaped, each with a waveform** | **36** |
| Assertions that notice no fault | 5 of 28 |
| Assertions with a clause that does nothing | 8 of 28 |

**The gate verdict is FAIL**, against the default threshold of 90%. One escaped fault leaves all four escalation signals on all the time, and every assertion still passes. The faults are planted, and no bug in OpenTitan is claimed. OpenTitan also has simulation and larger formal testbenches, which may notice many of these.

[2 pages](https://lemmasilicon.dev/demos/opentitan-esc-timer-upstream-executive.html) · [waveforms](https://lemmasilicon.dev/demos/opentitan-esc-timer-upstream-report.html) · [record and limits](https://lemmasilicon.dev/evidence.html#upstream-suite) · [a FIFO between two clocks](https://lemmasilicon.dev/evidence.html#multiclock)

## Results on third-party RTL

Two unmodified OpenTitan blocks. An AI model wrote the assertions from the public documents and the port list. The faults below were locked by hash before that, and graded once. The threshold was 85% on the effective rate.

| Block | Verdict | Raw kill rate [95% interval] | Effective kill rate [95% interval] | Reports |
| --- | --- | --- | --- | --- |
| OpenTitan `rv_timer`, 405 word-level cells | PASS | 78 of 88, **88.6%** [80.3%, 93.7%] | 78 of 80, **97.5%** [91.3%, 99.3%] | [2 pages](https://lemmasilicon.dev/demos/opentitan-rv-timer-executive.html) · [waveforms](https://lemmasilicon.dev/demos/opentitan-rv-timer-report.html) |
| OpenTitan `xbar_main`, 3,245 word-level cells | PASS | 50 of 60, **83.3%** [72.0%, 90.7%] | 50 of 53, **94.3%** [84.6%, 98.1%] | [2 pages](https://lemmasilicon.dev/demos/opentitan-xbar-main-executive.html) · [waveforms](https://lemmasilicon.dev/demos/opentitan-xbar-main-report.html) |

The raw rate counts every survivor. The effective rate leaves out the faults that are proven to change no output. **On the raw rate `xbar_main` would be FAIL, and the lower end of its effective interval is below the threshold too**, so its sample does not show that the rate over all faults is above 85%. OpenTitan is public, so the model may have seen this RTL in training. Read the [records and their limits](https://lemmasilicon.dev/evidence.html).

**The same suites, graded again on every generated security and temporal fault:** both PASS. The assertions catch 201 of 207 on `rv_timer`, and 67 of 73 on `xbar_main`, without the faults that are proven to change no output. These settings were chosen after the blind results were known, so this is not a second blind run. The 2-page reports show these grades and list every miss that fits.

## The Assertion Trust Audit

| | What you get | Fee (USD) |
| --- | --- | --- |
| **Do it yourself** | lemma-gate v0.8.0 | $0 |
| **[Single-Module Audit](https://lemmasilicon.dev/engagements.html#single-module)** | A sealed grade, every generated CWE and temporal fault, survivor triage, waveforms and a 2-page fix list | $1,500, or **$0 if zero non-equivalent surviving faults are found**. Two Founding Partner slots at $600 |
| **[Subsystem Assertion Trust Audit](https://lemmasilicon.dev/engagements.html#subsystem-audit)** | 3–5 critical blocks, SARIF, JUnit and UCIS-aligned files, a validation kit for VCS and Jasper that you run, a walkthrough | $4,500 – $8,500 |
| **[Supported Verification Appliance](https://lemmasilicon.dev/engagements.html#appliance)** | A version-locked container, offline or in your VPC, maintained by us, with a monthly survivor review | $750 – $1,500 per month |
| **[Enterprise Verification Appliance Program](https://lemmasilicon.dev/engagements.html#enterprise)** | One pinned appliance for several projects, with written air-gap and toolchain commitments | $18,000 – $30,000 per year |
| **[DV partners and EU CRA evidence](https://lemmasilicon.dev/engagements.html#dv-partners)** | White-label grading under your MSA, and evidence packs on locks, access checks and reset values | Quoted |

Best suited today for control, bus, register, and security-critical RTL blocks up to ~5,000–10,000 word-level cells, with one clock or with a dual-clock crossing inside. For a crossing we prove and grade its protocol. Its structure, metastability and timing stay with your CDC tool, and full-SoC UVM and sign-off stay in your commercial flow.

## Public work

- **lemma-gate:** the gate behind every audit, with its [record](https://lemmasilicon.dev/evidence.html#lemma-gate).
- **Machdyne open hardware:** [machdyne/angst #1](https://github.com/machdyne/angst/pull/1), a health-test fix in a random number core. Merged.
- **OpenHW CV32E20:** [cv32e20-dv #80](https://github.com/openhwfoundation/cv32e20-dv/pull/80), bind-based formal checks for the decoder and CSRs. Open and in review.

Contributions are independent. No endorsement by any project or maintainer is implied.

## Terms in one line each

You keep 100% of your IP. Client RTL is never used to train models. AI-assisted steps need your written consent. Nothing confidential moves before an NDA. What we could not prove is in the report.

Audits: [engagements@lemmasilicon.dev](mailto:engagements@lemmasilicon.dev) · Founder: [founder@lemmasilicon.dev](mailto:founder@lemmasilicon.dev) · Security: [security@lemmasilicon.dev](mailto:security@lemmasilicon.dev)
