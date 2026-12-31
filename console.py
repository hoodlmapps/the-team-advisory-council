# Copyright (c) 2026 Bryan C. Hood
# SPDX-License-Identifier: MIT
"""
Team Console -- a single window for the whole Team.

Double-click "Team Console.bat" (Team Console.command on a Mac). A console opens in your browser at
http://127.0.0.1:8777. Type, press Enter, and every selected AI goes to work.

The console runs only on this computer (it listens on 127.0.0.1, not your network)
and every request must carry a secret token created each time it starts,
so other websites can't drive it.
"""

import concurrent.futures
import re
import datetime
import http.server
import json
import os
import secrets
import sys
import threading
import time
import urllib.parse
import uuid
import webbrowser

import team as T  # the engine: API calls, costs, ledger, brief writer
import extract as X  # turns attached files (PDF, Office, photos) into text

HERE = os.path.dirname(os.path.abspath(__file__))
TOKEN = secrets.token_urlsafe(24)
JOBS = {}
LOCK = threading.Lock()
SAFE = re.compile(r"[^A-Za-z0-9 _&()-]+")


# ----------------------------------------------------------------- projects and knowledge

def projects_root(config):
    return T.path_in_workspace(config, "projects")


def clean_project(name):
    name = SAFE.sub("", (name or "").strip())[:60].strip()
    return name or "General"


def project_dir(config, name):
    return os.path.join(projects_root(config), clean_project(name))


def ensure_projects(config):
    root = projects_root(config)
    os.makedirs(root, exist_ok=True)
    for p in config.get("starter_projects", ["General"]):
        d = os.path.join(root, clean_project(p))
        if not os.path.isdir(d):
            os.makedirs(os.path.join(d, "Briefs"), exist_ok=True)
            with open(os.path.join(d, "instructions.md"), "w", encoding="utf-8") as f:
                f.write(f"# {p}\n\nStanding instructions and background for this project. "
                        "Everything here is sent to every AI on every question in this project.\n")


def read_text(path, limit=20000):
    if not os.path.exists(path):
        return ""
    with open(path, encoding="utf-8") as f:
        return f.read()[:limit].strip()


def knowledge(config):
    t = re.sub(r"<!--.*?-->", "", read_text(T.path_in_workspace(config, "knowledge")), flags=re.S)
    lines = [l for l in t.splitlines() if l.strip() not in ("-", "- Name:", "- Location:", "- Background:")]
    t = "\n".join(lines).strip()
    # Ignore a file that is still only the empty template headings
    return t if re.sub(r"[#\s]|About me|Basics|How I want answers|Current priorities|Things the team should always keep in mind", "", t) else ""


def project_memory(config, project):
    """The consolidated assessments from the most recent briefs in this project."""
    n = config.get("project_memory_briefs", 2)
    d = os.path.join(project_dir(config, project), "Briefs")
    if n <= 0 or not os.path.isdir(d):
        return ""
    out = []
    for name in sorted((x for x in os.listdir(d) if x.endswith(".md")), reverse=True)[:n]:
        t = read_text(os.path.join(d, name), 200000)
        a = t.find("## Consolidated assessment")
        b = t.find("## Independent answers")
        if a >= 0:
            q = t[t.find("## Question"):a] if "## Question" in t else ""
            out.append(f"--- {name} ---\n{q.strip()[:1500]}\n{t[a:b if b > a else None].strip()[:3500]}")
    return "\n\n".join(reversed(out))


def system_for(config, member, project):
    """Base advisor instructions + member role + knowledge base + project instructions."""
    parts = [config["team_instructions"]]
    role = config["team"][member].get("role")
    if role:
        parts.append(f"Your emphasis on this team: {role} Still answer the whole question.")
    kb = knowledge(config)
    if kb:
        parts.append("ABOUT THE USER (background they have chosen to share with the team):\n" + kb)
    pi = read_text(os.path.join(project_dir(config, project), "instructions.md"))
    if pi:
        parts.append(f"PROJECT: {clean_project(project)}\n{pi}")
    return "\n\n".join(parts)


# ----------------------------------------------------------------- planning

def unblind(text, names):
    """Swap the judge's letter labels back to real names. names: {"A": "ChatGPT", ...}.
    Covers "Advisor A", "Advisors A and B", "A's", runs like "A and C" or "B, C",
    "(B)", and B..Z used as a sentence subject ("C conceded"). A lone "A" is left
    alone outside those patterns, since it is also an English word; the key at the
    top covers anything missed."""
    lab = "(?:" + "|".join(sorted(names)) + ")"
    sep = r"(?:, and |, | and | or | & |/)"
    def run(m):
        n = [names[x] for x in re.findall(r"\b" + lab + r"\b", m.group(0))]
        return n[0] if len(n) == 1 else ", ".join(n[:-1]) + " and " + n[-1]
    text = re.sub(rf"\b[Aa]dvisors? {lab}(?:{sep}{lab})*\b", run, text)
    text = re.sub(rf"\b{lab}(?:{sep}{lab})+\b", run, text)
    text = re.sub(rf"\b({lab})'s\b", lambda m: names[m.group(1)] + "'s", text)
    text = re.sub(rf"\(({lab})\)", lambda m: "(" + names[m.group(1)] + ")", text)
    # a bare letter as the subject of a sentence or clause: "C conceded", "because A never saw"
    pos = r"(?:^|(?<=[.;:!?] )|(?<=\n)|(?<=\n- )|(?<=Even )|(?<=even )|(?<=because )|(?<=but )|(?<=while )|(?<=what )|(?<=and )|(?<=as )|(?<=that ))"
    strong = ("says|said|argues|argued|conceded|concedes|notes|noted|wants|proposes|proposed|reports|reported|"
              "flags|flagged|asserts|asserted|claims|claimed|agrees|agreed|disagrees|recommends|recommended|"
              "asks|asked|states|stated|initially|originally|explicitly|appropriately|never|drafted|lists|treats|"
              "offers|ends|starts|started|moved|uses|puts|makes|found|finds|missed|misses|gets|got|calls|called")
    text = re.sub(rf"{pos}({lab})(?= (?:{strong})\b)", lambda m: names[m.group(1)], text, flags=re.M)
    others = "|".join(x for x in sorted(names) if x != "A")
    if others:
        text = re.sub(rf"{pos}({others})(?= (?:is|was|has|had|also|then)\b)", lambda m: names[m.group(1)], text, flags=re.M)
        text = re.sub(rf"{pos}({others}), (?=\")", lambda m: names[m.group(1)] + ", ", text, flags=re.M)
    key = ", ".join(f"{k} = {v}" for k, v in sorted(names.items()))
    return f"*Advisor key: {key}. Names are restored below; the judge saw only letters.*\n\n" + text


def second_prepare(config, body):
    """Rebuild a finished brief's question, files and verdict so the advisors who sat out can weigh in."""
    proj = clean_project(body.get("project"))
    name = os.path.basename(str(body.get("brief") or ""))
    path = os.path.join(project_dir(config, proj), "Briefs", name)
    if not name.endswith(".md") or not os.path.exists(path):
        return 404, {"error": "That brief isn't on file anymore."}
    with open(path, encoding="utf-8") as f:
        text = f.read()
    def section(start, stops):
        m = re.search(start, text, re.M)
        if not m:
            return ""
        rest = text[m.end():]
        ends = [x.start() for s in stops for x in [re.search(s, rest, re.M)] if x]
        return rest[:min(ends)] if ends else rest
    q = section(r"^## Question\s*$", [r"^## Consolidated assessment", r"^## Independent answers"]).strip()
    verdict = section(r"^## Consolidated assessment.*$", [r"^## Independent answers"]).strip()
    names = "|".join(re.escape(n) for n in config["team"])
    answered = sorted(set(re.findall(rf"^### ({names})  \(", text, re.M)))
    # Peel off anything the console added around what the user typed: earlier context, memory, attachments
    if "===== NEW QUESTION =====" in q:
        q = q.split("===== NEW QUESTION =====", 1)[1].strip()
    parts = re.split(r"\n*===== ATTACHED FILE: (.*?) =====\n", "\n" + q)
    typed = parts[0].strip()
    files = [{"name": parts[i], "text": parts[i + 1].rstrip()} for i in range(1, len(parts) - 1, 2)]
    return 200, {"question": typed, "attachments": files, "verdict": verdict, "answered": answered,
                 "had_verdict": bool(verdict)}


def plan(config, body):
    team = config["team"]
    mode = body.get("mode") or config["default_mode"]
    if mode not in config["modes"]:
        raise ValueError(f"Unknown mode {mode}")
    members = body.get("members") or config["modes"][mode]["members"]
    members = [m for m in members if m in team]
    rebuttal = body.get("rebuttal")
    if rebuttal is None:
        rebuttal = config["modes"][mode]["rebuttal"]
    question = (body.get("question") or "").strip()
    if not question:
        raise ValueError("Type a question first.")
    attachments = [a for a in (body.get("attachments") or []) if isinstance(a, dict)]
    base_question = question                       # only what the user typed
    for a in attachments:
        question += f"\n\n===== ATTACHED FILE: {str(a.get('name'))[:120]} =====\n{str(a.get('text'))}"
    second = bool(body.get("second_opinion"))
    rounds = int(config["modes"][mode].get("rounds", 1)) if rebuttal else 0
    open_debate = bool(body.get("open_debate")) and rounds > 1
    share_all = (bool(body.get("share_attachments")) and (bool(attachments) or second)) or open_debate
    project = clean_project(body.get("project"))
    context = (body.get("context") or "").strip()
    if body.get("use_memory", False) and not context:
        mem = project_memory(config, project)
        if mem:
            question = ("EARLIER TEAM CONCLUSIONS IN THIS PROJECT (for reference only):\n"
                        f"{mem}\n\n===== NEW QUESTION =====\n{question}")
    if context:
        question = ("CONTEXT FROM AN EARLIER TEAM BRIEF (for reference; the new question follows):\n"
                    f"{context}\n\n===== NEW QUESTION =====\n{question}")
    if share_all:      # the user vouched for these files (and any earlier verdict): members that can read files get it all too
        base_question = question

    skipped = [f"{m} ({T.missing_reason(team[m])})" for m in members if not T.has_key(team[m])]
    members = [m for m in members if T.has_key(team[m])]
    # Members that can read files never see attachments or other AIs' text (prompt-injection risk).
    restricted = [m for m in members if not T.isolated(team[m])]
    if open_debate and restricted:
        skipped.append(f"note: {', '.join(restricted)} joined the debate at your request")
        restricted = []
    elif share_all and restricted:
        skipped.append(f"note: {'files and earlier verdict' if second else 'attachments'} shared with {', '.join(restricted)} at your request")
    if attachments and not share_all:
        for m in restricted:
            skipped.append(f"{m} (sat out: attachments go only to members that can't read files)")
        members = [m for m in members if m not in restricted]
        restricted = []
    if not members and attachments and not share_all and any("sat out: attachments" in s for s in skipped):
        raise ValueError("None of the selected AIs can take files unless you tick the box to share them with "
                         "ChatGPT and Grok. Otherwise, attachments go to Claude, Gemini and the Researcher.")
    if not members:
        raise ValueError("None of the selected AIs is set up yet. Run Check Team.")

    judge_req = body.get("judge") or config.get("default_judge", "Claude")
    # Don't advance the rotation just for an estimate
    if judge_req.lower() == "rotate":
        order = [j for j in config["judge_rotation"] if j in team and T.has_key(team[j])]
        state = os.path.join(HERE, ".judge_rotation")
        last = open(state).read().strip() if os.path.exists(state) else ""
        judge = (order[(order.index(last) + 1) % len(order)] if last in order else order[0]) if order else None
    else:
        judge = {k.lower(): k for k in team}.get(judge_req.lower())

    def usable(name):                    # switched on, set up, and unable to read files
        c = team.get(name)
        return bool(c and T.has_key(c) and T.isolated(c))

    if judge_req.lower() != "rotate" and not judge:
        skipped.append(f"judge {judge_req} isn't in the settings file")
    if (judge and not usable(judge)) or (not judge and judge_req.lower() != "rotate"):
        # Automatic fallback stays limited to Claude and Gemini. Another text-only advisor
        # judges only when the user picks it, because the judge sees every answer.
        fb = next((j for j in ("Claude", "Gemini") if j != judge and usable(j)), None)
        if judge:
            why = ("can read files, so it can't judge" if T.has_key(team[judge]) else "isn't available")
            skipped.append(f"judge {judge} {why}; " + (
                f"{fb} will judge instead and will see all the answers" if fb else
                "no judge available. Set up Claude or Gemini, or choose another text-only advisor as judge"))
        elif fb:
            skipped.append(f"{fb} will judge instead and will see all the answers")
        judge = fb
    if len(members) < 2 and not second:      # a second opinion is judged against the earlier verdict, so one answer is enough
        judge = None

    sys_len = max(len(system_for(config, m, project)) for m in members) - len(config["team_instructions"])
    est, lines = T.estimate(config, "x" * sys_len + question, members, judge, rebuttal)
    if rounds > 1:                       # each extra debate round costs about what one rebuttal round does
        extra = [(m, f"debate rounds 2-{rounds}", c * (rounds - 1)) for m, s, c in lines if s == "rebuttal"]
        lines += extra
        est += sum(c for _, _, c in extra)
    spent = T.month_to_date(config)
    lim = config["spending_limits"]
    block = None
    if est > lim["per_brief_usd"]:
        block = f"Estimate ~{T.money(est)} is over your per-brief limit of {T.money(lim['per_brief_usd'])}."
    elif spent + est > lim["monthly_usd"]:
        block = f"This would push the month past your {T.money(lim['monthly_usd'])} limit."
    return {
        "project": project, "mode": mode, "members": members, "judge": judge, "judge_req": judge_req,
        "rebuttal": bool(rebuttal), "question": question, "base_question": base_question, "second_opinion": second, "rounds": rounds,
        "restricted": restricted, "skipped": skipped,
        "estimate": est, "lines": [{"member": m, "stage": s, "cost": c} for m, s, c in lines],
        "spent": spent, "monthly_limit": lim["monthly_usd"], "blocked": block,
        "auto_ok": est <= config.get("auto_approve_under_usd", 0),
    }


# ----------------------------------------------------------------- running

def update(job_id, **kw):
    with LOCK:
        JOBS[job_id].update(kw)


def run_stage(config, job_id, jobs, stage, key=None):
    team = config["team"]
    timeout = config.get("timeout_seconds", 400)
    done, errors = {}, {}
    with concurrent.futures.ThreadPoolExecutor(max_workers=max(1, len(jobs))) as pool:
        futs = {pool.submit(T.ask, m, team[m], s, p, timeout, stage): m for m, (s, p) in jobs.items()}
        for fut in concurrent.futures.as_completed(futs):
            m = futs[fut]
            try:
                r = fut.result()
                done[m] = r
                with LOCK:
                    JOBS[job_id][stage + "s"][key(m) if key else m] = {"text": r.text, "cost": r.cost, "exact": r.exact,
                                                    "plan": r.billing == "subscription"}
            except Exception as e:
                errors[m] = str(e)
                with LOCK:
                    JOBS[job_id]["errors"][f"{key(m) if key else m} ({stage})"] = str(e)[:400]
    return done, errors


def execute(config, job_id, p):
    team = config["team"]
    question, members, judge, rebuttal, mode = p["question"], p["members"], p["judge"], p["rebuttal"], p["mode"]
    if p["judge_req"].lower() == "rotate" and judge:
        with open(os.path.join(HERE, ".judge_rotation"), "w") as f:
            f.write(judge)
    results, errors = [], {}
    try:
        update(job_id, status="Round 1: independent answers")
        restricted = set(p.get("restricted", []))
        answers, e = run_stage(config, job_id, {
            m: (system_for(config, m, p["project"]), p["base_question"] if m in restricted else question)
            for m in members}, "answer")
        errors.update(e)
        answered = [m for m in members if m in answers]
        results += [answers[m] for m in answered]

        rebuttals, history = {}, {}          # history: member -> [round-2 text, round-3 text, ...]
        rounds = p.get("rounds", 1 if rebuttal else 0)
        debaters = [x for x in answered if x not in restricted]
        for m in (answered if rounds else []):
            if m in restricted:
                note = "sat out: rebuttals contain other AIs' text, which only members that can't read files receive"
                errors[f"{m} (rebuttal)"] = note
                with LOCK:
                    JOBS[job_id]["errors"][f"{m} (rebuttal)"] = note
        latest = {m: answers[m].text for m in answered}
        # Letters are assigned once, before any rebuttal, so advisors answer "Advisor B" rather
        # than a company name and the judge's packet stays blind.
        import random
        order = answered[:]
        random.shuffle(order)
        blind = config.get("blind_judge", True)
        label = {m: (f"Advisor {chr(65 + i)}" if blind else m) for i, m in enumerate(order)}
        letters = {label[m].split()[-1]: m for m in order} if blind else {}
        for rnd in range(2, rounds + 2):
            if len(debaters) < 2 or not (rebuttal and len(answered) >= 2):
                break
            update(job_id, status=f"Round {rnd}: {'rebuttals' if rounds == 1 else 'debate'}")
            jobs = {}
            for m in debaters:
                others = "".join(f"===== {label[o].upper()}'S {'ANSWER' if rnd == 2 else 'LATEST POSITION'} =====\n{latest[o]}\n\n"
                                 for o in order if o != m)
                if blind:
                    others = (f"You are {label[m]}. The other advisors are identified only by letter; "
                              "refer to them that way.\n\n") + others
                instr = config["rebuttal_instructions"] if rounds == 1 else config.get("debate_instructions", config["rebuttal_instructions"])
                jobs[m] = (instr, f"ORIGINAL QUESTION:\n{question}\n\n===== YOUR LATEST POSITION =====\n{latest[m]}\n\n{others}"
                                  + (f"This is debate round {rnd - 1} of at most {rounds}." if rounds > 1 else ""))
            stage = "rebuttal"
            done, e = run_stage(config, job_id, jobs, stage, key=(lambda m, r=rnd: m if r == 2 else f"{m} · round {r}"))
            errors.update({(f"{k} (rebuttal)" if rnd == 2 else f"{k} (round {rnd})"): v for k, v in e.items()})
            for m, r in done.items():
                history.setdefault(m, []).append(r)
                latest[m] = r.text
                results.append(r)
            debaters = [m for m in debaters if m in done]
            if rounds > 1 and done and all(re.search(r"POSITION:\s*HELD", r.text, re.I) for r in done.values()):
                update(job_id, status=f"Debate settled after round {rnd}: every advisor held its position")
                break
        for m, rs in history.items():           # one entry per advisor for the brief and the judge
            if len(rs) == 1:
                rebuttals[m] = rs[0]
            else:
                import copy
                merged = copy.copy(rs[0])
                merged.text = "\n\n".join(f"**Debate round {i}**\n\n{r.text}" for i, r in enumerate(rs, 1))
                rebuttals[m] = merged

        verdict = None
        if judge and (len(answered) >= 2 or (p.get("second_opinion") and answered)):
            update(job_id, status=f"Adjudication by {judge}")
            packet = f"ORIGINAL QUESTION:\n{question}\n\n"
            missing = [m for m in members if m not in answers] + [s.split(" (")[0] for s in p["skipped"]
                                                                     if not s.startswith(("adjudicator", "note:"))]
            if missing:
                packet += f"ADVISORS WHO DID NOT ANSWER: {len(missing)} (their absence is not agreement)\n\n"
            packet += "".join(f"===== INDEPENDENT ANSWER FROM {label[m].upper()} =====\n{answers[m].text}\n\n" for m in order)
            packet += "".join(f"===== {'DEBATE TURNS' if len(history.get(m, [])) > 1 else 'REBUTTAL'} FROM {label[m].upper()} =====\n{rebuttals[m].text}\n\n"
                              for m in order if m in rebuttals)
            if p.get("rounds", 0) > 1:
                packet += ("This was a structured debate. In your assessment, say where the advisors converged, where they still "
                           "disagree, and who made the stronger case on each disputed point and why.\n\n")
            system = config["adjudicator_instructions"]
            kb = knowledge(config)
            if kb:
                system += "\n\nABOUT THE USER:\n" + kb
            pi = read_text(os.path.join(project_dir(config, p["project"]), "instructions.md"))
            if pi:
                system += f"\n\nPROJECT: {p['project']}\n{pi}"
            if judge in answered:
                system += (" You may also be one of the advisors; give no answer extra weight for sounding "
                           "like your own.")
            done, e = run_stage(config, job_id, {judge: (system, packet)}, "verdict")
            errors.update({f"{k} (adjudication)": v for k, v in e.items()})
            verdict = done.get(judge)
            if verdict and blind:                      # put the real names back for the user
                verdict.text = unblind(verdict.text, {label[m].split()[-1]: m for m in order})
                with LOCK:
                    if judge in JOBS[job_id]["verdicts"]:
                        JOBS[job_id]["verdicts"][judge]["text"] = verdict.text
            if verdict:
                results.append(verdict)

        if letters:                                    # the brief shows real names in rebuttals too
            for rs in history.values():
                for r in rs:
                    r.text = unblind(r.text, letters).split("\n\n", 1)[-1]
            for m, r in rebuttals.items():
                if r not in history.get(m, []):
                    r.text = unblind(r.text, letters).split("\n\n", 1)[-1]

        if not results:
            update(job_id, status="Failed: no answers came back", finished=True)
            return

        now = datetime.datetime.now()
        name = f"{now:%Y-%m-%d_%H%M}_{mode}_{T.slugify(p.get('display_question') or question)}.md"
        brief = T.build_brief(config, question, mode, members, judge, rebuttal, answers, rebuttals,
                              verdict, errors, p["skipped"], results)
        out = os.path.join(project_dir(config, p["project"]), "Briefs")
        os.makedirs(out, exist_ok=True)
        path = os.path.join(out, name)
        with open(path, "w", encoding="utf-8") as f:
            f.write(brief)
        T.write_ledger(config, results, f"{p['project']}/{name}", mode, {m: T.model_label(team[m]) for m in team})
        total = sum(r.cost for r in results)
        update(job_id, status="Done", finished=True, cost=total, brief=name, path=path,
               month=T.month_to_date(config))
    except Exception as e:
        update(job_id, status=f"Failed: {e}", finished=True)


# ----------------------------------------------------------------- phone access (Tailscale Serve + PIN)
#
# The console only ever listens on 127.0.0.1. "tailscale serve" forwards HTTPS requests from
# the owner's own Tailscale devices to it, adding a Tailscale-User-Login header (Tailscale strips any
# copy a client tries to send). Those requests must also unlock with a PIN.

import hashlib
import hmac

PIN_PATH = os.path.join(HERE, ".phone_pin.json")
SESSIONS_PATH = os.path.join(HERE, ".phone_sessions.json")
SESSION_DAYS = 30
LOCKOUT_PATH = os.path.join(HERE, ".phone_lockout.json")
MAX_BODY = 25 * 1024 * 1024      # attachments are capped at 2 MB each in the page; this is a hard ceiling


def fails():
    return load_json(LOCKOUT_PATH, {"count": 0, "until": 0.0})


def save_fails(f):
    with open(LOCKOUT_PATH, "w", encoding="utf-8") as fh:
        json.dump(f, fh)


def load_json(path, default):
    try:
        with open(path, encoding="utf-8") as f:
            return json.load(f)
    except (OSError, ValueError):
        return default


def pin_hash(pin, salt):
    return hashlib.pbkdf2_hmac("sha256", pin.encode("utf-8"), bytes.fromhex(salt), 200_000).hex()


def set_pin():
    import getpass
    print("\nSet the PIN your phone will use to unlock THE TEAM (6 or more digits).")
    while True:
        p1 = getpass.getpass("New PIN (hidden as you type): ").strip()
        if len(p1) < 6 or not p1.isdigit():
            print("Use at least 6 digits.")
            continue
        if getpass.getpass("Type it again: ").strip() != p1:
            print("They didn't match. Try again.")
            continue
        break
    salt = secrets.token_hex(16)
    with open(PIN_PATH, "w", encoding="utf-8") as f:
        json.dump({"salt": salt, "hash": pin_hash(p1, salt)}, f)
    try:
        os.remove(SESSIONS_PATH)          # a new PIN signs out every phone
    except OSError:
        pass
    try:                                  # setting a PIN is how the owner opts in to phone access
        with open(T.CONFIG_PATH, encoding="utf-8") as f:
            raw = json.load(f)
        if not raw.get("phone_access"):
            raw["phone_access"] = True
            tmp = T.CONFIG_PATH + ".tmp"
            with open(tmp, "w", encoding="utf-8") as f:
                json.dump(raw, f, indent=2)
            os.replace(tmp, T.CONFIG_PATH)
            print("Phone access is now switched on in team_config.json.")
    except (OSError, ValueError) as e:
        print(f"Couldn't switch phone access on in team_config.json ({e}). Set \"phone_access\": true there.")
    print("PIN saved. Any phone that was signed in will need the new PIN.\n")


def check_pin(pin):
    rec = load_json(PIN_PATH, None)
    if not rec:
        return False
    return hmac.compare_digest(pin_hash(pin, rec["salt"]), rec["hash"])


def new_session():
    sid = secrets.token_urlsafe(32)
    with LOCK:
        sess = load_json(SESSIONS_PATH, {})
        now = time.time()
        sess = {k: v for k, v in sess.items() if v > now}
        sess[hashlib.sha256(sid.encode()).hexdigest()] = now + SESSION_DAYS * 86400
        with open(SESSIONS_PATH, "w", encoding="utf-8") as f:
            json.dump(sess, f)
    return sid


def valid_session(sid):
    if not sid:
        return False
    exp = load_json(SESSIONS_PATH, {}).get(hashlib.sha256(sid.encode()).hexdigest())
    return bool(exp and exp > time.time())


PIN_PAGE = """<!DOCTYPE html><html><head><meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1"><title>THE TEAM</title>
<link rel="manifest" href="/manifest.json"><meta name="theme-color" content="#14171c">
<style>body{margin:0;min-height:100vh;display:flex;align-items:center;justify-content:center;background:#14171c;
color:#e6e9ee;font:17px system-ui,sans-serif}form{width:min(320px,86vw);text-align:center}
h1{color:#e0bd75;letter-spacing:.1em;font-size:22px}input{width:100%;box-sizing:border-box;font-size:28px;
text-align:center;letter-spacing:.3em;padding:12px;border-radius:10px;border:1px solid #2e3540;background:#0f1216;
color:#e6e9ee}button{margin-top:14px;width:100%;padding:13px;font-size:17px;border:0;border-radius:10px;
background:#c9a45c;color:#1a1408;font-weight:600}p{color:#e06c6c;min-height:1.4em}</style></head>
<body><form method="post" action="/login"><h1>THE TEAM</h1>
<input name="pin" type="password" inputmode="numeric" autocomplete="current-password" autofocus placeholder="PIN">
<button>Unlock</button><p>__MSG__</p></form></body></html>"""

MANIFEST = {
    "name": "THE TEAM", "short_name": "THE TEAM", "start_url": "/", "scope": "/",
    "display": "standalone", "background_color": "#14171c", "theme_color": "#14171c",
    "icons": [{"src": "/icon-192.png", "sizes": "192x192", "type": "image/png"},
              {"src": "/icon-512.png", "sizes": "512x512", "type": "image/png", "purpose": "any maskable"}],
}

SERVICE_WORKER = "self.addEventListener('fetch', () => {});\n"


# ----------------------------------------------------------------- web server

class Handler(http.server.BaseHTTPRequestHandler):
    def log_message(self, *a):
        pass

    def send(self, code, body, ctype="application/json"):
        data = body if isinstance(body, bytes) else (json.dumps(body) if ctype == "application/json" else body).encode("utf-8")
        self.send_response(code)
        self.send_header("Content-Type", ctype if ctype.startswith("image/") else ctype + "; charset=utf-8")
        self.send_header("Content-Length", str(len(data)))
        self.send_header("Cache-Control", "no-store")
        self.send_header("Content-Security-Policy",
                         "default-src 'self'; script-src 'self' 'unsafe-inline'; "
                         "style-src 'self' 'unsafe-inline'; img-src 'self' data:; connect-src 'self'; "
                         "frame-ancestors 'none'; form-action 'self'; base-uri 'none'")
        self.send_header("X-Content-Type-Options", "nosniff")
        self.send_header("Referrer-Policy", "no-referrer")
        self.end_headers()
        self.wfile.write(data)

    def origin(self):
        """'local' (this PC), 'phone' (via Tailscale Serve), or None (refuse)."""
        host = (self.headers.get("Host") or "").split(":")[0].lower()
        if host in ("127.0.0.1", "localhost"):
            return "local"
        login = (self.headers.get("Tailscale-User-Login") or "").strip().lower()
        if host.endswith(".ts.net") and login:
            rec = load_json(PIN_PATH, {})
            if T.load_config().get("phone_access", False) and rec:
                allowed = rec.get("login")
                if allowed and not hmac.compare_digest(allowed, login):
                    return None                        # someone else's Tailscale identity
                return "phone"
        return None

    def cookie(self, name):
        for part in (self.headers.get("Cookie") or "").split(";"):
            k, _, v = part.strip().partition("=")
            if k == name:
                return v
        return None

    def unlocked(self, origin):
        return origin == "local" or (origin == "phone" and valid_session(self.cookie("team_session")))

    def authorized(self):
        o = self.origin()
        return bool(o) and self.unlocked(o) and hmac.compare_digest(self.headers.get("X-Team-Token") or "", TOKEN)

    def send_file(self, name, ctype):
        p = os.path.join(HERE, "static", name)
        if not os.path.exists(p):
            return self.send(404, {"error": "not found"})
        with open(p, "rb") as f:
            return self.send(200, f.read(), ctype)

    def do_GET(self):
        u = urllib.parse.urlparse(self.path)
        origin = self.origin()
        if not origin:
            return self.send(403, {"error": "forbidden"})
        if u.path == "/manifest.json":
            return self.send(200, json.dumps(MANIFEST), "application/manifest+json")
        if u.path == "/sw.js":
            return self.send(200, SERVICE_WORKER, "text/javascript")
        if u.path in ("/icon-192.png", "/icon-512.png"):
            return self.send_file(u.path[1:], "image/png")
        if u.path in ("/marked.min.js", "/purify.min.js"):     # local copies, no CDN
            return self.send_file(u.path[1:], "text/javascript")
        if u.path == "/about":                                  # the plain-English guide to the console
            if not self.unlocked(origin):
                return self.send(200, PIN_PAGE.replace("__MSG__", ""), "text/html")
            return self.send_file("about.html", "text/html; charset=utf-8")
        if u.path == "/":
            if not self.unlocked(origin):
                return self.send(200, PIN_PAGE.replace("__MSG__", ""), "text/html")
            with open(os.path.join(HERE, "console.html"), encoding="utf-8") as f:
                return self.send(200, f.read().replace("__TOKEN__", TOKEN), "text/html")
        if not self.authorized():
            return self.send(403, {"error": "forbidden"})
        config = T.load_config()
        if u.path == "/api/config":
            team = config["team"]
            return self.send(200, {
                "user": config.get("user", {"name": "", "initials": ""}),
                "members": [{"name": m, "model": T.model_label(c), "has_key": T.has_key(c),
                             "missing": T.missing_reason(c), "plan": T.on_plan(c),
                             "isolated": T.isolated(c)} for m, c in team.items()],
                "modes": config["modes"], "default_mode": config["default_mode"],
                "default_judge": config["default_judge"], "spent": T.month_to_date(config),
                "limits": config["spending_limits"],
                "auto_approve_under_usd": config.get("auto_approve_under_usd", 0),
                "projects": sorted(os.listdir(projects_root(config))),
                "has_knowledge": bool(knowledge(config)),
                "knowledge_path": T.path_in_workspace(config, "knowledge")})
        if u.path.startswith("/api/job/"):
            with LOCK:
                job = JOBS.get(u.path.rsplit("/", 1)[-1])
                return self.send(200, dict(job) if job else {"error": "no such job"})
        q = urllib.parse.parse_qs(u.query)
        proj = clean_project(q.get("project", ["General"])[0])
        if u.path == "/api/project":
            path = os.path.join(project_dir(config, proj), "instructions.md")
            return self.send(200, {"name": proj, "instructions": read_text(path, 100000), "path": path})
        if u.path == "/api/briefs":
            d = os.path.join(project_dir(config, proj), "Briefs")
            names = sorted((n for n in os.listdir(d) if n.endswith(".md")), reverse=True) if os.path.isdir(d) else []
            return self.send(200, {"briefs": names[:200]})
        if u.path == "/api/brief":
            name = os.path.basename(q.get("name", [""])[0])
            path = os.path.join(project_dir(config, proj), "Briefs", name)
            if not name.endswith(".md") or not os.path.exists(path):
                return self.send(404, {"error": "not found"})
            with open(path, encoding="utf-8") as f:
                return self.send(200, {"name": name, "text": f.read()})
        return self.send(404, {"error": "not found"})

    def do_POST(self):
        if urllib.parse.urlparse(self.path).path == "/login":
            return self.login()
        if not self.authorized():
            return self.send(403, {"error": "forbidden"})
        length = int(self.headers.get("Content-Length", 0) or 0)
        if length > MAX_BODY:
            return self.send(413, {"error": "That's too large to send in one go (25 MB limit)."})
        try:
            body = json.loads(self.rfile.read(length) or b"{}")
        except ValueError:
            return self.send(400, {"error": "bad request"})
        config = T.load_config()
        u = urllib.parse.urlparse(self.path).path
        if u == "/api/project":
            d = project_dir(config, body.get("name"))
            os.makedirs(os.path.join(d, "Briefs"), exist_ok=True)
            path = os.path.join(d, "instructions.md")
            if "instructions" in body:
                with open(path, "w", encoding="utf-8") as f:
                    f.write(body["instructions"])
            elif not os.path.exists(path):
                with open(path, "w", encoding="utf-8") as f:
                    f.write(f"# {clean_project(body.get('name'))}\n\n")
            return self.send(200, {"ok": True, "name": os.path.basename(d)})
        if u == "/api/user":                 # first-run setup: the owner's name, used in prompts and on screen
            name = re.sub(r"[^\w .'-]", "", str(body.get("name") or "")).strip()[:60]
            if not name:
                return self.send(400, {"error": "Enter a name."})
            with open(T.CONFIG_PATH, encoding="utf-8") as f:
                raw = json.load(f)
            raw["user"] = {"name": name, "initials": "".join(w[0] for w in name.split()[:2]).upper()}
            tmp = T.CONFIG_PATH + ".tmp"
            with open(tmp, "w", encoding="utf-8") as f:
                json.dump(raw, f, indent=2, ensure_ascii=False)
            os.replace(tmp, T.CONFIG_PATH)
            return self.send(200, {"ok": True, "user": raw["user"]})
        if u == "/api/second_prepare":
            return self.send(*second_prepare(config, body))
        if u == "/api/extract":
            import base64, binascii
            name = os.path.basename(str(body.get("name") or "file"))[:160]
            try:
                data = base64.b64decode(body.get("data") or "", validate=True)
            except (binascii.Error, ValueError):
                return self.send(400, {"error": "The file didn't arrive intact. Try attaching it again."})
            if len(data) > 15 * 1024 * 1024:
                return self.send(413, {"error": f"{name} is over 15 MB. Trim it or split it."})
            try:
                return self.send(200, dict(X.extract(T, config, name, data), name=name))
            except X.ExtractError as e:
                return self.send(422, {"error": f"Couldn't attach {name}: {e}"})
            except Exception as e:                  # never let a strange file take the server down
                return self.send(422, {"error": f"Couldn't attach {name}: unexpected {type(e).__name__}."})
        try:
            p = plan(config, body)
        except ValueError as e:
            return self.send(400, {"error": str(e)})
        if u == "/api/estimate":
            return self.send(200, p)
        if u == "/api/run":
            if p["blocked"]:
                return self.send(400, {"error": p["blocked"]})
            if not (p["auto_ok"] or body.get("confirmed")):
                return self.send(409, {"error": "needs confirmation", "plan": p})
            p["display_question"] = (body.get("question") or "")[:200]
            job_id = uuid.uuid4().hex[:12]
            with LOCK:
                JOBS[job_id] = {"id": job_id, "status": "Starting", "finished": False, "plan": p,
                                "answers": {}, "rebuttals": {}, "verdicts": {}, "errors": {},
                                "started": time.time()}
            threading.Thread(target=execute, args=(config, job_id, p), daemon=True).start()
            return self.send(200, {"job": job_id, "plan": p})
        return self.send(404, {"error": "not found"})


def open_console(url):
    """Open the console in its own app-style window (Edge or Chrome --app), else the default browser."""
    if os.name == "nt" and T.load_config().get("app_window", True):
        pf = [os.environ.get(v, "") for v in ("PROGRAMFILES(X86)", "PROGRAMFILES", "LOCALAPPDATA")]
        candidates = [os.path.join(b, *p) for b in pf if b for p in (
            ("Microsoft", "Edge", "Application", "msedge.exe"),
            ("Google", "Chrome", "Application", "chrome.exe"))]
        for exe in candidates:
            if os.path.isfile(exe):
                try:
                    import subprocess
                    subprocess.Popen([exe, f"--app={url}", "--window-size=1400,950"])
                    return
                except OSError:
                    pass
    if T.IS_MAC and T.load_config().get("app_window", True):
        apps = os.path.expanduser("~/Applications")
        for app in ("Google Chrome", "Microsoft Edge"):
            for base in ("/Applications", apps):
                exe = f"{base}/{app}.app/Contents/MacOS/{app}"
                if os.path.isfile(exe):
                    try:
                        import subprocess
                        # Own session and no inherited settings: closing THE TEAM's window must not
                        # close the user's browser, and the browser gets nothing it doesn't need.
                        subprocess.Popen([exe, f"--app={url}", "--window-size=1400,950"], env=T.clean_env(),
                                         start_new_session=True, stdout=subprocess.DEVNULL,
                                         stderr=subprocess.DEVNULL, stdin=subprocess.DEVNULL)
                        return
                    except OSError:
                        pass
    webbrowser.open(url)


def _login(self):
    if self.origin() != "phone":
        return self.send(403, {"error": "forbidden"})
    now = time.time()
    f = fails()
    if f["until"] > now:
        mins = int((f["until"] - now) // 60) + 1
        return self.send(429, PIN_PAGE.replace("__MSG__", f"Too many wrong PINs. Try again in {mins} min."), "text/html")
    length = min(int(self.headers.get("Content-Length", 0) or 0), 1000)
    pin = urllib.parse.parse_qs(self.rfile.read(length).decode("utf-8", "replace")).get("pin", [""])[0].strip()
    if check_pin(pin):
        save_fails({"count": 0, "until": 0.0})
        rec = load_json(PIN_PATH, {})
        if not rec.get("login"):                       # first unlock pins your Tailscale identity
            rec["login"] = (self.headers.get("Tailscale-User-Login") or "").strip().lower()
            with open(PIN_PATH, "w", encoding="utf-8") as fh:
                json.dump(rec, fh)
        sid = new_session()
        self.send_response(303)
        self.send_header("Location", "/")
        self.send_header("Set-Cookie", f"team_session={sid}; Max-Age={SESSION_DAYS * 86400}; Path=/; "
                                       "Secure; HttpOnly; SameSite=Strict")
        self.send_header("Content-Length", "0")
        self.end_headers()
        return
    f["count"] = f.get("count", 0) + 1
    if f["count"] >= 5:
        f = {"count": 0, "until": now + 15 * 60}
        msg = "Too many wrong PINs. Locked for 15 minutes."
    else:
        msg = "Wrong PIN."
    save_fails(f)
    time.sleep(1)
    return self.send(401, PIN_PAGE.replace("__MSG__", msg), "text/html")


Handler.login = _login


def main():
    try:
        sys.stdout.reconfigure(encoding="utf-8")
    except Exception:
        pass
    if "--set-pin" in sys.argv:
        try:
            set_pin()
        except (KeyboardInterrupt, EOFError):
            print("\nPIN not changed.")
            sys.exit(1)
        except OSError as e:
            print(f"\nCouldn't save the PIN ({e}). Phone access was not set up.")
            sys.exit(1)
        return
    T.stop_tools_on_exit()
    try:
        config = T.load_config()
    except T.ConfigError as e:
        print(f"\n  {e}\n")
        sys.exit(1)
    ensure_projects(config)
    kb = T.path_in_workspace(config, "knowledge")
    if not os.path.exists(kb):
        os.makedirs(os.path.dirname(kb), exist_ok=True)
        with open(kb, "w", encoding="utf-8") as f:
            f.write(open(os.path.join(HERE, "about_me_template.md"), encoding="utf-8").read())
    port = config.get("console_port", 8777)
    url = f"http://127.0.0.1:{port}/"
    try:
        srv = http.server.ThreadingHTTPServer(("127.0.0.1", port), Handler)
    except OSError:
        print(f"\nTHE TEAM is already running. Opening it: {url}\n")
        open_console(url)
        return
    print(f"\nTeam Console running at {url}")
    print("Keep this window open while you use the console. Close it to shut the console down.\n")
    if "--no-browser" not in sys.argv:
        threading.Timer(0.8, lambda: open_console(url)).start()
    try:
        srv.serve_forever()
    except KeyboardInterrupt:
        pass
    finally:
        T.stop_all_tools()


if __name__ == "__main__":
    main()
