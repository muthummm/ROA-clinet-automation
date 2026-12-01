# ============================================================
# TEST DASHBOARD
# Builds reports/dashboard.html after every pytest run (called from conftest.py).
# History of all runs is kept in reports/history.json.
# No need to touch this file.
#
# Page order: verdict -> key numbers -> needs attention -> test cases -> stage comparison
#             -> details (every test case and sub-case) -> history
# ============================================================
import datetime as dt
import json
from html import escape

import config

STATUSES = ["PASSED", "FAILED", "BLOCKED", "SKIPPED"]
# status is never shown by colour alone: every use has this icon and/or a text label
ICONS = {"PASSED": "&#10003;", "FAILED": "&#10005;", "BLOCKED": "!", "SKIPPED": "&#8211;",
         "INFO": "i", "NOT RUN": "&#8211;"}


def load_history(path):
    try:
        with open(path, encoding="utf-8") as f:
            return json.load(f)
    except (FileNotFoundError, json.JSONDecodeError):
        return []


def save_history(path, history):
    with open(path, "w", encoding="utf-8") as f:
        json.dump(history, f, indent=2)


# ---------- small helpers ----------
def mins(seconds):
    m, s = divmod(int(round(seconds or 0)), 60)
    return f"{m}m {s:02d}s" if m else f"{s}s"


def css_name(status):
    return status.lower().replace(" ", "")


def pill(status, label=None):
    return (f'<span class="pill {css_name(status)}"><i>{ICONS.get(status, "")}</i>'
            f'{escape(label or status.title())}</span>')


def counts_of(cases):
    counts = {s: 0 for s in STATUSES}
    for c in cases:
        counts[c["status"]] = counts.get(c["status"], 0) + 1
    return counts


def sub_checks(case):
    """(passed, total) of the steps + checks of one test case."""
    checks = [k for k in case.get("checks", []) if k["status"] in ("PASSED", "FAILED")]
    return sum(1 for k in checks if k["status"] == "PASSED"), len(checks)


def stacked_bar(counts, big=False):
    parts = "".join(
        f'<span class="seg {css_name(s)}" style="flex:{counts[s]}" data-tip="{s.title()}: {counts[s]}"></span>'
        for s in STATUSES if counts.get(s))
    return f'<div class="stack{" big" if big else ""}">{parts}</div>'


def stage_name(stage):
    """'Stage 2 - ROA Application' -> 'ROA Application'"""
    return stage.split(" - ", 1)[-1]


def stages_of(cases):
    groups = {}
    for c in cases:
        groups.setdefault(c["stage"], []).append(c)
    return groups


def worst_status(cases):
    counts = counts_of(cases)
    for status in ("FAILED", "BLOCKED"):
        if counts[status]:
            return status
    return "PASSED" if counts["PASSED"] else "SKIPPED"


def run_status(run):
    return "PASSED" if run["outcome"] == "passed" else "FAILED"


def short_name(test):
    """'Test case 2 - Agent onboarding (...)' -> ('Test 2', 'Agent onboarding (...)')"""
    head, sep, tail = test.partition(" - ")
    if sep and head.lower().startswith("test case "):
        return "Test " + " ".join(head.split()[2:]), tail
    return test, test


# ---------- sections ----------
def verdict_banner(latest):
    total = len(latest)
    failed = sum(1 for r in latest if r["outcome"] != "passed")
    cases = [c for r in latest for c in r.get("testcases", [])]
    counts = counts_of(cases)
    plural = "s" if total != 1 else ""
    if failed:
        title = f"{failed} of {total} test case{plural} failed"
    else:
        title = "The test case passed" if total == 1 else f"All {total} test cases passed"
    sub = (f"{counts['PASSED']} of {len(cases)} sub test cases passed &middot; {counts['FAILED']} failed &middot; "
           f"{counts['BLOCKED']} blocked &middot; {counts['SKIPPED']} skipped") if cases else ""
    status = "FAILED" if failed else "PASSED"
    return (f'<section class="verdict {css_name(status)}"><span class="verdict-icon">{ICONS[status]}</span>'
            f'<div><h2>{title}</h2><p>{sub}</p></div></section>')


def kpi_tiles(latest):
    cases = [c for r in latest for c in r.get("testcases", [])]
    counts = counts_of(cases)
    passed_main = sum(1 for r in latest if r["outcome"] == "passed")
    executed = counts["PASSED"] + counts["FAILED"]
    rate = counts["PASSED"] / executed * 100 if executed else 0
    sub = [sub_checks(c) for c in cases]
    ok_checks, all_checks = sum(a for a, _ in sub), sum(b for _, b in sub)
    tiles = [
        ("Test cases passed", f"{passed_main}<small> / {len(latest)}</small>", "main flows"),
        ("Pass rate", f"{rate:.1f}<small>%</small>",
         f'<div class="meter"><span style="width:{rate:.1f}%"></span></div>of executed sub test cases'),
        ("Failed", f'{counts["FAILED"]}', "sub test cases"),
        ("Blocked", f'{counts["BLOCKED"]}', "not run after a failure"),
        ("Steps &amp; checks", f"{ok_checks}<small> / {all_checks}</small>", "passed"),
        ("Run time", mins(sum(r["duration"] for r in latest)), "all test cases"),
    ]
    return '<section class="tiles">' + "".join(
        f'<div class="tile"><div class="label">{label}</div><div class="value">{value}</div>'
        f'<div class="note">{note}</div></div>' for label, value, note in tiles) + "</section>"


def attention_section(latest):
    items = []
    for i, r in enumerate(latest):
        cases = r.get("testcases", [])
        failed = [c for c in cases if c["status"] == "FAILED"]
        if r["outcome"] == "passed" and not failed:
            continue
        rows = ""
        for c in failed:
            reasons = [k for k in c.get("checks", []) if k["status"] == "FAILED"]
            why = "".join(f'<li><b>{escape(k["name"])}</b>'
                          + (f'<span>{escape(k["detail"])}</span>' if k.get("detail") else "") + "</li>"
                          for k in reasons) or f"<li>{escape(c['actual'])}</li>"
            rows += (f'<div class="issue"><button class="jump" data-run="{i}" data-tc="{escape(c["id"])}" '
                     f'title="Show in details">{escape(c["id"])}</button><div><div class="issue-title">'
                     f'{escape(c["scenario"])} <em>{escape(c.get("priority", ""))}</em></div>'
                     f'<ul class="why">{why}</ul></div></div>')
        if not failed:
            rows = f'<div class="error">{escape(r.get("error") or "The run failed.")}</div>'
        shot = (f'<a class="shot" href="{escape(r["screenshot"])}" target="_blank">'
                f'<img src="{escape(r["screenshot"])}" alt="screen at the end of the failed run">'
                f'<span>Screen at the end of the run</span></a>') if r.get("screenshot") else ""
        blocked = counts_of(cases)["BLOCKED"]
        note = f'<p class="muted">{blocked} later sub test cases were not run (blocked).</p>' if blocked else ""
        items.append(f'<article class="attention-item"><h3>{escape(r["test"])}</h3>'
                     f'<div class="attention-body{" with-shot" if shot else ""}"><div>{rows}{note}</div>{shot}</div>'
                     f'</article>')
    if not items:
        return ""
    return f'<section><h2>Needs attention</h2><div class="panel">{"".join(items)}</div></section>'


def run_cards(latest):
    cards = ""
    for i, r in enumerate(latest):
        cases = r.get("testcases", [])
        counts = counts_of(cases)
        number, name = short_name(r["test"])
        status = run_status(r)
        seconds = {s["name"]: s["seconds"] for s in r.get("steps", [])}
        chips = ""
        for stage, items in stages_of(cases).items():
            st = worst_status(items)
            label = stage_name(stage)
            t = mins(seconds[label]) if label in seconds else ""
            chips += (f'<li class="{css_name(st)}" data-tip="{escape(label)}: {st.title()} {t}">'
                      f'<i>{ICONS[st]}</i><span>{escape(label)}</span><time>{t}</time></li>')
        legend = "".join(f'<span><b class="dot {css_name(s)}"></b>{counts[s]} {s.lower()}</span>'
                         for s in STATUSES if counts[s])
        user = r.get("user") or {}
        more = (f'<button class="open-details" data-run="{i}">View all {len(cases)} sub test cases &rarr;</button>'
                if cases else "")
        cards += f"""<article class="run {css_name(status)}">
          <header><span class="num">{escape(number)}</span>{pill(status)}</header>
          <h3>{escape(name)}</h3>
          <div class="muted">{escape(user.get('email', ''))} &middot; {mins(r['duration'])}</div>
          {stacked_bar(counts, big=True)}<div class="legend">{legend}</div>
          <ol class="timeline">{chips}</ol>{more}
        </article>"""
    return f'<section><h2>Test cases</h2><div class="runs">{cards}</div></section>'


def stage_matrix(latest):
    runs = [r for r in latest if r.get("testcases")]
    if len(runs) < 2:
        return ""
    names = []
    for r in runs:
        for stage in stages_of(r["testcases"]):
            if stage_name(stage) not in names:
                names.append(stage_name(stage))
    head = "".join(f'<th title="{escape(r["test"])}">{escape(short_name(r["test"])[0])}</th>' for r in runs)
    rows = ""
    for name in names:
        cells = ""
        for r in runs:
            items = [c for c in r["testcases"] if stage_name(c["stage"]) == name]
            if not items:
                cells += "<td>&ndash;</td>"
                continue
            st = worst_status(items)
            cells += (f'<td><span class="cell {css_name(st)}" data-tip="{st.title()}"><i>{ICONS[st]}</i>'
                      f'{counts_of(items)["PASSED"]} / {len(items)}</span></td>')
        rows += f"<tr><th>{escape(name)}</th>{cells}</tr>"
    return (f'<section><h2>Stage comparison</h2><div class="panel"><div class="table-wrap"><table class="matrix">'
            f'<thead><tr><th>Stage</th>{head}</tr></thead><tbody>{rows}</tbody></table></div>'
            f'<p class="muted">Passed / total sub test cases. The icon shows the worst status in that stage.</p>'
            f'</div></section>')


def subcase_list(case):
    """Every step (action) and check of one test case, in the order they ran."""
    items = case.get("checks") or []
    if not items:
        why = "Not executed" if case["status"] in ("BLOCKED", "NOT RUN") else "No sub-cases recorded"
        return f'<p class="muted">{why}</p>'
    kinds = {"step": "Step", "check": "Check", "info": "Info"}
    lis = ""
    for k in items:
        detail = f'<span class="detail">{escape(k["detail"])}</span>' if k.get("detail") else ""
        secs = f'<time>{k["seconds"]}s</time>' if k.get("kind") == "step" else ""
        lis += (f'<li class="{css_name(k["status"])}"><i>{ICONS.get(k["status"], "")}</i>'
                f'<span class="kind">{kinds.get(k["kind"], k["kind"])}</span>'
                f'<span class="what">{escape(k["name"])}{detail}</span>{secs}</li>')
    return f'<ul class="subcases">{lis}</ul>'


def case_row(c):
    ok, total = sub_checks(c)
    search = escape(f'{c["id"]} {c["scenario"]} {c.get("actual", "")}'.lower())
    note = (f'<div class="actual {css_name(c["status"])}">{escape(c["actual"])}</div>'
            if c["actual"] and c["actual"] != "As expected" else "")
    flag = ('<span class="flag" data-tip="Has a note">i</span>'
            if c["status"] == "PASSED" and c["actual"] != "As expected" else "")
    score = f"{ok}/{total}" if total else "&ndash;"
    return f"""<details class="case" data-s="{c['status']}" data-id="{escape(c['id'])}" data-q="{search}">
      <summary>{pill(c['status'])}<span class="id">{escape(c['id'])}</span>
        <span class="scenario">{escape(c['scenario'])}{flag}</span>
        <span class="prio">{escape(c.get('priority', ''))}</span>
        <span class="score" data-tip="steps and checks passed">{score}</span><time>{c['seconds']}s</time></summary>
      <div class="case-body">
        <dl><dt>Page</dt><dd>{escape(c.get('page', ''))}</dd><dt>Expected</dt><dd>{escape(c['expected'])}</dd></dl>
        {note}{subcase_list(c)}</div></details>"""


def detail_section(latest):
    runs = [(i, r) for i, r in enumerate(latest) if r.get("testcases")]
    if not runs:
        return ""
    first = next((i for i, r in runs if r["outcome"] != "passed"), runs[0][0])
    tabs = "".join(
        f'<button role="tab" class="tab" data-run="{i}" aria-selected="{str(i == first).lower()}">'
        f'<i class="{css_name(run_status(r))}">{ICONS[run_status(r)]}</i>{escape(short_name(r["test"])[0])}</button>'
        for i, r in runs)
    panels = ""
    for i, r in runs:
        cases = r["testcases"]
        counts = counts_of(cases)
        chips = f'<button class="chip active" data-f="all">All <b>{len(cases)}</b></button>' + "".join(
            f'<button class="chip" data-f="{s}"><i class="{css_name(s)}">{ICONS[s]}</i>{s.title()} '
            f'<b>{counts[s]}</b></button>' for s in STATUSES)
        groups = ""
        for stage, items in stages_of(cases).items():
            sc = counts_of(items)
            opened = " open" if sc["FAILED"] else ""
            groups += f"""<details class="stage"{opened}><summary>
                <span class="stage-title">{escape(stage)}</span>{stacked_bar(sc)}
                <span class="stage-count">{sc['PASSED']}/{len(items)} passed</span></summary>
                {"".join(case_row(c) for c in items)}</details>"""
        panels += f"""<div class="tabpanel" data-run="{i}"{'' if i == first else ' hidden'}>
            <div class="panel-title">{escape(r['test'])}<span class="muted">{escape(r['date'])}</span></div>
            <div class="toolbar"><div class="chips">{chips}</div>
              <input type="search" placeholder="Search TC ID or scenario" aria-label="Search test cases">
              <button class="expand">Expand all</button><button class="collapse">Collapse all</button></div>
            {groups}<p class="empty muted" hidden>No test cases match.</p></div>"""
    return (f'<section id="details"><h2>Details</h2><div class="panel"><div class="tabs" role="tablist">{tabs}</div>'
            f'{panels}</div></section>')


def history_section(history):
    recent = history[-30:]
    longest = max([r["duration"] for r in recent] or [1]) or 1
    bars = "".join(
        f'<span class="tbar {css_name(run_status(r))}" style="height:{max(6, r["duration"] / longest * 100):.0f}%" '
        f'data-tip="{escape(r["date"])} | {escape(short_name(r["test"])[0])} | {run_status(r).title()} | '
        f'{mins(r["duration"])}"></span>' for r in recent)
    rows = ""
    for r in reversed(history):
        user = r.get("user") or {}
        cases = r.get("testcases") or []
        passed = f"{counts_of(cases)['PASSED']}/{len(cases)}" if cases else ""
        shot = f'<a href="{escape(r["screenshot"])}" target="_blank">view</a>' if r.get("screenshot") else ""
        rows += f"""<tr><td>{escape(r['date'])}</td><td class="wrap">{escape(r['test'])}</td>
            <td>{pill(run_status(r))}</td><td class="n">{passed}</td><td class="n">{mins(r['duration'])}</td>
            <td>{escape(r.get('failed_step') or '')}</td><td>{escape(user.get('email', ''))}</td><td>{shot}</td></tr>"""
    total, ok = len(history), sum(1 for r in history if r["outcome"] == "passed")
    return f"""<section><h2>History</h2><div class="panel">
      <div class="panel-title">Last {len(recent)} runs
        <span class="muted">{ok} of {total} recorded runs passed &middot; bar height = time taken</span></div>
      <div class="trend">{bars}</div>
      <div class="legend"><span><b class="dot passed"></b>Passed</span><span><b class="dot failed"></b>Failed</span></div>
      <details class="all-runs"><summary>All runs ({total})</summary><div class="table-wrap"><table>
        <thead><tr><th>Date</th><th>Test case</th><th>Result</th><th>Passed</th><th>Time</th><th>Failed stage</th>
        <th>User</th><th>Screenshot</th></tr></thead><tbody>{rows}</tbody></table></div></details>
    </div></section>"""


DARK = """--bg:#0b0b0b;--surface:#191919;--soft:#222222;--ink:#efefef;--ink2:#9c9c9c;--line:#303030;--accent:#8fb0ff;
--good:#0aac23;--critical:#dc3c3d;--warning:#fbb315;--neutral:#6f6f6f;--good-bg:#10301a;--critical-bg:#3a1b1c;
--warning-bg:#37290d;--neutral-bg:#2b2b2b;color-scheme:dark"""

CSS = """
:root{--bg:#f9f9f9;--surface:#ffffff;--soft:#f3f4f6;--ink:#191919;--ink2:#666666;--line:#e7e7e7;--accent:#1f3864;
--good:#0aac23;--critical:#dc3c3d;--warning:#fbb315;--neutral:#a3a3a3;--good-bg:#e6f6e9;--critical-bg:#fbe9e9;
--warning-bg:#fef3d9;--neutral-bg:#eeeeee;color-scheme:light}
@media (prefers-color-scheme:dark){:root:not([data-theme=light]){""" + DARK + """}}
:root[data-theme=dark]{""" + DARK + """}
*{box-sizing:border-box}
[hidden]{display:none!important}
body{margin:0;background:var(--bg);color:var(--ink);font:14px/1.5 "Segoe UI",system-ui,sans-serif}
.top{display:flex;justify-content:space-between;align-items:center;gap:12px;flex-wrap:wrap;padding:16px 24px;
     background:var(--surface);border-bottom:1px solid var(--line)}
h1{margin:0;font-size:20px;color:var(--accent)}
h2{margin:0 0 10px;font-size:16px}
h3{margin:0 0 4px;font-size:14.5px;line-height:1.35}
main{max-width:1320px;margin:0 auto;padding:20px 24px 48px;display:grid;gap:24px;grid-template-columns:minmax(0,1fr)}
.muted{color:var(--ink2);font-size:12.5px;font-weight:400}
button,input{font:inherit;color:var(--ink)}
button{border:1px solid var(--line);background:var(--surface);border-radius:8px;padding:5px 12px;cursor:pointer}
button:hover{background:var(--soft)}
:focus-visible{outline:2px solid var(--accent);outline-offset:2px}
a{color:var(--accent)}
.panel,.tile,.run{background:var(--surface);border:1px solid var(--line);border-radius:14px}
.panel{padding:16px 18px}
/* status colours (always shown with an icon / label) */
.passed{--c:var(--good);--cb:var(--good-bg)}.failed{--c:var(--critical);--cb:var(--critical-bg)}
.blocked{--c:var(--warning);--cb:var(--warning-bg)}.skipped,.notrun,.info{--c:var(--neutral);--cb:var(--neutral-bg)}
i{font-style:normal}
.pill{display:inline-flex;align-items:center;gap:5px;padding:2px 10px 2px 3px;border-radius:20px;
      background:var(--cb);font-size:12px;font-weight:600;white-space:nowrap;color:var(--ink);width:max-content}
.pill i,.timeline i,.chip i,.tab i,.cell i,.subcases i,.verdict-icon,.flag{display:inline-grid;place-items:center;
      width:17px;height:17px;border-radius:50%;background:var(--c);color:#fff;font-size:10px;font-weight:700;
      flex:none;line-height:1}
.blocked i,i.blocked{color:#0b0b0b}
.flag{background:var(--neutral);margin-left:8px;width:15px;height:15px;vertical-align:-2px}
.dot{display:inline-block;width:9px;height:9px;border-radius:3px;background:var(--c);margin-right:5px}
.verdict{display:flex;gap:16px;align-items:center;padding:18px 20px;border-radius:14px;background:var(--cb);
         border:1px solid var(--c)}
.verdict h2{margin:0;font-size:22px}.verdict p{margin:2px 0 0}
.verdict .verdict-icon{width:44px;height:44px;font-size:22px}
.tiles{display:grid;grid-template-columns:repeat(auto-fit,minmax(170px,1fr));gap:12px}
.tile{padding:14px 16px}
.label{color:var(--ink2);font-size:12px;font-weight:600}
.value{font-size:30px;font-weight:650;line-height:1.25;margin:2px 0}
.value small{font-size:17px;color:var(--ink2);font-weight:500}
.note{font-size:12px;color:var(--ink2)}
.meter{height:6px;border-radius:4px;background:var(--neutral-bg);margin:2px 0 4px;overflow:hidden}
.meter span{display:block;height:100%;background:var(--good);border-radius:4px}
.attention-item+.attention-item{border-top:1px solid var(--line);margin-top:14px;padding-top:14px}
.attention-body.with-shot{display:grid;grid-template-columns:minmax(0,1fr) 260px;gap:18px}
.issue{display:grid;grid-template-columns:auto minmax(0,1fr);gap:12px;padding:8px 0}
.jump{font-weight:700;font-size:12px;border-color:var(--critical);height:max-content}
.issue-title{font-weight:600}.issue-title em{font-style:normal;color:var(--ink2);font-weight:400;font-size:12px}
.why{margin:4px 0 0;padding:0;list-style:none}
.why li{background:var(--critical-bg);border-radius:8px;padding:6px 10px;margin-top:4px;font-size:12.5px;
        word-break:break-word}
.why span{display:block;color:var(--ink2)}
.error{padding:8px 10px;background:var(--critical-bg);border-radius:8px;font:12px Consolas,monospace;
       white-space:pre-wrap;word-break:break-word}
.shot{display:block;text-decoration:none;font-size:12px;align-self:start}
.shot img{display:block;width:100%;border:1px solid var(--line);border-radius:10px}
.runs{display:grid;grid-template-columns:repeat(auto-fit,minmax(320px,1fr));gap:14px}
.run{padding:16px;border-top:4px solid var(--c);display:flex;flex-direction:column;gap:8px}
.run header{display:flex;justify-content:space-between;align-items:center}
.run .num{font-weight:700;color:var(--accent)}
.run h3{min-height:40px}
.stack{display:flex;gap:2px;height:8px;border-radius:4px;overflow:hidden;min-width:80px}
.stack.big{height:12px;margin-top:4px}
.seg{background:var(--c);flex:1}
.legend{display:flex;gap:14px;flex-wrap:wrap;font-size:12px;color:var(--ink2)}
.timeline{list-style:none;margin:4px 0;padding:0;display:grid;gap:3px}
.timeline li{display:grid;grid-template-columns:17px minmax(0,1fr) auto;gap:8px;align-items:center;padding:3px 6px;
             border-radius:7px;font-size:13px}
.timeline li.failed,.timeline li.blocked{background:var(--cb)}
time{color:var(--ink2);font-size:12px;font-variant-numeric:tabular-nums;white-space:nowrap}
.open-details{margin-top:auto}
.table-wrap{overflow-x:auto}
table{width:100%;border-collapse:collapse}
th,td{text-align:left;padding:7px 10px;border-bottom:1px solid var(--line);white-space:nowrap}
thead th{font-size:12px;color:var(--ink2)}
td.wrap{white-space:normal;min-width:220px}
td.n{font-variant-numeric:tabular-nums}
.matrix tbody th{font-weight:600}
.cell{display:inline-flex;align-items:center;gap:6px;padding:2px 10px 2px 4px;border-radius:20px;background:var(--cb);
      font-variant-numeric:tabular-nums}
.tabs{display:flex;gap:6px;flex-wrap:wrap;border-bottom:1px solid var(--line);padding-bottom:12px;margin-bottom:12px}
.tab{display:flex;align-items:center;gap:7px;font-weight:600}
.tab[aria-selected=true]{border-color:var(--accent);box-shadow:inset 0 0 0 2px var(--accent);background:var(--soft)}
.panel-title{font-weight:700;display:flex;justify-content:space-between;gap:10px;flex-wrap:wrap;margin-bottom:10px}
.toolbar{display:flex;gap:8px;flex-wrap:wrap;align-items:center;margin-bottom:12px}
.chips{display:flex;gap:6px;flex-wrap:wrap;margin-right:auto}
.chip{display:flex;align-items:center;gap:6px;border-radius:20px;font-size:12.5px}
.chip.active{border-color:var(--accent);box-shadow:inset 0 0 0 1px var(--accent)}
input[type=search]{border:1px solid var(--line);background:var(--surface);border-radius:8px;padding:5px 10px;
                   min-width:220px}
summary{cursor:pointer;list-style:none}
summary::-webkit-details-marker{display:none}
.stage{border:1px solid var(--line);border-radius:10px;margin-bottom:8px;overflow:hidden}
.stage>summary{display:grid;grid-template-columns:minmax(0,1fr) 160px 100px;gap:14px;align-items:center;
               padding:10px 14px;background:var(--soft);font-weight:600}
.stage-title::before,.all-runs>summary::before{content:"\\25B8";display:inline-block;margin-right:8px;color:var(--ink2)}
.stage[open]>summary .stage-title::before,.all-runs[open]>summary::before{content:"\\25BE"}
.stage-count{font-size:12px;color:var(--ink2);font-weight:400;text-align:right}
.case{border-top:1px solid var(--line)}
.case>summary{display:grid;grid-template-columns:92px 92px minmax(0,1fr) 64px 48px 56px;gap:10px;align-items:center;
              padding:8px 14px}
.case>summary:hover{background:var(--soft)}
.case .id{font-weight:700;font-size:12.5px}
.prio,.score{font-size:12px;color:var(--ink2);font-variant-numeric:tabular-nums}
.case>summary time{text-align:right}
.case.flash>summary{background:var(--warning-bg)}
.case-body{padding:4px 14px 14px 26px}
dl{display:grid;grid-template-columns:80px minmax(0,1fr);gap:4px 10px;margin:4px 0 10px;font-size:12.5px}
dt{color:var(--ink2)}dd{margin:0}
.actual{background:var(--cb);border-radius:8px;padding:6px 10px;margin-bottom:8px;font-size:12.5px;
        word-break:break-word}
.subcases{list-style:none;margin:0;padding:0;display:grid;gap:2px}
.subcases li{display:grid;grid-template-columns:17px 46px minmax(0,1fr) auto;gap:9px;align-items:start;
             padding:3px 6px;border-radius:7px;font-size:13px}
.subcases li.failed{background:var(--cb)}
.kind{font-size:11.5px;color:var(--ink2)}
.what{word-break:break-word}.detail{display:block;color:var(--ink2);font-size:12px}
.trend{display:flex;align-items:flex-end;gap:2px;height:120px;border-bottom:1px solid var(--line);margin-bottom:8px}
.tbar{flex:1;max-width:26px;min-width:5px;border-radius:4px 4px 0 0;background:var(--c)}
.all-runs{margin-top:14px}.all-runs>summary{font-weight:600;margin-bottom:6px}
#tip{position:fixed;pointer-events:none;background:var(--ink);color:var(--surface);padding:5px 9px;border-radius:7px;
     font-size:12px;z-index:9;max-width:320px}
@media (max-width:760px){
  main{padding:16px}.attention-body.with-shot{grid-template-columns:minmax(0,1fr)}
  .stage>summary{grid-template-columns:minmax(0,1fr) auto}.stage>summary .stack{display:none}
  .case>summary{grid-template-columns:auto minmax(0,1fr) auto}.case .scenario{grid-column:1/-1;order:5}
  .prio,.score{display:none}.runs{grid-template-columns:minmax(0,1fr)}
}
"""

JS = """
const $$ = (s, root = document) => [...root.querySelectorAll(s)];

// light / dark toggle (remembered in this browser)
const root = document.documentElement;
try { const t = localStorage.getItem('roa-theme'); if (t) root.dataset.theme = t; } catch (e) {}
document.getElementById('theme').addEventListener('click', () => {
  const dark = root.dataset.theme ? root.dataset.theme === 'dark' : matchMedia('(prefers-color-scheme: dark)').matches;
  root.dataset.theme = dark ? 'light' : 'dark';
  try { localStorage.setItem('roa-theme', root.dataset.theme); } catch (e) {}
});

// detail tabs
function showRun(run) {
  $$('.tab').forEach(t => t.setAttribute('aria-selected', t.dataset.run === run));
  $$('.tabpanel').forEach(p => p.hidden = p.dataset.run !== run);
}
$$('.tab').forEach(t => t.addEventListener('click', () => showRun(t.dataset.run)));

// filter chips + search
$$('.tabpanel').forEach(panel => {
  let status = 'all';
  const search = panel.querySelector('input[type=search]');
  function apply() {
    const q = search.value.trim().toLowerCase();
    let shown = 0;
    $$('.stage', panel).forEach(stage => {
      let inStage = 0;
      $$('.case', stage).forEach(c => {
        const ok = (status === 'all' || c.dataset.s === status) && c.dataset.q.includes(q);
        c.hidden = !ok; if (ok) inStage++;
      });
      stage.hidden = !inStage; shown += inStage;
      if ((status !== 'all' || q) && inStage) stage.open = true;
    });
    panel.querySelector('.empty').hidden = shown > 0;
  }
  $$('.chip', panel).forEach(b => b.addEventListener('click', () => {
    $$('.chip', panel).forEach(x => x.classList.remove('active'));
    b.classList.add('active'); status = b.dataset.f; apply();
  }));
  search.addEventListener('input', apply);
  panel.querySelector('.expand').addEventListener('click', () => $$('details', panel).forEach(d => d.open = true));
  panel.querySelector('.collapse').addEventListener('click', () => $$('details', panel).forEach(d => d.open = false));
});

// jump from the cards / "needs attention" to the details
$$('.open-details').forEach(b => b.addEventListener('click', () => {
  showRun(b.dataset.run); document.getElementById('details').scrollIntoView({behavior: 'smooth'});
}));
$$('.jump').forEach(b => b.addEventListener('click', () => {
  showRun(b.dataset.run);
  const panel = document.querySelector(`.tabpanel[data-run="${b.dataset.run}"]`);
  panel.querySelector('input[type=search]').value = '';
  panel.querySelector('.chip[data-f="all"]').click();
  const c = panel.querySelector(`.case[data-id="${b.dataset.tc}"]`);
  c.closest('.stage').open = true; c.open = true;
  c.scrollIntoView({behavior: 'smooth', block: 'center'});
  c.classList.add('flash'); setTimeout(() => c.classList.remove('flash'), 2000);
}));

// hover tooltip
const tip = document.getElementById('tip');
document.addEventListener('mousemove', e => {
  const t = e.target.closest('[data-tip]');
  tip.hidden = !t;
  if (!t) return;
  tip.textContent = t.dataset.tip;
  tip.style.left = Math.min(e.clientX + 12, innerWidth - tip.offsetWidth - 8) + 'px';
  tip.style.top = (e.clientY + 16) + 'px';
});
"""


def build_dashboard(history, latest, path):
    now = dt.datetime.now().strftime("%d %b %Y, %I:%M %p")
    html = f"""<!doctype html>
<html lang="en"><head><meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1">
<title>ROA Test Dashboard</title><style>{CSS}</style></head>
<body>
<header class="top">
  <div><h1>ROA Onboarding &ndash; Test Results</h1>
  <div class="muted">Updated {now} &middot; {escape(config.BASE_URL)}</div></div>
  <button id="theme" type="button">Light / Dark</button>
</header>
<main>
  {verdict_banner(latest)}
  {kpi_tiles(latest)}
  {attention_section(latest)}
  {run_cards(latest)}
  {stage_matrix(latest)}
  {detail_section(latest)}
  {history_section(history)}
</main>
<div id="tip" hidden></div>
<script>{JS}</script>
</body></html>"""
    with open(path, "w", encoding="utf-8") as f:
        f.write(html)
    return path
