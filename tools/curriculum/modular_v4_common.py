"""Shared Modular v4 migration helpers (deticketize -> ShopCore, PRIMM labs, rubric links)."""
from __future__ import annotations

import copy
import os
import re
import subprocess
from pathlib import Path
from typing import Any

os.environ.setdefault("DOTNET_CLI_TELEMETRY_OPTOUT", "1")
os.environ.setdefault("DOTNET_NOLOGO", "1")

# Ordered phrase replacements eliminate all Ticketing terms cleanly while keeping ShopCore natural.
_PERSIAN_PHRASE_MAP: tuple[tuple[str, str], ...] = (
    ("سفارش/تیکت/پرداخت", "سفارش/سبد/پرداخت"),
    ("تیکت/پرداخت", "سفارش/پرداخت"),
    ("کاربر/تیکت", "کاربر/سفارش"),
    ("سیستم‌های تیکتینگ", "سامانه‌های ShopCore"),
    ("سیستم تیکتینگ", "سامانهٔ ShopCore"),
    ("سرویس تیکتینگ", "سرویس ShopCore"),
    ("پروژهٔ تیکتینگ", "پروژهٔ ShopCore"),
    ("سامانهٔ تیکتینگ", "سامانهٔ ShopCore"),
    ("بستر تیکتینگ", "بستر ShopCore"),
    ("مخزن تیکتینگ", "مخزن ShopCore"),
    ("تیکتینگِ", "فروشگاهیِ"),
    ("تیکتینگ‌اند", "فروشگاهی‌اند"),
    ("تیکتینگ", "فروشگاه ShopCore"),
    ("تمام مهلت‌های SLA", "تمام مهلت‌های تحویل"),
    ("محاسبهٔ SLA", "محاسبهٔ تخفیف"),
    ("فرمول محاسبه امتیاز SLA", "فرمول محاسبه امتیاز وفاداری سفارش"),
    ("فرمول SLA", "فرمول تخفیف"),
    ("ماشین‌حساب SLA", "ماشین‌حساب کارمزد"),
    ("جدول تنظیمات ثابت و SLA", "جدول تنظیمات ثابت و تخفیف"),
    ("بستن تیکت", "بستن سفارش"),
    ("ثبت تیکت", "ثبت سفارش"),
    ("تیکت‌های", "سفارش‌های"),
    ("تیکت‌هاست", "سفارش‌هاست"),
    ("تیکت‌ها", "سفارش‌ها"),
    ("تیکتی", "سفارشی"),
    ("تیکتِ", "سفارشِ"),
    ("تیکت", "سفارش"),
)

_ASCII_TOKEN_REPLACEMENTS: tuple[tuple[re.Pattern[str], str], ...] = (
    (re.compile(r"Tier-1 SLA Breach"), "Tier-1 Shipping Delay"),
    (re.compile(r"SLA Warning"), "Order Delay Warning"),
    (re.compile(r'"sla"'), '"express"'),
    (re.compile(r"\bTKT-"), "ORD-"),
    (re.compile(r"whsec_ticketing_prod_secret"), "whsec_shopcore_prod_secret"),
    (re.compile(r"ticketing_created_total"), "orders_created_total"),
    (re.compile(r"TicketingApiFactory"), "ShopCoreApiFactory"),
    (re.compile(r"TicketingWeb"), "ShopCoreWeb"),
    (re.compile(r"TicketingApi"), "ShopCoreApi"),
    (re.compile(r"Ticketing"), "ShopCore"),
    (re.compile(r"ticketing"), "shopcore"),
    (re.compile(r"FirstTicket"), "FirstOrder"),
    (re.compile(r"TICKET_ALREADY_CLOSED"), "ORDER_ALREADY_CLOSED"),
    (re.compile(r"TICKET"), "ORDER"),
    (re.compile(r"Tickets"), "Orders"),
    (re.compile(r"tickets"), "orders"),
    (re.compile(r"(?<!Authentication)Ticket"), "Order"),
    (re.compile(r"ticket"), "order"),
)


def deticketize_text(text: str) -> str:
    """Replace Ticketing/SLA domain terms and identifiers cleanly with ShopCore Order equivalents."""
    if not text or not re.search(r"ticket|تیکت|TKT-|\bSLA\b", text, re.IGNORECASE):
        return text
    out = text
    for old, new in _PERSIAN_PHRASE_MAP:
        out = out.replace(old, new)
    for pat, repl in _ASCII_TOKEN_REPLACEMENTS:
        out = pat.sub(repl, out)
    return out


def deticketize_obj(obj: Any) -> Any:
    """Recursively deticketize strings inside dicts/lists without mutating input structure."""
    if isinstance(obj, str):
        return deticketize_text(obj)
    if isinstance(obj, list):
        return [deticketize_obj(item) for item in obj]
    if isinstance(obj, dict):
        return {k: deticketize_obj(v) for k, v in obj.items()}
    return obj


def estimate_session_minutes(text: str, is_primer: bool = False) -> int:
    """Estimate realistic reading + trace minutes for a modular teaching session."""
    length = len(text or "")
    base = 10 if is_primer else 12
    if length >= 3600:
        return base + 6
    if length >= 2800:
        return base + 4
    if length >= 2000:
        return base + 2
    return base


def derive_api_namespace(isolated_module_path: str) -> str:
    """Derive canonical ShopCore.Api namespace directly from IsolatedModulePath."""
    norm = isolated_module_path.replace("\\", "/").strip()
    prefix = "src/ShopCore.Api/"
    if not norm.startswith(prefix) or not norm.endswith(".cs") or "/" not in norm[len(prefix):]:
        raise ValueError(f"IsolatedModulePath must live under '{prefix}<Feature>/.../*.cs', got {isolated_module_path!r}")
    rel_dir = norm[len(prefix):].rsplit("/", 1)[0]
    return "ShopCore.Api." + rel_dir.replace("/", ".")


def derive_test_namespace_and_path(isolated_module_path: str, test_class_name: str) -> tuple[str, str]:
    """Derive matching ShopCore.Tests namespace and .cs file path from IsolatedModulePath."""
    norm = isolated_module_path.replace("\\", "/").strip()
    prefix = "src/ShopCore.Api/"
    rel_dir = norm[len(prefix):].rsplit("/", 1)[0]
    return "ShopCore.Tests." + rel_dir.replace("/", "."), f"tests/ShopCore.Tests/{rel_dir}/{test_class_name}.cs"


def make_lab(
    lab_id: str,
    title: str,
    lab_tier: str,
    lab_archetype: str,
    estimated_minutes: int,
    sort_order: int,
    isolated_module_path: str,
    linked_lesson_resume_indices: list[int],
    packages: str,
    predict_prompt: str,
    initial_code: str,
    expected_initial_output: str,
    fix_mission: str,
    reference_solution: str,
    unit_tests: str,
    *,
    initial_tests: str | None = None,
    investigate_steps: list[str] | tuple[str, ...] | str | None = None,
    modify_task: str | None = None,
    make_challenge: str | None = None,
    requires_docker_db: bool = False,
    allow_distinct_ref_signature: bool = False,
    setup_files: str | None = None,
    trap_test: str | None = None,
    anti_pattern: str | None = None,
    failure_mode: str | None = None,
    tradeoff: str | None = None,
    test_filter: str | None = None,
) -> dict[str, Any]:
    """Construct a complete Modular v4 PRIMM PracticalLab entry aligned with ShopCore & xUnit."""
    pkg_text = packages.strip()
    if setup_files:
        pkg_text += "\n\n" + setup_files.strip()

    filter_name = test_filter or (lab_id.replace("-LAB-", "Lab").replace("-", "") + "Tests")
    base_filter = filter_name[:-5] if filter_name.endswith("Tests") else filter_name
    init_filter = f"{base_filter}InitialTests"

    if initial_tests and initial_tests.strip():
        _, init_test_rel = derive_test_namespace_and_path(isolated_module_path, init_filter)
        infra_note = (
            "نیازمند اجرای سرویس‌های `Postgres/Redis` در مخزن `ShopCore`"
            if requires_docker_db
            else "بدون نیاز به Docker، دیتابیس یا Redis — اجرای آنی روی `.NET SDK`"
        )
        how_to_run = (
            f"۱. فایل اولیه در `samples/ShopCore/{isolated_module_path}` و تست مشاهدهٔ رفتار در `samples/ShopCore/{init_test_rel}` آماده است ({infra_note}).\n"
            f"۲. ترمینال را در پوشهٔ اصلی مخزن باز کن (یا اگر از قبل داخل `samples/ShopCore` هستی خط `cd` را نزن) و دستور زیر را اجرا کن تا نتیجهٔ واقعی پیش از اصلاح را ببینی:\n\n"
            f"```bash\n"
            f"cd samples/ShopCore\n"
            f"dotnet test tests/ShopCore.Tests --filter {init_filter}\n"
            f"```\n\n"
            f"### کد تست مشاهدهٔ اولیه (`xUnit` — پیش از اصلاح)\n\n"
            f"```csharp\n{initial_tests.strip()}\n```\n\n"
            "این تست عمداً رفتار اولیهٔ کد را ثبت می‌کند؛ پس از اصلاح کد در مرحلهٔ ۴، فایل تست پذیرش مرحلهٔ ۴ را بساز (و در صورت خطای کامپایل روی امضای قدیمی، فایل تست اولیهٔ بالا را با آن جایگزین کن) تا نتیجهٔ درست تأیید شود."
        )
    else:
        how_to_run = (
            f"۱. فایل آزمایش را در مسیر `{isolated_module_path}` داخل مخزن `ShopCore` قرار بده و اجرا کن.\n"
            f"۲. پیش از اجرای کد آزمایشی یا دستور `dotnet test tests/ShopCore.Tests --filter {filter_name}`، نتیجهٔ Initial را حدس بزن.\n"
            "۳. پس از ثبت پیش‌بینی، اصلاح را اعمال کن و با اجرای تست xUnit قبولی معیار پذیرش را ببین."
        )

    if investigate_steps is not None or modify_task is not None or make_challenge is not None:
        if isinstance(investigate_steps, (list, tuple)):
            inv_body = "\n".join(f"- {str(step).strip()}" for step in investigate_steps if str(step).strip())
        else:
            inv_body = (investigate_steps or "").strip()
        mod_body = (modify_task or fix_mission).strip()
        make_body = (make_challenge or "").strip()
        mission_text = (
            "### ۱. بررسی ریشه (Investigate)\n\n"
            f"{inv_body}\n\n"
            "### ۲. اصلاح هدفمند (Modify)\n\n"
            f"{mod_body}\n\n"
            "### ۳. ساخت و انتقال (Make)\n\n"
            f"{make_body}"
        )
    else:
        mission_text = fix_mission.strip()

    ref_spoiler = (
        "### کد اصلاح‌شده و استاندارد\n\n"
        f"```csharp\n{reference_solution.strip()}\n```\n\n"
        "### تست‌های تأیید (xUnit)\n\n"
        f"```csharp\n{unit_tests.strip()}\n```"
    )

    if initial_tests and lab_tier == "MicroLab":
        readme_template = (
            f"- [{lab_id}] مشاهدهٔ `{init_filter}` ثبت شد، `{isolated_module_path}` اصلاح گردید و تمرین `Make` در `ShopCore` پیاده شد."
        )
    elif initial_tests:
        readme_template = (
            f"### گزارش مهندسی {lab_id}: {title}\n"
            f"- **ماژول:** `{isolated_module_path}`\n"
            "- **شواهد پیش از اصلاح (`Run`):** (مقدار اندازه‌گیری‌شده پیش از تغییر)\n"
            f"- **نتیجهٔ پس از اصلاح (`Modify` و `Make`):** پاس شدن `{filter_name}` و تست انتقال در `ShopCore`"
        )
    else:
        readme_template = (
            f"### گزارش آزمایش {lab_id}: {title}\n"
            f"- **ماژول آزمایش:** `{isolated_module_path}`\n"
            "- **مشاهدهٔ اولیه:** (نتیجهٔ پیش‌بینی در برابر خروجی واقعی قبل از اصلاح)\n"
            f"- **اصلاح و نتیجهٔ تست:** اجرای موفق `dotnet test tests/ShopCore.Tests --filter {filter_name}`"
        )

    optional_pairs: list[tuple[str, str | None]] = [
        ("InterviewTrapHandsOnTest", trap_test.strip() if trap_test and trap_test.strip() else None),
        ("AntiPatternAndWhenNotToUse", anti_pattern.strip() if anti_pattern and anti_pattern.strip() else None),
        ("FailureModeAndEdgeCase", failure_mode.strip() if failure_mode and failure_mode.strip() else None),
        ("TradeoffAndTestabilityCheck", tradeoff.strip() if tradeoff and tradeoff.strip() else None),
    ]
    if lab_tier == "MicroLab":
        kept = 0
        normalized: dict[str, str | None] = {}
        for k, v in optional_pairs:
            if v is not None and kept < 2:
                normalized[k] = v
                kept += 1
            else:
                normalized[k] = None
    else:
        normalized = dict(optional_pairs)

    return {
        "Id": lab_id,
        "Title": title.strip(),
        "LabTier": lab_tier,
        "LabArchetype": lab_archetype,
        "EstimatedMinutes": estimated_minutes,
        "SortOrder": sort_order,
        "IsolatedModulePath": isolated_module_path,
        "LinkedLessonResumeIndices": list(linked_lesson_resume_indices),
        "RequiredPackagesAndSetup": pkg_text,
        "PredictPrompt": predict_prompt.strip(),
        "InitialExperimentCode": initial_code.strip(),
        "HowToRunAndObserve": how_to_run,
        "ExpectedInitialOutput": expected_initial_output.strip(),
        "FixOrNextMissionAndAcceptanceCriteria": mission_text,
        "InterviewTrapHandsOnTest": normalized["InterviewTrapHandsOnTest"],
        "AntiPatternAndWhenNotToUse": normalized["AntiPatternAndWhenNotToUse"],
        "FailureModeAndEdgeCase": normalized["FailureModeAndEdgeCase"],
        "TradeoffAndTestabilityCheck": normalized["TradeoffAndTestabilityCheck"],
        "ReferenceSolutionSpoiler": ref_spoiler,
        "ReadmeLogTemplate": readme_template,
    }


def apply_modular_v4_to_lesson(
    lesson: dict[str, Any],
    assess_map: dict[str, Any],
    spec: dict[str, Any],
) -> None:
    """Upgrade a v3 lesson in-place to Modular v4 (deticketized, briefing, 0 MCQs, labs, rubric links)."""
    lid = lesson["Id"]
    is_primer = bool((lesson.get("JobReady") or {}).get("IsFoundationPrimer"))

    # 1. Deticketize all text fields cleanly
    for key in ("Title", "Summary", "Topics", "Objective", "Example", "ExampleOutput"):
        if key in lesson and isinstance(lesson[key], str):
            lesson[key] = deticketize_text(lesson[key])

    lesson["Sessions"] = deticketize_obj(lesson.get("Sessions") or [])
    lesson["JobReady"] = deticketize_obj(lesson.get("JobReady") or {})

    from followups_v4 import apply_followups_to_lesson
    apply_followups_to_lesson(lid, lesson)

    # Optional explicit output/code adjustments if deticketizing altered measured string lengths
    for out_patch in spec.get("session_text_patches") or []:
        s_idx, old_txt, new_txt = out_patch
        lesson["Sessions"][s_idx]["Text"] = lesson["Sessions"][s_idx]["Text"].replace(old_txt, new_txt, 1)
    if "example_output_override" in spec:
        lesson["ExampleOutput"] = spec["example_output_override"]

    # 2. Remove MCQs & Practice from sessions and chapter
    lesson["Activities"] = []
    assess_map[lid] = []

    sessions = lesson["Sessions"]
    active_resume_indices = [s.get("ResumeIndex", idx) for idx, s in enumerate(sessions)]
    explicit_mins = spec.get("session_minutes") or []
    for idx, s in enumerate(sessions):
        s["SessionType"] = "Lesson"
        s["EstimatedMinutes"] = (
            explicit_mins[idx]
            if idx < len(explicit_mins)
            else estimate_session_minutes(s.get("Text", ""), is_primer=is_primer)
        )
        s["Practice"] = None
        s["ActivityIds"] = []
        s["IsDeprecated"] = False

    # 3. Populate JobReady Modular v4 metadata
    jr = lesson["JobReady"]
    jr["UsesModularFlow"] = True
    jr.pop("ProjectChecklist", None)
    jr["BriefingEstimatedMinutes"] = spec.get("briefing_minutes", 6)
    jr["InterviewEstimatedMinutes"] = spec.get("interview_minutes", 20)
    jr["CoreQuestion"] = spec["core_question"].strip()
    jr["BigPicture"] = spec["big_picture"].strip()

    # 4. Attach PracticalLabs & map every Rubric criterion -> valid Lesson & Lab
    labs = copy.deepcopy(spec["labs"])
    lesson["PracticalLabs"] = labs
    lab_ids = [lb["Id"] for lb in labs]

    lab_primary_session = {
        lb["Id"]: (lb["LinkedLessonResumeIndices"][0] if lb.get("LinkedLessonResumeIndices") else active_resume_indices[0])
        for lb in labs
    }
    explicit_links = spec.get("rubric_links") or {}

    scenarios = []
    if jr.get("Interview"):
        scenarios.append((0, jr["Interview"]))
    for extra_i, sc in enumerate(jr.get("AdditionalInterviews") or [], 1):
        scenarios.append((extra_i, sc))

    for sc_idx, sc in scenarios:
        rubric = sc.get("Rubric") or []
        custom_map = explicit_links.get(sc_idx)
        if rubric and (not custom_map or len(custom_map) < len(rubric)):
            raise ValueError(
                f"{lid} scenario {sc_idx} lacks complete spec['rubric_links'] "
                f"(expected {len(rubric)}, got {len(custom_map or [])})"
            )
        for rb_idx, rb in enumerate(rubric):
            target_lesson, target_lab = custom_map[rb_idx]
            rb["LinkedLessonResumeIndex"] = target_lesson
            rb["LinkedLabId"] = target_lab


def sandbox_dotnet_env(work: Path) -> tuple[dict[str, str], Path | None]:
    """Build hermetic env vars and local-cache NuGet.Config inside work dir for sandboxed dotnet runs."""
    env = os.environ.copy()
    env["DOTNET_CLI_TELEMETRY_OPTOUT"] = "1"
    env["DOTNET_NOLOGO"] = "1"
    env["DOTNET_CLI_DO_NOT_USE_MSBUILD_SERVER"] = "1"
    env["DOTNET_CLI_USE_MSBUILD_SERVER"] = "0"
    env["MSBUILDDISABLENODEREUSE"] = "1"
    env["UseSharedCompilation"] = "false"
    appdata = work / ".appdata"
    appdata.mkdir(parents=True, exist_ok=True)
    env["APPDATA"] = str(appdata)
    local_nuget = Path.home() / ".nuget" / "packages"
    if not local_nuget.exists():
        return env, None
    env["NUGET_PACKAGES"] = str(local_nuget)
    cfg = work / "NuGet.Config"
    cfg.write_text(
        f"""<?xml version="1.0" encoding="utf-8"?>
<configuration>
  <packageSources>
    <clear />
    <add key="local-cache" value="{local_nuget}" />
  </packageSources>
</configuration>""",
        encoding="utf-8",
    )
    return env, cfg


def restore_offline(target: Path, work: Path) -> dict[str, str]:
    """Restore a .csproj/.slnx hermetically using the local NuGet cache when available."""
    env, cfg = sandbox_dotnet_env(work)
    cmd = ["dotnet", "restore", str(target), "--nologo", "-m:1"]
    if cfg is not None:
        cmd.extend(["--configfile", str(cfg), "-p:RestoreIgnoreFailedSources=true"])
    res = subprocess.run(cmd, env=env, capture_output=True, text=True, encoding="utf-8", errors="replace")
    if res.returncode != 0 and cfg is not None:
        res2 = subprocess.run(
            ["dotnet", "restore", str(target), "--nologo", "-m:1"],
            env=env,
            capture_output=True,
            text=True,
            encoding="utf-8",
            errors="replace",
        )
        if res2.returncode != 0:
            raise RuntimeError(f"dotnet restore failed for {target}:\n{res.stdout}\n{res.stderr}\n---\n{res2.stdout}\n{res2.stderr}")
    elif res.returncode != 0:
        raise RuntimeError(f"dotnet restore failed for {target}:\n{res.stdout}\n{res.stderr}")
    return env
