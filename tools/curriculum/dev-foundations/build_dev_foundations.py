"""Authoritative builder + preflight validator for dev-foundations (Track 0)."""
from __future__ import annotations

import json
import re
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
TOOLS_PARENT = HERE.parent
for p in (str(HERE), str(TOOLS_PARENT)):
    if p not in sys.path:
        sys.path.insert(0, p)

import chapter_dev00
from modular_v4_validator import validate_modular_v4_chapter

COURSE_ID = "dev-foundations"

COURSE = {
    "Id": COURSE_ID,
    "Title": "مسیر ۰ · مبانی ترمینال، فایل‌سیستم و .NET 10 CLI (شروع از صفر)",
    "DisplayTitle": "مسیر ۰ · مبانی ابزار کار و .NET 10 CLI برای شروع از صفر (فصل اول روی ShopCore)",
    "Summary": (
        "شروع گام‌به‌گام برای صفر دانش برنامه‌نویسی پیش از ورود به C# و REST API: "
        "کار با ترمینال، مسیرها، Exit Code، تفاوت SDK و Runtime، ساختار .slnx/.csproj و انتشار Release روی ShopCore "
        "(فصل‌های Git و Docker این مسیر در گام‌های بعدی اضافه می‌شوند)."
    ),
    "PlacementQuestions": [],
}

KEY_TERMS_MUST_BE_TAUGHT = [
    "Exit Code",
    "$LASTEXITCODE",
    "|| true",
    "Path.Combine",
    "SDK",
    "Runtime",
    ".slnx",
    ".csproj",
    "Directory.Build.props",
    "global.json",
    "Directory.Packages.props",
    "ProjectReference",
    "PackageReference",
    "NuGet",
    "bin/",
    "obj/",
    "project.assets.json",
    "deps.json",
    "runtimeconfig.json",
    "dotnet restore --force",
    "--no-restore",
    "--no-build",
    "NETSDK1047",
    "MSB3030",
    "Debug",
    "Release",
    "Framework-Dependent",
    "Self-Contained",
    "PublishTrimmed",
    "dotnet run app.cs",
]

NON_PERSIAN_RE = re.compile(r"[\u06C1\u064A\u0643\u0629\u0649\u06BE\u06D2\u0660-\u0669]")
COLLOQUIAL_RE = re.compile(r"(?<![\u0622-\u06CC])(?:خوندن|موندن|برگردوندن|جدان)(?=[\s.،؛:!؟»\r\n]|$)")
SHOMA_RE = re.compile(
    r"(?:^|[\s،.:؛؟!\(\)\[\]«»\"'`—–\-])"
    r"(شما|می‌توانید|می‌کنید|می‌دهید|می‌بینید|می‌زنید|دارید|هستید|باشید|کنید|دهید|ببرید|بفرستید|ننویسید|بنویسید|بزنید|شوید|ببینید|بگذارید|نگذارید|بگیرید|بسازید|بخوانید|بدهید|بگویید|بیایید|بفرمایید)"
    r"(?=$|[\s،.:؛؟!\(\)\[\]«»\"'`—–\-])"
)
BIDI_CONTROL_RE = re.compile(r"[\u200e\u200f\u202a-\u202e\u2066-\u2069]")
LIST_OR_TABLE_RE = re.compile(r"(?m)^\s*(?:[-*•]|[0-9۰-۹]+[.)]|\|)")
RICH_INLINE_RE = re.compile(
    r"(`[^`\r\n]+`)|(\*\*(?=\S)(?:[^*\r\n]|\*(?!\*))+?(?<=\S)\*\*)|((?<![A-Za-z0-9_*])\*(?=\S)[^*\r\n]+?(?<=\S)\*(?![A-Za-z0-9_*]))"
)


def _check_markdown_leaks(context: str, text: str | None, failures: list[str]) -> None:
    if not text:
        return
    no_code = re.sub(r"```[\s\S]*?```", "", text)
    for line in no_code.splitlines():
        rem = RICH_INLINE_RE.sub("", line)
        if "**" in rem or "`" in rem:
            failures.append(f"{context}: markdown leak in '{line.strip()[:80]}'")


def validate_dev_foundations(course: dict, lessons: list[dict], assess_map: dict) -> list[str]:
    failures: list[str] = []
    expected_ids = [f"DEV{i:02d}" for i in range(len(lessons))]
    if [l["Id"] for l in lessons] != expected_ids:
        failures.append(f"Expected dev-foundations IDs {expected_ids}, got {[l['Id'] for l in lessons]}")
    if course.get("PlacementQuestions"):
        failures.append("dev-foundations PlacementQuestions must be empty in Modular v4")

    pos_by_id = {l["Id"]: i for i, l in enumerate(lessons)}
    full_corpus_parts: list[str] = []

    for key in ("Title", "DisplayTitle", "Summary"):
        cval = course.get(key) or ""
        if NON_PERSIAN_RE.search(cval):
            failures.append(f"COURSE.{key}: contains non-Persian Arabic/Urdu letter or digit")
        if COLLOQUIAL_RE.search(cval):
            failures.append(f"COURSE.{key}: contains colloquial stem")
        if SHOMA_RE.search(cval):
            failures.append(f"COURSE.{key}: contains formal/plural shoma verb")
        if BIDI_CONTROL_RE.search(cval):
            failures.append(f"COURSE.{key}: contains bidi control character")
        _check_markdown_leaks(f"COURSE.{key}", cval, failures)

    for lesson in lessons:
        lid = lesson["Id"]
        for key in ("Title", "Summary", "Topics", "Objective"):
            _check_markdown_leaks(f"{lid}.{key}", lesson.get(key), failures)
        for pre in lesson.get("Prerequisites") or []:
            if pre not in pos_by_id or pos_by_id[pre] >= pos_by_id[lid]:
                failures.append(f"{lid}: invalid topological prerequisite '{pre}'")

        if "`" in (lesson.get("Title") or ""):
            failures.append(f"{lid}: raw backtick in Lesson.Title")
        if "..." in (lesson.get("ExampleOutput") or ""):
            failures.append(f"{lid}: ellipsis '...' in ExampleOutput")

        blob = json.dumps(lesson, ensure_ascii=False)
        if NON_PERSIAN_RE.search(blob):
            failures.append(f"{lid}: contains non-Persian Arabic/Urdu letter or Arabic-Indic digit")
        if COLLOQUIAL_RE.search(blob):
            failures.append(f"{lid}: contains colloquial stem")
        if SHOMA_RE.search(blob):
            failures.append(f"{lid}: contains formal/plural shoma verb")
        if BIDI_CONTROL_RE.search(blob):
            failures.append(f"{lid}: contains hidden bidi control character")
        if "\\u200" in blob.lower():
            failures.append(f"{lid}: contains escaped \\u200 sequence")

        sessions = lesson.get("Sessions") or []
        if [s.get("ResumeIndex") for s in sessions] != list(range(len(sessions))):
            failures.append(f"{lid}: Session ResumeIndex must equal 0..{len(sessions) - 1}")
        for s_idx, s in enumerate(sessions):
            text = s.get("Text") or ""
            full_corpus_parts.append(text)
            if len(text) < 2200:
                failures.append(f"{lid} S{s_idx}: session too shallow ({len(text)} < 2200 chars)")
            if len(re.findall(r"(?m)^###\s+", text)) < 2:
                failures.append(f"{lid} S{s_idx}: needs >= 2 '### ' headings")
            if not LIST_OR_TABLE_RE.search(text):
                failures.append(f"{lid} S{s_idx}: needs >= 1 bullet/numbered list or table")
            if "```output" not in text:
                failures.append(f"{lid} S{s_idx}: needs >= 1 realistic ```output``` block")
            stripped_code = re.sub(r"```[\s\S]*?```", "", text)
            if re.search(r"\bwhy\b", stripped_code, re.IGNORECASE):
                failures.append(f"{lid} S{s_idx}: stray English word 'why' in prose")
            if "- - " in stripped_code:
                failures.append(f"{lid} S{s_idx}: double bullet '- - '")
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
                    failures.append(f"{lid} S{s_idx}: prose paragraph > 450 chars ({len(b)})")
            if not (s.get("CommonMistake") or "").strip():
                failures.append(f"{lid} S{s_idx}: missing CommonMistake")
            if not (s.get("Goal") or "").strip():
                failures.append(f"{lid} S{s_idx}: missing Goal")
            _check_markdown_leaks(f"{lid}.S{s_idx}.Title", s.get("Title"), failures)
            _check_markdown_leaks(f"{lid}.S{s_idx}.Goal", s.get("Goal"), failures)
            _check_markdown_leaks(f"{lid}.S{s_idx}.CommonMistake", s.get("CommonMistake"), failures)
            _check_markdown_leaks(f"{lid}.S{s_idx}", text, failures)

        jr = lesson.get("JobReady") or {}
        if len(jr.get("RedFlags") or []) < 3:
            failures.append(f"{lid}: needs >= 3 RedFlags")
        for sc_idx, sc in enumerate([jr.get("Interview")] + list(jr.get("AdditionalInterviews") or [])):
            if not sc:
                continue
            if len((sc.get("ModelAnswer") or "").strip()) < 150:
                failures.append(f"{lid} scenario[{sc_idx}]: ModelAnswer too short")
            if "\\\\" in (sc.get("Code") or ""):
                failures.append(f"{lid} scenario[{sc_idx}]: double backslash in Interview.Code")
            for label, txt in [("MainQuestion", sc.get("MainQuestion") or "")] + [
                (f"FollowUp[{fi}]", f) for fi, f in enumerate(sc.get("FollowUps") or [])
            ]:
                if str(txt).rstrip().endswith("?"):
                    failures.append(f"{lid} scenario[{sc_idx}].{label}: ASCII '?' at end")
            rubric = sc.get("Rubric") or []
            if len(rubric) < 3 or sum(r.get("Weight", 0) for r in rubric) != 100:
                failures.append(f"{lid} scenario[{sc_idx}]: invalid Rubric count/sum")
            if sum(1 for r in rubric if (r.get("RedFlagHint") or "").strip()) < 2:
                failures.append(f"{lid} scenario[{sc_idx}]: Rubric needs >= 2 RedFlagHints")

        for field_name in ("CoreQuestion", "BigPicture", "ProblemSolved", "WhenNotToUse", "EssentialPrerequisitesNote", "ReviewDeepSummary"):
            _check_markdown_leaks(f"{lid}.{field_name}", jr.get(field_name), failures)
        for rf_i, rf in enumerate(jr.get("RedFlags") or []):
            _check_markdown_leaks(f"{lid}.RedFlags[{rf_i}]", rf, failures)
        for sc_idx, sc in enumerate([jr.get("Interview")] + list(jr.get("AdditionalInterviews") or [])):
            if not sc:
                continue
            _check_markdown_leaks(f"{lid}.IV[{sc_idx}].ScenarioTitle", sc.get("ScenarioTitle"), failures)
            _check_markdown_leaks(f"{lid}.IV[{sc_idx}].MainQuestion", sc.get("MainQuestion"), failures)
            _check_markdown_leaks(f"{lid}.IV[{sc_idx}].ModelAnswer", sc.get("ModelAnswer"), failures)
            for fu_i, fu in enumerate(sc.get("FollowUps") or []):
                _check_markdown_leaks(f"{lid}.IV[{sc_idx}].FollowUp[{fu_i}]", fu, failures)
            for rb_i, rb in enumerate(sc.get("Rubric") or []):
                _check_markdown_leaks(f"{lid}.IV[{sc_idx}].Rubric[{rb_i}].Criterion", rb.get("Criterion"), failures)
                _check_markdown_leaks(f"{lid}.IV[{sc_idx}].Rubric[{rb_i}].RedFlagHint", rb.get("RedFlagHint"), failures)
        for lb in lesson.get("PracticalLabs") or []:
            lbid = lb.get("Id") or "?"
            for lf in (
                "Title", "RequiredPackagesAndSetup", "PredictPrompt", "HowToRunAndObserve",
                "ExpectedInitialOutput", "FixOrNextMissionAndAcceptanceCriteria",
                "InterviewTrapHandsOnTest", "AntiPatternAndWhenNotToUse",
                "FailureModeAndEdgeCase", "TradeoffAndTestabilityCheck",
                "ReferenceSolutionSpoiler", "ReadmeLogTemplate",
            ):
                _check_markdown_leaks(f"{lid}/{lbid}.{lf}", lb.get(lf), failures)

        failures.extend(validate_modular_v4_chapter(lesson, assess_map))

    corpus = "\n".join(full_corpus_parts)
    for term in KEY_TERMS_MUST_BE_TAUGHT:
        if term.lower() not in corpus.lower():
            failures.append(f"dev-foundations missing key taught term: '{term}'")

    return failures


def build_dev_foundations() -> tuple[dict, list[dict], dict]:
    lessons = [chapter_dev00.build_dev00()]
    assess_map = {l["Id"]: [] for l in lessons}
    errs = validate_dev_foundations(COURSE, lessons, assess_map)
    if errs:
        raise RuntimeError(
            "dev-foundations validation failed:\n" + "\n".join(f" - {e}" for e in errs)
        )
    return COURSE, lessons, assess_map


if __name__ == "__main__":
    course, lessons, assess = build_dev_foundations()
    print(
        f"dev-foundations OK: Lessons={len(lessons)}, "
        f"Sessions={sum(len(l['Sessions']) for l in lessons)}, "
        f"SessionChars={sum(len(s['Text']) for l in lessons for s in l['Sessions'])}, "
        f"Labs={sum(len(l['PracticalLabs']) for l in lessons)}"
    )
