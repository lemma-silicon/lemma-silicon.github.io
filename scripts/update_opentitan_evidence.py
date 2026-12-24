#!/usr/bin/env python3
"""Write the OpenTitan record in evidence.html and its summary in index.html.

Usage:
    python3 scripts/update_opentitan_evidence.py            # update both pages
    python3 scripts/update_opentitan_evidence.py --check    # exit 1 if a page is out of date
    python3 scripts/update_opentitan_evidence.py --values   # print the figures

Reads every ~/dev/lemma-gate/benchmarks/opentitan_*/attestation.json, or the same
file in a lemma-out/ folder below it. No number is typed by hand: each one is taken
from an attestation whose own SHA-256 has been recomputed first.

Nothing is written if any attestation has the wrong digest or schema, if its inputs
cannot be traced, or if the x64 Linux attestation gives another result than the sealed one. Every input hash must match manifest.json, which pins the
OpenTitan commit, or a file in the benchmark folder. A FAIL verdict is published as
FAIL. Standard library only.
"""
import argparse
import hashlib
import json
import pathlib
import re
import sys
from html import escape

SCHEMA = "lemma-gate/attestation/v2"
DIGEST = "attestation_sha256"
BENCHMARKS = pathlib.Path.home() / "dev" / "lemma-gate" / "benchmarks"
SITE = pathlib.Path(__file__).resolve().parent.parent
REPOSITORY = "https://github.com/lemma-silicon/lemma-gate"
YOSYS_BUILD = re.compile(r"(Yosys \S+ \(git sha1 [0-9a-f]+), .*\)")


def slot(name):
    return re.compile(rf"(<!-- {name}:[^\n]*-->\n).*?([ \t]*<!-- /{name} -->)", re.S)


class Refused(Exception):
    """The evidence is missing or cannot be trusted. Nothing is written."""


def find(benchmarks):
    paths = []
    for folder in sorted(p for p in benchmarks.glob("opentitan_*") if p.is_dir()):
        found = [p for p in (folder / "attestation.json", folder / "lemma-out" / "attestation.json") if p.is_file()]
        if len(found) != 1:
            raise Refused(f"{folder}: expected one attestation.json, found {len(found)}")
        paths.append((folder.name, found[0]))
    if not paths:
        raise Refused(f"no opentitan_*/attestation.json under {benchmarks}")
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
    body = {k: v for k, v in data.items() if k != DIGEST}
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
    }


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
    folder = f"{REPOSITORY}/tree/v{version}/benchmarks/{name}"
    blob = f"{REPOSITORY}/blob/v{version}/benchmarks/{name}"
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


def summary(name, data, origin, ci):
    """The block on the home page."""
    f = facts(data)
    held = data["stages"]["mutation"]["held_out"]
    survivors = held["total"] - held["killed"]
    chip = "pass" if data["verdict"] == "PASS" else "fail"
    return f"""      <div class="card mt" data-reveal>
        <span class="status status--{chip}">Gate verdict: {escape(data['verdict'])}</span>
        <h3>Flagship benchmark: OpenTitan <code>{escape(data['top'])}</code></h3>
        <p>Third-party RTL, {"with changes" if origin["changed"] else "unmodified"}, graded once under a secret split. Assertions: {escape(f['proofs'])}. Covers and triggers: {escape(f['covers'])}. Held-out faults killed: {escape(f['held_out_raw'])} raw, {escape(f['held_out_effective'])} effective. The effective rate leaves out the {held['proven_equivalent']} of {survivors} survivors that the gate proved equivalent to the design. Threshold: {escape(f['threshold'])}. Tuning faults killed: {escape(f['tuning_raw'])} raw, {escape(f['tuning_effective'])} effective. x64 Linux CI repeats the grade. The assertions were written by language models, and this is not a clean blind result.</p>{rule_change(data)}
        <a class="card-link" href="/evidence.html#opentitan">Read the OpenTitan record and its limits <span aria-hidden="true">→</span></a>
      </div>
"""


def values(name, data, origin, ci):
    f = facts(data)
    prefix = "OT"
    lines = [f"# {name}"]
    for key, value in (
        ("BLOCK", data["top"]), ("VERDICT", data["verdict"]), ("PROOFS", f["proofs"]), ("COVERS", f["covers"]),
        *((k.upper(), f[k]) for k in ("tuning_effective", "tuning_raw", "tuning_left", "held_out_effective",
                                      "held_out_raw", "held_out_left", "threshold", "split")),
        ("UNCOUNTED", f["uncounted"]), ("GATE", data["tools"]["lemma-gate"]), ("COMMIT", origin["commit"]), ("ATTESTATION", data[DIGEST]),
        ("ATTESTATION_X64", ci[DIGEST]), ("CROSS_HOST", cross_host_digest(data)),
    ):
        lines.append(f"{prefix}_{key} = {value}")
    return "\n".join(lines)


def main():
    parser = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    parser.add_argument("--benchmarks", type=pathlib.Path, default=BENCHMARKS)
    parser.add_argument("--site", type=pathlib.Path, default=SITE)
    mode = parser.add_mutually_exclusive_group()
    mode.add_argument("--check", action="store_true", help="write nothing; exit 1 if a page is out of date")
    mode.add_argument("--values", action="store_true", help="write nothing; print the figures")
    args = parser.parse_args()
    try:
        runs = []
        for name, path in find(args.benchmarks):
            data = load(path)
            folder = args.benchmarks / name
            runs.append((name, data, trace(folder, data), linux(folder, data)))
        if args.values:
            print("\n\n".join(values(*run) for run in runs))
            return 0
        pages = []
        for file, name, block in (("evidence.html", "OPENTITAN_SLOT", render), ("index.html", "OPENTITAN_SUMMARY", summary)):
            path, pattern = args.site / file, slot(name)
            page = path.read_text(encoding="utf-8")
            if len(pattern.findall(page)) != 1:
                raise Refused(f"{path}: expected exactly one {name}")
            body = "".join(block(*run) for run in runs)
            # A function, so that a backslash in the evidence is not read as a group reference.
            pages.append((path, page, pattern.sub(lambda m, body=body: m.group(1) + body + m.group(2), page)))
    except (Refused, KeyError, TypeError, AttributeError, ValueError, OSError) as error:
        reason = error if isinstance(error, (Refused, OSError)) else f"unexpected attestation content: {error!r}"
        print(f"refused, nothing written: {reason}", file=sys.stderr)
        return 2
    if args.check:
        current = all(page == updated for _, page, updated in pages)
        print("up to date" if current else "out of date")
        return 0 if current else 1
    for path, _, updated in pages:
        path.write_text(updated, encoding="utf-8")
    for name, data, *_ in runs:
        print(f"{name}: {data['verdict']} {data[DIGEST]}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
