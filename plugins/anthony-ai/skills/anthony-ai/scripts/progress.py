#!/usr/bin/env python3
"""Draws a member's progress page. Reads JSON on stdin, writes progress.html in the current folder.

See "The progress page" in SKILL.md for the fields. Dates come from the cohort month, never from the caller.
"""
import json, os, re, sys
from datetime import date, datetime, timedelta, timezone
from html import escape

HERE = os.path.dirname(os.path.abspath(__file__))
MONTHS = "january february march april may june july august september october november december".split()
PORTAL = "https://portal.recenello.com/c/"
COLORS = ["#14707f", "#c0561f", "#6b5aa0", "#2b4c7e"]


def e(text):
    text = re.sub(r'"([^"]*)"', "“\\1”", text)
    return escape(text.replace("'", "’"))


def stop(msg):
    sys.exit("PROBLEM: " + msg)


def nice(d):
    return f"{d:%a}, {d:%b} {d.day}"


def titles():
    """Lesson names and links, from program.md."""
    names, links = {12: "Building The Relationship"}, {}
    try:
        text = open(os.path.join(HERE, "..", "references", "program.md"), encoding="utf-8").read()
    except OSError:
        return names, links
    for n, t in re.findall(r"^\| (\d+) \| ([^|]+) \|", text, re.M):
        names[int(n)] = t.strip()
    for n, u in re.findall(r"^\| Lesson (\d+):[^|]*\| (\S+) \|", text, re.M):
        links[int(n)] = u
    return names, links


def levers(done, of, color):
    if of > 20:
        pct = max(0, min(100, round(100 * done / of)))
        return f'<div class="bar" style="--c:{color}"><i style="width:{pct}%"></i></div>'
    cols = of if of <= 10 else (of + 1) // 2
    cells = "".join(f'<i{" class=on" if k < done else ""}></i>' for k in range(of))
    return f'<div class="levers" style="--c:{color};--n:{cols}">{cells}</div>'


def goal(g, color):
    label = e(str(g.get("label", "")))
    if "state" in g:
        on = " class=on" if g.get("ok") else ""
        return f'<li class="yes"><div class="levers" style="--c:{color};--n:1"><i{on}></i></div><div><b>{label}</b><span>{e(str(g["state"]))}</span></div></li>'
    done, of = int(g.get("done", 0)), int(g.get("of", 0))
    count = f'<b class="big" style="color:{color}">{done}</b>' + (f"<span>of {of}</span>" if of else "")
    art = levers(done, of, color) if of else ""
    said = f"{done} of {of}" if of else str(done)
    return f'<li aria-label="{label}: {said}"><div class="row"><h2>{label}</h2><div class="count">{count}</div></div>{art}</li>'


def main():
    try:
        m = json.load(sys.stdin)
    except ValueError as x:
        stop(f"the JSON didn't parse ({x}).")
    found = re.match(r"\s*([A-Za-z]+)\s+(\d{4})", str(m.get("cohort", "")))
    if not found or found[1].lower() not in MONTHS:
        stop('cohort has to look like "January 2027".')
    first = date(int(found[2]), MONTHS.index(found[1].lower()) + 1, 1)
    start = first + timedelta(days=(2 - first.weekday()) % 7)
    try:
        from zoneinfo import ZoneInfo
        now = datetime.now(ZoneInfo(m.get("timezone") or "America/New_York"))
    except Exception:
        now = datetime.now(timezone.utc)
    today = now.date()
    opens = lambda n: start + timedelta(days=14 * (n - 1))
    newest = min(12, (today - start).days // 14 + 1) if today >= start else 0
    names, links = titles()
    n = max(1, min(12, int(m.get("challenge", 1))))
    posted = {int(p) for p in m.get("posted", [])}
    name = e(str(m.get("name", "")).strip())
    title = f"{name}’s progress" if name else "My progress"
    stamp = f"{nice(today)}, {now.strftime('%I:%M %p').lstrip('0')}"

    # The top: which challenge, and when it's due.
    if not newest:
        eyebrow, head = f"Welcome, {name}" if name else "Welcome", "Lesson 1 opens"
        when = f'<p class="due"><b>{opens(1):%A}, {opens(1):%B} {opens(1).day}</b><span data-day="{opens(1)}" data-kind="opens"></span></p>'
        goals = ""
    else:
        due = opens(n + 1)
        eyebrow, head = f"{name}, you’re on Challenge {n}" if name else f"Challenge {n}", e(names.get(n, f"Challenge {n}"))
        if n in posted:
            when = '<p class="due"><b>Posted</b><span>' + (f"Lesson {n+1} opens {nice(due)}" if n < 12 and due > today else "") + "</span></p>"
        else:
            when = f'<p class="due"><b>Due {nice(due)}</b><span data-day="{due}" data-kind="due"></span></p>'
        items = list(m.get("goals", [])) + [{"label": "Posted in Challenges", "state": "Done" if n in posted else "Not yet", "ok": n in posted}]
        out, k = "", 0
        for g in items:
            out += goal(g, COLORS[k % len(COLORS)])
            k += 1
        goals = f'<ul class="goals">{out}</ul>'

    # The side: next move, check-in, draft, the twelve challenges.
    side = ""
    if not newest:
        side += f'<section><h3>Until then</h3><p class="move"><a href="{PORTAL}welcome" target="_blank" rel="noopener">Open Start Here</a></p></section>'
    nxt = m.get("next") or {}
    if nxt.get("move"):
        side += f'<section><h3>Next move</h3><p class="move">{e(str(nxt["move"]))}</p><p class="soft">{e(str(nxt.get("when", "")))}</p></section>'
    if m.get("checkin"):
        side += f'<section><h3>Next check-in</h3><p>{e(str(m["checkin"]))}</p></section>'
    if m.get("draft") and n not in posted:
        side += (f'<section><h3>Your draft</h3><details><summary>Read it</summary><div class="draft" id="draft">{escape(str(m["draft"]).strip())}</div></details>'
                 f'<p class="acts"><button id="copy">Copy the draft</button><a href="{PORTAL}missions" target="_blank" rel="noopener">Open Challenges</a></p></section>')
    steps = ""
    for i in range(1, 13):
        kind = "posted" if i in posted else "now" if i == n and newest else "open" if i <= newest else ""
        say = {"posted": "posted", "now": "you’re here", "open": "open", "": f"opens {nice(opens(i))}"}[kind]
        steps += f'<li class="{kind}" aria-label="Challenge {i}, {say}"><i></i>{i}</li>'
    coming = f"Lesson {newest+1} opens {nice(opens(newest+1))}." if newest < 12 else "Every lesson is open."
    count = f"{len(posted)} of 12 posted. " if newest else ""
    side += f'<section><h3>Your 12 challenges</h3><ol class="path">{steps}</ol><p class="soft">{count}{coming}</p></section>'

    page = open(os.path.join(HERE, "progress-template.html"), encoding="utf-8").read()
    for key, val in {"TITLE": title, "STAMP": stamp, "EYEBROW": eyebrow, "HEAD": head, "WHEN": when, "GOALS": goals, "SIDE": side}.items():
        page = page.replace("{{" + key + "}}", val)
    path = os.path.abspath("progress.html")
    with open(path, "w", encoding="utf-8") as f:
        f.write(page)
    print(f"PAGE: {path}\nTITLE: {title}")


main()
