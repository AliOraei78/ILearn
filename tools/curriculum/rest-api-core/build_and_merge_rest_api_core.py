from collections import Counter
import copy
import gzip
import json
from pathlib import Path
import re
import sys
import unicodedata

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))

import additional_interviews_a
import additional_interviews_b
import assessments
from core_builder import REST_PHASE_TITLES
import modules_p0_p1
import modules_p2
import modules_p3
import modules_p4
import placement

PREREQ_DAG = {
    "RAJ00": [],
    "RAJ01": ["RAJ00"],
    "RAJ02": ["RAJ01"],
    "RAJ03": ["RAJ02"],
    "RAJ04": ["RAJ03"],
    "RAJ05": ["RAJ04"],
    "RAJ06": ["RAJ05"],
    "RAJ07": ["RAJ06"],
    "RAJ08": ["RAJ04", "RAJ07"],
    "RAJ09": ["RAJ04", "RAJ08"],
    "RAJ10": ["RAJ02", "RAJ03", "RAJ09"],
    "RAJ11": ["RAJ08", "RAJ09", "RAJ10"],
    "RAJ12": ["RAJ04", "RAJ07"],
    "RAJ13": ["RAJ03", "RAJ08", "RAJ11"],
    "RAJ14": ["RAJ03", "RAJ06"],
    "RAJ15": ["RAJ14"],
    "RAJ16": ["RAJ06", "RAJ14"],
    "RAJ17": ["RAJ06", "RAJ15"],
    "RAJ18": ["RAJ06", "RAJ16", "RAJ17"],
    "RAJ19": ["RAJ03", "RAJ06", "RAJ10"],
    "RAJ20": ["RAJ19"],
    "RAJ21": ["RAJ02", "RAJ11"],
    "RAJ22": ["RAJ05", "RAJ08", "RAJ10", "RAJ16"],
    "RAJ23": ["RAJ06", "RAJ18", "RAJ22"],
    "RAJ24": ["RAJ12", "RAJ20", "RAJ21", "RAJ23"],
}

NEW_COURSE_SUMMARY = (
    "۲۴ مبحث کلیدی پرتکرار مصاحبه‌های REST API و ASP.NET Core + فصل شروع از صفر (جمعاً ۲۵ درس، ۵۸ جلسه و ۶۵ سناریوی مصاحبه)؛ "
    "مهندسی‌معکوس‌شده از سؤالات واقعی بازار کار، OWASP API Top 10 و تاب‌آوری روی پروژهٔ تیکتینگ."
)

SPLIT_3_CHAPTERS = {"RAJ00", "RAJ02", "RAJ06", "RAJ07", "RAJ11", "RAJ14", "RAJ16", "RAJ21"}
EXPECTED_GUIDED_KINDS = {"choice", "explain", "workshop", "fill-blank", "bug-line", "order", "match", "repair"}

KEY_TERMS_MUST_BE_TAUGHT = [
    "HATEOAS",
    "Idempotency-Key",
    "ProblemDetails",
    "IExceptionHandler",
    "JsonStringEnumConverter",
    "BOPLA",
    "IMiddleware",
    "TypedResults",
    "IEndpointFilter",
    "AsParameters",
    "IServiceScopeFactory",
    "AsNoTracking",
    "Keyset",
    "If-Match",
    "If-None-Match",
    "DbUpdateConcurrencyException",
    "OperationCanceledException",
    "MapOpenApi",
    "FixedTimeEquals",
    "ClockSkew",
    "ValidAlgorithms",
    "PKCE",
    "HttpOnly",
    "BOLA",
    "BFLA",
    "IAuthorizationService",
    "SetPreflightMaxAge",
    "TokenBucket",
    "ValidateOnStart",
    "OutputCache",
    "EvictByTagAsync",
    "HybridCache",
    "Cache Stampede",
    "PooledConnectionLifetime",
    "DisableForUnsafeHttpMethods",
    "WebApplicationFactory",
    "ConfigureTestServices",
    "Testcontainers",
    "UseForwardedHeaders",
    "High Cardinality",
    "DataLoader",
    "BREACH",
    "Graceful Shutdown",
]

ROOT = HERE.parents[2]
PACK_PATH = ROOT / "artifacts" / "curriculum-study.pack"

COURSE = {
    "Id": "rest-api-core",
    "Title": "REST API مصاحبه‌محور (بازار کار)",
    "DisplayTitle": "مسیر سریع و عمیق REST API و ASP.NET Core برای مصاحبهٔ بک‌اند (.NET 10)",
    "Summary": NEW_COURSE_SUMMARY,
    "PlacementQuestions": copy.deepcopy(placement.PLACEMENT_QUESTIONS),
}

NON_PERSIAN_RE = re.compile(r"[\u06C1\u064A\u0643\u0629\u0649\u06BE\u06D2\u0660-\u0669]")
COLLOQUIAL_RE = re.compile(r"(?<![\u0622-\u06CC])(?:خوندن|موندن|برگردوندن|جدان)(?=[\s.،؛:!؟»\r\n]|$)")
LEGACY_UI_PHRASES = ["در این شبیه‌ساز", "مدل بازی", "هزینهٔ هر کارت", "گروه دوتایی", "نتیجه‌های مشاهده‌شده"]
DIAGNOSIS_SPOILER_RE = re.compile(r"(?:سمی‌کالن پایانی ندارد|نوع گیومه|نتیجهٔ\s*Replace\s*را دور می‌ریزد)")
ASCII_TOKEN_RE = re.compile(r"[A-Za-z_][A-Za-z0-9_]{2,}")
ALLOWED_EXTENDED_CHARS = set("\u200c\u200d\u00ab\u00bb\u2013\u2014\u2026\u2192\u2264\u2265\u00d7·")
BIDI_CONTROL_RE = re.compile(r"[\u200e\u200f\u202a-\u202e\u2066-\u2069]")


def norm_digits(text: str) -> str:
    return text.translate(str.maketrans("۰۱۲۳۴۵۶۷۸۹،", "0123456789,"))


def _phase_for_raj(rid: str) -> int:
    num = int(rid[3:])
    if num == 0:
        return 0
    if num <= 5:
        return 1
    if num <= 13:
        return 2
    if num <= 18:
        return 3
    return 4


def assemble_rest_api_core(course_template: dict):
    all_modules = (
        modules_p0_p1.MODULES_P0_P1
        + modules_p2.MODULES_P2
        + modules_p3.MODULES_P3
        + modules_p4.MODULES_P4
    )
    by_id = {m["Id"]: copy.deepcopy(m) for m in all_modules}
    all_additional = {}
    all_additional.update(copy.deepcopy(additional_interviews_a.ADDITIONAL_INTERVIEWS_A))
    all_additional.update(copy.deepcopy(additional_interviews_b.ADDITIONAL_INTERVIEWS_B))

    core_lessons = []
    for idx in range(25):
        rid = f"RAJ{idx:02d}"
        lesson = by_id[rid]
        phase = _phase_for_raj(rid)
        lesson["Phase"] = phase
        lesson["PhaseTitle"] = REST_PHASE_TITLES[phase]
        lesson["Prerequisites"] = list(PREREQ_DAG[rid])
        jr = lesson.setdefault("JobReady", {})
        if rid != "RAJ00":
            jr["AdditionalInterviews"] = all_additional.get(rid, [])
        else:
            jr["AdditionalInterviews"] = None
        core_lessons.append(lesson)

    core_assess = {k: copy.deepcopy(v) for k, v in assessments.ASSESSMENTS.items()}
    core_course = copy.deepcopy(course_template)
    core_course["Summary"] = NEW_COURSE_SUMMARY
    core_course["PlacementQuestions"] = copy.deepcopy(placement.PLACEMENT_QUESTIONS)
    return core_lessons, core_assess, core_course


def _taught_corpus_for(lid: str, lessons_by_id: dict[str, dict], cache: dict[str, str]) -> str:
    if lid in cache:
        return cache[lid]
    lesson = lessons_by_id[lid]
    parts = [
        lesson.get("Example") or "",
        lesson.get("ExampleOutput") or "",
        " ".join(s.get("Text", "") for s in lesson.get("Sessions", [])),
    ]
    for pre in lesson.get("Prerequisites", []):
        parts.append(_taught_corpus_for(pre, lessons_by_id, cache))
    combined = "\n".join(parts)
    cache[lid] = combined
    return combined


def validate_rest_api_core(lessons: list[dict], assess_map: dict, course: dict) -> list[str]:
    failures: list[str] = []
    lessons_by_id = {l["Id"]: l for l in lessons}
    expected_ids = [f"RAJ{i:02d}" for i in range(25)]
    if [l["Id"] for l in lessons] != expected_ids:
        failures.append(f"Expected lesson IDs {expected_ids}, got {[l['Id'] for l in lessons]}")

    pos_by_id = {l["Id"]: idx for idx, l in enumerate(lessons)}
    taught_cache: dict[str, str] = {}
    total_scenarios = 0
    total_sessions = 0
    seen_activity_kinds: set[str] = set()
    multi_file_workshops = 0

    def _clean_opt_len(opt_text: str) -> int:
        return len(re.sub(r"`([^`]+)`", r"\1", opt_text).strip())

    # Placement validation
    pq_list = course.get("PlacementQuestions", [])
    if len(pq_list) != 12:
        failures.append(f"Expected 12 placement questions, got {len(pq_list)}")
    pq_slots = Counter()
    pq_with_code = 0
    pq_longest_correct = 0
    pq_shortest_correct = 0
    for idx, q in enumerate(pq_list):
        if len(q.get("Options", [])) < 3 or len(q.get("OptionHints", [])) != len(q.get("Options", [])):
            failures.append(f"Placement Q{idx+1}: invalid options or hints length")
        ans = q.get("AnswerIndex", -1)
        if not (0 <= ans < len(q.get("Options", []))):
            failures.append(f"Placement Q{idx+1}: invalid AnswerIndex {ans}")
        else:
            pq_slots[ans] += 1
            lens = [_clean_opt_len(opt) for opt in q.get("Options", [])]
            if lens[ans] == max(lens):
                pq_longest_correct += 1
            if lens[ans] == min(lens):
                pq_shortest_correct += 1
        if q.get("Code") is None:
            failures.append(f"Placement Q{idx+1}: Code must be non-null string")
        elif (q.get("Code") or "").strip():
            pq_with_code += 1
        for oi, _ in enumerate(q.get("Options", [])):
            if oi != ans and not q["OptionHints"][oi].strip():
                failures.append(f"Placement Q{idx+1}: missing OptionHint at wrong index {oi}")
        rec = q.get("RecommendedTopicId")
        if rec not in lessons_by_id or rec == "RAJ00":
            failures.append(f"Placement Q{idx+1}: invalid RecommendedTopicId {rec}")
    if pq_slots != Counter({0: 3, 1: 3, 2: 3, 3: 3}):
        failures.append(f"Placement AnswerIndex slots imbalanced: {dict(pq_slots)}")
    if pq_with_code < 10:
        failures.append(f"Placement questions with Code must be >= 10, got {pq_with_code}")
    if pq_longest_correct > 4:
        failures.append(f"Placement longest-is-correct {pq_longest_correct}/12 > 4")
    if pq_shortest_correct > 4:
        failures.append(f"Placement shortest-is-correct {pq_shortest_correct}/12 > 4")

    # Lesson / Activity / Interview / Assessment validation
    for lesson in lessons:
        lid = lesson["Id"]
        for pre in lesson.get("Prerequisites", []):
            if pre not in pos_by_id or pos_by_id[pre] >= pos_by_id[lid]:
                failures.append(f"{lid}: invalid topological prerequisite '{pre}'")

        if not lesson.get("Summary", "").strip() or not lesson.get("Objective", "").strip():
            failures.append(f"{lid}: missing Summary or Objective")
        if "`" in (lesson.get("Title") or ""):
            failures.append(f"{lid}: raw backtick in Lesson.Title")
        if not (lesson.get("Example") or "").strip() or not (lesson.get("ExampleOutput") or "").strip():
            failures.append(f"{lid}: Example and ExampleOutput must both be non-empty")
        if "..." in (lesson.get("ExampleOutput") or ""):
            failures.append(f"{lid}: ExampleOutput must not contain ellipsis placeholder '...'")
        lesson_json = json.dumps(lesson, ensure_ascii=False)
        if r"\u200" in lesson_json or "____" in lesson_json:
            failures.append(f"{lid}: raw \\u200 escape or ____ double blank detected")
        if re.search(r"[\u1100-\u11FF\u3130-\u318F\uAC00-\uD7AF\u4E00-\u9FFF\u0400-\u04FF\u064A\u0643\u0629\u0649\u0660-\u0669]", lesson_json):
            failures.append(f"{lid}: forbidden non-Persian script or Arabic character detected")

        sessions = lesson.get("Sessions") or []
        total_sessions += len(sessions)
        if lid in SPLIT_3_CHAPTERS and len(sessions) != 3:
            failures.append(f"{lid}: expected 3 split sessions, got {len(sessions)}")
        elif lid not in SPLIT_3_CHAPTERS and len(sessions) != 2:
            failures.append(f"{lid}: expected 2 sessions, got {len(sessions)}")

        act_map = {a["Id"]: a for a in lesson.get("Activities", [])}
        for act in lesson.get("Activities", []):
            acode = act.get("Code") or ""
            if acode and acode != acode.strip("\r\n"):
                failures.append(f"{lid}/{act.get('Id')}: activity Code has leading/trailing newline")
            if (act.get("Prompt") or "").rstrip().endswith("?"):
                failures.append(f"{lid}/{act.get('Id')}: activity Prompt ends with ASCII '?'")
            if "`" in (act.get("Placeholder") or ""):
                failures.append(f"{lid}/{act.get('Id')}: activity Placeholder contains raw backtick")
            if act.get("Kind") == "bug-line":
                alines = acode.splitlines()
                alnum = int(act["Answers"][0]) if act.get("Answers") else -1
                if 1 <= alnum <= len(alines) and (not alines[alnum - 1].strip() or alines[alnum - 1].strip().startswith("//")):
                    failures.append(f"{lid}: guided bug-line '{act.get('Id')}' points to blank or pure comment line {alnum}")
        if len(act_map) != len(lesson.get("Activities", [])):
            failures.append(f"{lid}: duplicate activity Id")
        act_ids = [a.get("Id", "") for a in lesson.get("Activities") or []]
        sess_act_ids = [aid for s in sessions for aid in s.get("ActivityIds") or []]
        if Counter(act_ids) != Counter(sess_act_ids):
            failures.append(f"{lid}: Teaching sessions must cover each activity once (defined={act_ids}, sessions={sess_act_ids})")

        for s_idx, s in enumerate(sessions):
            text = s.get("Text", "")
            if len(text) < 1100:
                failures.append(f"{lid} session #{s_idx} too short ({len(text)} < 1100 chars)")
            h3_count = len(re.findall(r"(?m)^###\s+", text))
            if h3_count < 2:
                failures.append(f"{lid} session #{s_idx} needs >= 2 '### ' headings (got {h3_count})")
            if not re.search(r"(?m)^\s*(?:[-*•]|[0-9۰-۹]+[.)]|\|)", text):
                failures.append(f"{lid} session #{s_idx} needs >= 1 bullet/numbered list or table")
            stripped_code = re.sub(r"```[\s\S]*?```", "", text)
            if "- - " in stripped_code:
                failures.append(f"{lid} session #{s_idx} contains doubled bullet '- - '")
            if re.search(r"\bwhy\b", stripped_code, re.IGNORECASE):
                failures.append(f"{lid} session #{s_idx} contains stray English word 'why' in prose")
            for blk in stripped_code.split("\n\n"):
                b = blk.strip()
                if not b or b.startswith("#") or b.startswith("|") or re.match(r"^\s*(?:[-*•]|[0-9۰-۹]+[.)])\s+", b):
                    continue
                if len(b) > 450:
                    failures.append(f"{lid} session #{s_idx} prose paragraph > 450 chars ({len(b)})")
            if not s.get("CommonMistake", "").strip():
                failures.append(f"{lid} session #{s_idx} missing CommonMistake")
            p = s.get("Practice")
            if not p or not p.get("Prompt", "").strip() or not p.get("Criteria", "").strip():
                failures.append(f"{lid} session #{s_idx} missing Practice")
            for aid in s.get("ActivityIds", []):
                if aid not in act_map:
                    failures.append(f"{lid} session #{s_idx} references unknown activity '{aid}'")

        for act in lesson.get("Activities", []):
            kind = act["Kind"]
            seen_activity_kinds.add(kind)
            if kind == "workshop" and len(act.get("ReferenceFiles", {})) > 0:
                multi_file_workshops += 1
            if kind != "choice" and act.get("OptionHints"):
                failures.append(f"{lid}/{act['Id']}: non-choice activity must have empty OptionHints")
            if kind in ("fill-blank", "bug-line", "order", "match", "repair") and ASCII_TOKEN_RE.search(act.get("Title", "")):
                failures.append(f"{lid}/{act['Id']}: Fading activity Title '{act.get('Title')}' must stay pure Persian")
            if kind in ("fill-blank", "repair", "explain", "workshop"):
                ph = act.get("Placeholder", "").strip()
                min_ph = 10 if kind in ("fill-blank", "repair") else 8
                if len(ph) < min_ph:
                    failures.append(f"{lid}/{act['Id']}: short/missing placeholder ({len(ph)} < {min_ph})")
                if kind == "fill-blank" and act.get("Solution", "").strip() and act.get("Solution", "").strip() in ph:
                    failures.append(f"{lid}/{act['Id']}: fill-blank placeholder leaks expected solution")
            if kind == "choice":
                if len(act.get("OptionHints", [])) != len(act.get("Options", [])):
                    failures.append(f"{lid}/{act['Id']}: invalid choice hints")
            elif kind == "bug-line":
                lines = act.get("Code", "").splitlines()
                line_num = int(act["Answers"][0]) if act.get("Answers") else -1
                if len(lines) < 2 or not (1 <= line_num <= len(lines)):
                    failures.append(f"{lid}/{act['Id']}: invalid activity bug-line {line_num}")
                if re.search(rf"(?:خط|سطر)\s*(?:شمارهٔ?\s*)?{line_num}(?!\d)", norm_digits(act.get("Prompt", ""))):
                    failures.append(f"{lid}/{act['Id']}: bug-line activity prompt leaks line {line_num}")
            elif kind == "order":
                opts = act.get("Options", [])
                ans = act.get("Answers", [])
                if len(opts) < 3 or len(set(opts)) != len(opts) or sorted(ans) != [str(idx) for idx in range(len(opts))]:
                    failures.append(f"{lid}/{act['Id']}: invalid order activity options or permutation")
            elif kind == "match":
                rows = act.get("Rows", [])
                opts = act.get("Options", [])
                ans = act.get("Answers", [])
                if not rows or not opts or len(ans) != len(rows):
                    failures.append(f"{lid}/{act['Id']}: invalid match activity pairs")

        jr = lesson.get("JobReady")
        if not jr:
            failures.append(f"{lid}: missing JobReady metadata")
            continue
        if len(jr.get("RedFlags", [])) < 3:
            failures.append(f"{lid}: needs >= 3 RedFlags")
        chk = jr.get("ProjectChecklist", [])
        if not (2 <= len(chk) <= 3):
            failures.append(f"{lid}: ProjectChecklist must have 2-3 items (has {len(chk)})")
        if lid == "RAJ00":
            if not jr.get("IsFoundationPrimer"):
                failures.append("RAJ00 must have IsFoundationPrimer=True")
            if jr.get("Interview"):
                total_scenarios += 1
        else:
            if jr.get("IsFoundationPrimer"):
                failures.append(f"{lid} must have IsFoundationPrimer=False")
            primary = jr.get("Interview")
            extras = jr.get("AdditionalInterviews") or []
            if not extras:
                failures.append(f"{lid}: expected >= 1 AdditionalInterviews bonus scenario")
            taught = _taught_corpus_for(lid, lessons_by_id, taught_cache)
            for sc_idx, sc in enumerate([primary] + list(extras)):
                if not sc:
                    failures.append(f"{lid} scenario[{sc_idx}]: missing Interview object")
                    continue
                total_scenarios += 1
                if not (sc.get("Code") or "").strip():
                    failures.append(f"{lid} scenario[{sc_idx}]: empty Code snippet")
                fups = sc.get("FollowUps") or []
                if (sc.get("MainQuestion") or "").rstrip().endswith("?") or any((fu or "").rstrip().endswith("?") for fu in fups):
                    failures.append(f"{lid} scenario[{sc_idx}]: MainQuestion or FollowUp ends with ASCII '?'")
                if not (1 <= len(fups) <= 2):
                    failures.append(f"{lid} scenario[{sc_idx}]: FollowUps count must be 1..2, got {len(fups)}")
                if len((sc.get("ModelAnswer") or "").strip()) < 80:
                    failures.append(f"{lid} scenario[{sc_idx}]: ModelAnswer too short")
                rubric = sc.get("Rubric") or []
                if len(rubric) < 3:
                    failures.append(f"{lid} scenario[{sc_idx}]: Rubric must have >= 3 items (got {len(rubric)})")
                w_sum = sum(r.get("Weight", 0) for r in rubric)
                if w_sum != 100:
                    failures.append(f"{lid} scenario[{sc_idx}]: Rubric weight sum {w_sum} != 100")
                red_flags = sum(1 for r in rubric if (r.get("RedFlagHint") or "").strip())
                if red_flags < 2:
                    failures.append(f"{lid} scenario[{sc_idx}]: Rubric needs >= 2 non-empty RedFlagHints (got {red_flags})")
                sc_text = " ".join([sc.get("MainQuestion") or "", " ".join(fups), sc.get("ModelAnswer") or ""])
                for term in KEY_TERMS_MUST_BE_TAUGHT:
                    if term in sc_text and term not in taught:
                        failures.append(f"{lid} scenario[{sc_idx}]: untaught concept '{term}' not in Sessions/prerequisites")

        # Validate assessments
        taught = _taught_corpus_for(lid, lessons_by_id, taught_cache)
        variants = assess_map.get(lid)
        if not variants or len(variants) < 5:
            failures.append(f"{lid}: assessments need >= 5 variants")
            continue
        skills_ref = [q["Skill"] for q in variants[0]]
        if len(set(skills_ref)) != len(skills_ref) or len(skills_ref) < 2:
            failures.append(f"{lid}: variant 0 needs >= 2 distinct skills")
        seen_prompts = set()
        has_code_q = False
        for v_idx, var in enumerate(variants):
            if [q["Skill"] for q in var] != skills_ref:
                failures.append(f"{lid}:v{v_idx}: skill sequence mismatch")
            for q_idx, q in enumerate(var):
                if q["Prompt"] in seen_prompts:
                    failures.append(f"{lid}:v{v_idx}:q{q_idx}: duplicate prompt in chapter")
                seen_prompts.add(q["Prompt"])
                if ASCII_TOKEN_RE.search(q["Skill"]):
                    failures.append(f"{lid}:v{v_idx}:q{q_idx}: Skill '{q['Skill']}' should stay pure Persian without ASCII tokens")
                q_text = f"{q.get('Prompt', '')}\n{q.get('Code', '')}\n{q.get('Feedback', '')}"
                for term in KEY_TERMS_MUST_BE_TAUGHT:
                    if term in q_text and term not in taught:
                        failures.append(f"{lid} assess[v{v_idx}:q{q_idx}]: untaught concept '{term}' not in Sessions/prerequisites")
                kind = q["Kind"]
                qcode = q.get("Code") or ""
                if qcode and qcode != qcode.strip("\r\n"):
                    failures.append(f"{lid}:v{v_idx}:q{q_idx}: assessment Code has leading/trailing newline")
                if (q.get("Prompt") or "").rstrip().endswith("?"):
                    failures.append(f"{lid}:v{v_idx}:q{q_idx}: assessment Prompt ends with ASCII '?'")
                if "`" in (q.get("Placeholder") or ""):
                    failures.append(f"{lid}:v{v_idx}:q{q_idx}: assessment Placeholder contains raw backtick")
                if kind in ("code-blank", "code-fix", "bug-line"):
                    has_code_q = True
                    if "`" in qcode:
                        failures.append(f"{lid}:v{v_idx}:q{q_idx}: {kind} Code contains raw backtick")
                if kind == "code-blank":
                    combined = f"{q['Prompt']}\n{q.get('Code', '')}"
                    if "___" not in combined and "/*" not in combined:
                        failures.append(f"{lid}:v{v_idx}:q{q_idx}: code-blank missing visible ___ marker")
                    if "____" in combined:
                        failures.append(f"{lid}:v{v_idx}:q{q_idx}: code-blank has double blank ____")
                    if len(q.get("Placeholder", "").strip()) < 6:
                        failures.append(f"{lid}:v{v_idx}:q{q_idx}: short placeholder")
                elif kind == "code-fix":
                    if len(q.get("Placeholder", "").strip()) < 6:
                        failures.append(f"{lid}:v{v_idx}:q{q_idx}: short placeholder")
                elif kind == "bug-line":
                    lines = q.get("Code", "").splitlines()
                    line_num = int(q["Answer"])
                    if len(lines) < 2 or not (1 <= line_num <= len(lines)):
                        failures.append(f"{lid}:v{v_idx}:q{q_idx}: invalid bug-line number {line_num}")
                    elif lines[line_num - 1].strip().startswith("//"):
                        failures.append(f"{lid}:v{v_idx}:q{q_idx}: bug-line points to pure comment line {line_num}")
                    if re.search(rf"(?:خط|سطر)\s*(?:شمارهٔ?\s*)?{line_num}(?!\d)", norm_digits(q["Prompt"])):
                        failures.append(f"{lid}:v{v_idx}:q{q_idx}: bug-line prompt leaks line {line_num}")
                elif kind == "choice":
                    opts = q.get("Options", [])
                    hints = q.get("OptionHints", [])
                    ans_i = int(q["Answer"])
                    if len(opts) < 2 or len(hints) != len(opts):
                        failures.append(f"{lid}:v{v_idx}:q{q_idx}: invalid choice options/hints")
                    for hi, h in enumerate(hints):
                        if hi != ans_i and not h.strip():
                            failures.append(f"{lid}:v{v_idx}:q{q_idx}: missing hint at option {hi}")
                elif kind == "multi-choice":
                    opts = q.get("Options", [])
                    hints = q.get("OptionHints", [])
                    ans_parts = [int(p) for p in q["Answer"].split(",")]
                    if len(opts) < 3 or ans_parts != sorted(set(ans_parts)) or any(a < 0 or a >= len(opts) for a in ans_parts):
                        failures.append(f"{lid}:v{v_idx}:q{q_idx}: invalid multi-choice options or sorted answer indices")
                    if len(hints) != len(opts):
                        failures.append(f"{lid}:v{v_idx}:q{q_idx}: multi-choice OptionHints count mismatch")
                    for hi, h in enumerate(hints):
                        if hi not in ans_parts and not h.strip():
                            failures.append(f"{lid}:v{v_idx}:q{q_idx}: multi-choice missing hint at option {hi}")
                elif kind == "order":
                    opts = q.get("Options", [])
                    ans_parts = q["Answer"].split(",")
                    if len(opts) < 3 or len(set(opts)) != len(opts) or sorted(ans_parts) != [str(idx) for idx in range(len(opts))]:
                        failures.append(f"{lid}:v{v_idx}:q{q_idx}: invalid order options or permutation")
        if not has_code_q:
            failures.append(f"{lid}: missing code-based assessment question")

    if total_sessions != 58:
        failures.append(f"Expected 58 core sessions after 8 chapter splits, got {total_sessions}")
    missing_kinds = sorted(EXPECTED_GUIDED_KINDS - seen_activity_kinds)
    if missing_kinds:
        failures.append(f"Missing guided activity kinds across rest-api-core: {missing_kinds}")
    if total_scenarios != 65:
        failures.append(f"Expected 65 total interview scenarios across RAJ00..RAJ24, got {total_scenarios}")
    if multi_file_workshops < 4:
        failures.append(f"Need >= 4 multi-file workshops across rest-api-core, got {multi_file_workshops}")

    session_lens = [len(s["Text"]) for l in lessons for s in l["Sessions"]]
    avg_len = sum(session_lens) / max(1, len(session_lens))
    if avg_len < 1450:
        failures.append(f"Average session length {avg_len:.1f} is below 1450 chars")

    # Psychometrics & anti-identity
    guided_slots = Counter()
    guided_total = 0
    guided_longest = 0
    assess_slots = Counter()
    assess_total = 0
    assess_longest = 0
    for lesson in lessons:
        lid = lesson["Id"]
        ch_g_total = 0
        ch_g_longest = 0
        for act in lesson.get("Activities", []):
            ak = act["Kind"]
            if ak == "choice":
                opts = act.get("Options", [])
                ans = int(act["Answers"][0])
                guided_total += 1
                ch_g_total += 1
                guided_slots[ans] += 1
                lens = [_clean_opt_len(o) for o in opts]
                if lens[ans] == max(lens):
                    guided_longest += 1
                    ch_g_longest += 1
            elif ak == "order":
                opts = act.get("Options", [])
                if act.get("Answers", []) == [str(idx) for idx in range(len(opts))]:
                    failures.append(f"{lid}/{act['Id']}: identity order 0..{len(opts)-1}")
            elif ak == "match":
                rows = act.get("Rows", [])
                ans = act.get("Answers", [])
                if ans == [str(idx) for idx in range(len(rows))] or ans == [f"{idx}:{idx}" for idx in range(len(rows))]:
                    failures.append(f"{lid}/{act['Id']}: identity match pairs")
        if ch_g_total >= 2 and ch_g_longest > 1:
            failures.append(f"{lid}: per-chapter guided choice longest-is-correct {ch_g_longest}/{ch_g_total} > 1")

    for lid, variants in assess_map.items():
        ch_a_longest = 0
        for v_idx, var in enumerate(variants):
            for q_idx, q in enumerate(var):
                k = q["Kind"]
                if k == "choice":
                    opts = q.get("Options", [])
                    ans = int(q["Answer"])
                    assess_total += 1
                    assess_slots[ans] += 1
                    lens = [_clean_opt_len(o) for o in opts]
                    if lens[ans] == max(lens):
                        assess_longest += 1
                        ch_a_longest += 1
                elif k == "order":
                    opts = q.get("Options", [])
                    if q["Answer"].split(",") == [str(idx) for idx in range(len(opts))]:
                        failures.append(f"{lid}:v{v_idx}:q{q_idx}: identity assessment order")
        if ch_a_longest > 2:
            failures.append(f"{lid}: per-chapter assessment choice longest-is-correct {ch_a_longest} > 2")

    if guided_total == 0 or max(guided_slots.values()) / guided_total > 0.35:
        failures.append(f"Guided choice slots imbalanced: {dict(guided_slots)}/{guided_total}")
    if guided_total == 0 or guided_longest / guided_total > 0.35:
        failures.append(f"Guided choice longest-is-correct too high: {guided_longest}/{guided_total}")
    if assess_total == 0 or max(assess_slots.values()) / assess_total > 0.35:
        failures.append(f"Core MCQ slots imbalanced: {dict(assess_slots)}/{assess_total}")
    if assess_total == 0 or assess_longest / assess_total > 0.35:
        failures.append(f"Core MCQ longest-is-correct too high: {assess_longest}/{assess_total}")

    # Language, Arabic, colloquial & Markdown leak checks
    shoma_pat = re.compile(
        r'(?:^|[\s،.:؛؟!\(\)\[\]«»"\'`—–\-])(شما|می‌توانید|می‌کنید|می‌دهید|می‌بینید|می‌زنید|دارید|هستید|باشید|کنید|دهید|ببرید|بفرستید|ننویسید|بنویسید|بزنید|شوید|ببینید|بگذارید|نگذارید|بگیرید|بسازید|بخوانید|بدهید|بگویید|بیایید|بفرمایید)(?=$|[\s،.:؛؟!\(\)\[\]«»"\'`—–\-])'
    )
    bundle = json.dumps([course, lessons, assess_map], ensure_ascii=False)
    if BIDI_CONTROL_RE.search(bundle):
        failures.append("BiDi directional control char found in bundle")
    for m_sh in shoma_pat.finditer(bundle):
        start = max(0, m_sh.start() - 25)
        end = min(len(bundle), m_sh.end() + 25)
        failures.append(f"Shoma/formal-plural '{m_sh.group(1)}' near: {bundle[start:end]}")
    for phrase in LEGACY_UI_PHRASES:
        if phrase in bundle:
            failures.append(f"Legacy phrase found: {phrase}")
    if DIAGNOSIS_SPOILER_RE.search(bundle):
        failures.append("Diagnosis spoiler phrase found in bundle")
    m_np = NON_PERSIAN_RE.search(bundle)
    if m_np:
        start = max(0, m_np.start() - 30)
        end = min(len(bundle), m_np.end() + 30)
        failures.append(f"Non-Persian char U+{ord(m_np.group(0)):04X} near: {bundle[start:end]}")
    m_col = COLLOQUIAL_RE.search(bundle)
    if m_col:
        failures.append(f"Colloquial stem '{m_col.group(0)}' found")
    stray = {
        (ch, unicodedata.name(ch, "?"))
        for ch in bundle
        if ord(ch) > 127 and not (0x0600 <= ord(ch) <= 0x06FF) and ch not in ALLOWED_EXTENDED_CHARS
    }
    if stray:
        failures.append(f"Stray non-Persian Unicode chars: {sorted(stray)[:10]}")

    rich_inline_re = re.compile(
        r"(`[^`\r\n]+`)|(\*\*(?=\S)(?:[^*\r\n]|\*(?!\*))+?(?<=\S)\*\*)|((?<![A-Za-z0-9_*])\*(?=\S)[^*\r\n]+?(?<=\S)\*(?![A-Za-z0-9_*]))"
    )
    skip_md_keys = {"Code", "Example", "ExampleOutput", "SolutionCode", "ReferenceFiles"}

    def _scan_md(node, path: str):
        if isinstance(node, dict):
            for k, v in node.items():
                if k in skip_md_keys:
                    continue
                _scan_md(v, f"{path}.{k}")
        elif isinstance(node, list):
            for idx, v in enumerate(node):
                _scan_md(v, f"{path}[{idx}]")
        elif isinstance(node, str) and ("**" in node or "`" in node):
            no_code = re.sub(r"```[\s\S]*?```", "", node)
            for lno, line in enumerate(no_code.splitlines(), 1):
                rem = rich_inline_re.sub("", line)
                if "**" in rem or "`" in rem:
                    failures.append(f"Markdown leak at {path} L{lno}: {line.strip()[:120]}")

    _scan_md(course, "course")
    _scan_md(lessons, "lessons")
    _scan_md(assess_map, "assess_map")

    return failures


def build_rest_api_core() -> tuple[dict, list[dict], dict]:
    """Assemble and preflight-validate the rest-api-core curriculum."""
    core_lessons, core_assess, core_course = assemble_rest_api_core(copy.deepcopy(COURSE))

    failures = validate_rest_api_core(core_lessons, core_assess, core_course)
    if failures:
        print(f"REST-API-CORE PREFLIGHT FAILED ({len(failures)}):")
        for msg in failures[:40]:
            print(" -", msg)
        sys.exit(1)

    core_course.pop("Track", None)
    for lesson in core_lessons:
        for activity in lesson.get("Activities", []):
            activity.pop("CodeRoomTemplate", None)

    return core_course, core_lessons, {lid: core_assess[lid] for lid in sorted(core_assess.keys())}


def main():
    tools_dir = str(HERE.parent)
    if tools_dir not in sys.path:
        sys.path.insert(0, tools_dir)
    import build_core_pack
    build_core_pack.main()


if __name__ == "__main__":
    main()
