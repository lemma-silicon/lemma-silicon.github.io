# lemmasilicon.dev

The Lemma Silicon website: static HTML, one stylesheet and one script, with no framework and no build step. A push to `main` publishes it through GitHub Pages.

## Preview

```sh
python3 -m http.server 8765 --bind 127.0.0.1
```

Then open <http://127.0.0.1:8765/>.

## Header, drawer, footer and asset versions

The header, drawer and footer are repeated in each page, and one script holds them. The same script stamps the addresses of the stylesheet and the script with a hash of their content, so that no visitor sees a new page with old styles. Run it after a change to `assets/styles.css` or `assets/app.js` too:

```sh
python3 tools/sync_chrome.py          # write them into every page
python3 tools/sync_chrome.py --check  # report pages that differ
```

A new page also needs an entry in `sitemap.xml` and in the `Assemble site` step of `.github/workflows/deploy.yml`, which lists the pages by name.

## Requests and the eligibility worksheet

The builders on `order.html` and `engagements.html` run entirely in the visitor's browser. They write a structured request and offer two actions: open an email to engagements@lemmasilicon.dev (a Zoho group that delivers to founder@), or copy the text. No form is posted anywhere, and every page's content security policy sets `form-action 'none'`. A request therefore arrives only when the visitor sends the email.

The questions and rules of the eligibility worksheet are in two places that must agree: `initWorksheet` in `assets/app.js` and `tools/worksheet.html`, the source of the PDF.

## Benchmark records and demos

The blocks between comments such as `ASSESSMENT_CARD`, `RESULTS_TABLE` and the `…_SLOT` ones in `index.html` and `evidence.html` are written by a script. It reads the attestations at the release tag `RELEASE` of `~/dev/lemma-gate`, whatever the working tree there holds, and copies the reports of the benchmarks to `demos/`, each with one added style that makes it fit a phone (`SMALL_SCREENS` in the script):

```sh
python3 scripts/update_opentitan_evidence.py
```

It recomputes each attestation's digest and matches every input to the benchmark's `manifest.json` or its own files first, and writes nothing if one does not match, or if the x64 Linux attestation gives another result. `--check` reports a page that is out of date. After a release of Lemma Gate, set `RELEASE` to its tag.

The records in `benchmarks/*/certified/` hold their own LVEF v2.0 disposition, and `scripts/certified_evidence.py` writes their cards, tables and demos. It also checks the salt and the hash of each hidden half against the commitment that was public before the run.

The other records were made before LVEF v1.0. For those the script works out the disposition by the rules of LVEF v1.0, prints the recorded verdict beside it, and stops if the two contradict each other. The pages show them folded, under "Earlier records".

## PDFs

```sh
python3 tools/build_pdfs.py
```

It prints the two-page reports in `demos/` and the worksheet in `assets/docs/`, and stops if a page count is wrong. Run it after a report or `tools/worksheet.html` changes.

`security.html` prints as a vendor fact sheet. The sections marked `sheet` are on it. After a change to them, print to PDF, look at it, and update the version date in `sheet-head`. `methodology.html` prints as a whole document.

## Layout of the repository

| Path | Content |
| --- | --- |
| `*.html` | Pages |
| `assets/` | Styles, script, mark, social card, images and documents |
| `demos/` | Reports of Lemma Gate, one self-contained file each, and the PDFs of two |
| `scripts/` | `update_opentitan_evidence.py`, which fills the benchmark records and `demos/`, and `certified_evidence.py`, its part for LVEF v2.0 |
| `tools/` | Header and footer, PDFs, social card and the chip layout image |
| `github-org-profile/` | Text of the organization profile |

## Image credit

`assets/img/neorv32-layout*.webp` is drawn from the GDSII of a SKY130 OpenROAD run of [NEORV32](https://github.com/stnolting/neorv32), copyright Stephan Nolting and NEORV32 contributors, BSD-3-Clause. It is a design file, not fabricated silicon, and no endorsement is implied.
