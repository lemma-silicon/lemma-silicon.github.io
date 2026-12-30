"""The blocks about records of LVEF 2.0, graded by Lemma Gate v1.0.0.

update_opentitan_evidence.py calls this file. Every figure on the pages comes from a record that was
checked first: its digest, the result of the x64 Linux CI, the hash of every input, and the hidden
half of the faults against the hash and the salt that were published. If one of these does not
fit, nothing is written.
"""
import copy
import hashlib
import json
import pathlib
from html import escape

METHODOLOGY = "lvef-2.0"
BENCHMARKS = {
    # folder: what the pages say about the block, and the name of its reports in demos/
    "opentitan_xbar_main": {
        "project": "OpenTitan", "kind": "Main crossbar, 4 hosts and 31 devices", "suite": "an AI model", "anchor": "subsystem",
        "demo": "opentitan-xbar-main-lvef2", "asset": "xbar_main"},
    "upstream_suite_alert_handler_esc_timer": {
        "project": "OpenTitan", "kind": "Escalation timer of the alert handler", "suite": "its upstream authors", "anchor": "upstream-suite",
        "demo": "opentitan-esc-timer-lvef2", "asset": "upstream_suite"},
    "opentitan_rv_timer": {
        "project": "OpenTitan", "kind": "Timer peripheral", "suite": "an AI model", "anchor": "clean-room",
        "demo": "opentitan-rv-timer-lvef2", "asset": "rv_timer"},
    "multiclock_cdc_fifo_gray": {
        "project": "pulp-platform", "kind": "FIFO between two unrelated clocks", "suite": "Lemma Silicon", "anchor": "multiclock",
        "demo": "pulp-cdc-fifo-gray-lvef2", "asset": "multiclock"},
}
SPLITS = (("Held-out", "held_out"), ("Tuning", "tuning"))
KILLS = ("KILLED_SIM", "KILLED", "KILLED_LATE")
# What a row says about the trace that showed something, and not about the fault. As in lemma_gate.report.
TRACE = ("stage", "kill_depth", "kill_depth_is_least", "simulation", "engine_status")


def cross_host_digest(data, digest, yosys_build):
    """As lemma_gate.report.cross_host_digest for the method "certified"."""
    body = {k: v for k, v in data.items() if k != "container"}
    body["tools"] = {k: yosys_build.sub(r"\1)", v) for k, v in data["tools"].items()}
    body["stages"] = copy.deepcopy(data["stages"])
    mutation = body["stages"]["mutation"]
    mutation.pop("simulation", None)
    for _, split in SPLITS:
        score = mutation[split]
        for row in score["mutants"]:
            killed = row["class"] in KILLS
            for key in ("killed_by", *TRACE, *(("equivalence",) if killed else ())):
                row.pop(key, None)
            if killed:
                row["class"] = "KILLED"
            for key in ("by", "witness_length"):
                row.get("equivalence", {}).pop(key, None)
        halves = [score[k] for k in ("sampled", "exhaustive") if k in score]
        for part in (score, *halves, *score.get("by_fault_class", {}).values()):
            for stage in ("killed_sim", "killed_late"):
                part.pop(stage, None)
    for kind in mutation.get("state_and_output_coverage", {}).values():
        for one in kind.values():
            one.pop("by", None)
    return digest(body)


def on_x64(data):
    """Was this record made in the container of our x64 CI? The others are from an 8 GB laptop."""
    return (data.get("container") or {}).get("platform") == "linux-x64"


def read(folder, main):
    """One certified benchmark, or main.Refused. ``main`` is update_opentitan_evidence.py."""
    sealed = folder / "certified"
    data = main.load(sealed / "attestation.json")
    other = sealed / "attestation_x64_linux.json"
    ci = data if on_x64(data) and not other.exists() else main.load(other)
    for one in (data, ci):
        if one.get("schema_version") != METHODOLOGY or one["stages"]["mutation"].get("method") != "certified":
            raise main.Refused(f"{sealed}: not a record of {METHODOLOGY}")
    if ci["container"]["platform"] != "linux-x64":
        raise main.Refused(f"{sealed}: attestation_x64_linux.json was not written on x64 Linux")
    cross = cross_host_digest(data, main.digest, main.YOSYS_BUILD)
    if cross != cross_host_digest(ci, main.digest, main.YOSYS_BUILD):
        raise main.Refused(f"{sealed}: x64 Linux does not have the sealed result")
    for name, value in data["source"]["files_sha256"].items():
        path = sealed / name if name == "lemma.yaml" else folder / name
        if path.is_file():
            if hashlib.sha256(path.read_bytes()).hexdigest() != value:
                raise main.Refused(f"{sealed}: {name} is not the file in the benchmark folder")
        elif value not in pinned(folder):
            raise main.Refused(f"{sealed}: {name} is not the file that manifest.json pins")
    promised = json.loads((sealed / "holdout_commitment.json").read_text(encoding="utf-8"))
    kept = data["stages"]["mutation"]["commitments"]
    salt = (sealed / "revealed_salt.txt").read_text(encoding="utf-8").strip()
    if promised["held_out_sha256"] != data["acceptance_policy"]["held_out_sha256"] or promised["salt_sha256"] != kept["salt_sha256"]:
        raise main.Refused(f"{sealed}: the graded faults are not those of holdout_commitment.json")
    pages = []
    for file in ("report.html", "executive_triage.html"):
        page = (sealed / file).read_text(encoding="utf-8")
        if data[main.DIGEST] not in page or (file == "report.html" and ci[main.DIGEST] not in page):
            raise main.Refused(f"{sealed}: {file} is not about this attestation")
        if "://" in page.replace("https://lemmasilicon.dev", ""):
            raise main.Refused(f"{sealed}: {file} names an address outside the page")
        pages.append(page)
    old = [folder / name for name in ("attestation.json", "attestation_x64_linux.json")]
    return {"name": folder.name, "data": data, "ci": ci, "cross": cross, "salt": salt, "pages": pages,
            "before": [json.loads(p.read_text(encoding="utf-8")) for p in old], **BENCHMARKS[folder.name]}


def pinned(folder):
    found = json.loads((folder / "manifest.json").read_text(encoding="utf-8"))
    sources = found.get("sources", [found])
    return {value for source in sources for value in source["files_sha256"].values()}


# ---------------------------------------------------------------------- Figures of one record


def rate(part, whole):
    """100% only if nothing is missing."""
    if not whole:
        return "none"
    return "100%" if part == whole else f"{min(99.9, 100 * part / whole):.1f}%"


def total(data, key):
    return sum(data["stages"]["mutation"][split][key] for _, split in SPLITS)


def base(score):
    return score["total"] - score["proven_equivalent_design"]


def census(data):
    return all(data["dimensions"]["assertion_effectiveness"][split]["basis"] == "CENSUS" for _, split in SPLITS)


def points(data):
    count = data["disposition_basis"]["open_point_counts"]
    return f"{count['blocking']} blocking, {count['advisory']} advisory"


def in_simulation(data):
    """(faults that the simulation killed, all that were killed)."""
    return total(data, "killed_sim"), total(data, "killed")


def coverage(data):
    seen = data["dimensions"]["state_and_output_coverage"]
    if not seen["measured"]:
        return "Not measured", ""
    kinds = [seen[k] for k in ("registers", "outputs")]
    some, whole = sum(k["observed"] for k in kinds), sum(k["total"] for k in kinds)
    return rate(some, whole), f"{seen['registers']['observed']} of {seen['registers']['total']} registers, {seen['outputs']['observed']} of {seen['outputs']['total']} outputs"


def minutes(seconds):
    if seconds < 90:
        return f"{seconds:.0f} s"
    if seconds < 5400:
        return f"{seconds / 60:.0f} min"
    return f"{seconds / 3600:.1f} h"


def halves(data, cell):
    """One figure for each half. The two are never added up."""
    found = ""
    for words, split in SPLITS:
        value, note = cell(data["stages"]["mutation"][split], data["dimensions"]["assertion_effectiveness"][split])
        found += f'<span class="half"><b>{value}</b><span class="delta">{words}, {note}</span></span>'
    return found


def raw(score, _):
    return rate(score["killed"], score["total"]), f"{score['killed']} of {score['total']}"


def certified(score, _):
    return rate(score["killed"], base(score)), f"{score['killed']} of {base(score)}"


def minimal(_, effectiveness):
    least = effectiveness["minimal_set"]
    return rate(least["killed"], least["elements"]), f"{least['killed']} of {least['elements']}"


def chip(main, data):
    words, colour = main.DISPOSITIONS[data["disposition"]]
    return f'<span class="status status--{colour}">{words}</span>'


# ---------------------------------------------------------------------- Blocks of the pages


def download(one, tag):
    file = f"{one['asset']}.attestation.json"
    return (f"gh release download {tag} --repo lemma-silicon/lemma-gate --pattern {file}\n"
            f"gh attestation verify {file} --repo lemma-silicon/lemma-gate")


def snippet(name, one, tag, words="Check the signature"):
    return (f'<div class="snippet"><div class="snippet-head"><span>{words}</span><button class="btn btn--sm" type="button" data-copy-from="{name}">'
            f'<span data-copy-label>Copy</span></button></div><pre id="{name}" tabindex="0" aria-label="Commands that check the signature of this record">{escape(download(one, tag))}</pre></div>')


def bar(label, part, whole, limit):
    """A rate on 0 to 100 % with its threshold. A full census has no interval."""
    value = 100 * part / whole
    return (f'<svg class="meter" viewBox="0 0 100 10" preserveAspectRatio="none" role="img" aria-label="{label}: {value:.1f} percent, threshold {100 * limit:.0f}">'
            f'<title>{label}: {value:.1f}%, threshold {100 * limit:.0f}%</title><rect class="meter-track" x="0" y="3" width="100" height="4"/>'
            f'<rect class="meter-fill" x="0" y="3" width="{value:.2f}" height="4"/><rect class="meter-limit" x="{100 * limit - 0.3:.2f}" y="0" width="0.6" height="10"/></svg>')


def panel(number, one, main):
    data = one["data"]
    scores = data["stages"]["mutation"]
    held = scores["held_out"]
    graded, escaped, masked = total(data, "total"), total(data, "certified_escapes"), total(data, "assumption_masked")
    undecided = total(data, "equiv_undecided") + total(data, "undecided_effort")
    sim, killed = in_simulation(data)
    proven = asserted(data)
    said = [f"{escaped} fault{'s' * (escaped != 1)} proven to escape at any depth"]
    said += [f"{masked} hidden by an assumption"] * bool(masked) + [f"{undecided} undecided"] * bool(undecided)
    rates = "".join(
        f'<div><dt>{label}, held-out half</dt><dd><b>{rate(held["killed"], whole)}</b><span>{held["killed"]} of {whole}</span>{bar(label, held["killed"], whole, held["threshold"])}</dd></div>'
        for label, whole in (("Certified kill rate", base(held)), ("Raw kill rate", held["total"])))
    seen, note = coverage(data)
    rows = [
        ("Catalogue", "Full census" if census(data) else "Sample", f"All {graded} faults that can be graded" if census(data) else f"{graded} faults graded"),
        ("Tuning half, certified", *certified(scores["tuning"], None)),
        ("State and output coverage", seen, note),
        ("Killed in simulation", rate(sim, killed), f"{sim} of {killed} noticed faults, before any solver ran"),
        ("Assessment mode", "Predeclared holdout", "Hash published before the first run. This is the second, and not blind" if one["name"] == "opentitan_xbar_main" else "Hash published before the run, salt after it"),
        ("Reproducibility", "Replayed, identical", "Two runs of our x64 Linux CI, none on macOS" if on_x64(data) else "macOS and x64 Linux CI"),
    ]
    dims = "".join(f"<div><dt>{label}</dt><dd><b>{value}</b> <span>{note}</span></dd></div>" for label, value, note in rows)
    return f"""            <div class="assess-panel" id="assess-{number}" role="tabpanel" aria-labelledby="assess-tab-{number}">
              <div class="assess-top">
                <p><b>{one["project"]} <code>{escape(data["top"])}</code></b><span>{one["kind"]}. {data["design_scale"]["yosys_cell_count"]:,} cells, {proven} assertions, all proven</span></p>
                <p class="assess-disposition"><span>Disposition</span>{chip(main, data)}</p>
              </div>
              <p class="assess-points">{", ".join(said)}. Open points: {points(data)}. Profile “{data["acceptance_policy"]["profile"]["name"]}”, {held["threshold"]:.0%} certified in each half.</p>
              <dl class="assess-rates">{rates}</dl>
              <dl class="assess-dims">{dims}</dl>
              <div class="btn-row"><a class="btn btn--sm" href="/evidence.html#{one["anchor"]}">View Evidence</a> <a class="btn btn--sm" href="/demos/{one["demo"]}-executive.html">Read the 2-Page Report</a></div>
              {snippet(f"verify-card-{number}", one, main.RELEASE)}
            </div>
"""


def card(found, main):
    """The summary on the home page: the full census, and the upstream suite that faults escape."""
    chosen = [found[name] for name in ("opentitan_xbar_main", "upstream_suite_alert_handler_esc_timer")]
    tabs = "".join(f'<button class="assess-tab" type="button" role="tab" id="assess-tab-{n}" aria-controls="assess-{n}">{label}</button>'
                   for n, label in enumerate(("xbar_main", "esc_timer"), 1))
    panels = "".join(panel(n, one, main) for n, one in enumerate(chosen, 1))
    return f"""          <div class="assess" data-tabs>
            <div class="assess-head"><p>LVEF v2.0 Assessment Summary</p><div class="assess-tabs" role="tablist" aria-label="Assessed block">{tabs}</div></div>
{panels}            <p class="assess-foot"><strong>Signed records of third-party RTL.</strong> Lemma Gate {main.GRADED} wrote each disposition. Our public CI repeated it with {main.RELEASE} and signed that copy. The faults are planted, and no defect in OpenTitan is claimed. The rate of a full census is a count, so it has no interval.</p>
          </div>
"""


def table(found, main):
    """Every certified grade, the failed ones too."""
    heads = ("Block", "Disposition", "Certified", "Raw", "Minimal set", "Proven to escape", "State and output coverage", "Record")
    rows = ""
    for name in BENCHMARKS:
        one, data = found[name], found[name]["data"]
        seen, note = coverage(data)
        cells = (
            f'{chip(main, data)}<span class="delta">{points(data)}</span>', halves(data, certified), halves(data, raw), halves(data, minimal),
            f'<b>{total(data, "certified_escapes")}</b><span class="delta">and {total(data, "assumption_masked")} hidden by an assumption</span>',
            f'<b>{seen}</b><span class="delta">{note}</span>',
            f'<a href="/evidence.html#{one["anchor"]}">Evidence</a><br><a href="/demos/{one["demo"]}-executive.html">2 pages</a><br>'
            f'<a href="{main.REPOSITORY}/tree/{main.RELEASE}/benchmarks/{name}/certified" rel="noopener">Replay</a>')
        rows += (f'            <tr><th scope="row">{one["project"]} <code>{escape(data["top"])}</code><span class="delta">{total(data, "total")} faults, full census. Assertions by {one["suite"]}</span></th>'
                 + "".join(f'<td data-label="{label}">{cell}</td>' for label, cell in zip(heads[1:], cells, strict=True)) + "</tr>\n")
        if not census(data):
            raise main.Refused(f"{name}: the table says full census")
    head = "".join(f'<th scope="col">{label}</th>' for label in heads)
    return f"""      <div class="table-wrap table-wrap--stack" data-reveal>
        <table class="table-stack results">
          <caption>Native LVEF v2.0 records, graded by Lemma Gate {main.GRADED} with the policy profile “milestone”: at least 90% certified in each half. Raw counts every fault. Certified leaves out only the faults that are proven to change no output in any environment. The two halves are never added up.</caption>
          <thead><tr>{head}</tr></thead>
          <tbody>
{rows}          </tbody>
        </table>
      </div>
      <p class="note mt" data-reveal><strong>What these records rest on.</strong> The hash of the hidden half stood in the public repository before each run, and the salt was published after it. No assertion was changed after a result. x64 Linux CI repeats each grade, compares it with the record, and signs its own copy. Lemma Gate was developed with these public benchmarks as test cases. The record of <code>xbar_main</code> is from its second complete run. The first one gave each of the 951 faults the same class, and it revealed the hidden half. We then repaired a defect that had made the tool drop every kill of the simulation.</p>
      <p class="small text-2 mt" data-reveal>All four use the same fault catalogue, so they are <a href="/methodology.html#comparison">profile comparable</a>: they may stand in one table, and they are no ranking. OpenTitan is public, so an AI model may have seen this RTL in training. The faults are planted, and no defect in OpenTitan or pulp-platform is claimed.</p>
"""


STORIES = {
    "opentitan_xbar_main": (
        "Every fault that can be graded, and no sample. The earlier record of this block drew 120 of 1,281 faults.",
        "The run models one clock. The six outputs behind an asynchronous FIFO are not in the grade. This was the second complete run, so it was not blind."),
    "upstream_suite_alert_handler_esc_timer": (
        "<strong>The clearest example.</strong> At line 141, the default of the error flag <code>fsm_error</code> becomes 1. Then all four escalation signals are always on. "
        "The assertions that forbid this make an exception when that flag is set, so they read the broken flag and excuse the broken outputs. It is proven that none of them ever fails.",
        "This is one block and its own suite. OpenTitan also has simulation and larger formal testbenches, which may notice many of these faults. Two statements need a commercial tool and are not in the grade. "
        "The assumption that hides faults is there on purpose, to keep the proof small."),
    "opentitan_rv_timer": (
        "The same assertions as in the earlier record, on a wider catalogue and with proofs that have no depth limit.",
        "This is one run on one block, and nothing was run on commercial tools."),
    "multiclock_cdc_fifo_gray": (
        "The FIFO of pulp-platform is unmodified. The checker is ours and was written with the RTL in sight, because upstream has none for this block. We changed neither the checker nor the threshold, so the disposition stays as it is.",
        "Metastability is not modelled, and nothing here checks the structure or the timing of a crossing. The proofs hold for a FIFO of two items, 2 bits wide."),
}


def asserted(data):
    """The assertions of the suite. A library cell may bring one more, which the record also proves."""
    return data.get("suite", {}).get("assertions_checked") or len(data["stages"]["soundness"]["assertions"])


def heading(data):
    escaped, masked = total(data, "certified_escapes"), total(data, "assumption_masked")
    proven = asserted(data)
    left = f"{escaped} fault{'s are' if escaped != 1 else ' is'} proven to escape {'them' if proven != 1 else 'it'}" if escaped else "No fault is proven to escape them"
    return f"{proven} assertions pass. {left}{f', and an assumption hides {masked} more' if masked else ''}."


def block(one, main):
    """The top of the section of one benchmark on evidence.html."""
    data, scores = one["data"], one["data"]["stages"]["mutation"]
    story, limits = STORIES[one["name"]]
    if one["name"].startswith("upstream") and not any(
            (row["line"], row["original"], row["replacement"], row["class"]) == (141, "1'b0", "1'b1", "CERTIFIED_ESCAPE")
            for _, split in SPLITS for row in scores[split]["mutants"]):
        raise main.Refused(f"{one['name']}: the example at line 141 is not in the record")
    sim, killed = in_simulation(data)
    cost, scope = data["telemetry"], data["dimensions"]["catalogue_scope"]["faults"]
    undecided = total(data, "equiv_undecided") + total(data, "undecided_effort")
    seen, note = coverage(data)
    hiding = sorted({a["name"] for _, s in SPLITS for row in scores[s]["mutants"] for a in row.get("masked_by") or []})
    names = ", ".join(f"<code>{escape(name)}</code>" for name in hiding)
    figures = lambda cell: "; ".join(f"{words}: {' '.join((value, '(' + n + ')'))}" for words, (value, n) in (  # noqa: E731
        (w, cell(scores[s], data["dimensions"]["assertion_effectiveness"][s])) for w, s in SPLITS))
    rows = [
        ("Disposition", f"{chip(main, data)} {points(data)}"),
        ("Faults", f"{scope['generated']:,} made, {scope['graded']:,} graded. That is every one that can be graded"),
        ("Raw rate", figures(raw)), ("Certified rate", figures(certified)), ("Rate over the minimal set", figures(minimal)),
        ("Proven to escape at any depth", str(total(data, "certified_escapes"))),
        ("Hidden by an assumption", f"{total(data, 'assumption_masked')}{f', all by {names}' if len(hiding) == 1 else f', by {names}' if hiding else ''}"),
        ("Equivalent to the design", f"{total(data, 'proven_equivalent_design')}, proven without any assumption of the suite"),
        ("Undecided", f"{undecided}. They count against the suite"),
        ("State and output coverage", f"{seen}: {note}"),
        ("Killed in simulation", f"{sim} of {killed} noticed faults, in one netlist that holds every fault"),
        ("Run", f"{took(cost)[0]} {'in our x64 CI' if on_x64(data) else 'on a laptop'}, {took(cost)[1]}. Peak {cost['peak_rss_mb']:,.0f} MB for one process"),
    ]
    body = "".join(f'            <tr><th scope="row">{label}</th><td data-label="Recorded">{value}</td></tr>\n' for label, value in rows)
    return f"""      <div class="card mt">
        <p>{chip(main, data)}</p>
        <h3>{heading(data)}</h3>
        <p>{story}</p>
        <p><strong>Limits.</strong> {limits} The faults are planted, and no defect in {one["project"]} is claimed.</p>
        <div class="btn-row"><a class="btn btn--primary" href="/demos/{one["demo"]}-executive.html">Open the 2-page report <span aria-hidden="true">→</span></a> <a class="btn" href="/demos/{one["demo"]}-report.html">Open all waveforms</a> <a class="btn" href="{main.REPOSITORY}/tree/{main.RELEASE}/benchmarks/{one["name"]}/certified" rel="noopener">Open the record</a></div>
      </div>
      <div class="table-wrap table-wrap--stack mt">
        <table class="table-stack table-prose">
          <caption>{one["project"]} <code>{escape(data["top"])}</code>, LVEF v2.0, graded by Lemma Gate v{escape(data["tools"]["lemma-gate"])}</caption>
          <thead><tr><th scope="col">Figure</th><th scope="col">Recorded</th></tr></thead>
          <tbody>
{body}          </tbody>
        </table>
      </div>
      <div class="grid grid-2 mt">
        <div>{snippet(f"verify-{one['anchor']}", one, main.RELEASE)}
          <p class="small text-2">The signed file is the record of our x64 Linux CI for the release. It has the same result as the sealed one.</p></div>
        <div class="card">
          <h3>Run identity</h3>
          <ul class="hash-list">
            <li><span>Record SHA-256, sealed on {"x64 Linux" if on_x64(data) else "macOS"}</span><code>{data[main.DIGEST]}</code></li>
            <li><span>Cross-host SHA-256 of the result, {"the same in two CI runs" if on_x64(data) else "the same on x64 Linux"}</span><code>{one["cross"]}</code></li>
            <li><span>Hash of the hidden half, published before the run</span><code>{data["acceptance_policy"]["held_out_sha256"]}</code></li>
          </ul>
        </div>
      </div>
"""


def took(cost):
    """What a run took. The time of machines that shared the proofs is added up."""
    if "machines" not in cost:
        return minutes(cost["wall_s"]), f"{cost['workers']} workers"
    hours = lambda s: f"{s / 3600:.1f} h"  # noqa: E731
    return hours(cost["wall_s"]), f"{cost['machines']} machines with {cost['workers']} workers each, added up. From start to end {hours(cost['elapsed_s'])}"


def performance(found, example, main):
    """How long a grade takes, on a laptop and in CI, beside the release before."""
    lines = [(example, "Lemma Silicon", "AXI-Lite registers, our own example", None)]
    lines += [(found[name], found[name]["project"], found[name]["kind"], found[name]["before"]) for name in ("opentitan_rv_timer", "opentitan_xbar_main")]
    heads = ("Block", "Cells", "Flip-flops", "Faults", "Killed in simulation", "Left for solvers", "Faults per minute", "Peak memory", "Wall time")
    rows = ""
    for one, project, kind, before in lines:
        hosts = [] if on_x64(one["data"]) else [("Laptop", one["data"], before and before[0])]
        hosts += [("x64 CI", one["ci"], before and before[1])] if "ci" in one else []
        data = one["data"]
        sim, killed = in_simulation(data)
        graded = total(data, "total")

        def each(cell):
            return "".join(f'<span class="half"><b>{cell(d, old)[0]}</b><span class="delta">{host}{cell(d, old)[1]}</span></span>' for host, d, old in hosts)

        def speed(d, old):
            now, then = d["telemetry"]["mutants_per_minute"], (old or {}).get("telemetry")
            if "machines" in d["telemetry"]:  # each of them repeats the simulation: no fair comparison
                return f"{now:g}", f", all machines added up. {then['mutants_per_minute']:g} with v{old['tools']['lemma-gate']} on one machine" if then else ", all machines added up"
            return f"{now:g}", f", {then['mutants_per_minute']:g} with v{old['tools']['lemma-gate']}: {now / then['mutants_per_minute']:.1f} times" if then else ""

        cells = (
            f'<b>{data["design_scale"]["yosys_cell_count"]:,}</b>', f'<b>{data["design_scale"]["dff_count"]:,}</b>', f"<b>{graded:,}</b>",
            f'<b>{rate(sim, killed)}</b><span class="delta">{sim} of {killed} kills</span>', f"<b>{graded - sim:,}</b>",
            each(speed), each(lambda d, _: (f"{d['telemetry']['peak_rss_mb']:,.0f} MB", "")),
            each(lambda d, _: (took(d["telemetry"])[0], ", " + took(d["telemetry"])[1])))
        rows += (f'            <tr><th scope="row"><code>{escape(data["top"])}</code><span class="delta">{project}. {kind}</span></th>'
                 + "".join(f'<td data-label="{label}">{cell}</td>' for label, cell in zip(heads[1:], cells, strict=True)) + "</tr>\n")
    head = "".join(f'<th scope="col">{label}</th>' for label in heads)
    large = found["opentitan_xbar_main"]
    new, old = large["data"], large["before"][on_x64(large["data"])]
    drawn = sum(old["stages"]["mutation"][s]["total"] for _, s in SPLITS)
    whole = [60 * n / d["telemetry"]["wall_s"] for n, d in ((drawn, old), (total(new, "total"), new))]
    machines = new["telemetry"].get("machines", 1)
    shared = f", with the time of all {machines} machines added up" if machines > 1 else ""
    verdict = "So the whole run is slower than before." if whole[1] < whole[0] else "So the whole run is faster than before."
    alone, measured = "", pathlib.Path(__file__).with_name("one_machine.json")
    if measured.exists():  # what the job "speed (xbar_main, one machine)" of our CI measured
        one = json.loads(measured.read_text(encoding="utf-8"))
        then = old["telemetry"]["mutants_per_minute"]
        if one["faults"] != total(new, "total"):
            raise main.Refused("one_machine.json is about another number of faults")
        rates = sorted(60 * one["faults"] / run["grading_s"] for run in one["runs"])
        links = ", ".join(f'<a href="{run["run"]}" rel="noopener">{run["what"]}</a> {60 * one["faults"] / run["grading_s"]:.1f}' for run in one["runs"])
        alone = (f'<p><strong>On one machine</strong>, the check of all {one["faults"]} faults of <code>xbar_main</code> ran at {rates[0]:.1f} to {rates[-1]:.1f} faults per minute with {one["workers"]} workers, in {len(rates)} CI runs of the same step. '
                 f'v{old["tools"]["lemma-gate"]} had {then:g} there with {old["telemetry"]["workers"]} workers, so this is {rates[0] / then:.1f} to {rates[-1] / then:.1f} times that, with one worker more. The step holds the search for kills and the comparisons that give the simulation its traces. The proofs that a fault escapes come after it and are not in this rate. Runs: {links}</p>\n          ')
    return f"""      <div class="table-wrap table-wrap--stack" data-reveal>
        <table class="table-stack results">
          <caption>Full census under LVEF v2.0, measured by the tool. Faults per minute covers the check of the faults against the assertions, in both releases. Peak memory is that of the largest tool process.</caption>
          <thead><tr>{head}</tr></thead>
          <tbody>
{rows}          </tbody>
        </table>
      </div>
      <div class="grid grid-2 mt">
        <div class="card" data-reveal>
          <h3>What these figures cover</h3>
          <p>One netlist holds the design and every fault, and an input selects the fault. A simulation runs through all of them first, and the solvers get only what is left.</p>
          {alone}<p>For the whole run of <code>xbar_main</code>, with every proof, {"our CI" if on_x64(new) else "the laptop"} went from {whole[0]:.1f} to {whole[1]:.1f} faults per minute{shared}. {verdict} The new run also does more: it proves for each fault that is left that it escapes at any depth, and the old one stopped at a bound. The machines were in normal use, so times vary from run to run.</p>
        </div>
        <div class="card" data-reveal>
          <h3>How large a block may be</h3>
          <ul>
            <li><strong>Up to 10,000 word-level cells:</strong> supported, and eligible for a fixed price.</li>
            <li><strong>Largest block that we have graded:</strong> <code>xbar_main</code>, {new["design_scale"]["yosys_cell_count"]:,} cells and {new["design_scale"]["dff_count"]:,} flip-flops. Between this and 10,000 cells we have no public record.</li>
            <li><strong>Above 10,000 cells:</strong> technical scoping first. Usually one block is graded inside of its subsystem.</li>
            <li><strong>Not offered:</strong> a complete chip.</li>
          </ul>
        </div>
      </div>
""" + before_and_after(main)


def before_and_after(main):
    """What v1.1.0 costs beside v1.0.1. Every number is from release_cost.json, which holds what was measured."""
    cost = json.loads(pathlib.Path(__file__).with_name("release_cost.json").read_text(encoding="utf-8"))
    names, shared = cost["releases"], cost["crossbar_ci"]
    laptop, sim = cost.get("laptop"), cost.get("crossbar_simulation_laptop")  # None: not measured yet
    if names[1] != main.MEASURED:
        raise main.Refused(f"release_cost.json is about {names[1]}")

    def pair(old, new, unit):
        return "".join(f'<td data-label="{name}"><b>{unit(value)}</b></td>' for name, value in zip(names, (old, new), strict=True))

    def times(old, new):
        return f'<td data-label="Change"><b>{old / new:.1f}×</b></td>'

    rows = ""
    for row in laptop["rows"] if laptop else ():
        old, new = row["old"], row["new"]
        rows += (f'            <tr><th scope="row"><code>{row["block"]}</code><span class="delta">Laptop, whole grade, wall time</span></th>{pair(old["wall_s"], new["wall_s"], lambda v: f"{v:,.0f} s")}{times(old["wall_s"], new["wall_s"])}</tr>\n'
                 f'            <tr><th scope="row"><code>{row["block"]}</code><span class="delta">Laptop, peak memory of all processes together</span></th>{pair(old["tree_mb"], new["tree_mb"], lambda v: f"{int(v + 0.5):,} MB")}{times(old["tree_mb"], new["tree_mb"])}</tr>\n')
    alone = {run["what"]: run for run in json.loads(pathlib.Path(__file__).with_name("one_machine.json").read_text(encoding="utf-8"))["runs"]}
    old, new = (alone[name] for name in names)
    for words, key, unit in (("x64 CI, one machine, check of the faults without the unbounded proofs", "grading_s", minutes),
                             ("x64 CI, one machine, peak memory of the largest process in that step", "peak_rss_mb", lambda v: f"{v:,.0f} MB")):
        rows += f'            <tr><th scope="row"><code>xbar_main</code><span class="delta">{words}</span></th>{pair(old[key], new[key], unit)}{times(old[key], new[key])}</tr>\n'
    old, new = shared["old"], shared["new"]
    for words, key, unit in (("x64 CI, whole grade with all proofs, machine time added up", "machine_s", minutes), ("x64 CI, whole grade with all proofs, from start to end", "elapsed_s", minutes),
                             ("x64 CI, whole grade with all proofs, peak memory of the largest process", "peak_rss_mb", lambda v: f"{v:,.0f} MB")):
        rows += f'            <tr><th scope="row"><code>xbar_main</code><span class="delta">{words}</span></th>{pair(old[key], new[key], unit)}{times(old[key], new[key])}</tr>\n'
    host = f' Laptop: {laptop["host"]}, {laptop["workers"]} workers, both releases one after the other' if laptop else ""
    small = (f'<p>The simulation phase of <code>xbar_main</code>, from the first elaboration to the list of survivors, took {minutes(sim["wall_s"])} on the same laptop. It ran all {sim["faults"]} faults in {sim["parts"]} parts of at most {sim["chunk"]} and killed {sim["killed"]} of them. The peak was {sim["tree_mb"]:,.0f} MB for all processes together, and {sim["largest_mb"]:,.0f} MB for the largest one. The proofs for the faults that are left take hours, and they ran on CI machines.</p>\n        ' if sim else "")
    return f"""      <div class="table-wrap table-wrap--stack mt" data-reveal>
        <table class="table-stack results">
          <caption>{names[1]} beside {names[0]}: the same blocks, the same class for every fault.{host}</caption>
          <thead><tr><th scope="col">Block</th><th scope="col">{names[0]}</th><th scope="col">{names[1]}</th><th scope="col">Change</th></tr></thead>
          <tbody>
{rows}          </tbody>
        </table>
      </div>
      <div class="card mt" data-reveal>
        <h3>{"The crossbar on 8 GB" if sim else "The whole grade of the crossbar"}</h3>
        {small}<p><strong>One simulation for all machines.</strong> {names[0]} repeated the simulation on each of {old["machines"]} machines. Since {names[1]}, one machine does it once, and {new["machines"] - 1} others start from its file. {cost["note"]}</p>
        <p><strong>Two fast filters save seconds, not minutes.</strong> {cost["filters"]}</p>
      </div>
"""


def real_defects(folder, main):
    """Bugs that upstream really had: does the suite notice the old file? The blind suites come first."""
    blind = defect_table(folder, main, "blind_defects")
    return blind + defect_table(folder, main, "real_defects")


def defect_table(folder, main, name):
    record = json.loads((folder / name / "real_defects.json").read_text(encoding="utf-8"))
    recall, blind = record["recall"], name == "blind_defects"
    if blind != ("a script chose the defects" in recall["basis"]):
        raise main.Refused(f"{name}: the record says something else about how the suites were written")
    rows = ""
    for row in record["defects"]:
        found, planted = row["historical_defect"], row["planted_faults"]
        outcome = ("Refused by the front end" if found["class"] == "REFUSED_BY_FRONT_END" else
                   f"<code>{escape(found['assertions'][0])}</code><span class=\"delta\">cycle {found['depth']}</span>" if found["found"] else "<b>Missed</b>")
        rates_ = "".join(f'<span class="half"><b>{rate(planted[s]["killed"], planted[s]["of"])}</b><span class="delta">{words}, {planted[s]["killed"]} of {planted[s]["of"]}</span></span>'
                         for words, s in SPLITS)
        project = row["upstream"].removeprefix("https://github.com/")
        cells = (escape(row["title"]), f'<a href="{row["upstream"]}/commit/{row["commit"]}" rel="noopener">{project}</a><span class="delta">{row["date"]}, {escape(row["license"])}</span>', outcome, rates_)
        rows += (f'            <tr><th scope="row"><code>{row["id"]}</code></th>'
                 + "".join(f'<td data-label="{label}">{cell}</td>' for label, cell in zip(("Defect", "Corrected upstream", "Found by", "Certified, planted faults"), cells, strict=True)) + "</tr>\n")
    apart = recall["refused_by_front_end"]
    count = f'{recall["found"]} of {recall["of"]}{f", and {apart} more that the front end refused" if apart else ""}'
    if blind:
        text = f"""        <h3>Blind recall: {count}</h3>
        <p>A script chose the bugs from 158 public commits. An AI model then wrote each suite from the ports and the comments of the module alone, and the suites were sealed with their hashes before anybody looked at a bug, at its correction or at the body of a module. <a href="{main.REPOSITORY}/blob/{main.RELEASE}/benchmarks/blind_defects/PROTOCOL.md" rel="noopener">Protocol</a></p>
        <p><strong>Limits.</strong> The modules are small, and {recall["of"]} is no sample from which a rate for other designs follows, so there is no interval. The repositories are public, so the model may have seen them in training. An assertion that was wrong about the corrected module was taken out by rule, and each one is listed. A time limit stopped checks in {sum("stopped_by_the_clock" in r["planted_faults"] for r in record["defects"])} of these grades, so their rates can only be too low.</p>
        <p><strong>The kill rate did not say which bug would be found.</strong> The suite of <code>axi_ram_wr_if</code> notices 32 of 38 planted faults of the held-out half and misses its bug. The suite of <code>ptp_perout</code> notices 5 of 38 and finds it.</p>"""
        caption = "Blind suites: historical defects that a script chose, with the misses"
    else:
        text = f"""        <h3>Suites written with the corrections in sight: {count}</h3>
        <p>Each suite is proven on the corrected file of the project. Then the whole file from before the correction takes its place, and we check whether an assertion fails.</p>
        <p><strong>Limits.</strong> The suites are ours, and their author knew the corrections. So this shows that the method carries over from planted faults to real bugs, and not how many unknown bugs a suite finds. The defects were chosen by hand, so the count has no interval. The suites were committed before any of them met a defective file.</p>"""
        caption = "Historical defects of open-source projects that their authors have corrected"
    return f"""      <div class="card{"" if blind else " mt"}" data-reveal>
{text}
      </div>
      <div class="table-wrap table-wrap--stack mt" data-reveal>
        <table class="table-stack results">
          <caption>{caption}</caption>
          <thead><tr><th scope="col">Module</th><th scope="col">Defect</th><th scope="col">Corrected upstream</th><th scope="col">Found by</th><th scope="col">Certified, planted faults</th></tr></thead>
          <tbody>
{rows}          </tbody>
        </table>
      </div>
      <p class="small text-2 mt"><a href="{main.REPOSITORY}/tree/{main.RELEASE}/benchmarks/{name}" rel="noopener">Sources, licences and the replay</a></p>
"""
