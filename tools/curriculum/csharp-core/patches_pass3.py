"""Pass 3 surgical fixes addressing every Round-2 audit finding across CSJ00..CSJ24."""
from patches_pass2 import must_replace, _add_unique


def apply(course: dict, by_id: dict[str, dict], assess: dict[str, list]) -> None:
    # 1. Strip raw backticks from all lesson titles
    for lid, lesson in by_id.items():
        if "`" in lesson.get("Title", ""):
            lesson["Title"] = lesson["Title"].replace("`", "")

    _patch_csj00(by_id["CSJ00"])
    _patch_csj01(by_id["CSJ01"])
    _patch_csj02(assess["CSJ02"])
    _patch_csj03(by_id["CSJ03"], assess["CSJ03"])
    _patch_csj04(by_id["CSJ04"], assess["CSJ04"])
    _patch_csj05(assess["CSJ05"])
    _patch_csj06(assess["CSJ06"])
    _patch_csj08(by_id["CSJ08"])
    _patch_csj09(by_id["CSJ09"], assess["CSJ09"])
    _patch_csj10(by_id["CSJ10"], assess["CSJ10"])
    _patch_csj11(assess["CSJ11"])
    _patch_csj12(assess["CSJ12"])
    _patch_csj13(by_id["CSJ13"], assess["CSJ13"])
    _patch_csj14(assess["CSJ14"])
    _patch_csj15(by_id["CSJ15"], assess["CSJ15"])
    _patch_csj16(assess["CSJ16"])
    _patch_csj18(by_id["CSJ18"], assess["CSJ18"])
    _patch_csj19(by_id["CSJ19"])
    _patch_csj20(assess["CSJ20"])
    _patch_csj21(assess["CSJ21"])
    _patch_csj22(by_id["CSJ22"], assess["CSJ22"])
    _patch_csj23(by_id["CSJ23"])
    _patch_csj24(by_id["CSJ24"], assess["CSJ24"])


def _patch_csj00(csj00: dict) -> None:
    acts = {a["Id"]: a for a in csj00["Activities"]}
    # Rebalance primer-types-choice (ans="1") and primer-class-stack-choice (ans="2") so <= 1/3 longest
    acts["primer-types-choice"]["Options"][1] = (
        "با `decimal fee = 19.95m;` عدد با دقت مبنای ۱۰ بدون گردشدن می‌ماند"
    )
    acts["primer-class-stack-choice"]["Options"][2] = (
        "شیء نمونه روی Heap می‌رود و عضو `static` از روی نام کلاس خوانده می‌شود"
    )


def _patch_csj01(csj01: dict) -> None:
    iv = csj01["JobReady"]["Interview"]
    iv["MainQuestion"] = must_replace(
        iv["MainQuestion"],
        "بیایید مدل ۱۰۰ بایتی",
        "مدل ۱۰۰ بایتی",
        "CSJ01.Interview.RemoveFormalBiaid",
    )


def _patch_csj02(sa: list) -> None:
    # Reduce per-chapter longest-is-correct from 3/5 to 2/5 by trimming v4q0 Option 2
    q40 = sa[4][0]
    q40["Options"][2] = "`record struct` تغییرپذیر است اما با `readonly` ثابت می‌شود"
    # Accept concise/signature variants on v3q1
    q31 = sa[3][1]
    q31["AcceptedAnswers"] = _add_unique(
        q31.get("AcceptedAnswers", []),
        [
            "HashCode.Combine(Number, OrgId)",
            "public override int GetHashCode() => HashCode.Combine(Number, OrgId);",
            "public override int GetHashCode() => HashCode.Combine(OrgId, Number)",
            "public override int GetHashCode() => HashCode.Combine(Number, OrgId)",
        ],
    )


def _patch_csj03(csj03: dict, sa: list) -> None:
    for v in sa:
        for q in v:
            if q.get("Skill") == "اصلاح کدهای متنی و نبودمقدار":
                q["Skill"] = "اصلاح کدهای متنی و نبود مقدار"
    s1 = csj03["Sessions"][1]
    s1["Text"] = must_replace(
        s1["Text"],
        "پراپرتیِ غیرNullable شود.",
        "پراپرتیِ غیر-Nullable شود.",
        "CSJ03.S1.HyphenNullable",
    )


def _patch_csj04(csj04: dict, sa: list) -> None:
    s1 = csj04["Sessions"][1]
    s1["Text"] = must_replace(
        s1["Text"],
        "مثل \u200e+02:00\u200e.",
        "مثل `+02:00`.",
        "CSJ04.S1.RemoveBidiOffset",
    )
    # Name timeProvider explicitly and accept both timeProvider & clock + optional semicolon
    q41 = sa[4][1]
    q41["Prompt"] = (
        "با فرض فیلد آمادهٔ `timeProvider`، فراخوانی ایستای زیر را به متد استاندارد `TimeProvider` تبدیل کن:"
    )
    q41["AcceptedAnswers"] = _add_unique(
        q41.get("AcceptedAnswers", []),
        [
            "bool passed = timeProvider.GetUtcNow() >= deadlineUtc",
            "timeProvider.GetUtcNow() >= deadlineUtc;",
            "bool passed = clock.GetUtcNow() >= deadlineUtc;",
            "bool passed = clock.GetUtcNow() >= deadlineUtc",
            "clock.GetUtcNow() >= deadlineUtc",
            "clock.GetUtcNow() >= deadlineUtc;",
        ],
    )


def _patch_csj05(sa: list) -> None:
    # Balance CSJ05 v0q0 (multi-choice ans="0,2") so correct answers aren't signaled by length/clause tails
    q00 = sa[0][0]
    q00["Options"][0] = "`const` زمان کامپایل در IL کپی می‌شود و با تعویض DLL عوض نمی‌شود"
    q00["Options"][2] = "`static readonly` در اجرا خوانده می‌شود و با تعویض DLL تازه می‌شود"


def _patch_csj06(sa: list) -> None:
    q21 = sa[2][1]
    q21["AcceptedAnswers"] = _add_unique(
        q21.get("AcceptedAnswers", []),
        ["private protected", "private protected void AuditCore()"],
    )


def _patch_csj08(csj08: dict) -> None:
    rubric = csj08["JobReady"]["AdditionalInterviews"][0]["Rubric"]
    rubric[2]["Criterion"] = must_replace(
        rubric[2]["Criterion"],
        "تطبیق طول در زمان کامپایل روی `Span` و آرایه",
        "بررسی امن طول و عناصر در زمان اجرا روی `Span` و آرایه",
        "CSJ08.AddIv0.Rubric2",
    )


def _patch_csj09(csj09: dict, sa: list) -> None:
    s1 = csj09["Sessions"][1]
    s1["Text"] = must_replace(
        s1["Text"],
        "در کارگاه، Task و await به‌اختصار نتیجهٔ کاری را می‌گیرند که ممکن است بعداً کامل شود. ",
        "",
        "CSJ09.S1.RemoveLeftoverAsyncNote",
    )
    q31 = sa[3][1]
    q31["Code"] = must_replace(
        q31["Code"],
        "___ .Capture(ex).Throw();",
        "___.Capture(ex).Throw();",
        "CSJ09.v3q1.DotSpace",
    )


def _patch_csj10(csj10: dict, sa: list) -> None:
    s0 = csj10["Sessions"][0]
    s0["Text"] = s0["Text"].replace("غیرnullable", "غیر-nullable")
    sa[3][1]["AcceptedAnswers"] = _add_unique(
        sa[3][1].get("AcceptedAnswers", []),
        ["notnull"],
    )
    sa[4][1]["Prompt"] = sa[4][1]["Prompt"].replace("غیرnullable", "غیر-nullable")
    sa[4][1]["Feedback"] = sa[4][1]["Feedback"].replace("غیرnullable", "غیر-nullable")


def _patch_csj11(sa: list) -> None:
    # Remove giveaway "; چون..." rationale tail on CSJ11 v1q0 Option 3
    sa[1][0]["Options"][3] = "مقادیر `3, 3, 3` چاپ می‌شوند"


def _patch_csj12(sa: list) -> None:
    # Condense CSJ12 v3q0 Option 2 to match distractor length range (~70 chars)
    sa[3][0]["Options"][2] = "`ReadOnly` فقط نمای مالک است؛ `Immutable` مستقل و تغییرناپذیر می‌ماند"
    sa[2][1]["AcceptedAnswers"] = _add_unique(
        sa[2][1].get("AcceptedAnswers", []),
        [
            "new List<TicketDto>(capacity: tickets.Count)",
            "var result = new List<TicketDto>(tickets.Count)",
            "var result = new List<TicketDto>(capacity: tickets.Count)",
        ],
    )


def _patch_csj13(csj13: dict, sa: list) -> None:
    s0 = csj13["Sessions"][0]
    old_poh = (
        "LOH به‌طور عادی **Compact (چسباندن فضاهای آزاد)** نمی‌شود؛ پس حفره‌های تکه‌تکه (**Fragmentation**) جلوی جای‌گرفتن آرایهٔ بزرگ را می‌گیرند و حتی با وجود رم خالی باعث `OutOfMemoryException` می‌شوند (تنها با `CompactOnce` می‌توان فشرده‌سازی خواست). برای بافرهای Pin‌شده هم از .NET 5+ هیپ اختصاصی **POH (`GC.AllocateArray<byte>(len, pinned: true)`)** داریم."
    )
    new_poh = (
        "LOH به‌طور عادی **Compact (چسباندن فضاهای آزاد)** نمی‌شود؛ پس حفره‌های تکه‌تکه (**Fragmentation**) جلوی جای‌گرفتن آرایهٔ بزرگ را می‌گیرند و حتی با رم خالی خطای `OutOfMemoryException` می‌دهند (جز با تنظیم صریح `GCSettings.LargeObjectHeapCompactionMode = GCLargeObjectHeapCompactionMode.CompactOnce` پیش از `GC.Collect()`).\n\n"
        "برای بافرهای **Pin‌شده** (بافرهایی که آدرس حافظه‌شان قفل می‌شود تا GC هنگام جابه‌جایی تکانشان ندهد، مثل تماس با کد بومی/I/O) هم از .NET 5+ هیپ اختصاصی **POH (`GC.AllocateArray<byte>(len, pinned: true)`)** داریم."
    )
    s0["Text"] = must_replace(s0["Text"], old_poh, new_poh, "CSJ13.S0.PohAndCompactOnce")

    q21 = sa[2][1]
    q21["AcceptedAnswers"] = _add_unique(
        q21.get("AcceptedAnswers", []),
        [
            "finally { ArrayPool<byte>.Shared.Return(buffer, clearArray: false); }",
            "finally { ArrayPool<byte>.Shared.Return(buffer, false); }",
            "finally\n{\n    ArrayPool<byte>.Shared.Return(buffer);\n}",
            "finally\n{\n    ArrayPool<byte>.Shared.Return(buffer, clearArray: true);\n}",
            "finally\n{\n    ArrayPool<byte>.Shared.Return(buffer, true);\n}",
            "finally\n{\n    ArrayPool<byte>.Shared.Return(buffer, clearArray: false);\n}",
            "ArrayPool<byte>.Shared.Return(buffer);",
            "ArrayPool<byte>.Shared.Return(buffer, clearArray: true);",
        ],
    )

    add1 = csj13["JobReady"]["AdditionalInterviews"][1]
    add1["ModelAnswer"] = must_replace(
        add1["ModelAnswer"],
        "و اگر قبل از پاکسازی پس داده شود ممکن است دادهٔ کاربر قبلی به بعدی نشت کند.",
        "و اگر بدون پاکسازی (`clearArray: false`) پس داده شود ممکن است دادهٔ کاربر قبلی به بعدی نشت کند.",
        "CSJ13.AddIv1.ClearArrayWording",
    )


def _patch_csj14(sa: list) -> None:
    q41 = sa[4][1]
    q41["AcceptedAnswers"] = _add_unique(
        q41.get("AcceptedAnswers", []),
        ["if (_disposed) return", "if (_disposed)\n    return;", "if (_disposed)\n{\n    return;\n}"],
    )


def _patch_csj15(csj15: dict, sa: list) -> None:
    s0 = csj15["Sessions"][0]
    s0["Text"] = must_replace(
        s0["Text"],
        "var json = JsonSerializer.Serialize(item, AppJsonDefaults.IgnoreCycles);",
        "// در مثال زیر JsonDocument.Parse متن JSON را موقتاً برای بررسی فیلد می‌خواند (در بخش ۲ کامل توضیح داده می‌شود):\n"
        "var json = JsonSerializer.Serialize(item, AppJsonDefaults.IgnoreCycles);",
        "CSJ15.S0.JsonDocGloss",
    )

    q21 = sa[2][1]
    q21["AcceptedAnswers"] = _add_unique(
        q21.get("AcceptedAnswers", []),
        [
            "public static readonly JsonSerializerOptions JsonOpts = new() { PropertyNamingPolicy = JsonNamingPolicy.CamelCase };",
            "public static readonly JsonSerializerOptions jsonOpts = new() { PropertyNamingPolicy = JsonNamingPolicy.CamelCase };",
            "public static readonly JsonSerializerOptions JsonOpts = new JsonSerializerOptions { PropertyNamingPolicy = JsonNamingPolicy.CamelCase };",
            "public static readonly JsonSerializerOptions jsonOpts = new JsonSerializerOptions { PropertyNamingPolicy = JsonNamingPolicy.CamelCase };",
        ],
    )

    ws15 = next(a for a in csj15["Activities"] if a["Kind"] == "workshop")
    ws15["ReferenceFiles"]["Services/ReportFormatter.cs"] = ws15["SolutionCode"] + "\n"

    q41 = sa[4][1]
    q41["AcceptedAnswers"] = _add_unique(
        q41.get("AcceptedAnswers", []),
        [
            "var attr = type.GetCustomAttribute<AuditTagAttribute>()",
            "type.GetCustomAttribute<AuditTagAttribute>()",
            "type.GetCustomAttribute<AuditTagAttribute>();",
            "AuditTagAttribute? attr = type.GetCustomAttribute<AuditTagAttribute>();",
            "AuditTagAttribute? attr = type.GetCustomAttribute<AuditTagAttribute>()",
        ],
    )


def _patch_csj16(sa: list) -> None:
    q21 = sa[2][1]
    q21["AcceptedAnswers"] = _add_unique(
        q21.get("AcceptedAnswers", []),
        [
            "public IReadOnlyList<TicketDto> GetSnapshot() => _list.ToList().AsReadOnly()",
            "public IReadOnlyList<TicketDto> GetSnapshot() { return _list.ToList().AsReadOnly(); }",
            "IReadOnlyList<TicketDto> GetSnapshot() => _list.ToList().AsReadOnly();",
            "IReadOnlyList<TicketDto> GetSnapshot() => new List<TicketDto>(_list).AsReadOnly();",
            "public IReadOnlyList<TicketDto> GetSnapshot() => _list.ToArray().AsReadOnly();",
            "public IReadOnlyList<TicketDto> GetSnapshot() => [.. _list];",
            "IReadOnlyList<TicketDto> GetSnapshot() => [.. _list];",
        ],
    )


def _patch_csj18(csj18: dict, sa: list) -> None:
    csj18["Objective"] = must_replace(
        csj18["Objective"],
        "کوئری‌ها وIteratorها،",
        "کوئری‌ها و Iteratorها،",
        "CSJ18.Objective.Space",
    )
    # Rebalance CSJ18 v0q0, v1q0, v2q0 so per-chapter longest-is-correct drops from 4/5 to 1/5
    sa[0][0]["Options"][0] = "پدیدهٔ Multiple Enumeration: کوئری چند بار از نو اجرا می‌شود"
    sa[1][0]["Options"][1] = "`AnyAsync` در اولین ردیف می‌ایستد ولی `CountAsync` همه را می‌شمارد"
    sa[2][0]["Options"][2] = "`SingleOrDefault` تا `LIMIT 2` می‌خواند؛ `FirstOrDefault` فقط یکی"


def _patch_csj19(csj19: dict) -> None:
    csj19["Topics"] = must_replace(csj19["Topics"], "Stack `Trace`", "`Stack Trace`", "CSJ19.Topics.StackTrace")
    iv = csj19["JobReady"]["Interview"]
    iv["FollowUps"][1] = must_replace(iv["FollowUps"][1], "Stack `Trace`", "`Stack Trace`", "CSJ19.Interview.FollowUp1.StackTrace")
    iv["Rubric"][3]["Criterion"] = must_replace(iv["Rubric"][3]["Criterion"], "Stack `Trace`", "`Stack Trace`", "CSJ19.Interview.Rubric3.StackTrace")


def _patch_csj20(sa: list) -> None:
    # Rebalance CSJ20 v0q0 & v2q0 so per-chapter longest-is-correct drops from 3/5 to 1/5
    sa[0][0]["Options"][2] = "`Thread Pool Starvation`: تردها قفل می‌شوند و ترد آزاد نمی‌ماند"
    sa[2][0]["Options"][0] = "`await` تک‌خطا می‌دهد؛ کل خطاها در `InnerExceptions` تسک می‌ماند"


def _patch_csj21(sa: list) -> None:
    q41 = sa[4][1]
    q41["AcceptedAnswers"] = _add_unique(
        q41.get("AcceptedAnswers", []),
        ["await foreach (string item in stream)", "await foreach"],
    )


def _patch_csj22(csj22: dict, sa: list) -> None:
    ws = next(a for a in csj22["Activities"] if a["Kind"] == "workshop")
    ws["Code"] = must_replace(
        ws["Code"],
        "public async Task NotifyAllAsync(IEnumerable<int> ticketIds, CancellationToken ct)",
        "// _auditChannel از نوع ChannelWriter<int> به‌عنوان فیلد کلاس تزریق شده است:\n"
        "public async Task NotifyAllAsync(IEnumerable<int> ticketIds, CancellationToken ct)",
        "CSJ22.Workshop.ChannelWriterComment",
    )
    csj22["Sessions"][0]["CommonMistake"] = must_replace(
        csj22["Sessions"][0]["CommonMistake"],
        "(باعث قفل شدن چرخش Handler و بی‌اطلاعی از DNS جدید می‌شود).",
        "(در `HttpClientHandler` پیش‌فرضِ قدیمی DNS تازه نمی‌شود و در `.NET 9+` چرخش `Handler` کارخانه متوقف می‌ماند).",
        "CSJ22.S0.CommonMistake",
    )
    sa[4][0]["OptionHints"][3] = (
        "کد بدون خطای کامپایل اجرا می‌شود اما چرخش Handler کارخانه (و در `HttpClientHandler` قدیمی کش DNS) قفل می‌ماند."
    )
    q41 = sa[4][1]
    q41["Prompt"] = (
        "خط رهاشدهٔ Fire-and-Forget زیر روی `ChannelWriter<int>` (`auditChannel`) را به ارسال ناهمزمان قابل انتظار تبدیل کن:"
    )
    q41["AcceptedAnswers"] = _add_unique(
        q41.get("AcceptedAnswers", []),
        [
            "await auditChannel.WriteAsync(ticketId, ct)",
            "await auditChannel.WriteAsync(ticketId)",
            "await auditChannel.Writer.WriteAsync(ticketId, ct);",
            "await auditChannel.Writer.WriteAsync(ticketId);",
            "await auditChannel.Writer.WriteAsync(ticketId, ct)",
            "await auditChannel.Writer.WriteAsync(ticketId)",
        ],
    )


def _patch_csj23(csj23: dict) -> None:
    s1 = csj23["Sessions"][1]
    s1["Text"] = must_replace(
        s1["Text"],
        "از `HybridCache` یا `SemaphoreSlim` بهره ببر).",
        "از `HybridCache` — کتابخانهٔ کش رسمی .NET 9+ با محافظت توکار در برابر هجوم هم‌زمان (Cache Stampede) — یا `SemaphoreSlim` بهره ببر).",
        "CSJ23.S1.HybridCacheGloss",
    )


def _patch_csj24(csj24: dict, sa: list) -> None:
    # Rebalance CSJ24 v0q0, v1q0, v2q0, v4q0 so longest-is-correct drops from 5/5 to 1/5
    sa[0][0]["Options"][2] = "در I/O ناهمگام هم هزینهٔ کپی `struct` دارد و هم Task می‌سازد"
    sa[1][0]["Options"][3] = "دوبار `await` روی یک `ValueTask` یا خواندن `.Result`"
    sa[2][0]["Options"][0] = "برای ماندن در Stack و منع Dangling Pointer؛ نباید از `await` بگذرد"
    sa[4][0]["Options"][2] = "پارامتر در کلاس تغییرپذیر است مگر صریحاً در فیلد `readonly` بگذاریم"

    s2 = csj24["Sessions"][2]
    s2["Text"] = must_replace(
        s2["Text"],
        "روی `record` پارامترها `init` می‌شوند،",
        "روی `record class` و `readonly record struct` پارامترها `init` می‌شوند،",
        "CSJ24.S2.RecordClassInit",
    )
    s2["Text"] = must_replace(
        s2["Text"],
        "Console.WriteLine($\"{ticket.Code} | Tags={SumLens([\"a\", \"bc\"])} | {ticket.Code.TicketSlug}\");\n\nstatic int SumLens(params ReadOnlySpan<string> items) => items.Length;",
        "Console.WriteLine($\"{ticket.Code} | Tags={CountTags(ticket.Tags)} | {ticket.Code.TicketSlug}\");\n\nstatic int CountTags(params ReadOnlySpan<string> items) => items.Length;",
        "CSJ24.S2.CountTags",
    )
    s2["Practice"]["Prompt"] = must_replace(
        s2["Practice"]["Prompt"],
        "در تمرین جای‌خالی و کارگاه چندفایلی نهایی (Capstone)،",
        "در کارگاه چندفایلی نهایی (Capstone)،",
        "CSJ24.S2.PracticePrompt",
    )
