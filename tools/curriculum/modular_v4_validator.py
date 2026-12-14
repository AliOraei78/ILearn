"""Shared validation helpers for modular v4 (ChapterBriefing -> Lessons -> PracticalLabs -> Interview/Test-Out) chapters."""
import gzip
import json
import re
import sys
from pathlib import Path

from modular_v4_common import derive_api_namespace, derive_test_namespace_and_path


VALID_LAB_TIERS = {"MicroLab", "CrisisLab"}
VALID_LAB_ARCHETYPES = {"TechniqueVsWithout", "BugAndFix", "PerformanceBenchmark", "ComparisonXY"}
REQUIRED_LAB_FIELDS = (
    "Id",
    "Title",
    "IsolatedModulePath",
    "RequiredPackagesAndSetup",
    "PredictPrompt",
    "HowToRunAndObserve",
    "ExpectedInitialOutput",
    "FixOrNextMissionAndAcceptanceCriteria",
    "ReferenceSolutionSpoiler",
    "ReadmeLogTemplate",
)
OPTIONAL_LAB_FIELDS = (
    "InterviewTrapHandsOnTest",
    "AntiPatternAndWhenNotToUse",
    "FailureModeAndEdgeCase",
    "TradeoffAndTestabilityCheck",
)

_SPOILER_TITLE_RE = re.compile(
    r"(?:حذف\s+(?:خطای|باگ|تخصیص|اعتماد|مخفی‌سازی|وضعیت محلی|ضدالگو|Async|Boxing|نشت|کوئری‌های تکراری|کوئری‌های\s+N\+1|Sync-over-Async|خطر)|"
    r"رفع\s+(?:باگ|خطای|ضدالگوی|مقایسهٔ|دام|Data\s*Drift|Race)|"
    r"کشف\s+(?:خطای|کپی|حفره)|"
    r"پیشگیری از\s+(?:مسمومیت|خطای|Socket|Stale)|"
    r"مسمومیت\s+دائمی|"
    r"جلوگیری از\s+(?:پاک‌شدن|ساخت|Lost Update|قحطی|حملهٔ\s*DoS|ID Enumeration)|"
    r"مسدود(?:سازی|کردن)|"
    r"بستن\s+(?:حفره|نفوذ|جعل|دسترسی|نشت|BFLA|سقف)|"
    r"مخفی‌سازی\s+متد|به‌جای\s+`?override`?|با\s+`?decimal`?|با\s+`?StringBuilder`?|با\s+`?OrdinalIgnoreCase`?|"
    r"با\s+`?IServiceScopeFactory`?|با\s+`?Result<T>`?|با\s+`?FrozenSet`?|با\s+`?RightJoin`?|با\s+`?SemaphoreSlim`?|"
    r"با\s+`?Interlocked\.Increment`?|با\s+`?Lazy<Task<T>>`?|با\s+`?Channel\.CreateBounded`?|با\s+`?ReadOnlySpan`?|"
    r"با\s+`?DataLoader`?|با\s+`?KnownProxies`?|با\s+`?DisableForUnsafeHttpMethods`?|با\s+`?EvictByTagAsync`?|"
    r"!=\s*0\.3|200\s*\{\s*ok:\s*false)",
    re.IGNORECASE,
)

_INVESTIGATE_SELF_ANSWER_RE = re.compile(
    r"(?:\؟\s*(?:بله|خیر)\b|مثال:\s*خیر|می‌سازد!\)|چه عددی\s*\([0-9۰-۹]+\)\s*می‌شود|\*\*بله\*\*|\*\*خیر\*\*|\(چون\s+[^\)]{10,}\))",
    re.IGNORECASE,
)

_PASSIVE_ESSAY_START_RE = re.compile(
    r"^\s*[-*•]\s*(?:توضیح\s+(?:بده|ده)|چرا\s+(?!با\s+(?:حذف|تغییر|برداشتن|افزودن|ارسال|گذاشتن|جایگزینی))|مقایسه\s+کن\b|فکر\s+کن\b|در\s+ذهن\b|ببین\s+چرا\b|بررسی\s+کن\s+چرا)",
    re.IGNORECASE,
)

_DEAD_DISCARD_STUB_RE = re.compile(
    r"^\s*_\s*=\s*(?:[A-Za-z_][A-Za-z0-9_.]*|\([^)]+\))\s*;",
    re.MULTILINE,
)

_SPOILER_COMMENT_RE = re.compile(
    r"(باگ|اشتباه|غلط|نقص|تله|ضد\s*الگو|فراموشی|کپی دفاعی|غیر[\s-]*readonly|حفره|آسیب\s*پذیر|ناامن|افشا|گم\s*شد|نشت|"
    r"\b(?:bug|buggy|anti[\s-]?pattern|trap|wrong|broken|vulnerable|unsafe|defensive|leak|fix|todo|bad|fail|slow|spoiler|poison|racy|race|deadlock|starvation|elision)\b)",
    re.IGNORECASE,
)

_SPOILER_TYPE_NAME_RE = re.compile(
    r"^(?:Buggy|Broken|Wrong|Unsafe|Leaky|Bad(?!Request)|Vulnerable|Trap|Pitfall|Naive|Flaky|Racy|Slow|Ignorant|Monolithic|"
    r"Fragile|Brittle|Initial|Unvalidated|Unswapped|LastWriterWins|NonIdempotent|DuplicateCheckRace|"
    r"DefaultClockSkew|NonRotating|ExposedProd|BlockingExport|PseudoAsync|SkipAuth|WildcardCreds|CascadingRestart|"
    r"HighCardinalityTrap|Untracked|LostInnerExceptions|DeferredThrow|DoubleEnumeration|ClientEval|LohAllocating|"
    r"StatefulNode|Legacy|BoplaVulnerable|Muted|SilentBroken|PoisonedStatic|Deadlock|"
    r"Anti|Strict|Safe(?!ty)|Explicit|Deterministic|FailFast|LowCardinality|Captive|EnvironmentSafe|BreachSafe|Secure(?!Cookie)|AtomicUnique)"
    r"|(?:Fix$|AntiStampede)"
)

_IGNORE_PREDICT_TOKENS = {
    "in", "ref", "out", "var", "dynamic", "static", "readonly", "struct", "class", "record", "interface", "enum",
    "async", "void", "await", "null", "true", "false", "using", "new", "return", "throw", "try", "catch", "finally",
    "public", "private", "internal", "protected", "sealed", "override", "virtual", "abstract", "this", "base",
    "string", "int", "long", "decimal", "double", "float", "bool", "byte", "char", "object", "nint", "nuint",
    "Task", "ValueTask", "List", "Dictionary", "HashSet", "IEnumerable", "IQueryable", "IAsyncEnumerable",
    "IDisposable", "IAsyncDisposable", "CancellationToken", "OperationCanceledException", "NullReferenceException",
    "InvalidOperationException", "ArgumentException", "ArgumentNullException", "TypeInitializationException",
    "RuntimeBinderException", "ArrayTypeMismatchException", "ObjectDisposedException", "AggregateException",
    "DbUpdateConcurrencyException", "Span", "ReadOnlySpan", "Memory", "StringBuilder", "ArrayPool", "Channel",
    "BoundedChannel", "Lazy", "SemaphoreSlim", "Interlocked", "Volatile", "Lock", "FrozenSet", "FrozenDictionary",
    "AsReadOnly", "JsonDocument", "JsonNode", "JsonElement", "JsonSerializer", "JsonSerializerOptions",
    "TimeProvider", "FakeTimeProvider", "DateTimeOffset", "DateTime", "TimeZoneInfo", "StringComparison",
    "OrdinalIgnoreCase", "InvariantCulture", "SearchValues", "GeneratedRegex", "Parallel", "ForEachAsync",
    "SocketsHttpHandler", "PooledConnectionLifetime", "IHttpClientFactory", "Results", "TypedResults", "DefaultHttpContext",
    "TestServer", "WebApplication", "ProblemDetails", "ValidationProblem", "IExceptionHandler", "IEndpointFilter",
    "IAuthorizationService", "IHttpContextAccessor", "IServiceScopeFactory", "IMiddleware", "AsParameters",
    "HybridCache", "OutputCache", "EvictByTagAsync", "ValidateOnStart", "ForwardedHeadersOptions", "KnownProxies",
    "ApplicationStopping", "DataLoader", "HealthChecks", "ClockSkew", "FixedTimeEquals", "AsNoTracking",
    "ToQueryString", "CountAsync", "ToListAsync", "LeftJoin", "RightJoin", "HasQueryFilter", "IgnoreQueryFilters",
    "CreateLinkedTokenSource", "RunContinuationsAsynchronously", "Extension", "Method", "Instance", "Static",
    "ShopCore", "Order", "Orders", "OrderItem", "OrderItems", "Product", "Products", "Payment", "Payments",
    "User", "Users", "StoreDbContext", "BogusSeeder", "xUnit", "Fact", "Theory", "InlineData", "Assert",
    "GET", "POST", "PUT", "PATCH", "DELETE", "OPTIONS", "HEAD", "HTTP", "HTTPS", "JSON", "SQL", "LINQ",
    "NRT", "DTO", "LOH", "GC", "JIT", "BOLA", "IDOR", "BFLA", "BOPLA", "CORS", "CSRF", "PKCE", "JWT", "HMAC",
    "REST", "GraphQL", "BREACH", "OpenAPI", "Scalar", "Swagger", "Redis", "Postgres", "PostgreSQL", "Docker",
    "PRIMM", "RFC", "URI", "URL", "ETag", "CSP", "TLS", "DNS", "TCP", "CPU", "I/O", "DB", "ID", "API",
    "FormatException", "KeyNotFoundException", "StackTrace", "ExpandoObject", "GC", "GetAllocatedBytesForCurrentThread",
    "Scoped", "Singleton", "Transient", "Clear", "Contains", "GetField", "IsLiteral", "IsInitOnly",
    "Property", "List", "Pattern", "Matching", "Switch", "ValueTuple", "Tuple", "Record", "Nullable",
    "LEFT", "RIGHT", "INNER", "OUTER", "CROSS", "JOIN", "SELECT", "FROM", "WHERE", "ORDER", "GROUP", "BY",
    "LIMIT", "TOP", "OFFSET", "FETCH", "INSERT", "UPDATE", "DELETE", "INDEX", "INCLUDE", "UNIQUE", "PRIMARY",
    "KEY", "NULL", "NOT", "AND", "OR", "ASC", "DESC", "BEGIN", "COMMIT", "TRANSACTION", "REPEATABLE", "SNAPSHOT",
}


def _extract_comments(code: str) -> list[str]:
    comments: list[str] = []
    for m in re.finditer(r"//([^\n]*)|/\*([\s\S]*?)\*/", code):
        comments.append((m.group(1) or m.group(2) or "").strip())
    return comments


def _extract_namespaces(code: str) -> list[str]:
    return re.findall(r"\bnamespace\s+([A-Za-z_][A-Za-z0-9_.]*)", code)


def _extract_declared_types(code: str) -> list[str]:
    return re.findall(
        r"\b(?:class|struct|record|interface|enum)\s+([A-Za-z_][A-Za-z0-9_]*)",
        re.sub(r"\brecord\s+(?:struct|class)\b", "record", code),
    )


def _extract_backtick_identifiers(prompt: str) -> list[str]:
    tokens: list[str] = []
    for raw in re.findall(r"`([^`\r\n]+)`", prompt):
        s = raw.strip()
        if s.startswith(("/", "dotnet ", "curl ", "http", "Content-Type", "If-", "Cache-Control", "Retry-After",
                         "X-", "SetIsOriginAllowed", "AllowCredentials", "Authorization:", "Strict-Transport",
                         "Vary", "Deprecation", "Sunset", "Location", "Accept", ".NET", "EF Core", "O(")):
            continue
        # Strip quoted string literals and invocation args / generics cleanly
        cleaned = re.sub(r'"[^"]*"', "", s)
        cleaned = re.sub(r"\([^)]*\)", "", cleaned)
        cleaned = re.sub(r"<[^>]*>", "", cleaned)
        for part in re.findall(r"\b[A-Za-z_][A-Za-z0-9_]*\b", cleaned):
            if part in _IGNORE_PREDICT_TOKENS or part.isdigit() or len(part) <= 1:
                continue
            tokens.append(part)
    return list(dict.fromkeys(tokens))


def validate_primm_compliance(lesson: dict) -> list[str]:
    """Enforce deep PRIMM pedagogical & technical quality invariants on all PracticalLabs in a lesson."""
    failures: list[str] = []
    lid = lesson["Id"]
    for lab in lesson.get("PracticalLabs") or []:
        lab_id = lab.get("Id") or "?"
        lab_title = (lab.get("Title") or "").strip()
        prefix = f"{lid}/{lab_id}"
        init_code = (lab.get("InitialExperimentCode") or "").strip()
        setup_code = lab.get("RequiredPackagesAndSetup") or ""
        predict = lab.get("PredictPrompt") or ""
        how_to_run = lab.get("HowToRunAndObserve") or ""
        fix_mission = lab.get("FixOrNextMissionAndAcceptanceCriteria") or ""
        spoiler = lab.get("ReferenceSolutionSpoiler") or ""
        readme = lab.get("ReadmeLogTemplate") or ""
        iso_path = (lab.get("IsolatedModulePath") or "").strip()

        if _SPOILER_TITLE_RE.search(lab_title):
            failures.append(f"{prefix}: Lab.Title spoils Predict/solution: '{lab_title}'")

        if not init_code:
            failures.append(f"{prefix}: missing InitialExperimentCode")
            continue

        # 1. Zero spoiler comments in InitialExperimentCode
        for cm in _extract_comments(init_code):
            if _SPOILER_COMMENT_RE.search(cm):
                failures.append(f"{prefix}: spoiler comment in InitialExperimentCode: '{cm[:80]}'")

        # 2. Zero spoiler type names or dead discard stubs in InitialExperimentCode
        init_types = _extract_declared_types(init_code)
        for tname in init_types:
            if _SPOILER_TYPE_NAME_RE.search(tname):
                failures.append(f"{prefix}: spoiler type name '{tname}' in InitialExperimentCode")
        if _DEAD_DISCARD_STUB_RE.search(init_code):
            failures.append(f"{prefix}: dead parameter discard stub ('_ = ...;') in InitialExperimentCode")

        # 3. Path <-> Namespace exact alignment across Init, InitialTests, Ref, FinalTests
        try:
            exp_api_ns = derive_api_namespace(iso_path)
            exp_test_ns, _ = derive_test_namespace_and_path(iso_path, "DummyTests")
        except ValueError as ex:
            failures.append(f"{prefix}: {ex}")
            exp_api_ns = None
            exp_test_ns = None

        if exp_api_ns:
            init_ns = _extract_namespaces(init_code)
            if exp_api_ns not in init_ns:
                failures.append(f"{prefix}: Init namespace {init_ns} != expected '{exp_api_ns}' from path '{iso_path}'")

        run_blocks = re.findall(r"```csharp\s*\n(.*?)```", how_to_run, re.S)
        if not run_blocks:
            failures.append(f"{prefix}: Run stage (HowToRunAndObserve) missing runnable initial xUnit code block")
        else:
            init_test_code = run_blocks[0]
            if "[Fact" not in init_test_code and "[Theory" not in init_test_code:
                failures.append(f"{prefix}: Initial test block in Run stage lacks [Fact]/[Theory]")
            if exp_test_ns and exp_test_ns not in _extract_namespaces(init_test_code):
                failures.append(f"{prefix}: Initial test namespace != '{exp_test_ns}'")
        if "dotnet test" not in how_to_run:
            failures.append(f"{prefix}: HowToRunAndObserve missing 'dotnet test' command")

        ref_blocks = re.findall(r"```csharp\s*\n(.*?)```", spoiler, re.S)
        if len(ref_blocks) < 2:
            failures.append(f"{prefix}: ReferenceSolutionSpoiler must contain both solution block and xUnit test block")
        else:
            ref_code, final_test_code = ref_blocks[0], ref_blocks[1]
            if exp_api_ns and exp_api_ns not in _extract_namespaces(ref_code):
                failures.append(f"{prefix}: Reference solution namespace != '{exp_api_ns}'")
            if exp_test_ns and exp_test_ns not in _extract_namespaces(final_test_code):
                failures.append(f"{prefix}: Reference test namespace != '{exp_test_ns}'")
            ref_types = _extract_declared_types(ref_code)
            if init_types and ref_types and not (set(init_types) & set(ref_types)):
                failures.append(f"{prefix}: Reference solution renamed types {init_types} -> {ref_types} instead of modifying in-place")

        # 4. Predict prompt symbol alignment with InitialExperimentCode (+ Setup)
        combined_starter = init_code + "\n" + setup_code
        missing_tokens = [
            tok for tok in _extract_backtick_identifiers(predict)
            if not re.search(rf"\b{re.escape(tok)}\b", combined_starter)
        ]
        if missing_tokens:
            failures.append(f"{prefix}: PredictPrompt cites symbol(s) missing from starter code: {missing_tokens}")

        # 5. Stage 3 Investigate / Modify / Make completeness
        m_inv = re.search(r"###\s*۱\.\s*بررسی ریشه\s*\(Investigate\)([\s\S]*?)###\s*۲\.\s*اصلاح هدفمند\s*\(Modify\)", fix_mission)
        m_mod = re.search(r"###\s*۲\.\s*اصلاح هدفمند\s*\(Modify\)([\s\S]*?)###\s*۳\.\s*ساخت و انتقال\s*\(Make\)", fix_mission)
        m_make = re.search(r"###\s*۳\.\s*ساخت و انتقال\s*\(Make\)([\s\S]*)$", fix_mission)
        if not (m_inv and m_mod and m_make):
            failures.append(f"{prefix}: Missing structured Investigate / Modify / Make subsections in FixOrNextMissionAndAcceptanceCriteria")
        else:
            inv_bullets = [ln for ln in m_inv.group(1).splitlines() if re.match(r"^\s*[-*•]\s+\S", ln)]
            if len(inv_bullets) < 2:
                failures.append(f"{prefix}: Investigate stage needs >= 2 guided micro-experiments (found {len(inv_bullets)})")
            for ib in inv_bullets:
                if _INVESTIGATE_SELF_ANSWER_RE.search(ib):
                    failures.append(f"{prefix}: Investigate bullet spoils its own answer: '{ib.strip()[:80]}'")
                if _PASSIVE_ESSAY_START_RE.match(ib) or "در ذهن" in ib or "فکر کن" in ib:
                    failures.append(f"{prefix}: Investigate bullet is passive theory instead of a hands-on mini-experiment: '{ib.strip()[:80]}'")
            if len(m_mod.group(1).strip()) < 20:
                failures.append(f"{prefix}: Modify stage too brief")
            make_txt = m_make.group(1).strip()
            if "ShopCore" not in make_txt or len(make_txt) < 25:
                failures.append(f"{prefix}: Make stage must specify a fresh ShopCore transfer task")
            if ".cs" not in make_txt or "dotnet test" not in make_txt:
                failures.append(f"{prefix}: Make stage must specify target file path (.cs) and 'dotnet test' verification command")

        # 6. Proportionate documentation on MicroLab
        if lab.get("LabTier") == "MicroLab":
            if re.search(r"Mini-?ADR|رزومه|گزارش آزمایش", readme, re.IGNORECASE):
                failures.append(f"{prefix}: MicroLab ReadmeLogTemplate contains heavy Mini-ADR/resume boilerplate")

    return failures


def validate_modular_v4_chapter(lesson: dict, assess_map: dict) -> list[str]:
    """Validate a single modular v4 chapter across briefing, sessions, labs, and interview rubrics."""
    failures: list[str] = []
    lid = lesson["Id"]
    jr = lesson.get("JobReady") or {}
    sessions = lesson.get("Sessions") or []

    if lesson.get("Activities"):
        failures.append(f"{lid}: modular v4 chapter must have 0 Activities/MCQs")
    if assess_map.get(lid):
        failures.append(f"{lid}: modular v4 chapter must have 0 StudyAssessments variants")
    if jr.get("ProjectChecklist"):
        failures.append(f"{lid}: modular v4 ProjectChecklist must be empty")

    if (jr.get("BriefingEstimatedMinutes") or 0) <= 0 or (jr.get("InterviewEstimatedMinutes") or 0) <= 0:
        failures.append(f"{lid}: modular v4 requires positive BriefingEstimatedMinutes and InterviewEstimatedMinutes")
    if not (jr.get("CoreQuestion") or "").strip() or not (jr.get("BigPicture") or "").strip():
        failures.append(f"{lid}: modular v4 requires non-empty CoreQuestion and BigPicture")

    lesson_dump = re.sub(r"\bAuthenticationTicket\b", "", json.dumps(lesson, ensure_ascii=False))
    if re.search(r"ticket|تیکت|TKT-|\bSLA\b", lesson_dump, re.IGNORECASE):
        failures.append(f"{lid}: modular v4 chapter still contains Ticketing/TKT/SLA reference")

    session_indices = set()
    for s_idx, s in enumerate(sessions):
        if s.get("SessionType") != "Lesson":
            failures.append(f"{lid} S{s_idx}: SessionType must be 'Lesson'")
        if (s.get("EstimatedMinutes") or 0) <= 0:
            failures.append(f"{lid} S{s_idx}: EstimatedMinutes must be > 0")
        if s.get("Practice") is not None or (s.get("ActivityIds") or []):
            failures.append(f"{lid} S{s_idx}: modular chapter must omit Practice and ActivityIds")
        if not s.get("IsDeprecated"):
            session_indices.add(s.get("ResumeIndex"))

    labs = lesson.get("PracticalLabs") or []
    if not labs:
        failures.append(f"{lid}: modular v4 requires at least 1 PracticalLab")
    lab_ids: set[str] = set()
    lab_links_map: dict[str, set[int]] = {}
    session_pos_map = {
        s.get("ResumeIndex", idx): idx
        for idx, s in enumerate(sessions)
        if not s.get("IsDeprecated")
    }
    prev_anchor = -1
    for li, lb in enumerate(labs):
        lab_id = lb.get("Id") or f"lab[{li}]"
        if lab_id in lab_ids:
            failures.append(f"{lid}/{lab_id}: duplicate PracticalLab Id")
        lab_ids.add(lab_id)
        if lb.get("SortOrder") != li + 1:
            failures.append(f"{lid}/{lab_id}: invalid SortOrder {lb.get('SortOrder')} != {li + 1}")
        if lb.get("LabTier") not in VALID_LAB_TIERS:
            failures.append(f"{lid}/{lab_id}: invalid LabTier {lb.get('LabTier')!r}")
        if lb.get("LabArchetype") not in VALID_LAB_ARCHETYPES:
            failures.append(f"{lid}/{lab_id}: invalid LabArchetype {lb.get('LabArchetype')!r}")
        est = lb.get("EstimatedMinutes") or 0
        if est <= 0:
            failures.append(f"{lid}/{lab_id}: EstimatedMinutes must be > 0")
        if lb.get("LabTier") == "MicroLab" and est > 25:
            failures.append(f"{lid}/{lab_id}: MicroLab EstimatedMinutes {est} > 25")

        for opt_k in OPTIONAL_LAB_FIELDS:
            val = lb.get(opt_k)
            if isinstance(val, str) and not val.strip():
                failures.append(f"{lid}/{lab_id}: optional field {opt_k} should be None instead of empty string")

        opt_cnt = sum(1 for k in OPTIONAL_LAB_FIELDS if (lb.get(k) or "").strip())
        if lb.get("LabTier") == "MicroLab" and opt_cnt > 2:
            failures.append(f"{lid}/{lab_id}: MicroLab must have <= 2 optional sections (got {opt_cnt})")

        for req_k in REQUIRED_LAB_FIELDS:
            if not (lb.get(req_k) or "").strip():
                failures.append(f"{lid}/{lab_id}: missing {req_k}")

        linked = lb.get("LinkedLessonResumeIndices") or []
        if len(linked) > 2 or len(set(linked)) != len(linked):
            failures.append(f"{lid}/{lab_id}: LinkedLessonResumeIndices must have <= 2 unique items (got {linked})")
        for ridx in linked:
            if ridx not in session_indices:
                failures.append(f"{lid}/{lab_id}: invalid LinkedLessonResumeIndex {ridx}")
        lab_links_map[lab_id] = set(linked)
        if session_pos_map:
            anchor = max((session_pos_map[ridx] for ridx in linked if ridx in session_pos_map), default=max(session_pos_map.values()))
            if anchor < prev_anchor:
                failures.append(f"{lid}/{lab_id}: non-monotonic SortOrder {lb.get('SortOrder')} (linked pos {anchor} < {prev_anchor})")
            prev_anchor = anchor

    primary = jr.get("Interview")
    extras = jr.get("AdditionalInterviews") or []
    chapter_corpus = " ".join([
        lesson.get("Summary") or "",
        lesson.get("Topics") or "",
        jr.get("BigPicture") or "",
        " ".join((s.get("Text") or "") + " " + (s.get("CommonMistake") or "") for s in sessions),
        " ".join(
            (lb.get("InitialExperimentCode") or "") + " " + (lb.get("ReferenceSolutionSpoiler") or "") + " "
            + (lb.get("FixOrNextMissionAndAcceptanceCriteria") or "") + " " + (lb.get("PredictPrompt") or "") + " "
            + (lb.get("RequiredPackagesAndSetup") or "")
            for lb in labs
        ),
    ]).lower()

    for sc_idx, sc in enumerate([primary] + list(extras)):
        if not sc:
            continue
        fu = sc.get("FollowUps") or []
        if len(fu) != 2 or any(not str(x).strip() for x in fu):
            failures.append(f"{lid} scenario[{sc_idx}]: expected exactly 2 non-empty FollowUps (got {len(fu)})")
        for rb in sc.get("Rubric") or []:
            ridx = rb.get("LinkedLessonResumeIndex")
            rlab = rb.get("LinkedLabId")
            if ridx is not None and ridx not in session_indices:
                failures.append(f"{lid} scenario[{sc_idx}]: rubric invalid LinkedLessonResumeIndex {ridx}")
            if rlab is not None and rlab not in lab_ids:
                failures.append(f"{lid} scenario[{sc_idx}]: rubric invalid LinkedLabId {rlab}")
            if ridx is not None and rlab is not None and rlab in lab_links_map:
                if lab_links_map[rlab] and ridx not in lab_links_map[rlab]:
                    failures.append(f"{lid} scenario[{sc_idx}]: rubric pairs lesson {ridx} with {rlab} whose LinkedLessonResumeIndices={sorted(lab_links_map[rlab])}")

        iv_prompt_text = " ".join([
            sc.get("Prompt") or "",
            sc.get("MainQuestion") or "",
            sc.get("MainPrompt") or "",
            " ".join(str(x) for x in fu),
            " ".join(r.get("Criterion") or "" for r in sc.get("Rubric") or []),
        ])
        sc_code_corpus = (sc.get("Code") or "").lower()
        keyword_allowlist = {"null", "switch", "case", "delete", "true", "false", "void", "program.cs", "staging"}
        for tok in sorted(set(re.findall(r"`([A-Za-z_][A-Za-z0-9_.]+)`", iv_prompt_text))):
            low = tok.lower()
            if (
                len(tok) > 2
                and low not in chapter_corpus
                and low not in sc_code_corpus
                and low not in keyword_allowlist
            ):
                failures.append(f"{lid} scenario[{sc_idx}]: interview cites backticked symbol `{tok}` absent from chapter lessons/labs")

    failures.extend(validate_primm_compliance(lesson))
    return failures


def validate_pack_primm(pack_path: Path, chapter_prefix: str = "") -> list[str]:
    """Run validate_primm_compliance across all lessons in a built curriculum pack."""
    with gzip.open(pack_path, "rt", encoding="utf-8") as f:
        pack = json.load(f)["Content"]
    failures: list[str] = []
    for lesson in pack["Lessons"]:
        if chapter_prefix and not lesson["Id"].startswith(chapter_prefix):
            continue
        failures.extend(validate_primm_compliance(lesson))
    return failures


if __name__ == "__main__":
    default_pack = Path(__file__).resolve().parents[2] / "artifacts" / "curriculum-study.pack"
    prefix_arg = sys.argv[1] if len(sys.argv) > 1 and not sys.argv[1].startswith("-") else ""
    errs = validate_pack_primm(default_pack, prefix_arg)
    print(f"PRIMM_COMPLIANCE_FAILURES={len(errs)}")
    for msg in errs[:60]:
        print(" -", msg)
    sys.exit(1 if errs else 0)
