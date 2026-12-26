# lemmasilicon.dev

The Lemma Silicon website: static HTML, one stylesheet and one script, with no framework and no build step. A push to `main` publishes it through GitHub Pages.

## Preview

```sh
python3 -m http.server 8765 --bind 127.0.0.1
```

Then open <http://127.0.0.1:8765/>.

## Orders and scoping briefs

The builders on `order.html` and `engagements.html` run entirely in the visitor's browser. They write a structured brief and offer two actions: open an email to engagements@lemmasilicon.dev (a Zoho group that delivers to founder@), or copy the brief. No form is posted anywhere, and every page's content security policy sets `form-action 'none'`.

An inquiry therefore arrives only when the visitor sends the email.

## Benchmark records and demos

The blocks between the `…_SLOT` and `PROOF_STRIP` comments in `evidence.html` and `index.html` are written by a script, from the attestations in `~/dev/lemma-gate/benchmarks/`. It also copies the `report.html` and `executive_triage.html` of the benchmarks to `demos/`:

```sh
python3 scripts/update_opentitan_evidence.py
```

It recomputes each attestation's digest and matches every input to the benchmark's `manifest.json` or its own files first, and writes nothing if one does not match, or if the x64 Linux attestation gives another result. `--check` reports a page that is out of date. After a release of lemma-gate, set `RELEASE` in the script to its tag, because the links go there.

## Vendor security fact sheet

`security.html` prints as a two-page fact sheet. The sections marked `sheet` are on it. After a change to them, print to PDF and check that it is still two pages, and update the version date in `sheet-head`.

## Layout of the repository

| Path | Content |
| --- | --- |
| `*.html` | Pages. The header and footer are repeated in each. |
| `assets/` | Styles, script, mark, social card and images |
| `tools/` | Scripts that draw the social card and the chip layout image |
| `github-org-profile/` | Text of the organization profile |
| `demos/` | Interactive reports of `lemma-gate report`, one self-contained file each |
| `scripts/` | `update_opentitan_evidence.py`, which fills the benchmark records and `demos/` |

## Image credit

`assets/img/neorv32-layout*.webp` is drawn from the GDSII of a SKY130 OpenROAD run of [NEORV32](https://github.com/stnolting/neorv32), copyright Stephan Nolting and NEORV32 contributors, BSD-3-Clause. It is a design file, not fabricated silicon, and no endorsement is implied.
