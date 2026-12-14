"""Authoritative builder + preflight validator for LIVE csharp-core (CSJ00..CSJ24)."""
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

import patches_p0_p2
import patches_p2_p4
import patches_pass2
import patches_pass3
import patches_pass4
import pilot_csj18_v4
import modular_v4_labs_p0_p2
import modular_v4_labs_p3_p4
import modular_v4_wave5

ROOT = HERE.parents[2]
BASELINE_PATH = HERE / "baseline_csharp_core.json"
PACK_PATH = ROOT / "artifacts" / "curriculum-study.pack"

SPLIT_3_CHAPTERS = {"CSJ06", "CSJ07", "CSJ11", "CSJ13", "CSJ15", "CSJ21", "CSJ22", "CSJ23", "CSJ24"}
SPLIT_4_CHAPTERS = {"CSJ00"}
EXPECTED_TOTAL_SESSIONS = 65
EXPECTED_SCENARIOS = 71
EXPECTED_GUIDED_KINDS = {"choice", "explain", "workshop", "fill-blank", "bug-line", "order", "match", "repair"}

NON_PERSIAN_RE = re.compile(r"[\u06C1\u064A\u0643\u0629\u0649\u06BE\u06D2\u0660-\u0669]")
COLLOQUIAL_RE = re.compile(r"(?<![\u0622-\u06CC])(?:خوندن|موندن|برگردوندن|جدان)(?=[\s.،؛:!؟»\r\n]|$)")
LEGACY_UI_PHRASES = ["در این شبیه‌ساز", "مدل بازی", "هزینهٔ هر کارت", "گروه دوتایی", "نتیجه‌های مشاهده‌شده"]
DIAGNOSIS_SPOILER_RE = re.compile(r"(?:سمی‌کالن پایانی ندارد|نوع گیومه|نتیجهٔ\s*Replace\s*را دور می‌ریزد)")
ASCII_TOKEN_RE = re.compile(r"[A-Za-z_][A-Za-z0-9_]{2,}")
ALLOWED_EXTENDED_CHARS = set("\u200c\u200d\u00ab\u00bb\u2013\u2014\u2026\u2192\u2264\u2265\u00d7·\u0130")
BIDI_CONTROL_RE = re.compile(r"[\u200e\u200f\u202a-\u202e\u2066-\u2069]")


def norm_digits(text: str) -> str:
    return text.translate(str.maketrans("۰۱۲۳۴۵۶۷۸۹،", "0123456789,"))


def _clean_opt_len(opt_text: str) -> int:
    return len(re.sub(r"`([^`]+)`", r"\1", opt_text).strip())


def validate_live_csharp(course: dict, lessons: list[dict], assess_map: dict) -> list[str]:
    failures: list[str] = []
    pos_by_id = {l["Id"]: idx for idx, l in enumerate(lessons)}
    expected_ids = [f"CSJ{i:02d}" for i in range(27)]
    if [l["Id"] for l in lessons] != expected_ids:
        failures.append(f"Expected lesson IDs {expected_ids}, got {[l['Id'] for l in lessons]}")

    # Placement validation (Modular v4 purged MCQ placements)
    pqs = course.get("PlacementQuestions") or []
    if pqs:
        failures.append(f"PlacementQuestions must be empty in Modular v4, got {len(pqs)}")

    total_sessions = 0
    total_scenarios = 0
    has_non_modular = False
    seen_activity_kinds: set[str] = set()
    guided_slots = Counter()
    guided_total = 0
    guided_longest = 0
    assess_slots = Counter()
    assess_total = 0
    assess_longest = 0

    for lesson in lessons:
        lid = lesson["Id"]
        for pre in lesson.get("Prerequisites") or []:
            if pre not in pos_by_id or pos_by_id[pre] >= pos_by_id[lid]:
                failures.append(f"{lid}: invalid topological prerequisite '{pre}'")

        if not (lesson.get("Summary") or "").strip() or not (lesson.get("Objective") or "").strip():
            failures.append(f"{lid}: missing Summary or Objective")
        if "`" in (lesson.get("Title") or ""):
            failures.append(f"{lid}: raw backtick in Lesson.Title")
        ex_out = (lesson.get("ExampleOutput") or "").strip()
        if not (lesson.get("Example") or "").strip() or not ex_out:
            failures.append(f"{lid}: Example and ExampleOutput must both be non-empty")
        if "..." in ex_out:
            failures.append(f"{lid}: ellipsis '...' found in ExampleOutput")

        sessions = lesson.get("Sessions") or []
        total_sessions += len(sessions)
        if lid in SPLIT_4_CHAPTERS and len(sessions) != 4:
            failures.append(f"{lid}: expected 4 foundation sessions, got {len(sessions)}")
        elif lid in SPLIT_3_CHAPTERS and len(sessions) != 3:
            failures.append(f"{lid}: expected 3 sessions, got {len(sessions)}")
        elif lid not in SPLIT_4_CHAPTERS and lid not in SPLIT_3_CHAPTERS and len(sessions) != 2:
            failures.append(f"{lid}: expected 2 sessions, got {len(sessions)}")

        if [s.get("ResumeIndex") for s in sessions] != list(range(len(sessions))):
            failures.append(f"{lid}: Session ResumeIndex must equal 0..{len(sessions)-1}")

        is_modular = bool((lesson.get("JobReady") or {}).get("UsesModularFlow"))
        acts = lesson.get("Activities") or []
        act_map = {a["Id"]: a for a in acts}
        if len(act_map) != len(acts):
            failures.append(f"{lid}: duplicate activity Id")

        if is_modular:
            if acts:
                failures.append(f"{lid}: modular v4 chapter must have 0 Activities/MCQs")
            if assess_map.get(lid):
                failures.append(f"{lid}: modular v4 chapter must have 0 StudyAssessments variants")
            lesson_dump = re.sub(r"\bAuthenticationTicket\b", "", json.dumps(lesson, ensure_ascii=False))
            if re.search(r"ticket|تیکت|TKT-|\bSLA\b", lesson_dump, re.IGNORECASE):
                failures.append(f"{lid}: modular v4 chapter still contains Ticketing/TKT/SLA reference")
        else:
            ch_guided_total = sum(1 for a in acts if a.get("Kind") == "choice")
            has_non_modular = True
            ch_guided_longest = sum(
                1 for a in acts
                if a.get("Kind") == "choice"
                and _clean_opt_len(a["Options"][int(a["Answers"][0])]) == max(_clean_opt_len(o) for o in a["Options"])
            )
            if ch_guided_total >= 2 and ch_guided_longest > 1:
                failures.append(f"{lid}: per-chapter guided longest-is-correct {ch_guided_longest}/{ch_guided_total} > 1")
            act_ids = [a["Id"] for a in acts]
            sess_act_ids = [aid for s in sessions for aid in s.get("ActivityIds") or []]
            if Counter(act_ids) != Counter(sess_act_ids):
                failures.append(f"{lid}: Teaching sessions must cover each activity once ({act_ids} vs {sess_act_ids})")

        for s_idx, s in enumerate(sessions):
            text = s.get("Text") or ""
            min_len = 800 if is_modular else 1100
            if len(text) < min_len:
                failures.append(f"{lid} S{s_idx}: session too short ({len(text)} < {min_len} chars)")
            h3_count = len(re.findall(r"(?m)^###\s+", text))
            if h3_count < 2:
                failures.append(f"{lid} S{s_idx}: needs >= 2 '### ' headings (got {h3_count})")
            if not re.search(r"(?m)^\s*(?:[-*•]|[0-9۰-۹]+[.)]|\|)", text):
                failures.append(f"{lid} S{s_idx}: needs >= 1 bullet/numbered list or table")
            stripped_code = re.sub(r"```[\s\S]*?```", "", text)
            if re.search(r"\bwhy\b", stripped_code, re.IGNORECASE):
                failures.append(f"{lid} S{s_idx}: stray English word 'why' in prose")
            for blk in stripped_code.split("\n\n"):
                b = blk.strip()
                if (
                    not b
                    or b.startswith("#")
                    or b.startswith("|")
                    or b.startswith(">")
                    or re.match(r"^\s*(?:[-*•]|[0-9۰-۹]+[.)])\s+", b)
                ):
                    continue
                if len(b) > 450:
                    failures.append(f"{lid} S{s_idx}: prose paragraph > 450 chars ({len(b)}): {b[:70]}...")
            if "- - " in text:
                failures.append(f"{lid} S{s_idx}: double bullet '- - ' in session text")
            if not (s.get("CommonMistake") or "").strip():
                failures.append(f"{lid} S{s_idx}: missing CommonMistake")
            if is_modular:
                if s.get("SessionType") != "Lesson":
                    failures.append(f"{lid} S{s_idx}: SessionType must be 'Lesson'")
                if (s.get("EstimatedMinutes") or 0) <= 0:
                    failures.append(f"{lid} S{s_idx}: EstimatedMinutes must be > 0")
                if s.get("Practice") is not None or (s.get("ActivityIds") or []):
                    failures.append(f"{lid} S{s_idx}: modular chapter must omit Practice and ActivityIds")
            else:
                p = s.get("Practice")
                if not p or not (p.get("Prompt") or "").strip() or not (p.get("Criteria") or "").strip():
                    failures.append(f"{lid} S{s_idx}: missing Practice")
                if not (s.get("ActivityIds") or []):
                    failures.append(f"{lid} S{s_idx}: session must map >= 1 ActivityId")

        for act in acts:
            ak = act["Kind"]
            seen_activity_kinds.add(ak)
            if "____" in (act.get("Code") or "") or "____" in (act.get("Prompt") or ""):
                failures.append(f"{lid}/{act['Id']}: invalid >=4 underscore blank '____'")
            if (act.get("Code") or "").startswith(("\n", "\r")) or (act.get("Code") or "").endswith(("\n", "\r")):
                failures.append(f"{lid}/{act['Id']}: leading/trailing newline in Activity Code")
            if "`" in (act.get("Placeholder") or ""):
                failures.append(f"{lid}/{act['Id']}: raw backtick in Activity Placeholder")
            if act.get("Prompt", "").rstrip().endswith("?"):
                failures.append(f"{lid}/{act['Id']}: ASCII '?' at end of Persian prompt")
            if ak != "choice" and act.get("OptionHints"):
                failures.append(f"{lid}/{act['Id']}: non-choice activity has OptionHints")
            if ak in ("fill-blank", "bug-line", "order", "match", "repair") and ASCII_TOKEN_RE.search(act.get("Title", "")):
                failures.append(f"{lid}/{act['Id']}: Fading Title '{act.get('Title')}' must be pure Persian")
            if ak == "choice":
                opts = act.get("Options", [])
                ans = int(act["Answers"][0])
                guided_total += 1
                guided_slots[ans] += 1
                lens = [_clean_opt_len(o) for o in opts]
                if lens[ans] == max(lens):
                    guided_longest += 1
            elif ak == "bug-line":
                lines = (act.get("Code") or "").splitlines()
                ln = int(act["Answers"][0])
                if len(lines) < 2 or not (1 <= ln <= len(lines)):
                    failures.append(f"{lid}/{act['Id']}: invalid bug-line {ln}")
                elif lines[ln - 1].strip().startswith("//"):
                    failures.append(f"{lid}/{act['Id']}: bug-line {ln} points to pure comment")
            elif ak == "order":
                opts = act.get("Options", [])
                if act.get("Answers", []) == [str(i) for i in range(len(opts))]:
                    failures.append(f"{lid}/{act['Id']}: identity order 0..{len(opts)-1}")
            elif ak == "match":
                rows = act.get("Rows", [])
                ans = act.get("Answers", [])
                if ans == [str(i) for i in range(len(rows))] or ans == [f"{i}:{i}" for i in range(len(rows))]:
                    failures.append(f"{lid}/{act['Id']}: identity match pairs")

        jr = lesson.get("JobReady") or {}
        if lid == "CSJ00":
            if not jr.get("IsFoundationPrimer"):
                failures.append("CSJ00 must have IsFoundationPrimer=True")
            if jr.get("Interview"):
                total_scenarios += 1
        else:
            if jr.get("IsFoundationPrimer"):
                failures.append(f"{lid} must have IsFoundationPrimer=False")
            primary = jr.get("Interview")
            extras = jr.get("AdditionalInterviews") or []
            if not extras:
                failures.append(f"{lid}: expected >= 1 AdditionalInterviews")
            for sc_idx, sc in enumerate([primary] + list(extras)):
                total_scenarios += 1
                if not sc or not (sc.get("Code") or "").strip():
                    failures.append(f"{lid} scenario[{sc_idx}]: empty Code")
                    continue
                if not (1 <= len(sc.get("FollowUps") or []) <= 2):
                    failures.append(f"{lid} scenario[{sc_idx}]: FollowUps count must be 1..2")
                if len((sc.get("ModelAnswer") or "").strip()) < 80:
                    failures.append(f"{lid} scenario[{sc_idx}]: ModelAnswer too short")
                rubric = sc.get("Rubric") or []
                if len(rubric) < 3 or sum(r.get("Weight", 0) for r in rubric) != 100:
                    failures.append(f"{lid} scenario[{sc_idx}]: invalid Rubric")
                if sum(1 for r in rubric if (r.get("RedFlagHint") or "").strip()) < 2:
                    failures.append(f"{lid} scenario[{sc_idx}]: Rubric needs >= 2 RedFlagHints")

        if is_modular:
            tools_parent = str(HERE.parent)
            if tools_parent not in sys.path:
                sys.path.insert(0, tools_parent)
            from modular_v4_validator import validate_modular_v4_chapter

            failures.extend(validate_modular_v4_chapter(lesson, assess_map))
            continue

        # Assessments (legacy unconverted chapters until Phase 2)
        variants = assess_map.get(lid) or []
        if len(variants) < 5:
            failures.append(f"{lid}: assessments need >= 5 variants")
            continue
        skills_ref = [q["Skill"] for q in variants[0]]
        if len(set(skills_ref)) != len(skills_ref) or len(skills_ref) < 2:
            failures.append(f"{lid}: variant 0 needs >= 2 distinct skills")
        seen_prompts = set()
        has_code_q = False
        ch_assess_longest = 0
        for v_idx, var in enumerate(variants):
            if [q["Skill"] for q in var] != skills_ref:
                failures.append(f"{lid}:v{v_idx}: skill sequence mismatch")
            for q_idx, q in enumerate(var):
                if q["Prompt"] in seen_prompts:
                    failures.append(f"{lid}:v{v_idx}:q{q_idx}: duplicate prompt in chapter")
                seen_prompts.add(q["Prompt"])
                if ASCII_TOKEN_RE.search(q["Skill"]):
                    failures.append(f"{lid}:v{v_idx}:q{q_idx}: Skill '{q['Skill']}' must be pure Persian")
                k = q["Kind"]
                if (q.get("Code") or "").startswith(("\n", "\r")) or (q.get("Code") or "").endswith(("\n", "\r")):
                    failures.append(f"{lid}:v{v_idx}:q{q_idx}: leading/trailing newline in Assessment Code")
                if "`" in (q.get("Placeholder") or ""):
                    failures.append(f"{lid}:v{v_idx}:q{q_idx}: raw backtick in Assessment Placeholder")
                if k in ("code-blank", "code-fix", "bug-line") and "`" in (q.get("Code") or ""):
                    failures.append(f"{lid}:v{v_idx}:q{q_idx}: raw backtick in code-quiz Code")
                if q["Prompt"].rstrip().endswith("?"):
                    failures.append(f"{lid}:v{v_idx}:q{q_idx}: ASCII '?' at end of Persian prompt")
                if k in ("code-blank", "code-fix", "bug-line"):
                    has_code_q = True
                if k == "code-blank":
                    if "____" in (q.get("Code") or "") or "____" in q["Prompt"]:
                        failures.append(f"{lid}:v{v_idx}:q{q_idx}: invalid >=4 underscore blank '____'")
                    if "___" not in f"{q['Prompt']}\n{q.get('Code', '')}" and "/*" not in (q.get("Code") or ""):
                        failures.append(f"{lid}:v{v_idx}:q{q_idx}: missing blank marker")
                elif k == "bug-line":
                    lines = (q.get("Code") or "").splitlines()
                    ln = int(q["Answer"])
                    if len(lines) < 2 or not (1 <= ln <= len(lines)):
                        failures.append(f"{lid}:v{v_idx}:q{q_idx}: invalid bug-line {ln}")
                    elif lines[ln - 1].strip().startswith("//"):
                        failures.append(f"{lid}:v{v_idx}:q{q_idx}: bug-line {ln} points to pure comment")
                elif k == "choice":
                    opts = q.get("Options", [])
                    hints = q.get("OptionHints", [])
                    ans_i = int(q["Answer"])
                    if len(opts) < 2 or len(hints) != len(opts):
                        failures.append(f"{lid}:v{v_idx}:q{q_idx}: invalid choice options/hints")
                    for hi, h in enumerate(hints):
                        if hi != ans_i and not h.strip():
                            failures.append(f"{lid}:v{v_idx}:q{q_idx}: missing hint at option {hi}")
                    assess_total += 1
                    assess_slots[ans_i] += 1
                    lens = [_clean_opt_len(o) for o in opts]
                    if lens[ans_i] == max(lens):
                        assess_longest += 1
                        ch_assess_longest += 1
                elif k == "order":
                    opts = q.get("Options", [])
                    if q["Answer"].split(",") == [str(i) for i in range(len(opts))]:
                        failures.append(f"{lid}:v{v_idx}:q{q_idx}: identity order permutation")
        if ch_assess_longest > 2:
            failures.append(f"{lid}: per-chapter assessment choice longest-is-correct {ch_assess_longest} > 2")
        if not has_code_q:
            failures.append(f"{lid}: missing code-based assessment question")

    if total_sessions != EXPECTED_TOTAL_SESSIONS:
        failures.append(f"Expected {EXPECTED_TOTAL_SESSIONS} sessions, got {total_sessions}")
    if total_scenarios != EXPECTED_SCENARIOS:
        failures.append(f"Expected {EXPECTED_SCENARIOS} interview scenarios, got {total_scenarios}")
    if has_non_modular:
        failures.append("All csharp-core chapters must be migrated to Modular v4")

    # Bundle-wide text hygiene: zero raw literal escapes, Arabic letters, formal plural, raw markdown leaks
    bundle = json.dumps([course, lessons, assess_map], ensure_ascii=False)
    shoma_pat = re.compile(
        r'(?:^|[\s،.:؛؟!\(\)\[\]«»"\'`—–\-])(شما|می‌توانید|می‌کنید|می‌دهید|می‌بینید|می‌زنید|دارید|هستید|باشید|کنید|دهید|ببرید|بفرستید|ننویسید|بنویسید|بزنید|شوید|ببینید|بگذارید|نگذارید|بگیرید|بسازید|بخوانید|بدهید|بگویید|بیایید|بفرمایید)(?=$|[\s،.:؛؟!\(\)\[\]«»"\'`—–\-])'
    )
    for m_sh in shoma_pat.finditer(bundle):
        failures.append(f"Shoma/formal-plural '{m_sh.group(1)}' near: {bundle[max(0,m_sh.start()-20):m_sh.end()+20]}")
    if BIDI_CONTROL_RE.search(bundle):
        failures.append("BiDi directional control char found in bundle")
    for phrase in LEGACY_UI_PHRASES:
        if phrase in bundle:
            failures.append(f"Legacy phrase found: {phrase}")
    if DIAGNOSIS_SPOILER_RE.search(bundle):
        failures.append("Diagnosis spoiler phrase found")
    m_np = NON_PERSIAN_RE.search(bundle)
    if m_np:
        failures.append(f"Non-Persian char U+{ord(m_np.group(0)):04X} near: {bundle[max(0,m_np.start()-20):m_np.end()+20]}")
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

    # Detect double-escaped unicode/newlines inside rendered strings
    def _scan_raw_escapes(node, path: str):
        if isinstance(node, dict):
            for k, v in node.items():
                _scan_raw_escapes(v, f"{path}.{k}")
        elif isinstance(node, list):
            for idx, v in enumerate(node):
                _scan_raw_escapes(v, f"{path}[{idx}]")
        elif isinstance(node, str) and ("\\u200" in node or "\\u06" in node):
            failures.append(f"Raw escaped unicode in {path}: {node[:80]}")

    _scan_raw_escapes(course, "course")
    _scan_raw_escapes(lessons, "lessons")
    _scan_raw_escapes(assess_map, "assess_map")

    rich_inline_re = re.compile(
        r"(`[^`\r\n]+`)|(\*\*(?=\S)(?:[^*\r\n]|\*(?!\*))+?(?<=\S)\*\*)|((?<![A-Za-z0-9_*])\*(?=\S)[^*\r\n]+?(?<=\S)\*(?![A-Za-z0-9_*]))"
    )
    skip_md_keys = {
        "Code", "Example", "ExampleOutput", "SolutionCode", "ReferenceFiles",
        "InitialExperimentCode", "ReadmeLogTemplate",
    }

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


def build_csharp_core() -> tuple[dict, list[dict], dict]:
    """Build, patch, and preflight-validate the csharp-core curriculum."""
    baseline = json.loads(BASELINE_PATH.read_text(encoding="utf-8"))
    course = copy.deepcopy(baseline["Course"])
    lessons = copy.deepcopy(baseline["Lessons"])
    assess = copy.deepcopy(baseline["StudyAssessments"])
    by_id = {l["Id"]: l for l in lessons}

    patches_p0_p2.apply(course, by_id, assess)
    patches_p2_p4.apply(course, by_id, assess)
    patches_pass2.apply(course, by_id, assess)
    patches_pass3.apply(course, by_id, assess)
    patches_pass4.apply(course, by_id, assess)
    pilot_csj18_v4.apply(by_id["CSJ18"], assess)
    modular_v4_labs_p0_p2.apply(by_id, assess)
    modular_v4_labs_p3_p4.apply(by_id, assess)
    modular_v4_wave5.apply(course, by_id, assess)

    course.pop("PlacementQuestions", None)
    ordered_lessons = [by_id[f"CSJ{i:02d}"] for i in range(27)]
    failures = validate_live_csharp(course, ordered_lessons, assess)
    if failures:
        print(f"CSHARP-CORE PREFLIGHT FAILED ({len(failures)}):")
        for msg in failures[:40]:
            print(" -", msg)
        sys.exit(1)

    course.pop("Track", None)
    for lesson in ordered_lessons:
        if lesson.get("JobReady"):
            lesson["JobReady"].pop("ProjectChecklist", None)
        for activity in lesson.get("Activities", []):
            activity.pop("CodeRoomTemplate", None)

    return course, ordered_lessons, {lid: assess[lid] for lid in sorted(assess.keys())}


def main() -> None:
    tools_dir = str(HERE.parent)
    if tools_dir not in sys.path:
        sys.path.insert(0, tools_dir)
    import build_core_pack
    build_core_pack.main()


if __name__ == "__main__":
    main()
