"""Pass 4 Part 2: Zero-beginner continuity, runtime accuracy, and .NET 10 depth fixes for CSJ13..CSJ24."""
from patches_pass2 import must_replace, _add_unique


def apply(by_id: dict[str, dict], assess: dict[str, list]) -> None:
    _patch_csj13(by_id["CSJ13"], assess["CSJ13"])
    _patch_csj14(by_id["CSJ14"], assess["CSJ14"])
    _patch_csj15(by_id["CSJ15"], assess["CSJ15"])
    _patch_csj16(by_id["CSJ16"], assess["CSJ16"])
    _patch_csj17(by_id["CSJ17"])
    _patch_csj18(by_id["CSJ18"], assess["CSJ18"])
    _patch_csj19(by_id["CSJ19"], assess["CSJ19"])
    _patch_csj20(by_id["CSJ20"])
    _patch_csj21(by_id["CSJ21"], assess["CSJ21"])
    _patch_csj22(by_id["CSJ22"], assess["CSJ22"])
    _patch_csj23(by_id["CSJ23"], assess["CSJ23"])
    _patch_csj24(by_id["CSJ24"], assess["CSJ24"])
    _patch_round2_p3_p4(by_id, assess)


def _patch_round2_p3_p4(by_id: dict[str, dict], assess: dict[str, list]) -> None:
    # 1) CSJ14: explain ~Finalizer -> Dispose(false) and rule against touching managed fields
    csj14 = by_id["CSJ14"]
    csj14["Sessions"][1]["Text"] = must_replace(
        csj14["Sessions"][1]["Text"],
        "1. در کلاس قابل ارث‌بری (غیر-`sealed`), الگوی استاندارد **`protected virtual void Dispose(bool disposing)`** را پیاده کن: وقتی `disposing == true` است می‌توانی اعضای مدیریت‌شده را Dispose کنی، و بخش آزادسازی بومی در هر دو حالت اجرا می‌شود.",
        "1. در کلاس قابل ارث‌بری (غیر-`sealed`)، الگوی استاندارد **`protected virtual void Dispose(bool disposing)`** را پیاده کن: فراخوانی `Dispose()` عمومی مقدار `disposing == true` می‌فرستد تا اعضای مدیریت‌شده را ببندی؛ اما اگر خودِ کلاس یا فرزندش **`~Finalizer`** (`~ClassName() => Dispose(disposing: false);`) داشته باشد، GC هنگام پاک‌سازی **`disposing == false`** را صدا می‌زند (که در آن نباید به اشیای مدیریت‌شده دست بزنی چون ترتیب نابودی GC قطعی نیست، و فقط بخش بومی آزاد می‌شود).",
        "CSJ14.S1.DisposeBoolExplained",
    )

    # 2) CSJ18: explain LeftJoin + default(TInner) NullReferenceException trap
    csj18 = by_id["CSJ18"]
    csj18["Sessions"][1]["Text"] = must_replace(
        csj18["Sessions"][1]["Text"],
        "و `.NET 10` **`LeftJoin`** بهره ببر.",
        "و `.NET 10` **`LeftJoin`** (نگه‌داشتن تمام سطرهای سمت چپ حتی اگر همتای راست نباشد و ارسال `default` برای سمت راست) بهره ببر.",
        "CSJ18.S1.LeftJoinGloss",
    )
    csj18["Sessions"][1]["Text"] = must_replace(
        csj18["Sessions"][1]["Text"],
        "var slaPolicies = new[] { (Tier: \"Vip\", Hours: 2) };\nvar joined = ticketRows.LeftJoin(slaPolicies, t => t.Tier, s => s.Tier,\n    (t, s) => $\"T{t.Id}->{s.Hours}h\");\nConsole.WriteLine(string.Join(\", \", joined));",
        "var slaPolicies = new[] { (Tier: \"Vip\", Hours: 2) };\n// برای تیکت ۳ (Free) همتایی پیدا نمی‌شود؛ پس s برابر default(ValueTuple) یعنی Hours=0 می‌گیرد\n// (مهم: اگر سمت راست class یا record باشد s برابر null است و برای جلوگیری از NullReferenceException باید s?.Hours ?? 0 بنویسی!)\nvar joined = ticketRows.LeftJoin(slaPolicies, t => t.Tier, s => s.Tier,\n    (t, s) => $\"T{t.Id}->{s.Hours}h\");\nConsole.WriteLine(string.Join(\", \", joined));",
        "CSJ18.S1.LeftJoinNullTrapComment",
    )

    # 3) CSJ21: TimeProvider CreateLinkedTokenSource comment + workshop Hint align
    csj21 = by_id["CSJ21"]
    csj21["Sessions"][1]["Text"] = must_replace(
        csj21["Sessions"][1]["Text"],
        "linked.CancelAfter(TimeSpan.FromSeconds(3)); // برای تست‌پذیری تایم‌اوت بدون انتظار واقعی، CreateLinkedTokenSource را با TimeProvider (CSJ04) بساز",
        "linked.CancelAfter(TimeSpan.FromSeconds(3)); // برای تست‌پذیری تایم‌اوت بدون انتظار واقعی: ابتدا timeoutCts = new CancellationTokenSource(TimeSpan.FromSeconds(3), timeProvider) بساز و سپس به CreateLinkedTokenSource(requestCt, timeoutCts.Token) بده",
        "CSJ21.S1.TimeProviderLinkedCtsFix",
    )
    for act in csj21["Activities"]:
        if act["Id"] == "workshop":
            act["Hint"] = must_replace(
                act["Hint"],
                "when (!requestCt.IsCancellationRequested)",
                "when (cts.IsCancellationRequested && !requestCt.IsCancellationRequested)",
                "CSJ21.Workshop.HintFilterFix",
            )

    # 4) CSJ23: volatile on DCL _cachedToken in workshop SolutionCode + Explanation
    csj23 = by_id["CSJ23"]
    for act in csj23["Activities"]:
        if act["Id"] == "workshop":
            act["SolutionCode"] = must_replace(
                act["SolutionCode"],
                "private string? _cachedToken;",
                "private volatile string? _cachedToken;",
                "CSJ23.Workshop.VolatileDcl",
            )
            act["Explanation"] = (
                "ترکیب `WaitAsync` + Double-Check + `finally { Release(); }` در کش‌های نیازمند I/O تضمین می‌کند پس از اولین واکشی موفق، منتظران همان توکن را بگیرند و تردها مسدود نشوند؛ "
                "کلیدواژهٔ `volatile` (یا `Volatile.Read`) نیز خوانش بدون قفل روی معماری ARM64 را ایمن نگه می‌دارد."
            )

    # 5) CSJ24: Span in async accuracy + field initializer comment
    csj24 = by_id["CSJ24"]
    csj24["Sessions"][2]["Text"] = must_replace(
        csj24["Sessions"][2]["Text"],
        "و تا پیش از اولین `await` درون متد ناهمزمان استفاده از `Span<T>` آزاد است (اما عبور از مرز `await` هنوز ممنوع است).",
        "و درون متد ناهمزمان استفاده از `Span<T>` (چه پیش از `await` و چه در بلاک‌های مجزا میان/پس از `await`ها تا وقتی از مرز `await` عبور نکند) آزاد است.",
        "CSJ24.S2.SpanAcrossAwaitAccuracy",
    )
    csj24["Sessions"][2]["Text"] = must_replace(
        csj24["Sessions"][2]["Text"],
        "public string Code { get; set => field = value.Trim().ToUpperInvariant(); } = initialCode.Trim().ToUpperInvariant();",
        "public string Code { get; set => field = value.Trim().ToUpperInvariant(); } = initialCode.Trim().ToUpperInvariant(); // مقدار اولیه مستقیم به field می‌رود و از set عبور نمی‌کند",
        "CSJ24.S2.FieldInitializerComment",
    )


def _patch_csj13(csj13: dict, sa: list) -> None:
    csj13["Example"] = must_replace(
        csj13["Example"],
        "source.CopyTo(buf.AsSpan());",
        "source.CopyTo(buf.AsSpan()); // AsSpan() نمای بدون کپی از آرایه می‌سازد (جزئیات Span در فصل ۲۴)",
        "CSJ13.Example.AsSpanComment",
    )

    s0 = csj13["Sessions"][0]
    s0["Text"] = must_replace(
        s0["Text"],
        "و پاد سرور بی‌مورد **OOMKill** نشود!",
        "و پاد سرور بی‌مورد **OOMKill** (کشته‌شدن اجباری کانتینر بر اثر اتمام رم) نشود!",
        "CSJ13.S1.OomKillGloss",
    )

    s1 = csj13["Sessions"][1]
    s1["Text"] = must_replace(
        s1["Text"],
        "(در طراحی‌های خاص برای پیوند سست بدون نگه‌داشتن مرجع قوی از **`WeakReference`** / الگوی **Weak Event** هم استفاده می‌کنند).",
        "(در طراحی‌های خاص برای پیوند سست تا شیء فقط از این مسیر در GC زنده نماند از **`WeakReference`** / الگوی **Weak Event** هم استفاده می‌کنند).",
        "CSJ13.S2.WeakRefGloss",
    )
    s1["Text"] = must_replace(
        s1["Text"],
        "روی `Timer` / `CancellationTokenRegistration`",
        "روی `Timer` / `CancellationTokenRegistration` (ثبت Callback روی توکن لغو — فصل ۲۱)",
        "CSJ13.S2.CtrGloss",
    )

    s2 = csj13["Sessions"][2]
    # HIGH FIX: ArrayPool<byte>.Shared caches up to 1 GB (2^30) since .NET 6+, NOT 1 MB!
    s2["Text"] = must_replace(
        s2["Text"],
        "همچنین درخواست‌های بزرگ‌تر از حدود **۱ مگابایت** در `ArrayPool<byte>.Shared` کش نمی‌شوند و بهتر است با Streaming یا `RecyclableMemoryStream` مدیریت شوند.",
        "اگرچه `ArrayPool<byte>.Shared` از .NET 6+ تا سقف **۱ گیگابایت** (`2^30` بایت در ۲۷ سطل) را کش می‌کند (محدودیت پیش‌فرض ۱ مگابایت مربوط به `ArrayPool<T>.Create()` است)، اما برای بافرهای چندمگابایتی همچنان باید از Streaming یا بستهٔ NuGet **`RecyclableMemoryStream`** (استخر چندتکه‌ای جریان بافر) بهره ببری تا آرایه‌های غول‌پیکر در LOH و کش استخر حبس نشوند.",
        "CSJ13.S3.ArrayPoolShared1GbFix",
    )
    s2["Text"] = must_replace(
        s2["Text"],
        "3. **`dotnet-dump` (`gcroot` / `dumpheap -stat`):** تنها وقتی فایل بزرگ رم و جزئیات مقادیر متغیرها برای عیب‌یابی نهایی لازم بود.",
        "3. **`dotnet-dump` (`gcroot` / `dumpheap -stat`):** دستورهای دیدن زنجیرهٔ ریشه‌ها و آمار نوع‌ها در فایل دامپ، تنها وقتی تحلیل عمیق رم لازم بود.",
        "CSJ13.S3.DumpCommandsGloss",
    )

    sa[2][1]["Prompt"] = (
        "خط سوم کد زیر را اصلاح کن تا پس از پایان استفاده، بافر قرض‌گرفته‌شده به‌درستی به استخر برگردد و ظرفیت استخر هدر نرود."
    )
    sa[2][1]["AcceptedAnswers"] = [
        x for x in sa[2][1].get("AcceptedAnswers", [])
        if x.strip().startswith("finally")
    ]
    sa[2][1]["AcceptedAnswers"] = _add_unique(
        sa[2][1]["AcceptedAnswers"],
        [
            "finally { ArrayPool<byte>.Shared.Return(buffer, true) }",
            "finally { ArrayPool<byte>.Shared.Return(buffer, false) }",
        ],
    )
    csj13["JobReady"]["Interview"]["ModelAnswer"] = must_replace(
        csj13["JobReady"]["Interview"]["ModelAnswer"],
        "(`byte[85_000]` یا رشته‌های `char[42_500]`)",
        "(`byte[85_000]`، آرایه‌های `char[42_500]` یا رشته‌های با حدود ۴۲٬۵۰۰ کاراکتر)",
        "CSJ13.Primary.LohCharArrayFix",
    )
    sa[4][0]["Prompt"] = must_replace(
        sa[4][0]["Prompt"],
        "بدون محدودیت سقف و TTL",
        "بدون محدودیت سقف و زمان انقضا (TTL)",
        "CSJ13.Set5Q1.TtlGloss",
    )
    sa[4][1]["Prompt"] = (
        "در متد اکشن کنترلر وب پایین (`IActionResult` خروجی استاندارد وب در کنترلر است)، کدام خط با مداخلهٔ مصنوعی در زمان‌بندی GC سرور را کند می‌کند؟"
    )


def _patch_csj14(csj14: dict, sa: list) -> None:
    s0 = csj14["Sessions"][0]
    s0["Text"] = must_replace(
        s0["Text"],
        "یک **اتصال دیتابیس (`DbConnection`)** استخر اتصال را اشغال کرده،",
        "یک **اتصال دیتابیس (`DbConnection`)** استخر اتصال (**Connection Pool** یعنی مخزن اتصال‌های آماده تا هر درخواست TCP جدید نسازد) را اشغال کرده،",
        "CSJ14.S1.ConnPoolGloss",
    )

    extra1 = csj14["JobReady"]["AdditionalInterviews"][0]
    extra1["Code"] = must_replace(
        extra1["Code"],
        "public void CreateReport([FromServices] AppDbContext db)",
        "// [FromServices] سرویس تزریق‌شده را در پارامتر اکشن وب می‌گیرد:\npublic void CreateReport([FromServices] AppDbContext db)",
        "CSJ14.Extra1.FromServicesGloss",
    )

    # Align Set4.Q2 with act dispose-fillblank (ReleaseNativeHandle instead of _handle.Dispose() with Finalizer)
    q31 = sa[3][1]
    q31["Code"] = "public void Dispose()\n{\n    ReleaseNativeHandle();\n}"
    q31["Answer"] = "public void Dispose()\n{\n    ReleaseNativeHandle();\n    GC.SuppressFinalize(this);\n}"
    q31["AcceptedAnswers"] = [
        "ReleaseNativeHandle(); GC.SuppressFinalize(this);",
        "GC.SuppressFinalize(this);",
        "public void Dispose() { ReleaseNativeHandle(); GC.SuppressFinalize(this); }",
        "GC.SuppressFinalize(this)",
        "ReleaseNativeHandle();\nGC.SuppressFinalize(this);",
    ]


def _patch_csj15(csj15: dict, sa: list) -> None:
    s0 = csj15["Sessions"][0]
    s0["Text"] = must_replace(
        s0["Text"],
        "بک‌اند مدرن .NET بر **`System.Text.Json`** تکیه دارد؛ چون مستقیماً بر پایهٔ `Span<byte>` بدون تخصیص رشتهٔ اضافه کار می‌کند",
        "بک‌اند مدرن .NET بر **`System.Text.Json`** تکیه دارد؛ چون مستقیماً روی پنجرهٔ بایت‌های UTF-8 (`Span<byte>` بدون تخصیص رشته — فصل ۲۴) کار می‌کند",
        "CSJ15.S1.SpanByteGloss",
    )

    s1 = csj15["Sessions"][1]
    s1["Text"] = must_replace(
        s1["Text"],
        "var node = JsonNode.Parse(\"{\\\"id\\\":10}\")!.AsObject();\nnode[\"status\"] = \"Open\";\nConsole.WriteLine(node.ToJsonString());\n\npublic sealed record TicketBrief(int Id, string Title);\n\n[JsonSerializable(typeof(TicketBrief))]\ninternal partial class AppJsonContext : JsonSerializerContext { }",
        "var node = JsonNode.Parse(\"{\\\"id\\\":10}\")!.AsObject();\nnode[\"status\"] = \"Open\";\nConsole.WriteLine(node.ToJsonString());\n\n// مثال فراخوانی Source Generator بدون نیاز به Reflection:\nvar aotJson = System.Text.Json.JsonSerializer.Serialize(new TicketBrief(10, \"VPN\"), AppJsonContext.Default.TicketBrief);\nConsole.WriteLine(aotJson);\n\npublic sealed record TicketBrief(int Id, string Title);\n\n[JsonSerializable(typeof(TicketBrief))]\ninternal partial class AppJsonContext : JsonSerializerContext { }",
        "CSJ15.S2.InvokeSourceGen",
    )
    s1["Text"] = must_replace(
        s1["Text"],
        "```output\n{\"id\":10,\"status\":\"Open\"}\n```",
        "```output\n{\"id\":10,\"status\":\"Open\"}\n{\"Id\":10,\"Title\":\"VPN\"}\n```",
        "CSJ15.S2.InvokeSourceGenOutput",
    )

    s2 = csj15["Sessions"][2]
    s2["Text"] = must_replace(
        s2["Text"],
        "(نردبان سرعت: Reflection خام -> کش `PropertyInfo` -> `Delegate.CreateDelegate` -> Source Generator).",
        "(نردبان سرعت: Reflection خام -> کش `PropertyInfo` -> `Delegate.CreateDelegate` (ساخت فراخوانندهٔ تایپ‌شدهٔ سریع روی متد کشف‌شده) -> Source Generator).",
        "CSJ15.S3.CreateDelegateGloss",
    )
    s2["Text"] = must_replace(
        s2["Text"],
        "Console.WriteLine($\"Tag={tag1}, SameCached={tag1 == tag2}\");",
        "Console.WriteLine($\"Tag={tag1}, SameCached={ReferenceEquals(tag1, tag2)}\");",
        "CSJ15.S3.ReferenceEquals",
    )

    csj15["JobReady"]["Interview"]["Code"] = must_replace(
        csj15["JobReady"]["Interview"]["Code"],
        "var json = JsonSerializer.Serialize(_db.Tickets.Include(t => t.Category).ToList(), opts);",
        "// .Include(t => t.Category) جدول مرتبط را با گراف Entity بارگذاری می‌کند (EF Core در فصل ۱۸)\n    var json = JsonSerializer.Serialize(_db.Tickets.Include(t => t.Category).ToList(), opts);",
        "CSJ15.IV.IncludeComment",
    )

    sa[2][1]["AcceptedAnswers"] = _add_unique(
        sa[2][1].get("AcceptedAnswers", []),
        [
            "private static readonly JsonSerializerOptions _jsonOpts = new() { PropertyNamingPolicy = JsonNamingPolicy.CamelCase };",
            "static readonly JsonSerializerOptions _jsonOpts = new() { PropertyNamingPolicy = JsonNamingPolicy.CamelCase };",
            "private static readonly JsonSerializerOptions _jsonOpts = new JsonSerializerOptions { PropertyNamingPolicy = JsonNamingPolicy.CamelCase };",
            "static readonly JsonSerializerOptions JsonOpts = new() { PropertyNamingPolicy = JsonNamingPolicy.CamelCase }",
            "private static readonly JsonSerializerOptions JsonOpts = new() { PropertyNamingPolicy = JsonNamingPolicy.CamelCase }",
            "static readonly JsonSerializerOptions jsonOpts = new() { PropertyNamingPolicy = JsonNamingPolicy.CamelCase }",
            "private static readonly JsonSerializerOptions jsonOpts = new() { PropertyNamingPolicy = JsonNamingPolicy.CamelCase }",
            "static readonly JsonSerializerOptions JsonOpts = new JsonSerializerOptions() { PropertyNamingPolicy = JsonNamingPolicy.CamelCase };",
            "private static readonly JsonSerializerOptions JsonOpts = new JsonSerializerOptions() { PropertyNamingPolicy = JsonNamingPolicy.CamelCase };",
            "private static readonly JsonSerializerOptions JsonOpts = JsonSerializerOptions.Web;",
            "static readonly JsonSerializerOptions JsonOpts = JsonSerializerOptions.Web;",
            "JsonSerializerOptions.Web",
        ],
    )
    sa[3][0]["Options"][1] = "کد ایستا می‌سازد و نیاز به `Reflection` زمان اجرا و زمان راه‌اندازی (Cold Start) را می‌برد"


def _patch_csj16(csj16: dict, sa: list) -> None:
    s0 = csj16["Sessions"][0]
    s0["Text"] = must_replace(
        s0["Text"],
        "ضمناً درون `try/catch` حق نوشتن `yield return` نداری (فقط `try/finally` مجاز است).",
        "ضمناً درون بدنهٔ `try` وقتی `catch` دارد (`CS1626`) و درون `finally` (`CS1625`) نمی‌توان `yield return` نوشت؛ اما در بدنهٔ `try` درون ساختار `try/finally` مجاز است (درون خود بلوک `catch` هم خطای کامپایل `CS1631` می‌دهد).",
        "CSJ16.S1.YieldTryCatchPrecision",
    )
    sa[4][0]["Options"][3] = "`ArrayList` غیرژنریک تا تمام انواع مدل‌ها را در یک صف مشترک بپذیرد"


def _patch_csj17(csj17: dict) -> None:
    s0 = csj17["Sessions"][0]
    s0["Text"] = must_replace(
        s0["Text"],
        "| **`IQueryable<T>`** | **`Expression<Func<T, bool>>`** (درخت عبارت) | ترجمه به **SQL** روی دیتابیس | تنها ردیف‌های مطابقِ فیلتر و ستون‌های خواسته‌شده منتقل می‌شوند |",
        "| **`IQueryable<T>`** | **`Expression<Func<T, bool>>`** (درخت نحوی انتزاعی / `AST`) | ترجمه به **SQL** با `IQueryProvider` (مترجم دیتابیس مثل هستهٔ EF Core) | تنها ردیف‌های مطابقِ فیلتر و ستون‌های خواسته‌شده منتقل می‌شوند |",
        "CSJ17.S1.AstIQueryProviderGloss",
    )
    s0["Text"] = must_replace(
        s0["Text"],
        "اگر متد محلی خودت یا `.Compile()` را وسط `Where`/`OrderBy` بگذاری، EF Core قادر به ترجمه نیست و خطا می‌گیرد.",
        "اگر متد محلی خودت یا `.Compile()` (تبدیل درخت عبارت به `Func` باینریِ غیرقابل‌ترجمه) را وسط `Where`/`OrderBy` بگذاری، EF Core قادر به ترجمه نیست و خطا می‌گیرد.",
        "CSJ17.S1.CompileGloss",
    )

    s1 = csj17["Sessions"][1]
    s1["Text"] = must_replace(
        s1["Text"],
        "### دو نکتهٔ کلیدی تولیدی در صفحه‌بندی و مرز Repository",
        "### ویرایش و حذف گروهی سمت سرور با `ExecuteUpdateAsync` / `ExecuteDeleteAsync`\n\nوقتی می‌خواهی ۱٬۰۰۰ سفارش لغوشدهٔ قدیمی را ببندی، هرگز همه‌شان را با `ToListAsync` وارد رم نکن؛ در EF Core از `.ExecuteUpdateAsync(...)` و `.ExecuteDeleteAsync(...)` مستقیم روی `IQueryable` استفاده کن تا یک دستور `UPDATE` / `DELETE` مستقیم در SQL اجرا شود و `ChangeTracker` دور زده شود (فقط حواست باشد به تغییر وضعیتِ این عملیات در همان ردیف‌های داخل حافظهٔ همین `DbContext` فعلی اعمال نمی‌شود).\n\n### دو نکتهٔ کلیدی تولیدی در صفحه‌بندی و مرز Repository",
        "CSJ17.S2.BulkOpsCallout",
    )


def _patch_csj18(csj18: dict, sa: list) -> None:
    s1 = csj18["Sessions"][1]
    # Expand N+1 Query + AsSplitQuery + runnable .NET 9 CountBy / .NET 10 LeftJoin
    s1["Text"] = must_replace(
        s1["Text"],
        "- **تلهٔ `N+1 Query` و `AsSplitQuery()`:** لودکردن فرزندها داخل حلقه N+1 کوئری می‌سازد؛ اما گرفتن چند `.Include()` هم‌زمان روی جدول یک-به-چند نیز ضرب دکارتی (**Cartesian Explosion**) می‌دهد که با `.AsSplitQuery()` حل می‌شود.\n- **Streaming vs Buffering و نوآوری .NET 9/10:** عملگرهای `Where`/`Select`/`Take` جریان‌پذیرند اما `OrderBy`/`GroupBy`/`Distinct` باید کل ورودی را اول بافر کنند. در EF Core `GroupBy(...).Select(...)` را پیش از `ToListAsync()` بنویس؛ و در حافظه از `.NET 9` **`CountBy`/`AggregateBy`** (بدون تخصیص گروه میانی!) و `.NET 10` **`LeftJoin`** بهره ببر.",
        "- **Streaming vs Buffering و نوآوری .NET 9/10:** عملگرهای `Where`/`Select`/`Take` جریان‌پذیرند اما `OrderBy`/`GroupBy`/`Distinct` باید کل ورودی را اول بافر کنند. در EF Core `GroupBy(...).Select(...)` را پیش از `ToListAsync()` بنویس؛ و در حافظه از `.NET 9` **`CountBy`/`AggregateBy`** (شمارش مستقیم بدون تخصیص گروه میانی) و `.NET 10` **`LeftJoin`** بهره ببر.\n\n### مقابلهٔ عملی با `N+1 Query`، انفجار دکارتی و `.AsSplitQuery()`\n\nاگر ۱۰۰ تیکت را بخوانی و درون `foreach` برای هر کدام پیام‌هایش را جداگانه بخوانی، **۱۰۱ کوئری (`1 + N`)** به دیتابیس می‌زنی! اما نوشتن چند `.Include()` کنار هم روی رابطه‌های یک-به-چند هم باعث **Cartesian Explosion** می‌شود (مثلاً ۱ تیکت با ۱۰ کامنت و ۱۰ پیوست = `10 × 10 = 100` سطر تکراری در یک `JOIN`!).\n\n```csharp\n// ۱) رفع N+1 و پرهیز از Join سنگین با Split Query در EF Core (روی IQueryable):\n// var tickets = await _db.Tickets.AsNoTracking()\n//     .Include(t => t.Comments)\n//     .Include(t => t.Attachments)\n//     .AsSplitQuery() // ۱ کوئری برای تیکت، ۱ برای کامنت‌ها، ۱ برای پیوست‌ها!\n//     .ToListAsync(ct);\n// نکته: در تغییرات هم‌زمان برای دید ثابت بین چند کوئریِ Split، تراکنش خواندنی باز کن؛ در گزارش‌ها `.Select(...)` همچنان سریع‌تر است.\n\n// ۲) نمونهٔ زندهٔ LINQ مدرن در .NET 9/10 (CountBy و LeftJoin):\nvar ticketRows = new[] { (Id: 1, Tier: \"Vip\"), (Id: 2, Tier: \"Vip\"), (Id: 3, Tier: \"Free\") };\nforeach (var pair in ticketRows.CountBy(t => t.Tier))\n    Console.WriteLine($\"{pair.Key}:{pair.Value}\");\n\nvar slaPolicies = new[] { (Tier: \"Vip\", Hours: 2) };\nvar joined = ticketRows.LeftJoin(slaPolicies, t => t.Tier, s => s.Tier,\n    (t, s) => $\"T{t.Id}->{s.Hours}h\");\nConsole.WriteLine(string.Join(\", \", joined));\n```\n\n```output\nVip:2\nFree:1\nT1->2h, T2->2h, T3->0h\n```",
        "CSJ18.S2.NPlusOneAndNet10Linq",
    )

    # Upgrade redundant Set4.Q1 (duplicated SelectMany from Set1.Q2) to test N+1 & AsSplitQuery!
    sa[3][0] = {
        "Skill": "عملگرها و دام‌های پیمایش",
        "Prompt": "گرفتن هم‌زمان `.Include(t => t.Comments).Include(t => t.Attachments)` برای یک تیکت چه مشکلی می‌سازد و راه‌حل دقیق EF Core چیست (با توجه به نکتهٔ ثبات داده)؟",
        "Kind": "choice",
        "Options": [
            "خطای کامپایل می‌دهد چون فقط یک `.Include()` در هر کوئری مجاز است",
            "انفجار دکارتی می‌سازد؛ راهش `AsSplitQuery` (یا `Select` DTO) است",
            "باعث تبدیل کل دستور SQL به `N+1` بدون امکان استفاده از `AsNoTracking` می‌شود",
            "تنها راه حذف ضرب دکارتی حذف تمام رابطه‌های جدول در دیتابیس است",
        ],
        "Answer": "1",
        "OptionHints": [
            "چند Include کامپایل می‌شود اما JOIN چند کلکسیون یک-به-چند سطرها را ضرب می‌کند.",
            "",
            "`AsSplitQuery` کوئری را به چند SELECT جدا می‌شکند، ولی تعداد آن‌ها ثابت و مستقل از N است و با AsNoTracking سازگار است.",
            "با `.AsSplitQuery()` (و در نیاز به Snapshot یکدست درون تراکنش) یا `.Select(...)` مشکل بی‌تغییر Schema حل می‌شود.",
        ],
        "Feedback": "`AsSplitQuery()` هر کلکسیون را با یک کوئری مستقل (به جای ضرب دکارتی) می‌گیرد و برای خواندن گزارش، Projection با `.Select(...)` حتی بهینه‌تر است.",
    }

    # Enrich IV Primary FollowUp #2 with N+1 / AsSplitQuery depth
    ivp = csj18["JobReady"]["Interview"]
    ivp["FollowUps"][1] = (
        "روی `List<Ticket>` در حافظه آیا `list.Any()` سریع‌تر از `list.Count > 0` است؟ همچنین اگر دو `.Include()` یک-به-چند کنار هم داشتیم چه خطری رخ می‌دهد و `.AsSplitQuery()` چه مصالحه‌ای دارد؟"
    )
    ivp["ModelAnswer"] = must_replace(
        ivp["ModelAnswer"],
        "و در جمع‌آوری آرایه‌های تودرتو `SelectMany` به کار می‌آید).",
        "و در جمع‌آوری آرایه‌های تودرتو `SelectMany` به کار می‌آید). هنگام لود دو کلکسیون (`Include(Comments).Include(Attachments)`) به‌جای ضرب دکارتی (Cartesian Explosion) می‌توان با `.AsSplitQuery()` هر کدام را با یک `SELECT` جدا خواند (به شرط پذیرش یا بستن تراکنش برای ثبات خوانش میان کوئری‌ها؛ و برای گزارش‌ها DTO `.Select(...)` همیشه سبک‌تر است).",
        "CSJ18.IVP.SplitQueryDepth",
    )


def _patch_csj19(csj19: dict, sa: list) -> None:
    s0 = csj19["Sessions"][0]
    s0["Text"] = must_replace(
        s0["Text"],
        "تنها چیزی را که قرارداد **`GetAwaiter()` / `INotifyCompletion`** داشته باشد می‌پذیرد و **`ExecutionContext` / `AsyncLocal<T>`** (مثل TraceId و Culture) را هنگام تعلیق هم‌راستا به ادامهٔ اجرا منتقل می‌کند:",
        "تنها چیزی را که قرارداد **`GetAwaiter()` / `INotifyCompletion`** (یا **`ICriticalNotifyCompletion`** برای پرهیز از ثبت اضافه در `AwaitUnsafeOnCompleted`) داشته باشد می‌پذیرد.\n\nاین سازوکار **`ExecutionContext`** همراه **`AsyncLocal<T>`** (داده‌های جاریِ همراه جریان ناهمگام مثل `TraceId` و `Culture`) را هنگام تعلیق به ادامهٔ اجرا منتقل می‌کند:",
        "CSJ19.S1.AsyncLocalAndCritical",
    )
    sa[2][1]["AcceptedAnswers"] = _add_unique(
        sa[2][1].get("AcceptedAnswers", []),
        [
            "public Task<Ticket?> FindAsync(int id, CancellationToken ct) => _db.Tickets.AsNoTracking().FirstOrDefaultAsync(x => x.Id == id, ct);",
            "public Task<Ticket?> FindAsync(int id, CancellationToken ct) => _db.Tickets.AsNoTracking().FirstOrDefaultAsync(t => t.Id == id, ct);",
            "public Task<Ticket?> FindAsync(int id, CancellationToken ct) => _db.Tickets.FirstOrDefaultAsync(t => t.Id == id, ct);",
            "public async Task<Ticket?> FindAsync(int id, CancellationToken ct) => await _db.Tickets.AsNoTracking().FirstOrDefaultAsync(t => t.Id == id, ct);",
            "public async Task<Ticket?> FindAsync(int id, CancellationToken ct) => await _db.Tickets.FirstOrDefaultAsync(t => t.Id == id, ct);",
            "_db.Tickets.AsNoTracking().FirstOrDefaultAsync(t => t.Id == id, ct);",
            "_db.Tickets.FirstOrDefaultAsync(t => t.Id == id, ct);",
        ],
    )


def _patch_csj20(csj20: dict) -> None:
    s0 = csj20["Sessions"][0]
    s0["Text"] = must_replace(
        s0["Text"],
        "(یا در `dotnet-dump` با `parallelstacks`/`clrthreads` تردهای قفل روی `.Result` دیده می‌شوند).",
        "(یا در `dotnet-dump` با دستورهای بررسی تردها یعنی `parallelstacks`/`clrthreads` می‌توان قفل‌شدن تردها روی `.Result` را دید).",
        "CSJ20.S1.DumpGloss",
    )
    s0["Text"] = must_replace(
        s0["Text"],
        "از الگوی **`CreateAsync(...)` / `Lazy<Task<T>>` / `IHostedService.StartAsync`** کمک بگیر.",
        "از الگوی متد سازندهٔ **`CreateAsync(...)` / `Lazy<Task<T>>` (تولید تنبل تک‌باره — فصل ۲۳) / `IHostedService.StartAsync` (متد ناهمگام راه‌اندازی سرویس میزبان)** کمک بگیر.",
        "CSJ20.S1.LazyHostedGloss",
    )


def _patch_csj21(csj21: dict, sa: list) -> None:
    s0 = csj21["Sessions"][0]
    s0["Text"] = must_replace(
        s0["Text"],
        "کافی است این `ct` را تا پایین‌ترین لایه‌ها برسانی:\n- **در EF Core:**",
        "کافی است این `ct` را تا پایین‌ترین لایه‌ها برسانی:\n\n- **در EF Core:**",
        "CSJ21.S1.ParagraphBreak",
    )
    s0["Text"] = must_replace(
        s0["Text"],
        "- **در Dapper:** استفاده از **`new CommandDefinition(sql, param, cancellationToken: ct)`**",
        "- **در Dapper (میکرو-ORM سبکِ اجرای مستقیم SQL) / `NpgsqlConnection` (درایور PostgreSQL):** استفاده از **`new CommandDefinition(sql, param, cancellationToken: ct)`**",
        "CSJ21.S1.DapperNpgsqlGloss",
    )

    s1 = csj21["Sessions"][1]
    s1["Text"] = must_replace(
        s1["Text"],
        "linked.CancelAfter(TimeSpan.FromSeconds(3));",
        "linked.CancelAfter(TimeSpan.FromSeconds(3)); // برای تست‌پذیری تایم‌اوت بدون انتظار واقعی، CreateLinkedTokenSource را با TimeProvider (CSJ04) بساز",
        "CSJ21.S2.TimeProviderNote",
    )

    s2 = csj21["Sessions"][2]
    s2["Text"] = must_replace(
        s2["Text"],
        "بستن `StreamWriter` یا `Utf8JsonWriter` نیاز دارد بایت‌های ماندهٔ بافر ناهمگام روی خروجی **Flush** شوند. همچنین اگر کلاسی **هم `IDisposable` و هم `IAsyncDisposable`** دارد، الگوی دوگانهٔ رسمی این است: `DisposeAsync()` متد `await DisposeAsyncCore()` را می‌زند، سپس `Dispose(false)` و `GC.SuppressFinalize(this)` تا کار دو بار انجام نشود.",
        "بستن `StreamWriter` یا `Utf8JsonWriter` نیاز دارد بایت‌های ماندهٔ بافر ناهمگام روی خروجی **Flush** شوند. همچنین اگر کلاسی **هم `IDisposable` و هم `IAsyncDisposable`** دارد، الگوی دوگانهٔ رسمی این است (`DisposeAsync` ابتدا `await DisposeAsyncCore()` را صدا می‌زند، سپس `Dispose(disposing: false)` و `GC.SuppressFinalize(this)` تا کار دو بار انجام نشود):\n\n```csharp\npublic class DualExportStream : IDisposable, IAsyncDisposable\n{\n    private Stream? _stream = new MemoryStream();\n    public void Dispose() { Dispose(disposing: true); GC.SuppressFinalize(this); }\n    public async ValueTask DisposeAsync()\n    {\n        await DisposeAsyncCore();\n        Dispose(disposing: false);\n        GC.SuppressFinalize(this);\n    }\n    protected virtual void Dispose(bool disposing) { if (disposing) { _stream?.Dispose(); _stream = null; } }\n    protected virtual async ValueTask DisposeAsyncCore() { if (_stream is not null) { await _stream.DisposeAsync(); _stream = null; } }\n}\n```",
        "CSJ21.S3.DualDisposeAsyncCoreCode",
    )
    s2["Text"] = must_replace(
        s2["Text"],
        "برای اینکه یک `DataReader` و اتصال دیتابیس چندین دقیقه باز نماند",
        "برای اینکه یک `DataReader` (خوانندهٔ روبه‌جلوی سطرهای دیتابیس که تا پایان خوانش اتصال را باز نگه می‌دارد) و اتصال دیتابیس چندین دقیقه باز نماند",
        "CSJ21.S3.DataReaderGloss",
    )

    sa[2][1]["Prompt"] = (
        "این متد جست‌وجو را طوری اصلاح کن که پارامتر `CancellationToken ct` بگیرد و لغو درخواست از کنترلر تا لایهٔ EF Core عبور داده شود."
    )
    sa[2][1]["AcceptedAnswers"] = _add_unique(
        sa[2][1].get("AcceptedAnswers", []),
        [
            "public Task<List<Ticket>> SearchAsync(string q, CancellationToken cancellationToken) => _db.Tickets.Where(t => t.Title.Contains(q)).ToListAsync(cancellationToken);",
            "public Task<List<Ticket>> SearchAsync(string q, CancellationToken token) => _db.Tickets.Where(t => t.Title.Contains(q)).ToListAsync(token);",
            "public async Task<List<Ticket>> SearchAsync(string q, CancellationToken cancellationToken) => await _db.Tickets.Where(t => t.Title.Contains(q)).ToListAsync(cancellationToken);",
            "public async Task<List<Ticket>> SearchAsync(string q, CancellationToken ct = default) => await _db.Tickets.Where(t => t.Title.Contains(q)).ToListAsync(ct);",
            "ToListAsync(cancellationToken)",
        ],
    )


def _patch_csj22(csj22: dict, sa: list) -> None:
    csj22["Example"] = must_replace(
        csj22["Example"],
        "using var client = new HttpClient(new SocketsHttpHandler",
        "// فقط در این دموی کنسول از using استفاده شده؛ در سرویس وب این نمونه را static/Singleton نگه دار یا از IHttpClientFactory بگیر:\nusing var client = new HttpClient(new SocketsHttpHandler",
        "CSJ22.Example.ConsoleDisclaimer",
    )
    s0 = csj22["Sessions"][0]
    s0["Text"] = must_replace(
        s0["Text"],
        "**هرگز هدر کاربری (`DefaultRequestHeaders.Authorization`) را روی کلاینت مشترک عوض نکن** تا بین کاربران Race Condition و نشت توکن ندهد (از `HttpRequestMessage` یا `DelegatingHandler` استفاده کن).",
        "**هرگز هدر کاربری (`DefaultRequestHeaders.Authorization`) را روی کلاینت مشترک عوض نکن** تا بین کاربران Race Condition و نشت توکن ندهد (هدر را روی `HttpRequestMessage` یا درون `DelegatingHandler` یعنی لایهٔ میانی درخواست‌های `HttpClient` بگذار).",
        "CSJ22.S1.DelegatingHandlerGloss",
    )
    s0["Text"] = must_replace(
        s0["Text"],
        "using var exampleClient = new HttpClient(handler, disposeHandler: false);",
        "// فقط در دموی کنسول؛ در سرویس واقعی این کلاینت را static/Singleton نگه دار یا از کارخانه بگیر:\nusing var exampleClient = new HttpClient(handler, disposeHandler: false);",
        "CSJ22.S1.ConsoleDisclaimer",
    )

    s1 = csj22["Sessions"][1]
    s1["Text"] = must_replace(
        s1["Text"],
        "این متد از بستهٔ `Microsoft.Extensions.Http.Resilience` می‌آید.",
        "این متد از بستهٔ `Microsoft.Extensions.Http.Resilience` (.NET 8+ بر پایهٔ Polly v8) می‌آید (در کدهای قدیمی‌تر Polly v7 ممکن است شکل `AddPolicyHandler(...RetryAsync(5))` را ببینی که بدون Backoff و Jitter خطرناک بود).",
        "CSJ22.S2.PollyV7Bridge",
    )

    s2 = csj22["Sessions"][2]
    s2["Text"] = must_replace(
        s2["Text"],
        "Scope تازه می‌سازد. حواست باشد",
        "Scope تازه می‌سازد.\n\nحواست باشد",
        "CSJ22.S3.ParagraphBreak",
    )
    s2["Text"] = must_replace(
        s2["Text"],
        "حتماً از صف پایدار بیرونی (مثل الگوی **Transactional Outbox** در دیتابیس کنار RabbitMQ/Kafka) استفاده کن.",
        "حتماً از صف پایدار بیرونی (مثل الگوی **Transactional Outbox** یعنی ذخیرهٔ پیام کنار رکورد در همان تراکنش دیتابیس برای ارسال مطمئن به RabbitMQ/Kafka) استفاده کن.",
        "CSJ22.S3.OutboxGloss",
    )
    s2["Text"] = must_replace(
        s2["Text"],
        "موقع Shutdown سرور (`SIGTERM`) هم نیمه‌کاره کشته می‌شود.",
        "موقع Shutdown سرور (`SIGTERM` یعنی سیگنال توقف عادی سرور/کانتینر) هم نیمه‌کاره کشته می‌شود.",
        "CSJ22.S3.SigtermGloss",
    )

    acts = {a["Id"]: a for a in csj22["Activities"]}
    acts["resilience-bugline"]["Prompt"] = (
        "در کد زیر از API قدیمی‌تر Polly v7 استفاده شده؛ کدام سطر باعث طوفان Retry بدون وقفه و تصادفی‌سازی (`Thundering Herd`) و ریسک اجرای تکراری تراکنش می‌شود؟"
    )
    sa[3][1]["AcceptedAnswers"] = _add_unique(
        sa[3][1].get("AcceptedAnswers", []),
        [
            "await Parallel.ForEachAsync(ids, async (id, token) => await SendAsync(id, token))",
            "await Parallel.ForEachAsync(ids, (id, token) => SendAsync(id, token));",
            "await Parallel.ForEachAsync(ids, (id, token) => SendAsync(id, token))",
        ],
    )


def _patch_csj23(csj23: dict, sa: list) -> None:
    csj23["Example"] = must_replace(
        csj23["Example"],
        "counts.AddOrUpdate(\"open\", 1, static (_, oldVal) => oldVal + 1);",
        "// AddOrUpdate اگر کلید نباشد مقدار اولیه می‌گذارد و اگر باشد مقدار جدید را محاسبه می‌کند:\ncounts.AddOrUpdate(\"open\", 1, static (_, oldVal) => oldVal + 1);",
        "CSJ23.Example.AddOrUpdateGloss",
    )

    s0 = csj23["Sessions"][0]
    # HIGH: System.Threading.Lock code + CS9216 trap + PeriodicTimer snippet
    s0["Text"] = must_replace(
        s0["Text"],
        "### خط قرمز مرگبار در کار با `SemaphoreSlim`",
        "### کلاس جدید **`System.Threading.Lock`** (.NET 9+ / C# 13) و تلهٔ **`CS9216`**\n\nدر **.NET 9+** به‌جای قفل‌کردن یک `object` عمومی از کلاس سبک **`System.Threading.Lock`** استفاده کن؛ کامپایلر وقتی متغیر از نوع `Lock` باشد، بلوک `lock (_sync)` را به الگوی سریعِ `using (_sync.EnterScope())` (`ref struct Lock.Scope` با سربار کمتر و عدم امکان دستکاری تصادفی بیرون قفل) تبدیل می‌کند.\n\n**تلهٔ مصاحبه‌ای `CS9216`:** هرگز یک نمونهٔ `new Lock()` را در متغیر `private readonly object _sync` نریز! چون کامپایلر دیگر نوع `Lock` را نمی‌بیند و بی‌صدا به `Monitor.Enter` قدیمی برمی‌گردد (و اگر جایی به عنوان `Lock` و جای دیگر به عنوان `object` قفل بزنی، **دو قفل کاملاً جداگانه** گرفته می‌شود!). همچنین در سرویس‌های پس‌زمینه به‌جای `while + Task.Delay` از **`PeriodicTimer`** استفاده کن تا انحراف زمانی ایجاد نشود.\n\n```csharp\n// ۱) شکل درست در .NET 9+ (هرگز Lock را توی object نریز -> هشدار CS9216!):\nvar gate = new Lock();\nint shared = 0;\nlock (gate) { shared++; } // کامپایلر به EnterScope() تبدیل می‌کند\nConsole.WriteLine($\"LockedVal={shared}\");\n\n// ۲) الگوی بدون انحراف برای کار دوره‌ای در BackgroundService:\nusing var timer = new PeriodicTimer(TimeSpan.FromMilliseconds(5));\nint ticks = 0;\nwhile (await timer.WaitForNextTickAsync() && ++ticks < 2) { }\nConsole.WriteLine($\"TimerTicks={ticks}\");\n```\n\n```output\nLockedVal=1\nTimerTicks=2\n```\n\n### خط قرمز مرگبار در کار با `SemaphoreSlim`",
        "CSJ23.S1.LockClassAndPeriodicTimer",
    )

    s1 = csj23["Sessions"][1]
    s1["Text"] = must_replace(
        s1["Text"],
        "در الگوی **`Double-Check Locking`** یک‌بار پیش از قفل چک می‌کنیم و بعد از ورود به `SemaphoreSlim` دوباره چک می‌کنیم.",
        "در الگوی **`Double-Check Locking`** یک‌بار پیش از قفل چک می‌کنیم (در کار با فیلد ساده روی معماری‌های ARM64 از `volatile` یا `Volatile.Read` برای خوانش مطمئن بین هسته‌های CPU کمک بگیر) و بعد از ورود به `SemaphoreSlim` دوباره چک می‌کنیم.",
        "CSJ23.S2.VolatileDoubleCheck",
    )
    s1["Text"] = must_replace(
        s1["Text"],
        "حتماً در `catch` آن نمونهٔ خراب را دقیق با `cache.TryRemove(KeyValuePair.Create(key, lazyVal));` پاک کن!",
        "حتماً در `catch` آن نمونهٔ خراب را دقیق با `cache.TryRemove(KeyValuePair.Create(key, lazyVal));` پاک کن!\n\nچرا `KeyValuePair`؟ چون اگر ترد دیگری در این فاصله یک مقدار سالم تازه درج کرده باشد، `TryRemove(key, out _)` ساده آن مقدار سالم را هم پاک می‌کرد، اما این اضافه‌بار فقط همان نمونهٔ خراب را حذف می‌کند.",
        "CSJ23.S2.TryRemoveKvpWhy",
    )

    sa[2][1]["AcceptedAnswers"] = _add_unique(
        sa[2][1].get("AcceptedAnswers", []),
        [
            "await _gate.WaitAsync(ct);\ntry { await SaveAsync(ct); } finally { _gate.Release(); }",
            "await _gate.WaitAsync(ct);\ntry\n{\n    await SaveAsync(ct);\n}\nfinally\n{\n    _gate.Release();\n}",
            "try { await SaveAsync(ct); } finally { _gate.Release(); }",
        ],
    )
    sa[4][0]["Prompt"] = (
        "اگر پس از گرفتن مجوز با `await _semaphore.WaitAsync(ct);` در بدنهٔ کار استثنا رخ دهد ولی `_semaphore.Release()` داخل `finally` گذاشته نشده باشد چه می‌شود؟"
    )


def _patch_csj24(csj24: dict, sa: list) -> None:
    s1 = csj24["Sessions"][1]
    s1["Text"] = must_replace(
        s1["Text"],
        "موقت روی Heap می‌سازد. اما با `code.AsSpan()`",
        "موقت روی Heap می‌سازد.\n\nاما با `code.AsSpan()`",
        "CSJ24.S2.ParagraphBreak",
    )
    # HIGH: cache SearchValues as static readonly + remove .ToString() inside $"Year={year}"!
    s1["Text"] = must_replace(
        s1["Text"],
        "و برای جست‌وجوی پرسرعت سیمد/برداری از .NET 8+ با **`SearchValues<char>`**، کل عملیات با **صفر بایت Heap Allocation** انجام می‌شود!",
        "و برای جست‌وجوی پرسرعت سیمد/برداری از .NET 8+ با **`SearchValues<char>`** (که **حتماً باید در فیلد `static readonly` کش شود** تا جدول جست‌وجویش فقط یک‌بار هنگام شروع ساخته شود، نه در هر فراخوانی!)، کل عملیات با **صفر بایت Heap Allocation** انجام می‌شود!",
        "CSJ24.S2.SearchValuesStaticRule",
    )
    s1["Text"] = must_replace(
        s1["Text"],
        "using System.Buffers;\n\nvar sep = SearchValues.Create(\"-:\");\nReadOnlySpan<char> raw = \"TKT-2026:042\".AsSpan();\nint firstSep = raw.IndexOfAny(sep);\nvar year = raw.Slice(firstSep + 1, 4);\nConsole.WriteLine($\"Year={year.ToString()}\");",
        "using System.Buffers;\n\nReadOnlySpan<char> raw = \"TKT-2026:042\".AsSpan();\nint firstSep = raw.IndexOfAny(TicketFormats.Separators);\nReadOnlySpan<char> year = raw.Slice(firstSep + 1, 4);\nConsole.WriteLine($\"Year={year}\"); // در C# 10+ ارسال مستقیم Span به $\"...\" بدون .ToString() صفر تخصیص دارد!",
        "CSJ24.S2.NoToStringAndStaticSearchValues",
    )
    s1["Text"] = must_replace(
        s1["Text"],
        "    if (rented is not null) ArrayPool<byte>.Shared.Return(rented);\n}",
        "    if (rented is not null) ArrayPool<byte>.Shared.Return(rented);\n}\n\nstatic class TicketFormats\n{\n    public static readonly SearchValues<char> Separators = SearchValues.Create(\"-:\");\n}",
        "CSJ24.S2.AddTicketFormatsClass",
    )

    s2 = csj24["Sessions"][2]
    # C# 13 Span before await + allows ref struct code + params ReadOnlySpan<T> direct call site + Frozen/TimeProvider callback
    s2["Text"] = must_replace(
        s2["Text"],
        "- **C# 13 — `params ReadOnlySpan<T>` و `allows ref struct`:** متدهای `params` دیگر نیازی به ساخت آرایهٔ Heap در هر فراخوانی ندارند و قید `where T : allows ref struct` بالاخره اجازهٔ ارسال `Span<T>` به متدهای ژنریک را می‌دهد!\n- **C# 14 — کلیدواژهٔ `field` و `extension` Blocks:** در Setter ویژگی بدون نوشتن فیلد پشتیبان صریح، به مقدار ذخیره‌شده با `field` دست می‌یابی؛ و با بلوک `extension(...)` می‌توانی حتی Extension Property روی نوع‌ها بنویسی (نکته: `Span<T>` را تا پیش از اولین `await` در متد ناهمزمان می‌شود استفاده کرد، اما حق عبور از مرز `await` را ندارد).",
        "- **C# 13 — `params ReadOnlySpan<T>`، `allows ref struct` و `Span` پیش از `await`:** متدهای `params` دیگر نیازی به ساخت آرایهٔ Heap در هر فراخوانی ندارند، قید `where T : allows ref struct` اجازهٔ ارسال `Span<T>` به متدهای ژنریک را می‌دهد، و تا پیش از اولین `await` درون متد ناهمزمان استفاده از `Span<T>` آزاد است (اما عبور از مرز `await` هنوز ممنوع است).\n- **C# 14 — کلیدواژهٔ `field` و `extension` Blocks:** در Setter ویژگی بدون نوشتن فیلد پشتیبان صریح، به مقدار ذخیره‌شده با `field` دست می‌یابی و با بلوک `extension(...)` می‌توانی Extension Property تعریف کنی (یادآوری .NET 8+: برای جدول خواندنی استارتاپ از `FrozenDictionary` در CSJ12 و برای ساعت تست‌پذیر از `TimeProvider` در CSJ04 کمک بگیر).",
        "CSJ24.S3.FixCSharp13VersionAndCallbacks",
    )
    s2["Text"] = must_replace(
        s2["Text"],
        "Console.WriteLine($\"{ticket.Code} | Tags={CountTags(ticket.Tags)} | {ticket.Code.TicketSlug}\");\n\nstatic int CountTags(params ReadOnlySpan<string> items) => items.Length;",
        "Console.WriteLine($\"{ticket.Code} | Tags={CountTags(\"Auth\", \"Urgent\")} | SpanGeneric={MeasureLen(\"ok\".AsSpan())} | {ticket.Code.TicketSlug}\");\n\nstatic int CountTags(params ReadOnlySpan<string> items) => items.Length;\nstatic int MeasureLen(ReadOnlySpan<char> span) => EchoSpanLen(new SliceLen(span));\nstatic int EchoSpanLen<T>(T value) where T : IHasLen, allows ref struct => value.Len;\n\npublic interface IHasLen { int Len { get; } }\npublic readonly ref struct SliceLen(ReadOnlySpan<char> s) : IHasLen { public int Len { get; } = s.Length; }",
        "CSJ24.S3.ParamsCallAndAllowsRefStructCode",
    )
    s2["Text"] = must_replace(
        s2["Text"],
        "```output\nVIP | Tags=2 | TKT:VIP\n```",
        "```output\nVIP | Tags=2 | SpanGeneric=2 | TKT:VIP\n```",
        "CSJ24.S3.UpdatedOutput",
    )

    # HIGH: Fix workshop prompt/starter/hint contradiction!
    acts = {a["Id"]: a for a in csj24["Activities"]}
    ws = acts["workshop"]
    ws["Prompt"] = (
        "متد زیر با `.Split('-')` و `int.Parse` در مسیر پرترافیک هم آرایه/رشته روی Heap می‌سازد و هم روی فرمت خراب کرش می‌کند. امضا و بدنه را به `public static bool TryExtractTicketNumber(ReadOnlySpan<char> code, out int number)` تغییر بده تا شمارهٔ بخش سوم (مثلاً `42` از `TKT-2026-042`) را با `IndexOf`/`Slice` و `int.TryParse` برگرداند و اگر نامعتبر بود `false` بدهد."
    )
    ws["Code"] = (
        "public static int ExtractTicketNumber(string code)\n"
        "{\n"
        "    var parts = code.Split('-');\n"
        "    return int.Parse(parts[2]);\n"
        "}"
    )
    ws["Hint"] = (
        "ابتدا امضا را به `bool TryExtractTicketNumber(ReadOnlySpan<char> code, out int number)` عوض کن و سپس با `code.IndexOf('-')` و `code.Slice(...)` بخش سوم را به `int.TryParse(tail, out number)` بده."
    )

    sa[4][1]["Feedback"] = (
        "`ReadOnlyMemory<T>` (و `Memory<T>`) برخلاف `Span` یک Struct مجاز روی Heap است و هر زمان نیاز شد با `.Span` تبدیل به `Span` می‌شود؛ برای برش‌های خواندنیِ `string` (`string.AsMemory()`) باید نوع خواندنیِ `ReadOnlyMemory<char>` را بنویسی."
    )
