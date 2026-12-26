#!/usr/bin/env python3
"""Write the benchmark records in evidence.html, the assessment card and results in index.html, and demos/.

Usage:
    python3 scripts/update_opentitan_evidence.py            # update both pages
    python3 scripts/update_opentitan_evidence.py --check    # exit 1 if a page is out of date
    python3 scripts/update_opentitan_evidence.py --values   # print the figures

Reads every benchmarks/{opentitan,cleanroom}_*/attestation.json of ~/dev/lemma-gate at the tag
RELEASE, or the same file in a lemma-out/ folder below it. The tag is read, and never the working
tree, so work in progress there cannot reach the site. --benchmarks names another folder. No number
is typed by hand: each one is taken from an attestation whose own SHA-256 has been recomputed first.

The records were made before LVEF v1.0. The disposition beside each one is computed here from its
figures, by the rules on methodology.html, and is always shown with the verdict that was recorded.

Nothing is written if any attestation has the wrong digest or schema, if its inputs
cannot be traced, or if the x64 Linux attestation gives another result than the sealed one.
Every input hash must match manifest.json, which pins the OpenTitan commit, or a file in the
benchmark folder. A FAIL verdict is published as FAIL.

A benchmark with a PREREGISTRATION.json is a clean-room run. It has its own slot, above the
others, and it is refused if the run is not the registered one or if more than one model
answered. A cleanroom_* benchmark is on RTL of our own, so there is no manifest.json: every input
must be a file of the benchmark folder. Its bug hunt must be one of the sealed suite.

The report.html of a benchmark is copied to demos/, after a check that it shows the same
attestation and loads nothing from elsewhere. So is strict/executive_triage.html, the two-page
report of a second grade: the sealed suite, unchanged, on every security and temporal fault.
That grade is refused if one of its inputs is not an input of the sealed one. Every copy gets one
style of ours, SMALL_SCREENS, so that it fits a phone.

upstream_suite_* and multiclock_* have slots of their own. No model wrote those suites blind, so
there is no registration. Every input must be pinned by manifest.json or lie in the benchmark folder,
and in the grade of an upstream suite only lemma.yaml may be ours.
Standard library only.
"""
import argparse
import hashlib
import io
import json
import math
import pathlib
import re
import subprocess
import sys
import tarfile
import tempfile
from html import escape

SCHEMA = "lemma-gate/attestation/v2"
DIGEST = "attestation_sha256"
GATE = pathlib.Path.home() / "dev" / "lemma-gate"
SITE = pathlib.Path(__file__).resolve().parent.parent
REPOSITORY = "https://github.com/lemma-silicon/lemma-gate"
RELEASE = "v0.9.0"  # the tag that the links go to; it holds every record on these pages
DEMOS = {
    "cleanroom_secure_ctrl": "cleanroom-secure-ctrl-report.html",
    "opentitan_rv_timer": "opentitan-rv-timer-report.html",
    "opentitan_xbar_main": "opentitan-xbar-main-report.html",
}
EXECUTIVE = {
    "opentitan_rv_timer": "opentitan-rv-timer-executive.html",
    "opentitan_xbar_main": "opentitan-xbar-main-executive.html",
}
KIND = {
    "opentitan_rv_timer": "Timer peripheral",
    "opentitan_xbar_main": "Main crossbar, 4 hosts and 31 devices",
}
EARLY = "opentitan_tlul_adapter_sram"
FIRST = "v0.2.0"  # the release whose grade of EARLY failed; it had another schema and no equivalence proofs
ANCHOR = {"opentitan_rv_timer": "clean-room", "opentitan_xbar_main": "subsystem", EARLY: "opentitan"}
DISPOSITIONS = {  # LVEF v1.0 name: (words, chip)
    "CRITERIA_MET": ("Criteria met", "pass"),
    "CONDITIONAL": ("Conditional", "gate"),
    "REVIEW_REQUIRED": ("Review required", "fail"),
    "INCONCLUSIVE": ("Inconclusive", "pending"),
}
UPSTREAM = "upstream_suite_alert_handler_esc_timer"
CLOCKS = "multiclock_cdc_fifo_gray"
SMALL_SCREENS = """/* Added by lemmasilicon.dev for small screens. The rest is the report as it was released. */
@media screen and (max-width: 840px) {
  body > main, main { grid-template-columns: minmax(0, 1fr); }
  .sheet { justify-self: center; }
}
@media screen and (max-width: 700px) {
  h1 { overflow-wrap: anywhere; max-width: 100%; }
  .checks { grid-template-columns: minmax(0, 1fr); }
  .readout ul { grid-template-columns: minmax(0, 1fr); }
  .readout li b { overflow-wrap: anywhere; min-width: 0; }
  .sheet { padding: 20px 16px; font-size: 13px; }
  .sheet header, .sheet small, .sheet .note, .sheet .why, .sheet thead th, .sheet .tiles dt { font-size: 12px; }
  .sheet .rates th:first-child { width: 30%; }
  .sheet .actions h2 { font-size: 14px; }
  .sheet .actions p, .sheet .lead { font-size: 13px; }
  .sheet .facts div { display: block; }
  .sheet .facts dd { font-size: 11px; }
  /* the audit of the classes: the name, then its six figures with their names */
  .sheet .audit, .sheet .audit tbody, .sheet .plan, .sheet .plan tbody, .sheet .plan tr, .sheet .plan th, .sheet .plan td { display: block; width: auto; min-width: 0; }
  .sheet .audit thead, .sheet .plan thead { display: none; }
  .sheet .audit tr { display: grid; grid-template-columns: repeat(3, minmax(0, 1fr)); gap: 6px 12px; padding: 10px 0; border-top: 1px solid var(--line); }
  .sheet .audit th { grid-column: 1 / -1; padding: 0; border: 0; }
  .sheet .audit td { padding: 0; border: 0; text-align: left; }
  .sheet .audit td.none { grid-column: 1 / -1; }
  .sheet .audit td:not(.none)::before, .sheet .plan td:nth-child(n+3)::before { display: block; font: 400 12px/1.4 var(--body); color: var(--label); }
  .sheet .audit td:nth-child(2)::before { content: "Made"; }
  .sheet .audit td:nth-child(3)::before { content: "Graded"; }
  .sheet .audit td:nth-child(4)::before { content: "Noticed"; }
  .sheet .audit td:nth-child(5)::before { content: "No effect"; }
  .sheet .audit td:nth-child(6)::before { content: "Open"; }
  .sheet .audit td:nth-child(7)::before { content: "Coverage"; }
  /* the action plan: one fault below the other, each part with its name */
  .sheet .plan th, .sheet .plan td { padding: 0 0 8px; border: 0; }
  .sheet .plan tr:not(.drawn) { padding-top: 12px; border-top: 1px solid var(--line); }
  .sheet .plan td, .sheet .plan td p { font-size: 13px; }
  .sheet .plan td h2 { font-size: 14px; }
  .sheet .plan td:nth-child(3)::before { content: "Recommended Action"; }
  .sheet .plan td:nth-child(4)::before { content: "Owner Role"; }
  .sheet .plan td:nth-child(5)::before { content: "Closure Evidence"; }
  .sheet .plan .wave { max-width: 340px; }
}
"""
AUDITS = {  # benchmark: (interactive report, two-page report) in demos/
    UPSTREAM: ("opentitan-esc-timer-upstream-report.html", "opentitan-esc-timer-upstream-executive.html"),
    CLOCKS: ("pulp-cdc-fifo-gray-report.html", "pulp-cdc-fifo-gray-executive.html"),
}
ASSURANCE = "assertion_assurance_record"
TELEMETRY = "telemetry"  # memory and times of one run, so it is in no digest
CLASSES = {
    "operator": "Operator",
    "temporal": "Temporal",
    "cwe_1262_lock_bypass": "CWE-1262, lock bypass",
    "cwe_1280_access_guard": "CWE-1280, access guard",
    "cwe_1271_reset_leak": "CWE-1271, reset",
}
YOSYS_BUILD = re.compile(r"(Yosys \S+ \(git sha1 [0-9a-f]+), .*\)")


def slot(name):
    return re.compile(rf"(<!-- {name}:[^\n]*-->\n).*?([ \t]*<!-- /{name} -->)", re.S)


class Refused(Exception):
    """The evidence is missing or cannot be trusted. Nothing is written."""


def find(benchmarks):
    paths = []
    folders = [*benchmarks.glob("opentitan_*"), *benchmarks.glob("cleanroom_*")]
    for folder in sorted(p for p in folders if p.is_dir()):
        found = [p for p in (folder / "attestation.json", folder / "lemma-out" / "attestation.json") if p.is_file()]
        if len(found) != 1:
            raise Refused(f"{folder}: expected one attestation.json, found {len(found)}")
        paths.append((folder.name, found[0]))
    if not paths:
        raise Refused(f"no benchmark with an attestation.json under {benchmarks}")
    return paths


def load(path):
    try:
        data = json.loads(path.read_text(encoding="utf-8"))
    except ValueError as error:
        raise Refused(f"{path}: not valid JSON ({error})") from error
    if not isinstance(data, dict) or data.get("schema") != SCHEMA:
        raise Refused(f"{path}: schema is not {SCHEMA}")
    if digest(data) != data.get(DIGEST):
        raise Refused(f"{path}: content does not match its {DIGEST}")
    return data


def digest(data):
    """The same canonical form as lemma_gate.report.digest."""
    body = {k: v for k, v in data.items() if k not in (DIGEST, TELEMETRY)}
    text = json.dumps(body, sort_keys=True, separators=(",", ":"), ensure_ascii=False)
    return hashlib.sha256(text.encode()).hexdigest()


def cross_host_digest(data):
    """As lemma_gate.report.cross_host_digest: without the Yosys compiler, the container
    record, and which of several broken assertions the solver shows for a killed mutant."""
    body = {k: v for k, v in data.items() if k != "container"}
    body["tools"] = {k: YOSYS_BUILD.sub(r"\1)", v) for k, v in data["tools"].items()}
    body["stages"] = json.loads(json.dumps(data["stages"]))
    for split in ("tuning", "held_out"):
        for mutant in body["stages"]["mutation"].get(split, {}).get("mutants", []):
            del mutant["killed_by"]
    return digest(body)


def linux(folder, data):
    """The attestation of the x64 Linux CI run. It must hold the same result as the sealed one."""
    path = folder / "attestation_x64_linux.json"
    found = load(path)
    if found["container"]["platform"] != "linux-x64":
        raise Refused(f"{path}: not written on x64 Linux")
    if cross_host_digest(found) != cross_host_digest(data):
        raise Refused(f"{path}: the result is not the sealed one")
    return found


def trace(folder, data):
    """Return the pinned OpenTitan origin, after matching every input of the run to it.

    The gate's own git fields cannot show this: the OpenTitan files are fetched, not
    committed, and the sealed grade runs in a copy outside any repository.
    """
    if folder.name.startswith("cleanroom_"):
        return own_design(folder, data)
    manifest = json.loads((folder / "manifest.json").read_text(encoding="utf-8"))
    upstream = folder / "opentitan"
    own = {
        hashlib.sha256(p.read_bytes()).hexdigest()
        for p in folder.rglob("*") if p.is_file() and upstream not in p.parents
    }
    pinned = 0
    for name, value in data["source"]["files_sha256"].items():
        if name.startswith("opentitan/"):
            if manifest["files_sha256"].get(name.removeprefix("opentitan/")) != value:
                raise Refused(f"{folder.name}: {name} is not the file that manifest.json pins")
            pinned += 1
        elif value not in own:
            raise Refused(f"{folder.name}: {name} matches no file in the benchmark folder")
    if not pinned:
        raise Refused(f"{folder.name}: the run used no OpenTitan file")
    changed = manifest["modified"] is not False or bool(manifest["stubs"])
    return {
        "repository": manifest["repository"], "commit": manifest["commit"], "files": pinned,
        "changed": changed, "methodology": (folder / "METHODOLOGY.md").is_file(),
        "run": clean_room(folder, data), "own": False,
    }


def own_design(folder, data):
    """RTL written for the benchmark. Every input must be a file of the benchmark folder."""
    for name, value in data["source"]["files_sha256"].items():
        path = folder / name
        if not path.is_file() or hashlib.sha256(path.read_bytes()).hexdigest() != value:
            raise Refused(f"{folder.name}: {name} is not the file in the benchmark folder")
    run = clean_room(folder, data)
    hunt = json.loads((folder / "bug_hunt.json").read_text(encoding="utf-8"))
    if hunt["suite_sha256"] != run["suite_sha256"]:
        raise Refused(f"{folder.name}: bug_hunt.json is not about the sealed suite")
    for bug in hunt["bugs"]:
        if hashlib.sha256((folder / "bugs" / f"{bug['id']}.sv").read_bytes()).hexdigest() != bug["rtl_sha256"]:
            raise Refused(f"{folder.name}: bug_hunt.json is not about the published {bug['id']}.sv")
    return {"run": run, "own": True, "bugs": hunt["bugs"]}


def clean_room(folder, data):
    """The evidence of a registered run, or None. It must be the run that was registered."""
    path = folder / "PREREGISTRATION.json"
    if not path.is_file():
        return None
    registered = json.loads(path.read_text(encoding="utf-8"))
    run = json.loads((folder / "evidence.json").read_text(encoding="utf-8"))
    mutation = data["stages"]["mutation"]
    checks = {
        "the registration": hashlib.sha256(path.read_bytes()).hexdigest() == run["preregistration"]["sha256"],
        "the config": hashlib.sha256((folder / "lemma.yaml").read_bytes()).hexdigest() == registered["config_sha256"],
        "the model": {t["model"] for t in run["turns"]} == {registered["agent"]["model"]},
        "the threshold": all(mutation[s]["threshold"] == registered[f"{s}_threshold"] for s in ("tuning", "held_out")),
        "the threshold basis": mutation["threshold_basis"] == registered["threshold_basis"],
        "the mutants": all(mutation["commitments"][f"{s}_sha256"] == registered["mutants"][f"{s}_sha256"]
                           for s in ("tuning", "held_out")),
        "the grade": run["grade"]["attestation_sha256"] == data[DIGEST],
        "the empty start": registered["base_suite"].startswith("EMPTY") and run["baseline"]["killed"] == 0,
    }
    wrong = [name for name, ok in checks.items() if not ok]
    if wrong:
        raise Refused(f"{folder.name}: not the registered run: {', '.join(wrong)}")
    return {"registered": registered, **run}


def raw(split):
    return f"{split['killed']}/{split['total']} ({split['raw_kill_rate']:.2%})"


def effective(split):
    """The rate without the mutants that the gate proved equivalent to the design."""
    return f"{split['killed']}/{split['total'] - split['proven_equivalent']} ({split['effective_kill_rate']:.2%})"


def left(split):
    survivors = split["total"] - split["killed"]
    return (f"{survivors}: {split['proven_equivalent']} proven equivalent, {split['survived_real']} real, "
            f"{split['equiv_undecided']} undecided")


def facts(data):
    """The published figures. A stage that did not run is "not measured", never zero."""
    stages = data["stages"]
    sound, vacuity, mutation = stages["soundness"], stages["non_vacuity"], stages["mutation"]
    missing = "not measured"
    result = dict.fromkeys(
        ("proofs", "covers", "tuning_raw", "tuning_effective", "tuning_left", "held_out_raw", "held_out_effective",
         "held_out_left", "threshold", "split", "uncounted", "ports"), missing)
    if sound["status"] != "NOT_RUN":
        count = len(sound["assertions"])
        # The attestation holds one proof status for all assertions, not one for each.
        result["proofs"] = f"{count}/{count} proven" if sound["prove"] == "PASS" else (
            f"{count} assertions, unbounded proof {sound['prove']}")
        if sound["status"] != "PASS":
            result["proofs"] = f"{count} assertions, stage {sound['status']}, unbounded proof {sound['prove']}"
    if vacuity["status"] != "NOT_RUN":
        result["covers"] = f"{sum(vacuity['covers'].values())}/{len(vacuity['covers'])} reached"
    if mutation["status"] != "NOT_RUN":
        for name in ("tuning", "held_out"):
            result[f"{name}_raw"] = raw(mutation[name])
            result[f"{name}_effective"] = effective(mutation[name])
            result[f"{name}_left"] = left(mutation[name])
        limits = {f"{mutation[n]['threshold']:.0%}" for n in ("tuning", "held_out")}
        result["threshold"] = f"{' and '.join(sorted(limits))} on the {mutation['threshold_basis']} rate"
        result["split"] = "secret salt" if mutation["salted"] else "public seed"
        result["uncounted"] = f"{len(mutation['stillborn'])} did not elaborate"
        if "inactive" in mutation:  # since lemma-gate 0.2
            result["uncounted"] += f", {len(mutation['inactive'])} gave the unchanged netlist"
    if "port_only" in stages:  # since lemma-gate 0.2, if the config asks for it
        result["ports"] = stages["port_only"]["status"]
    return result


def rule_change(data):
    """A PASS on the effective rate must not hide that the raw rate misses the threshold."""
    mutation = data["stages"]["mutation"]
    low = [n for n in ("tuning", "held_out") if mutation[n]["raw_kill_rate"] < mutation[n]["threshold"]]
    if mutation["threshold_basis"] != "effective" or data["verdict"] != "PASS" or not low:
        return ""
    return ("\n        <p><strong>On the raw rate the verdict would be FAIL.</strong> lemma-gate v0.2.0 judged the raw rate and "
            "failed this block. The rule was changed after that result was known, because no assertion can kill a mutant "
            "that is equivalent to the design.</p>")


def render(name, data, origin, ci):
    f = facts(data)
    verdict = data["verdict"]
    chip = "pass" if verdict == "PASS" else "fail"
    version = data["tools"]["lemma-gate"]
    folder = f"{REPOSITORY}/tree/{RELEASE}/benchmarks/{name}"
    blob = f"{REPOSITORY}/blob/{RELEASE}/benchmarks/{name}"
    detail = "" if verdict == "PASS" else (
        f"\n        <p><strong>The gate verdict is {escape(verdict)}.</strong> Stages that did not pass: "
        f"{escape(', '.join(data['failed_stages']))}. We publish the result as it is.</p>")
    detail += rule_change(data)
    rows = [
        ("Assertions, unbounded proof", f["proofs"]),
        ("Covers and triggers", f["covers"]),
        ("Tuning kill rate, effective", f["tuning_effective"]),
        ("Tuning kill rate, raw", f["tuning_raw"]),
        ("Tuning survivors", f["tuning_left"]),
        ("Held-out kill rate, effective", f["held_out_effective"]),
        ("Held-out kill rate, raw", f["held_out_raw"]),
        ("Held-out survivors", f["held_out_left"]),
        ("Threshold", f["threshold"]),
        ("Held-out split", f["split"]),
        ("Mutants not counted", f["uncounted"]),
        ("Assertions refer to ports only", f["ports"]),
        ("Bound for BMC and mutant grading", f"{data['settings']['depth']} cycles"),
    ]
    hashes = [
        ("Sealed attestation SHA-256, macOS", data[DIGEST]),
        ("Attestation SHA-256, x64 Linux CI", ci[DIGEST]),
        ("Cross-host SHA-256, the same for both", cross_host_digest(data)),
        ("Held-out bank SHA-256, fixed before grading", data["stages"]["mutation"]["commitments"]["held_out_sha256"]),
        ("Container base image", ci["container"]["base_image"]),
        ("OpenTitan commit", origin["commit"]),
    ]
    tools = "".join(f"<li>{escape(k)} {escape(YOSYS_BUILD.sub(chr(92) + '1)', str(v)))}</li>" for k, v in sorted(data["tools"].items()))
    row_html = "\n".join(
        f'            <tr><th scope="row">{escape(k)}</th><td data-label="Recorded">{escape(v)}</td></tr>' for k, v in rows)
    hash_html = "\n".join(
        f"          <li><span>{escape(k)}</span><code>{escape(v)}</code></li>" for k, v in hashes)
    state = "with local changes or stubs, listed in manifest.json" if origin["changed"] else "unmodified"
    notes = ""
    if origin["methodology"]:
        notes = (
            f'\n        <p>The assertions were written by language models. Only the newer part was written blind. The author of the base suite had '
            f'seen some internal signal values in a discarded run, so this is <strong>not a clean blind result</strong>. <a href="{escape(blob)}/METHODOLOGY.md" rel="noopener">Read '
            "the methodology</a> with these figures.</p>")
    return f"""      <div class="card mt">
        <span class="status status--{chip}">{escape(verdict)}</span>
        <h3><code>{escape(data['top'])}</code></h3>
        <p>Graded by lemma-gate v{escape(version)} on {origin['files']} OpenTitan source files, {state}.</p>{detail}{notes}
        <div class="btn-row"><a class="btn" href="{escape(folder)}" rel="noopener">Open the full record</a> <a class="btn" href="{escape(blob)}/REPORT.md" rel="noopener">Read the report</a></div>
      </div>
      <div class="table-wrap table-wrap--stack mt">
        <table class="table-stack">
          <caption>Recorded results for {escape(data['top'])}. The verdict is judged on the {escape(data["stages"]["mutation"]["threshold_basis"])} rate. The raw rate counts every survivor, also those that are proven equivalent.</caption>
          <thead><tr><th scope="col">Check</th><th scope="col">Recorded</th></tr></thead>
          <tbody>
{row_html}
          </tbody>
        </table>
      </div>
      <div class="card mt">
        <h3>Run identity</h3>
        <ul class="hash-list">
{hash_html}
        </ul>
        <p class="small text-2 mt">The hash of each source file is in <a href="{escape(blob)}/manifest.json" rel="noopener">manifest.json</a>. The two attestations agree on every verdict, count and mutant outcome. They differ in the compiler named by Yosys, the container record and, for some mutants, in which of several broken assertions the solver shows.</p>
        <ul class="meta-row mt">{tools}</ul>
      </div>
"""


def score(split):
    """killed / all, and killed / all that are not proven equivalent."""
    return raw(split), effective(split)


def rejected(run, number=None):
    """What lemma-gate removed from the model's answers, by kind."""
    kinds = {}
    for item in run["rejected_by_lemma_gate"]["list"]:
        if number in (None, item["round"]) and item["kind"] != "not_judged":
            kinds[item["kind"]] = kinds.get(item["kind"], 0) + 1
    words = {"unsound": "false", "unproven": "not proven in time", "does_not_compile": "did not compile"}
    return ", ".join(f"{count} {words.get(kind, kind.replace('_', ' '))}" for kind, count in kinds.items()) or "none"


def progression(run, data):
    """Round 0 to the sealed grade."""
    base, final = run["baseline"], data["stages"]["mutation"]["held_out"]
    proven = len(data["stages"]["soundness"]["assertions"])
    rows = [("Round 0", "0", "-", *score(base))]
    for item in run["rounds"]:
        kill = score(item["tuning"]) if item["tuning"] else ("not graded", "not graded")
        why = rejected(run, item["round"]) if item["tuning"] else "no verdict: the check of all assertions together timed out"
        rows.append((f"Round {item['round']}", str(item["assertions_proven"]), why, *kill))
    rows.append(("Sealed suite, held-out", str(proven), "-", *score(final)))
    labels = ("Assertions proven", "Rejected by the gate", "Raw kill rate", "Effective kill rate")
    return "\n".join(
        f'            <tr><th scope="row">{escape(row[0])}</th>'
        + "".join(f'<td data-label="{label}">{escape(cell)}</td>' for label, cell in zip(labels, row[1:], strict=True))
        + "</tr>" for row in rows)


def fault_classes(data):
    """The table of the fault classes, for both sets."""
    mutation = data["stages"]["mutation"]

    def cells(pick):
        found = []
        for name in ("tuning", "held_out"):
            score = pick(mutation[name])
            left_over = score["survived_real"] + score["equiv_undecided"]
            found += [f"{score['killed']}/{score['total']}", str(score["proven_equivalent"]), str(left_over)]
        return found

    none = {"killed": 0, "total": 0, "proven_equivalent": 0, "survived_real": 0, "equiv_undecided": 0}
    rows = [(title, *cells(lambda split, key=key: split["by_fault_class"].get(key, none))) for key, title in CLASSES.items()
            if any(key in mutation[name]["by_fault_class"] for name in ("tuning", "held_out"))]
    rows.append(("All classes", *cells(lambda split: split)))
    labels = [f"{split} {what}" for split in ("Tuning", "Held-out") for what in ("killed", "equivalent", "missed")]
    body = "\n".join(
        f'            <tr><th scope="row">{escape(row[0])}</th>'
        + "".join(f'<td data-label="{label}">{escape(cell)}</td>' for label, cell in zip(labels, row[1:], strict=True))
        + "</tr>" for row in rows)
    head = "".join(f'<th scope="col">{label}</th>' for label in labels)
    return f"""      <div class="table-wrap table-wrap--stack mt">
        <table class="table-stack">
          <caption>Faults by class. The held-out faults were graded once, after the suite was sealed. Equivalent: proven to change no output. Missed: every other fault that was not killed, also an undecided one.</caption>
          <thead><tr><th scope="col">Fault class</th>{head}</tr></thead>
          <tbody>
{body}
          </tbody>
        </table>
      </div>
"""


def interval(split, name):
    found = split["confidence_intervals"][name]
    return f"{found['wilson_ci_95_low']:.1%} to {found['wilson_ci_95_high']:.1%}"


def beside_the_pass(data):
    """What a reader must know with the verdict of a sampled run."""
    held = data["stages"]["mutation"]["held_out"]
    low, limit = held["confidence_intervals"]["effective"]["wilson_ci_95_low"], held["threshold"]
    text = ""
    if data["verdict"] == "PASS" and held["raw_kill_rate"] < limit:
        text += (f" <strong>On the raw rate the verdict would be FAIL:</strong> {raw(held)} of the held-out faults is below "
                 f"{limit:.0%}. The effective rate was registered as the basis before the run.")
    if data["verdict"] == "PASS" and low < limit:
        text += (f" The 95% interval of the effective held-out rate starts at {low:.1%}, so the sample does not show that the "
                 f"rate over all faults is above {limit:.0%}.")
    return text


def scale_rows(data):
    """How large the design is, what was sampled, and what the sealed grade took."""
    scale, cost, mutation = data["design_scale"], data[TELEMETRY], data["stages"]["mutation"]
    median, high, most = cost["solver_p50_p95_max_s"]
    rows = [
        ("Modules, instances", f"{scale['module_count']:,} modules, {scale['instance_count']:,} instances"),
        ("Yosys cells after elaboration", f"{scale['yosys_cell_count']:,} word-level cells. These are not gates"),
        ("State", f"{scale['dff_count']:,} flip-flop bits and {scale['memory_bits']:,} memory bits"),
    ]
    if coi := mutation.get("coi"):
        rows.append(("Cone-of-influence pruning", f"{coi['cell_reduction']:.1%} fewer cells, {coi['mutants_in_cone']:,} of "
                     f"{coi['mutants_before']:,} mutants left, for {len(coi['targets'])} target outputs"))
    if sample := mutation.get("sampling"):
        rows.append(("Stratified sample", f"{sample['sampled_size']:,} of {sample['population_size']:,} mutants"))
    for name, title in (("held_out", "Held-out"), ("tuning", "Tuning")):
        for kind in ("effective", "raw"):
            rows.append((f"{title}, {kind} rate, 95% Wilson interval",
                         f"{effective(mutation[name]) if kind == 'effective' else raw(mutation[name])}, {interval(mutation[name], kind)}"))
    rows += [
        ("Peak memory of one tool process", f"{cost['peak_rss_mb']:,.0f} MB"),
        ("Solver time, p50 / p95 / longest", f"{median:g} s / {high:g} s / {most:g} s over {cost['solver_jobs']:,} jobs"),
        ("Throughput", f"{cost['mutants_per_minute']:g} mutants per minute with {cost['workers']} workers, {cost['wall_s'] / 60:.0f} minutes in total"),
    ]
    return rows


def scale_table(data):
    body = "\n".join(
        f'            <tr><th scope="row">{escape(k)}</th><td data-label="Recorded">{escape(v)}</td></tr>' for k, v in scale_rows(data))
    return f"""      <div class="table-wrap table-wrap--stack mt">
        <table class="table-stack">
          <caption>Design scale, sampling and telemetry of the sealed grade. Memory and times are from an 8 GB laptop and are in no digest.</caption>
          <thead><tr><th scope="col">Measure</th><th scope="col">Recorded</th></tr></thead>
          <tbody>
{body}
          </tbody>
        </table>
      </div>
"""


def bug_table(bugs):
    """What the sealed suite says about each design with a planted bug."""
    labels = ("What is wrong", "Found", "First failing assertion", "Cycle", "Failing assertions")
    rows = []
    for bug in bugs:
        cells = (bug["title"], "yes" if bug["detected"] else "no", bug["assertion"] or "none",
                 "-" if bug["cycle"] is None else str(bug["cycle"]), str(len(bug["failed_assertions"])))
        rows.append(f'            <tr><th scope="row"><code>{escape(bug["id"])}</code></th>' + "".join(
            f'<td data-label="{label}">' + (f"<code>{escape(cell)}</code>" if label == "First failing assertion" else escape(cell)) + "</td>"
            for label, cell in zip(labels, cells, strict=True)) + "</tr>")
    head = "".join(f'<th scope="col">{label}</th>' for label in labels)
    body = "\n".join(rows)
    return f"""      <div class="table-wrap table-wrap--stack mt">
        <table class="table-stack">
          <caption>Blind bug hunt: the sealed suite, unchanged, on three designs with one planted bug each. The cycle is that of the shortest counterexample, counted from the reset cycle 0.</caption>
          <thead><tr><th scope="col">Defective design</th>{head}</tr></thead>
          <tbody>
{body}
          </tbody>
        </table>
      </div>
"""


def found(bugs):
    return f"{sum(b['detected'] for b in bugs)} of {len(bugs)}"


def report_button(name, kind=" btn--primary"):
    return f'<a class="btn{kind}" href="/demos/{DEMOS[name]}">Inspect Interactive Waveform Report <span aria-hidden="true">→</span></a>'


def render_clean(name, data, origin, ci):
    f, run = facts(data), origin["run"]
    own = origin["own"]
    verdict, mutation = data["verdict"], data["stages"]["mutation"]
    version, agent = data["tools"]["lemma-gate"], run["registered"]["agent"]
    folder = f"{REPOSITORY}/tree/{RELEASE}/benchmarks/{name}"
    blob = f"{REPOSITORY}/blob/{RELEASE}/benchmarks/{name}"
    commit = run["preregistration"]["commit"]
    failed = "" if verdict == "PASS" else (
        f" Stages that did not pass: {escape(', '.join(data['failed_stages']))}. We publish the result as it is.")
    if "design_scale" in data:
        failed += beside_the_pass(data)
    rows = [
        ("Assertions, unbounded proof", f["proofs"]),
        ("Covers and triggers", f["covers"]),
        ("Drafts rejected by the gate", rejected(run)),
        ("Tuning survivors", f["tuning_left"]),
        ("Held-out survivors", f["held_out_left"]),
        ("Threshold, registered before round 1", f["threshold"]),
        ("Mutants not counted", f["uncounted"]),
        ("Assertions refer to ports only", f["ports"]),
        ("Portability to other SVA tools", f"{data['stages']['portability']['status']}, checked statically; not run on Jasper or Questa"),
        ("Bound for BMC and mutant grading", f"{data['settings']['depth']} cycles"),
    ]
    if "design_scale" not in data:  # the table of a sampled run has them already
        held = mutation["held_out"]
        rows[5:5] = [
            ("Held-out, raw rate, 95% Wilson interval", f"{raw(held)}, {between(held['killed'], held['total'])}"),
            ("Held-out, effective rate, 95% Wilson interval",
             f"{effective(held)}, {between(held['killed'], held['total'] - held['proven_equivalent'])}"),
        ]
    hashes = [
        ("Attestation SHA-256, x64 Linux CI", ci[DIGEST]),
        ("Sealed attestation SHA-256, macOS", data[DIGEST]),
        ("Cross-host SHA-256, the same for both", cross_host_digest(data)),
        ("Commit of the registration, before round 1", commit),
        ("Held-out bank SHA-256, registered", mutation["commitments"]["held_out_sha256"]),
        ("Sealed suite SHA-256", run["suite_sha256"]),
    ]
    if not own:
        hashes.append(("OpenTitan commit", origin["commit"]))
    row_html = "\n".join(
        f'            <tr><th scope="row">{escape(k)}</th><td data-label="Recorded">{escape(v)}</td></tr>' for k, v in rows)
    hash_html = "\n".join(f"          <li><span>{escape(k)}</span><code>{escape(v)}</code></li>" for k, v in hashes)
    slower = ", with three times the time limit for each solver job, because that machine is slower" if "design_scale" in data else ""
    seen = (
        "<strong>What the model saw of a surviving fault:</strong> a trace of the ports from the formal miter, with the inputs, the outputs of the design "
        "and the outputs of the faulty design. The feedback held no line, line number or internal name of the RTL.")
    if len(run["rounds"]) == 1:
        seen = (
            "<strong>There was only one round.</strong> After the first answer, no tuning fault was left that an assertion could still kill, so the model "
            "never got a trace of a missed fault. The gate rejected none of its drafts.")
        assert not run["rejected_by_lemma_gate"]["list"]
    if own:
        about = f"One pinned model, <code>{escape(agent['model'])}</code> at effort {escape(agent['effort'])}, wrote every assertion from one specification and the port list."
        limits = (
            "The RTL was written for this benchmark, on the day of the run, so it cannot be in the training data of the model. "
            "The same model wrote the specification, the RTL and the three bugs, in another session, so its habits are on both sides. "
            "The specification is a best case: short, complete and exact to the cycle. "
            "This is one run on one small design of our own.")
        source = "RTL written for this benchmark"
        extra = bug_table(origin["bugs"]) + fault_classes(data)
        title = "from a specification and ports"
    else:
        state = "with local changes or stubs, listed in manifest.json" if origin["changed"] else "unmodified"
        about = f"One pinned model, <code>{escape(agent['model'])}</code> at effort {escape(agent['effort'])}, wrote every assertion from the OpenTitan documents and the port list with its type packages."
        limits = "OpenTitan is public, so the model may have seen this RTL in training. &ldquo;Blind&rdquo; means that no prompt held it. This is one run on one block."
        source = f"{origin['files']} OpenTitan source files, {state}"
        extra, title = "", "from documents and ports"
        if "design_scale" in data:
            extra = scale_table(data) + fault_classes(data)
            limits += (
                " The gate models one clock, so the target outputs are the 29 that do not sit behind a clock crossing. "
                "The four resets are assumed to be equal. "
                f"{len(run['plan_trace']['open'])} of the {run['plan_trace']['obligations']} requirements that the model had planned have no "
                "assertion of their own.")
    return f"""      <div class="card mt">
        <span class="status status--{"pass" if verdict == "PASS" else "fail"}">{escape(verdict)}</span>
        <h3>From no assertion to {len(data["stages"]["soundness"]["assertions"])} proven ones, {title}</h3>
        <p>{about} The rules were <a href="{REPOSITORY}/commit/{escape(commit)}" rel="noopener">committed before round 1</a>. The gate graded the sealed suite once on faults that the model had never seen.{failed}</p>
        <p>{seen} The prompts and the answers are in the repository.</p>
        <p><strong>Limits.</strong> {limits} <a href="{escape(blob)}/METHODOLOGY.md" rel="noopener">Read the methodology</a> with these figures.</p>
        <div class="btn-row">{report_button(name)} <a class="btn" href="{escape(folder)}" rel="noopener">Open the full record</a> <a class="btn" href="{escape(blob)}/REPORT.md" rel="noopener">Read the report</a> <a class="btn" href="{escape(blob)}/PREREGISTRATION.json" rel="noopener">See the registration</a></div>
      </div>
      <div class="table-wrap table-wrap--stack mt">
        <table class="table-stack">
          <caption>Round 0 to the sealed grade. Rounds are graded on the tuning faults, the sealed suite on the held-out faults. The raw rate counts every survivor. The effective rate leaves out those that are proven equivalent to the design.</caption>
          <thead><tr><th scope="col">Step</th><th scope="col">Assertions proven</th><th scope="col">Rejected by the gate</th><th scope="col">Raw kill rate</th><th scope="col">Effective kill rate</th></tr></thead>
          <tbody>
{progression(run, data)}
          </tbody>
        </table>
      </div>
{extra}      <div class="table-wrap table-wrap--stack mt">
        <table class="table-stack">
          <caption>The sealed suite for {escape(data["top"])}, graded by lemma-gate v{escape(version)} on {source}</caption>
          <thead><tr><th scope="col">Check</th><th scope="col">Recorded</th></tr></thead>
          <tbody>
{row_html}
          </tbody>
        </table>
      </div>
      <div class="card mt">
        <h3>Run identity</h3>
        <ul class="hash-list">
{hash_html}
        </ul>
        <p class="small text-2 mt">CI repeats the grade on x64 Linux{slower}. It agrees with the sealed one on every verdict, count and mutant outcome.</p>
      </div>
"""


def wilson(killed, total):
    """The 95% interval, as lemma_gate.scaling.wilson. Runs before v0.6.0 do not record it."""
    z = 1.959963984540054
    rate, spread = killed / total, z * z / total
    half = z * math.sqrt(rate * (1 - rate) / total + spread / (4 * total))
    return (rate + spread / 2 - half) / (1 + spread), (rate + spread / 2 + half) / (1 + spread)


def between(killed, total):
    low, high = wilson(killed, total)
    return f"{low:.1%} to {high:.1%}"


def rates(split, mixed=False):
    """The two kill rates of one split, side by side. Neither is ever shown alone.

    ``mixed``: a sample together with classes that were graded in full. One interval over both would
    say nothing, so it is given for the sample alone.
    """
    killed = split["killed"]
    cells = ""
    for title, total in (("Raw kill rate", split["total"]), ("Effective kill rate", split["total"] - split["proven_equivalent"])):
        note = "every survivor counts" if title.startswith("Raw") else "without proven equivalent faults"
        interval = f"95% interval {between(killed, total)}"
        if mixed:
            part = split["sampled"]
            drawn = part["total"] - (0 if title.startswith("Raw") else part["proven_equivalent"])
            interval = f"The sample in it: {part['killed']} of {drawn}, 95% interval {between(part['killed'], drawn)}"
        cells += (f"<div><dt>{title}</dt><dd><b>{killed / total:.1%}</b>{killed} of {total} faults, {note}<br>"
                  f"{interval}</dd></div>")
    return f'<dl class="rates">{cells}</dl>'


def strict_grade(folder, sealed):
    """The second grade of the sealed suite, or None. Its inputs must be those of the sealed one."""
    path = folder / "strict" / "attestation.json"
    if folder.name not in EXECUTIVE or not path.is_file():
        return None
    data = load(path)
    known = set(sealed["source"]["files_sha256"].values())
    config = hashlib.sha256((path.parent / "lemma.yaml").read_bytes()).hexdigest()
    for name, value in data["source"]["files_sha256"].items():
        if value not in known and value != config:
            raise Refused(f"{path}: {name} is not an input of the sealed grade")
    page = (path.parent / "executive_triage.html").read_text(encoding="utf-8")
    if data[DIGEST] not in page:
        raise Refused(f"{path.parent}: executive_triage.html is not about this attestation")
    if "://" in page.replace("https://lemmasilicon.dev", ""):
        raise Refused(f"{path.parent}: executive_triage.html names an address outside the page")
    return {"data": data, "page": page}


def full_classes(data):
    """What became of the faults of the classes that are never sampled, over both splits."""
    mutation = data["stages"]["mutation"]
    names = mutation["strict_coverage"]["classes"]
    rows = []
    for name in names:
        total = dict.fromkeys(("total", "killed", "proven_equivalent", "survived_real", "equiv_undecided"), 0)
        for split in ("tuning", "held_out"):
            for key, value in mutation[split]["by_fault_class"].get(name, {}).items():
                if key in total:
                    total[key] += value
        rows.append((name, mutation["strict_coverage"]["by_fault_class"][name], total))
    return rows


def open_points(data):
    """(faults that escaped, faults that are undecided), over both splits."""
    mutation = data["stages"]["mutation"]
    return tuple(sum(mutation[split][key] for split in ("tuning", "held_out")) for key in ("survived_real", "equiv_undecided"))


def met(split, basis, best=False):
    """Is the threshold met? ``best``: as if each fault without a final answer had been caught."""
    base = split["total"] - (split["proven_equivalent"] if basis == "effective" else 0)
    more = sum(row["outcome"] == "unresolved" and row["class"] != "PROVEN_EQUIVALENT" for row in split["mutants"]) if best else 0
    return (split["killed"] + more) / base >= split["threshold"]


def disposition(data):
    """The LVEF v1.0 reading of a recorded grade. The rules are those on methodology.html."""
    mutation = data["stages"]["mutation"]
    splits, basis = [mutation[name] for name in ("tuning", "held_out")], mutation["threshold_basis"]
    others = [name for name in data["failed_stages"] if name != "mutation"]
    passed = all(met(split, basis) for split in splits) and not others
    if passed != (data["verdict"] == "PASS"):
        raise Refused(f"{data['top']}: the disposition would contradict the recorded verdict")
    if passed:
        return "CONDITIONAL" if any(open_points(data)) else "CRITERIA_MET"
    return "REVIEW_REQUIRED" if others or not all(met(split, basis, best=True) for split in splits) else "INCONCLUSIVE"


def disposition_chip(name, lead=""):
    words, chip = DISPOSITIONS[name]
    return f'<span class="status status--{chip}">{lead}{words}</span>'


def meter(name, killed, total, limit):
    """One rate as a bar on 0 to 100 %, with its 95% interval and the threshold."""
    low, high = (100 * end for end in wilson(killed, total))
    rate = 100 * killed / total
    return (f'<svg class="meter" viewBox="0 0 100 10" preserveAspectRatio="none" role="img" aria-label="{name}: {rate:.1f} percent, '
            f'95 percent interval {low:.1f} to {high:.1f}, threshold {100 * limit:.0f}">'
            f'<title>{name}: {rate:.1f}%, 95% interval {low:.1f}% to {high:.1f}%, threshold {100 * limit:.0f}%</title>'
            f'<rect class="meter-track" x="0" y="3" width="100" height="4"/><rect class="meter-fill" x="0" y="3" width="{rate:.2f}" height="4"/>'
            f'<rect class="meter-range" x="{low:.2f}" y="4.4" width="{high - low:.2f}" height="1.2"/>'
            f'<rect class="meter-limit" x="{100 * limit - 0.3:.2f}" y="0" width="0.6" height="10"/></svg>')


def percent(part, whole):
    """As LVEF v1.0 has it: 100 only if nothing is missing."""
    return "100%" if part == whole else f"{min(99.9, 100 * part / whole):.1f}%"


def assessment_panel(number, name, data, strict):
    """One block on the summary card of the home page. The rates are those of the blind held-out half.

    Completeness and certainty are over both halves, by chapters 8 and 9 of docs/LVEF_v1_0.md.
    """
    mutation = data["stages"]["mutation"]
    held = mutation["held_out"]
    total, killed, counted = held["total"], held["killed"], held["total"] - held["proven_equivalent"]
    graded = [row for split in ("tuning", "held_out") for row in mutation[split]["mutants"]]
    stopped = [row["outcome"] == "unresolved" for row in graded]
    ended = len(graded) - sum(stopped)
    clear = len(graded) - sum(row["class"] == "EQUIV_UNDECIDED" or (late and row["class"] == "SURVIVED_REAL")
                              for row, late in zip(graded, stopped, strict=True))
    escaped, undecided = open_points(data)
    if not mutation["salted"]:
        raise Refused(f"{name}: the card says predeclared holdout, and the split has no salt")
    points = [f"{escaped} fault{'s' * (escaped != 1)} escaped"] * bool(escaped) + [f"{undecided} undecided"] * bool(undecided)
    if held["raw_kill_rate"] < held["threshold"]:
        points.append("the raw rate is below the threshold")
    sample = mutation.get("sampling")
    scope = (f"{sample['sampled_size']:,} of {sample['population_size']:,} faults, a stratified sample" if sample
             else f"{mutation['generated']:,} faults generated, {sum(mutation[s]['total'] for s in ('tuning', 'held_out')):,} graded")
    scale = strict["data"]["design_scale"]
    proven = len(data["stages"]["soundness"]["assertions"])
    rows = [
        ("Assessment completeness", percent(ended, len(graded)), f"{ended} of {len(graded)} faults ran to the end"),
        ("Classification certainty", percent(clear, len(graded)), f"{clear} of {len(graded)} conclusive, {len(graded) - clear} undecided"),
        ("Reproducibility status", "Replayed, identical", "macOS and x64 Linux CI"),
        ("Assessment mode", "Predeclared holdout", scope),
    ]
    cells = "".join(f'<div><dt>{label}</dt><dd><b>{value}</b> <span>{note}</span></dd></div>' for label, value, note in rows)
    rates = "".join(
        f'<div><dt>{label}</dt><dd><b>{killed / base:.1%}</b><span>{killed} of {base}, 95% interval {between(killed, base)}</span>'
        f'{meter(label, killed, base, held["threshold"])}</dd></div>'
        for label, base in (("Assertion effectiveness, raw", total), ("Assertion effectiveness, effective", counted)))
    return f"""            <div class="assess-panel" id="assess-{number}" role="tabpanel" aria-labelledby="assess-tab-{number}">
              <div class="assess-top">
                <p><b>OpenTitan <code>{escape(data["top"])}</code></b><span>{KIND[name]}. {scale["yosys_cell_count"]:,} cells, {proven} assertions, all proven</span></p>
                <p class="assess-disposition"><span>Disposition, our reading</span>{disposition_chip(disposition(data))}</p>
              </div>
              <p class="assess-points">Recorded verdict: {data["verdict"]} at {held["threshold"]:.0%} effective. Open for a reviewer: {", ".join(points)}.</p>
              <dl class="assess-rates">{rates}</dl>
              <dl class="assess-dims">{cells}</dl>
              <div class="btn-row"><a class="btn btn--sm" href="/evidence.html#{ANCHOR[name]}">View Evidence</a> <a class="btn btn--sm" href="/demos/{EXECUTIVE[name].replace(".html", ".pdf")}" download>Download 2-Page Report</a></div>
            </div>
"""


def assessment_card(cards):
    tabs = "".join(f'<button class="assess-tab" type="button" role="tab" id="assess-tab-{n}" aria-controls="assess-{n}">{escape(card[1]["top"])}</button>'
                   for n, card in enumerate(cards, 1))
    panels = "".join(assessment_panel(n, name, data, strict) for n, (name, data, _, _, strict) in enumerate(cards, 1))
    versions = " and ".join(f"v{card[1]['tools']['lemma-gate']}" for card in cards)
    return f"""          <div class="assess" data-tabs>
            <div class="assess-head"><p>LVEF v1.0 Assessment Summary</p><div class="assess-tabs" role="tablist" aria-label="Assessed block">{tabs}</div></div>
{panels}            <p class="assess-foot"><strong>Records from before v0.9.0.</strong> These attestations of third-party open-source RTL, by Lemma Gate {versions}, hold no LVEF disposition. The disposition and the mode are <a href="/methodology.html#status">our reading</a> of them, and the recorded verdict of both is PASS. The 2-page report covers a later development assessment of the same assertions.</p>
          </div>
"""


def first_grade(repository):
    """The figures of the grade of EARLY that failed. The file is older than schema v2."""
    path = f"{FIRST}:benchmarks/{EARLY}/attestation.json"
    found = subprocess.run(["git", "-C", str(repository), "show", path], capture_output=True, check=False)
    if found.returncode:
        raise Refused(f"{repository} has no {path}")
    data = json.loads(found.stdout)
    if digest(data) != data[DIGEST]:
        raise Refused(f"{path}: content does not match its {DIGEST}")
    return data


def result_row(block, suite, mode, scope, raw_cell, effective_cell, chip, verdict, version, links):
    labels = ("Assertions from", "Mode and scope", "Raw", "Effective", "Outcome", "Method version", "Replay")
    outcome = f'{chip}<span class="delta">Recorded verdict: {verdict}</span>'
    cells = (suite, f'{mode}<span class="delta">{scope}</span>', raw_cell, effective_cell, outcome,
             f'Lemma Gate {version}<span class="delta">Before LVEF v1.0</span>', links)
    return (f'            <tr><th scope="row">{block}</th>'
            + "".join(f'<td data-label="{label}">{cell}</td>' for label, cell in zip(labels, cells, strict=True)) + "</tr>\n")


def share(killed, base):
    return f'<b>{killed / base:.1%}</b><span class="delta">{killed} of {base}</span>'


def by_half(splits, effective=False):
    """The rate of each half on its own. LVEF v1.0, chapter 7: the two must not be added up."""
    cells = ""
    for words, key in (("Held-out", "held_out"), ("Tuning", "tuning")):
        split = splits[key]
        base = split["total"] - (split["proven_equivalent"] if effective else 0)
        cells += f'<span class="half"><b>{split["killed"] / base:.1%}</b><span class="delta">{words}, {split["killed"]} of {base}</span></span>'
    return cells


def replay(name, anchor, tag=RELEASE):
    return (f'<a href="/evidence.html#{anchor}">Record</a><br><a href="{REPOSITORY}/tree/{tag}/benchmarks/{name}" rel="noopener">Replay</a>')


def results_table(runs, audits, first):
    """Every grade of third-party RTL, with those that failed. Home page and top of evidence.html."""
    rows = ""
    for name, data, *_ in runs:
        mutation = data["stages"]["mutation"]
        held = mutation["held_out"]
        sample = mutation.get("sampling")
        scope = f"{held['total']} held-out faults" + (", sampled" if sample else "")
        mode = "Predeclared holdout" if name != EARLY else "Development"
        if name == EARLY:
            scope += ". Not a clean blind run"
        rows += result_row(
            f"OpenTitan <code>{escape(data['top'])}</code>", "An AI model", mode, scope, share(held["killed"], held["total"]),
            share(held["killed"], held["total"] - held["proven_equivalent"]), disposition_chip(disposition(data)),
            f"{data['verdict']} at {held['threshold']:.0%} effective", f"v{data['tools']['lemma-gate']}", replay(name, ANCHOR[name]))
    for name, project, suite, anchor in ((UPSTREAM, "OpenTitan", "Its own upstream authors", "upstream-suite"),
                                         (CLOCKS, "pulp-platform", "Lemma Silicon", "multiclock")):
        data, total = audits[name]["data"], audits[name]["total"]
        splits = data["stages"]["mutation"]
        limit = splits["held_out"]["threshold"]
        rows += result_row(
            f"{project} <code>{escape(data['top'])}</code>", suite, "Development", f"All {total['total']} faults that can be graded, in two halves",
            by_half(splits), by_half(splits, effective=True),
            disposition_chip(disposition(data)), f"{data['verdict']} at {limit:.0%} effective, required in each half",
            f"v{data['tools']['lemma-gate']}", replay(name, anchor))
    held = first["stages"]["mutation"]["held_out"]
    if first["verdict"] != "FAIL" or held["killed"] / held["total"] >= held["threshold"]:
        raise Refused(f"{FIRST}: the first grade of {EARLY} is not the failed one")
    rows += result_row(
        f"OpenTitan <code>{escape(first['top'])}</code>, first grade", "An AI model", "Development", f"{held['total']} held-out faults. Not a clean blind run",
        share(held["killed"], held["total"]), 'Not measured<span class="delta">No equivalence proofs yet</span>', disposition_chip("REVIEW_REQUIRED"),
        f"FAIL at {held['threshold']:.0%} raw", f"v{first['tools']['lemma-gate']}", replay(EARLY, ANCHOR[EARLY], FIRST))
    heads = ("Block", "Assertions from", "Mode and scope", "Raw", "Effective", "Outcome", "Method version", "Replay")
    head = "".join(f'<th scope="col">{label}</th>' for label in heads)
    return f"""      <div class="table-wrap table-wrap--stack" data-reveal>
        <table class="table-stack results">
          <caption>Grades of third-party RTL, including the ones that failed. Raw counts every fault. Effective leaves out the faults that are proven to change no output. The two halves of a fault set are never added up.</caption>
          <thead><tr>{head}</tr></thead>
          <tbody>
{rows}          </tbody>
        </table>
      </div>
      <p class="note mt" data-reveal><strong>These records hold no LVEF disposition.</strong> Every row comes from an attestation of a release before v0.9.0. The outcome is our reading of it by the <a href="/methodology.html#dispositions">LVEF v1.0 dispositions</a>, the mode is <a href="/methodology.html#status">our reading</a> too, and the verdict that the record does hold stands below the outcome.</p>
      <p class="small text-2 mt" data-reveal>Two later development grades are in the <a href="/evidence.html#reports">2-page reports</a>. The rows differ in fault set, threshold and engine version, so they are <a href="/methodology.html#comparison">not eligible for comparison</a> with one another. OpenTitan is public, so an AI model may have seen this RTL in training. The faults are planted, and no defect in OpenTitan or pulp-platform is claimed.</p>
"""


def audit(folder):
    """A benchmark whose suite was not written blind: an upstream suite, or a checker of ours."""
    data = load(folder / "attestation.json")
    ci = linux(folder, data)
    manifest = json.loads((folder / "manifest.json").read_text(encoding="utf-8"))
    pinned = {f"{source['folder']}/{name}": value for source in manifest["sources"]
              for name, value in source["files_sha256"].items()}
    ours = []
    for name, value in data["source"]["files_sha256"].items():
        if name in pinned:
            if pinned[name] != value:
                raise Refused(f"{folder.name}: {name} is not the file that manifest.json pins")
        elif hashlib.sha256((folder / name).read_bytes()).hexdigest() != value:
            raise Refused(f"{folder.name}: {name} is not the file in the benchmark folder")
        else:
            ours.append(name)
    if folder.name == UPSTREAM and not any(
            (row["line"], row["original"], row["replacement"], row.get("class")) == (141, "1'b0", "1'b1", "SURVIVED_REAL")
            for split in ("tuning", "held_out") for row in data["stages"]["mutation"][split]["mutants"]):
        raise Refused(f"{folder.name}: the example at line 141 is not in the record")  # the text of both pages names it
    if folder.name == UPSTREAM and ours != ["lemma.yaml"]:
        raise Refused(f"{folder.name}: a file of ours is in the grade of the upstream suite: {ours}")
    pages = []
    for file, both in (("report.html", True), ("executive_triage.html", False)):
        page = (folder / file).read_text(encoding="utf-8")
        if data[DIGEST] not in page or (both and ci[DIGEST] not in page):
            raise Refused(f"{folder.name}: {file} is not about this attestation")
        if "://" in page.replace("https://lemmasilicon.dev", ""):
            raise Refused(f"{folder.name}: {file} names an address outside the page")
        pages.append(page)
    mutation = data["stages"]["mutation"]
    total = {key: sum(mutation[split][key] for split in ("tuning", "held_out"))
             for key in ("total", "killed", "proven_equivalent", "survived_real", "equiv_undecided")}
    if mutation["generated"] != total["total"] + sum(len(mutation[k]) for k in ("stillborn", "inactive", "duplicates")):
        raise Refused(f"{folder.name}: not every fault was graded")
    return {"name": folder.name, "data": data, "ci": ci, "sources": manifest["sources"], "pages": pages, "total": total}


def weak(record):
    """(assertions that notice nothing, audited ones, assertions with a dead clause, limiting assumptions, all)."""
    rows = [row for row in record["assertions"] if not row.get("library")]
    dead = {(row["file"], row["assertion"]) for row in record["clauses"]["dead"]}
    limiting = sum(bool(a["hides"] or a["fixes_inputs"]) for a in record["assumptions"])
    return sum(row["zero_kill"] for row in rows), len(rows), len(dead), limiting, len(record["assumptions"])


def verdict_chip(data, words="Gate verdict"):
    return f'<span class="status status--{"pass" if data["verdict"] == "PASS" else "fail"}">{words}: {escape(data["verdict"])}</span>'


def two_columns(caption, rows, heads=("Check", "Recorded")):
    body = "\n".join(f'            <tr><th scope="row">{k}</th>' + "".join(
        f'<td data-label="{head}">{cell}</td>' for head, cell in zip(heads[1:], cells, strict=True)) + "</tr>" for k, *cells in rows)
    head = "".join(f'<th scope="col">{h}</th>' for h in heads)
    return f"""      <div class="table-wrap table-wrap--stack mt">
        <table class="table-stack">
          <caption>{caption}</caption>
          <thead><tr>{head}</tr></thead>
          <tbody>
{body}
          </tbody>
        </table>
      </div>
"""


def coded(text):
    """Text of the record. What stands between backticks is code."""
    return re.sub(r"`([^`<]+)`", r"<code>\1</code>", escape(text))


def grade_rows(found):
    data, total = found["data"], found["total"]
    mutation = data["stages"]["mutation"]
    idle, audited, dead, limiting, made = weak(data[ASSURANCE])
    clauses = data[ASSURANCE]["clauses"]
    noticed = ". ".join(
        f"{words} half: {split['killed']} of {split['total']} raw ({split['killed'] / split['total']:.2%}), "
        f"{split['killed']} of {split['total'] - split['proven_equivalent']} effective ({split['effective_kill_rate']:.2%})"
        for words, split in (("Held-out", mutation["held_out"]), ("Tuning", mutation["tuning"])))
    missed = [words for words, key in (("held-out", "held_out"), ("tuning", "tuning")) if not met(mutation[key], mutation["threshold_basis"])]
    outcome = {0: "Both halves reach it", 1: f"The {missed[0] if missed else ''} half misses it", 2: "Both halves miss it"}[len(missed)]
    left_out = [f"{len(mutation[key])} {words}" for key, words in (
        ("inactive", "in a branch that this configuration does not build, or without effect on the netlist"),
        ("stillborn", "did not elaborate"), ("duplicates", "the same circuit as another")) if mutation[key]]
    return [
        ("Faults made", f"{mutation['generated']}: {total['total']} graded, {', '.join(left_out)}"),
        ("Noticed", noticed),
        ("Not noticed", f"{total['survived_real']} real, {total['proven_equivalent']} proven equivalent, {total['equiv_undecided']} undecided"),
        ("Threshold", f"{mutation['held_out']['threshold']:.0%} on the {mutation['threshold_basis']} rate, required in each half. {outcome}"),
        ("Assertions that notice no fault", f"{idle} of {audited}"),
        ("Assertions with a dead clause", f"{dead} of {audited}; {len(clauses['dead'])} of {clauses['checked']} clauses"),
        ("Assumptions that hide a case", f"{limiting} of {made}"),
        ("Bound for the grade", f"{data['settings']['depth']} steps. The proofs have no bound"),
    ]


def identity(found):
    data, ci = found["data"], found["ci"]
    rows = [("Attestation SHA-256, x64 Linux CI", ci[DIGEST]), ("Attestation SHA-256, macOS", data[DIGEST]),
            ("Cross-host SHA-256, the same for both", cross_host_digest(data)), ("Container base image", ci["container"]["base_image"])]
    rows += [(f"Commit of {source['repository'].removeprefix('https://github.com/')}", source["commit"]) for source in found["sources"]]
    items = "\n".join(f"          <li><span>{escape(k)}</span><code>{escape(v)}</code></li>" for k, v in rows)
    return f"""      <div class="card mt">
        <h3>Run identity</h3>
        <ul class="hash-list">
{items}
        </ul>
        <p class="small text-2 mt">CI repeats the grade on x64 Linux on every change, and must meet the recorded file byte for byte.</p>
      </div>
"""


def audit_buttons(name):
    full, pages = AUDITS[name]
    return (f'<div class="btn-row"><a class="btn btn--primary" href="/demos/{pages}">Open the 2-page report <span aria-hidden="true">→</span></a> '
            f'<a class="btn" href="/demos/{full}">Interactive waveforms</a> <a class="btn" href="{REPOSITORY}/tree/{RELEASE}/benchmarks/{name}" rel="noopener">Open the full record</a> '
            f'<a class="btn" href="{REPOSITORY}/blob/{RELEASE}/benchmarks/{name}/METHODOLOGY.md" rel="noopener">Read the methodology</a></div>')


def upstream_block(found):
    data, total = found["data"], found["total"]
    read, record = data["suite"], data[ASSURANCE]
    aside = " and ".join(f"<code>{escape(row['name'])}</code>" for row in read["set_aside"])
    kinds = {"zero_kill": "Notices no fault", "dead_clause": "Dead clause", "over_constraint": "Hides a case",
             "never_triggered": "Never triggered", "reset_only": "True in reset only"}
    findings = [(f"<code>{escape(f['name'])}</code>", kinds[f["kind"]], coded(f["text"])) for f in record["findings"]]
    rows = [("Assertions in the upstream suite", f"{read['assertions_written']} in this configuration, {read['assertions_checked']} checked, {len(read['set_aside'])} set aside"),
            ("Unbounded proof", f"{read['assertions_checked']} of {read['assertions_checked']} checked assertions"), *grade_rows(found)]
    return f"""      <div class="card mt">
        {verdict_chip(data)}
        <h3>{read["assertions_checked"]} upstream assertions pass. {total["survived_real"]} faults escape them.</h3>
        <p>One command made this record, <code>lemma-gate mirror</code>, on unmodified files of OpenTitan. No assertion was written for it, by a person or by a model.</p>
        <p><strong>The clearest example.</strong> At line 141, the default of the error flag <code>fsm_error</code> becomes 1. Then all four escalation signals are always on. The assertions that forbid this make an exception when that flag is set, so they read the broken flag and excuse the broken outputs. All {read["assertions_checked"]} pass.</p>
        <p><strong>Limits.</strong> This is one block and its own suite. OpenTitan also has simulation and larger formal testbenches, which may notice many of these faults. {aside} need a commercial tool and are not in the grade. The two assumptions that hide cases are there on purpose. No bug in OpenTitan is claimed.</p>
        {audit_buttons(UPSTREAM)}
      </div>
{two_columns(f"The upstream suite of {escape(data['top'])}, graded by lemma-gate v{escape(data['tools']['lemma-gate'])}", rows)}{two_columns("What the audit says about the assertions that pass. A dead clause is no error: it says that the assertion holds without it.", findings, ("Name", "Finding", "What was seen"))}{identity(found)}"""


def clocks_block(found):
    data, total = found["data"], found["total"]
    survivors = [(f"<code>{escape(row['file'].rsplit('/', 1)[-1])}:{row['line']}</code>", f"<code>{escape(row['original'])}</code> to <code>{escape(row['replacement'])}</code>")
                 for split in ("tuning", "held_out") for row in data["stages"]["mutation"][split]["mutants"] if row.get("class") == "SURVIVED_REAL"]
    proven = len(data["stages"]["soundness"]["assertions"])
    rows = [("Clocks", "2, unrelated. Each may rise at any step, alone or with the other, or stop"),
            ("Resets", "2, asynchronous. Each is released at any time"),
            ("Assertions, unbounded proof", f"{proven} of {proven}"), *grade_rows(found)]
    return f"""      <div class="card mt">
        {verdict_chip(data)}
        <h3>{proven} assertions hold for every ratio of the two clocks. {total["survived_real"]} faults escape them.</h3>
        <p>The FIFO <code>{escape(data["top"])}</code> of pulp-platform is unmodified. The checker is ours and was written with the RTL in sight, because upstream has none for this block. We changed neither the checker nor the threshold after the result was known, so the verdict stays as it is.</p>
        <p><strong>Limits.</strong> Metastability is not modelled, and nothing here checks the structure or the timing of a crossing. A synchronizer with one stage less escapes for that reason. The proofs hold for a FIFO of two items, 2 bits wide.</p>
        {audit_buttons(CLOCKS)}
      </div>
{two_columns(f"{escape(data['top'])} with two clocks, graded by lemma-gate v{escape(data['tools']['lemma-gate'])}", rows)}{two_columns("The faults that escape. The methodology says why for each.", survivors, ("Place", "Fault"))}{identity(found)}"""


def executive_card(name, data, origin, ci, strict):
    second = strict["data"]
    mutation = second["stages"]["mutation"]
    verdict = second["verdict"]
    head = "".join(f'<th scope="col">{label}</th>' for label in ("Generated", "Graded", "Caught", "Equivalent", "Missed", "Undecided"))
    body = ""
    for kind, made, total in full_classes(second):
        cells = (made["generated"], made["graded"], total["killed"], total["proven_equivalent"], total["survived_real"], total["equiv_undecided"])
        body += f'            <tr><th scope="row">{escape(CLASSES[kind])}</th>' + "".join(
            f'<td data-label="{label}">{value}</td>' for label, value in
            zip(("Generated", "Graded", "Caught", "Equivalent", "Missed", "Undecided"), cells, strict=True)) + "</tr>\n"
    reasons = "" if verdict == "PASS" else (
        " <strong>Why it does not pass:</strong> " + escape("; ".join(mutation.get("reasons", []) or second["failed_stages"])) + ".")
    sample = mutation.get("sampling")
    mixed = bool(sample) and sample["examined"] < sample["population_size"]
    others = (f"The operator faults are a stratified sample, {sample['sampled_size']:,} of {sample['population_size']:,}." if mixed
              else "Every operator fault was graded too, so nothing here is a sample.")
    stopped = sum(row["outcome"] == "unresolved" and row["class"] == "SURVIVED_REAL"
                  for split in ("tuning", "held_out") for row in mutation[split]["mutants"])
    if stopped:
        others += (f" On {stopped} of the missed faults, the solver stopped before it had checked every assertion. They count as "
                   "missed, but an assertion might still catch them.")
    left = ("Generated faults that are not graded lie outside the outputs under test, do not elaborate, change nothing in the netlist, "
            "or give the same circuit as another fault. The attestation counts each kind.")
    return f"""      <div class="card mt" data-reveal>
        <p><span class="status status--{"pass" if verdict == "PASS" else "fail"}">Strict grade: {escape(verdict)}</span></p>
        <h3>OpenTitan <code>{escape(second["top"])}</code></h3>
        {rates(mutation["held_out"], mixed)}
        <p class="mt">{others} The table counts the classes that are never sampled, over both splits.{reasons}</p>
        <div class="btn-row"><a class="btn btn--primary" href="/demos/{EXECUTIVE[name]}">Open the 2-page report <span aria-hidden="true">→</span></a> <a class="btn" href="/demos/{DEMOS[name]}">Interactive waveforms of the blind grade</a> <a class="btn" href="{REPOSITORY}/tree/{RELEASE}/benchmarks/{name}/strict" rel="noopener">Open the record</a></div>
      </div>
      <div class="table-wrap table-wrap--stack mt" data-reveal>
        <table class="table-stack">
          <caption>Security and temporal faults of {escape(second["top"])}, both splits. {left}</caption>
          <thead><tr><th scope="col">Fault class</th>{head}</tr></thead>
          <tbody>
{body}          </tbody>
        </table>
      </div>
      <p class="small text-2 mt">Attestation SHA-256: <code class="hash">{escape(second[DIGEST])}</code></p>
"""


def demo(folder, data, ci):
    """The interactive report of a benchmark, if it has one. It must show this attestation."""
    if folder.name not in DEMOS:
        return None
    page = (folder / "report.html").read_text(encoding="utf-8")
    if data[DIGEST] not in page or ci[DIGEST] not in page:
        raise Refused(f"{folder.name}: report.html is not about this attestation")
    if "://" in page:
        raise Refused(f"{folder.name}: report.html names an address outside the page")
    return page


def values(name, data, origin, ci):
    f = facts(data)
    prefix = "OT"
    lines = [f"# {name}"]
    for key, value in (
        ("BLOCK", data["top"]), ("VERDICT", data["verdict"]), ("PROOFS", f["proofs"]), ("COVERS", f["covers"]),
        *((k.upper(), f[k]) for k in ("tuning_effective", "tuning_raw", "tuning_left", "held_out_effective",
                                      "held_out_raw", "held_out_left", "threshold", "split")),
        ("UNCOUNTED", f["uncounted"]), ("GATE", data["tools"]["lemma-gate"]), ("COMMIT", origin.get("commit", "own design")), ("ATTESTATION", data[DIGEST]),
        ("ATTESTATION_X64", ci[DIGEST]), ("CROSS_HOST", cross_host_digest(data)),
    ):
        lines.append(f"{prefix}_{key} = {value}")
    return "\n".join(lines)


def main():
    parser = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    parser.add_argument("--gate", type=pathlib.Path, default=GATE, help="a clone of lemma-gate with its tags")
    parser.add_argument("--benchmarks", type=pathlib.Path, help="read this folder in place of the tag RELEASE")
    parser.add_argument("--site", type=pathlib.Path, default=SITE)
    mode = parser.add_mutually_exclusive_group()
    mode.add_argument("--check", action="store_true", help="write nothing; exit 1 if a page is out of date")
    mode.add_argument("--values", action="store_true", help="write nothing; print the figures")
    args = parser.parse_args()
    with tempfile.TemporaryDirectory() as folder:
        try:
            if not args.benchmarks:
                args.benchmarks = export(args.gate, pathlib.Path(folder))
            return update(args)
        except (Refused, KeyError, TypeError, AttributeError, ValueError, OSError) as error:
            reason = error if isinstance(error, (Refused, OSError)) else f"unexpected attestation content: {error!r}"
            print(f"refused, nothing written: {reason}", file=sys.stderr)
            return 2


def export(repository, folder):
    """The benchmarks as they are at the tag RELEASE."""
    found = subprocess.run(["git", "-C", str(repository), "archive", RELEASE, "benchmarks"], capture_output=True, check=False)
    if found.returncode:
        raise Refused(f"{repository} has no tag {RELEASE}")
    with tarfile.open(fileobj=io.BytesIO(found.stdout)) as archive:
        archive.extractall(folder, filter="data")
    return folder / "benchmarks"


def for_phones(page):
    """The report with SMALL_SCREENS added. It changes no figure and nothing on paper, so the PDFs stay the same."""
    if page.count("</head>") != 1 or page.count('id="verdict"') != 1:
        raise Refused("a report does not have the expected structure for the small-screen style")
    return page.replace("</head>", f"<style>\n{SMALL_SCREENS}</style>\n</head>")


def update(args):
    runs, demos, strict = [], {}, {}
    for name, path in find(args.benchmarks):
        data = load(path)
        folder = args.benchmarks / name
        runs.append((name, data, trace(folder, data), linux(folder, data)))
        if page := demo(folder, data, runs[-1][3]):
            demos[args.site / "demos" / DEMOS[name]] = page
        if second := strict_grade(folder, data):
            strict[name] = second
            demos[args.site / "demos" / EXECUTIVE[name]] = second["page"]
    audits = {name: audit(args.benchmarks / name) for name in AUDITS}
    for name, found in audits.items():
        demos.update(zip((args.site / "demos" / file for file in AUDITS[name]), found["pages"], strict=True))
    if missing := set(EXECUTIVE) - set(strict):
        raise Refused(f"no strict grade for {', '.join(sorted(missing))}")
    if args.values:
        print("\n\n".join(values(*run) for run in runs))
        return 0
    pages = []
    own = [run for run in runs if run[2]["own"]]
    registered = [run for run in runs if run[2]["run"] and not run[2]["own"] and "design_scale" not in run[1]]
    large = [run for run in runs if run[2]["run"] and "design_scale" in run[1]]
    others = [run for run in runs if not run[2]["run"]]
    cards = [(*run, strict[run[0]]) for run in (*registered, *large)]
    results = results_table((*registered, *large, *others), audits, first_grade(args.gate))
    for file, slots in (
        ("evidence.html", (("RESULTS_TABLE", results), ("EXECUTIVE_SLOT", "".join(executive_card(*card) for card in cards)),
                           ("UPSTREAM_SLOT", upstream_block(audits[UPSTREAM])), ("MULTICLOCK_SLOT", clocks_block(audits[CLOCKS])),
                           *((name, "".join(block(*run) for run in chosen)) for name, block, chosen in (
                               ("SUBSYSTEM_SLOT", render_clean, large), ("ZERO_SLOT", render_clean, own),
                               ("CLEAN_ROOM_SLOT", render_clean, registered), ("OPENTITAN_SLOT", render, others))))),
        ("index.html", (("ASSESSMENT_CARD", assessment_card(cards)), ("RESULTS_TABLE", results))),
    ):
        path = args.site / file
        page = updated = path.read_text(encoding="utf-8")
        for name, body in slots:
            pattern = slot(name)
            if len(pattern.findall(page)) != 1:
                raise Refused(f"{path}: expected exactly one {name}")
            # A function, so that a backslash in the evidence is not read as a group reference.
            updated = pattern.sub(lambda m, body=body: m.group(1) + body + m.group(2), updated)
        pages.append((path, page, updated))
    pages += [(path, path.read_text(encoding="utf-8") if path.is_file() else "", for_phones(page)) for path, page in demos.items()]
    if args.check:
        current = all(page == updated for _, page, updated in pages)
        print("up to date" if current else "out of date")
        return 0 if current else 1
    (args.site / "demos").mkdir(exist_ok=True)
    for path, _, updated in pages:
        path.write_text(updated, encoding="utf-8")
    for name, data in [*((name, data) for name, data, *_ in runs), *((name, a["data"]) for name, a in audits.items())]:
        print(f"{name}: {data['verdict']} {data[DIGEST]}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
