"""Pass 2 surgical fixes addressing every Round-1 Phase 5 audit finding across Placement and CSJ00..CSJ24."""
from pathlib import Path


def must_replace(text: str, old: str, new: str, label: str = "") -> str:
    if old not in text:
        raise AssertionError(f"Pattern not found for {label}: {old[:120]!r}")
    return text.replace(old, new, 1)


def _add_unique(lst: list[str], items: list[str]) -> list[str]:
    return list(dict.fromkeys(list(lst or []) + items))


def apply(course: dict, by_id: dict[str, dict], assess: dict[str, list]) -> None:
    _patch_placement(course)
    _patch_csj00(by_id["CSJ00"], assess["CSJ00"])
    _patch_csj01(by_id["CSJ01"], assess["CSJ01"])
    _patch_csj02(by_id["CSJ02"])
    _patch_csj03(by_id["CSJ03"])
    _patch_csj04(by_id["CSJ04"], assess["CSJ04"])
    _patch_csj05(by_id["CSJ05"], assess["CSJ05"])
    _patch_csj06(by_id["CSJ06"])
    _patch_csj07(by_id["CSJ07"], assess["CSJ07"])
    _patch_csj08(by_id["CSJ08"], assess["CSJ08"])
    _patch_csj09(by_id["CSJ09"])
    _patch_csj10(by_id["CSJ10"])
    _patch_csj11(by_id["CSJ11"], assess["CSJ11"])
    _patch_csj12(by_id["CSJ12"], assess["CSJ12"])
    _patch_csj13(by_id["CSJ13"], assess["CSJ13"])
    _patch_csj14(by_id["CSJ14"], assess["CSJ14"])
    _patch_csj15(by_id["CSJ15"], assess["CSJ15"])
    _patch_csj16(by_id["CSJ16"])
    _patch_csj17(by_id["CSJ17"], assess["CSJ17"])
    _patch_csj18(by_id["CSJ18"], assess["CSJ18"])
    _patch_csj19(by_id["CSJ19"], assess["CSJ19"])
    _patch_csj20(by_id["CSJ20"], assess["CSJ20"])
    _patch_csj21(by_id["CSJ21"], assess["CSJ21"])
    _patch_csj22(by_id["CSJ22"])
    _patch_csj23(by_id["CSJ23"], assess["CSJ23"])
    _patch_csj24(by_id["CSJ24"], assess["CSJ24"])


def _patch_placement(course: dict) -> None:
    pqs = course["PlacementQuestions"]
    pqs[1]["Options"][1] = "`false`، چون هش ذخیره‌شدهٔ زمان درج دیگر با کد هش جدید کلید نمی‌خواند"
    pqs[1]["OptionHints"][3] = (
        "دیکشنری پیش از `Equals`، کد هش جدید را (و باقیماندهٔ تقسیمش برای یافتن سطل) با هش ذخیره‌شدهٔ زمان درج چک می‌کند و ناموفق می‌ماند."
    )
    pqs[3]["OptionHints"][1] = must_replace(
        pqs[3]["OptionHints"][1],
        "در فایل اجرایی مصرف‌کننده",
        "در کد IL اسمبلیِ مصرف‌کننده",
        "Placement[3].OptionHints[1]",
    )


def _patch_csj00(csj00: dict, sa: list) -> None:
    s0 = csj00["Sessions"][0]
    s0["Text"] = must_replace(
        s0["Text"],
        "### پنج نوع پایه، پسوند `m` و عملگرها",
        "### متغیر بدون تکرار نام نوع (`var`)\n\n"
        "می‌توانی به‌جای تکرار نام نوع، **`var`** بنویسی تا کامپایلر خودکار نوع متغیر را در زمان کامپایل از مقدار سمت راست ببیند (`var count = 5;` دقیقاً همان `int count = 5;` است و برخلاف جاوااسکریپت پویا و بی‌نوع نیست).\n\n"
        "### نوع‌های پایه، پسوند `m` و عملگرها",
        "CSJ00.S0.VarAndHeading",
    )
    s0["Text"] = must_replace(
        s0["Text"],
        "- **`decimal`:** مخصوص پول و مبالغ مالی با دقت مبنای ۱۰؛ اعداد اعشاری ساده مثل `19.95` به‌طور پیش‌فرض `double` هستند، پس برای `decimal` همیشه پسوند `m` بگذار (مثل `19.95m`).",
        "- **`decimal`:** مخصوص پول با دقت مبنای ۱۰؛ اعداد اعشاری ساده مثل `19.95` پیش‌فرض `double` هستند، پس برای `decimal` پسوند `m` بگذار (`float`/`double` در مبنای ۲ مثل `0.1 + 0.2` خطای گردشدن می‌سازند).",
        "CSJ00.S0.DecimalBase2Note",
    )
    s0["Text"] = must_replace(
        s0["Text"],
        "- **`DateTimeOffset.UtcNow`:** زمان جهانی (UTC، ساعت مرجع بدون وابستگی به ساعت محلی سرور یا کانتینر) به همراه اختلاف ساعتی (Offset).",
        "- **`DateTimeOffset`:** نوع ثبت زمان با آفست دقیق؛ برای زمان لحظه‌ای سرور از `DateTimeOffset.UtcNow` (زمان جهانی UTC مستقل از ساعت محلی سرور یا سرور دیگر) استفاده کن.",
        "CSJ00.S0.DateTimeOffsetBullet",
    )
    s0["Text"] = must_replace(
        s0["Text"],
        "شرط `if (...)` درستی عبارت را می‌سنجد و در صورت درست‌بودن بدنهٔ اول وگرنه شاخهٔ `else` را اجرا می‌کند. برای شرط‌های ساده می‌توانی شکل کوتاه سه‌تایی `شرط ? مقدار_درست : مقدار_نادرست` را هم بنویسی. اگر چند وضعیت ثابت داری، با `enum` نام‌های خوانا و مشخص بساز تا متن دلخواه اشتباهی وارد نشود.",
        "شرط `if (...)` درستی عبارت را می‌سنجد و در صورت درست‌بودن بدنهٔ `{ ... }` اول وگرنه شاخهٔ `else` را اجرا می‌کند (مثال ساده پایین). برای شرط تک‌خطی از `شرط ? درست : نادرست` بهره ببر، و برای چند وضعیت ثابت **`enum`** بساز تا نام‌های خوانا پشت صحنه به عدد (`0, 1, 2`) وصل شوند:\n\n"
        "```csharp\nint hoursLeft = 3;\nif (hoursLeft <= 4)\n{\n    Console.WriteLine(\"فوری\");\n}\nelse\n{\n    Console.WriteLine(\"عادی\");\n}\n```\n\n```output\nفوری\n```",
        "CSJ00.S0.IfElseExample",
    )
    s0["Text"] = must_replace(
        s0["Text"],
        "مقدار پیش‌فرض `enum` صفر است؛ پس همیشه معنای صفر را روشن بگذار و تعریف `enum` را در فایل کنسول پایین‌تر از دستورهای اجراشدنی بنویس.",
        "وقتی متغیر `enum` بدون مقدار اولیه ساخته شود مقدار صفر می‌گیرد؛ پس همیشه نام اول (`0`) را روشن بگذار و تعریف نوع‌های `enum` را در `Program.cs` پایین‌تر از دستورهای اجراشدنی بنویس.",
        "CSJ00.S0.EnumDefaultNote",
    )

    s1 = csj00["Sessions"][1]
    s1["Text"] = must_replace(
        s1["Text"],
        "- **`foreach`:** امن‌ترین حلقه برای پیمایش دانه به دانهٔ کل مجموعه است؛ فقط دقت کن اگر وسط `foreach` عضوی را از همان لیست حذف یا اضافه کنی، برنامه با خطای **`InvalidOperationException`** متوقف می‌شود!",
        "- **`foreach`:** امن‌ترین حلقه برای پیمایش کل مجموعه است؛ شمارشگر داخلی (**`Enumerator`**) نسخهٔ لیست را چک می‌کند و اگر وسط حلقه عضوی حذف یا اضافه کنی خطای **`InvalidOperationException`** می‌دهد!",
        "CSJ00.S1.EnumeratorNote",
    )

    s2 = csj00["Sessions"][2]
    s2["Text"] = must_replace(
        s2["Text"],
        "Console.WriteLine(FindFirst(new[] { 101, 105, 105 }, 105));",
        "int[] sampleIds = { 101, 105, 105 };\nConsole.WriteLine(FindFirst(sampleIds, 105));",
        "CSJ00.S2.ExplicitArrayInit",
    )

    s3 = csj00["Sessions"][3]
    s3["Text"] = must_replace(
        s3["Text"],
        "- **`static` در برابر عضو نمونه:** عضو نمونه (مثل `t.Title`) مال هر شیء جداگانه است؛ عضو `static` (مثل `TicketCard.DefaultPriority`) متعلق به خودِ نوع و مشترک بین همه است.",
        "- **`static` در برابر عضو نمونه:** عضو نمونه (مثل `t.Title`) مال هر شیء جداگانه است؛ عضو `static` (مثل `TicketCard.DefaultLabel`) متعلق به خودِ نوع و مشترک بین همه است. عبارت `{ Status = \"باز\" }` بعد از `new TicketCard(101)` نیز **Object Initializer** است و ویژگی را هنگام ساخت تنظیم می‌کند.",
        "CSJ00.S3.ObjectInitializerNote",
    )
    s3["Text"] = must_replace(
        s3["Text"],
        "public sealed class TicketCard(int id) // نمونهٔ سادهٔ Primary Constructor در C# 12+\n{\n    public const string DefaultLabel = \"Ticket\";",
        "public class TicketCard(int id) // نمونهٔ سادهٔ Primary Constructor در C# 12+\n{\n    public static string DefaultLabel => \"Ticket\";",
        "CSJ00.S3.TicketCardStaticLabel",
    )
    s3["Text"] = must_replace(
        s3["Text"],
        "برای برگرداندن مقدار از متغیر `object` به نوع اصلی باید تبدیل صریح (**Cast**) بزنی (مثل `(int)raw`).",
        "برای برگرداندن مقدار از متغیر `object` به نوع اصلی باید تبدیل صریح (**Cast**) بزنی (مثلاً `object raw = 42; int n = (int)raw;`).",
        "CSJ00.S3.ExplicitCast",
    )

    sa[3][0]["OptionHints"][2] = (
        "ساعت محلی سیستم می‌تواند بین دو سرور فرق کند؛ `DateTimeOffset.UtcNow` همیشه ساعت مرجع جهانی UTC با Offset را ثبت می‌کند."
    )
    sa[3][1]["AcceptedAnswers"] = _add_unique(sa[3][1].get("AcceptedAnswers", []), ['status ?? "Pending";'])


def _patch_csj01(csj01: dict, sa: list) -> None:
    s0 = csj01["Sessions"][0]
    s0["Text"] = must_replace(
        s0["Text"],
        "- **`Lambda`:** تابع کوتاه و بی‌نام مثل `x => x + 1` برای نوشتن منطق سریع یا کالبک (آموزش کامل در فصل ۱۱).",
        "- **`Lambda (Closure)`:** تابع کوتاه و بی‌نام مثل `x => x + 1`؛ وقتی به متغیر محلی بیرون تکیه کند (**Closure** — فصل ۱۱)، آن متغیر می‌تواند همراهش در Heap نگه داشته شود.",
        "CSJ01.S0.LambdaClosure",
    )
    s0["Text"] = must_replace(
        s0["Text"],
        "public sealed class TicketRecord",
        "public class TicketRecord",
        "CSJ01.S0.RemoveSealed",
    )

    s1 = csj01["Sessions"][1]
    s1["Text"] = must_replace(
        s1["Text"],
        "درون `HashSet`/`Dictionary` (کالکشن‌های جست‌وجوی سریع بر پایهٔ هش — فصل ۱۲) پارامتر دوم Box می‌شود!",
        "درون `HashSet`/`Dictionary` (کالکشن‌های جست‌وجوی سریع بر پایهٔ هش — فصل ۱۲) پارامتر دوم (و اگر `Equals(object)` هم بازنویسی نشده باشد حتی خودِ شیء اول با خطر Reflection) Box می‌شود!",
        "CSJ01.S1.ValueTypeEqualsNote",
    )
    s1["Text"] = must_replace(
        s1["Text"],
        "پیاده‌سازی `IEquatable<T>` در کنار `Equals(object?)` و `GetHashCode()` هم مقایسه در کالکشن‌های ژنریک را بدون Boxing و سریع می‌کند.",
        "پیاده‌سازی `IEquatable<T>` در کنار جایگزینی متد پیش‌فرضِ `object` با `override` (`Equals(object?)` و `GetHashCode()` — جزئیات `override` در فصل ۶) مقایسه در کالکشن‌های ژنریک را بدون Boxing و سریع می‌کند.",
        "CSJ01.S1.OverrideGloss",
    )

    jr = csj01["JobReady"]
    jr["ReviewDeepSummary"] = (
        "`struct` یعنی Value Semantics نه «همیشه Stack»: فیلدهای کلاس، آرایه‌ها و Closureها به Heap می‌روند. "
        "ریختن `struct` داخل `object` یا متغیر/پارامتر از نوع `interface` (چه ساده و چه ژنریک!) Boxing می‌سازد؛ "
        "راه نجات متد ژنریک مقید `<T>`، `IEquatable<T>` و `readonly struct` + `in` است."
    )
    jr["RedFlags"][1] = must_replace(
        jr["RedFlags"][1],
        "ساخت `struct` بزرگ و قابل تغییر پاس‌دادن `struct`",
        "ساخت `struct` بزرگ و قابل تغییر، یا پاس‌دادن `struct`",
        "CSJ01.JR.RedFlags[1]",
    )
    jr["Interview"]["Rubric"][1]["Criterion"] = (
        "تشخیص Boxing هنگام ارسال `struct` به پارامتر اینترفیسی `IAuditable` و تولید زبالهٔ Heap برای GC"
    )

    sa[1][1]["Prompt"] = "خطی که مقدار `counter` را با عملیات Boxing به‌عنوان یک کپی مستقل روی Heap می‌سازد کدام است؟"
    sa[3][1]["Prompt"] = (
        "امضای متد زیر را به یک متد جنریک مقید تبدیل کن تا هنگام پاس‌دادن `struct`های پیاده‌ساز `IAudit` هیچ Boxing روی Heap رخ ندهد."
    )
    sa[3][1]["Code"] = "void EmitAudit(IAudit entry)"
    sa[3][1]["AcceptedAnswers"] = _add_unique(
        sa[3][1].get("AcceptedAnswers", []),
        [
            "static void EmitAudit<T>(T entry) where T : struct, IAudit",
            "void EmitAudit<T>(T entry) where T : struct, IAudit { entry.Write(); }",
            "void EmitAudit<T>(T entry) where T : IAudit { entry.Write(); }",
        ],
    )


def _patch_csj02(csj02: dict) -> None:
    s0 = csj02["Sessions"][0]
    s0["Text"] = must_replace(
        s0["Text"],
        "| `readonly record struct` | اغلب Stack / Inline | برابری بر اساس داده‌ها | مقادیر کوچک و تغییرناپذیر (مثل `Money`) |",
        "| `readonly record struct` | اغلب Stack / Inline | برابری بر اساس داده‌ها | مقادیر کوچک و تغییرناپذیر (مثل `Money`) |\n\n"
        "### سینتکس کوتاه Positional Record و فرق `record class` با `record struct`\n\n"
        "وقتی می‌نویسی `public record TicketDto(int Id);` (شکل کوتاه **Positional Record**)، در `record class` ویژگی‌ها خودکار **`init`** (فقط قابل‌مقداردهی هنگام ساخت — فصل ۵) می‌شوند؛ اما `record struct` ساده به‌طور پیش‌فرض قابل‌تغییر (`get; set;`) است و تنها با **`readonly record struct`** تغییرناپذیر می‌شود. همچنین `SequenceEqual` از کتابخانهٔ پیمایشی `System.Linq` (فصل ۱۶) می‌آید و در پروژه‌های کنسول مدرن خودکار در دسترس است.",
        "CSJ02.S0.PositionalAndRecordStruct",
    )

    s1 = csj02["Sessions"][1]
    s1["Text"] = must_replace(
        s1["Text"],
        "// استفاده از HashCode.Combine برای ساخت کلیدهای استاندارد در صورت نیاز به سفارشی‌سازی:",
        "// جایگزینی Equals/GetHashCode پیش‌فرض object با override (آموزش کامل override در فصل ۶):",
        "CSJ02.S1.OverrideGloss",
    )

    add0 = csj02["JobReady"]["AdditionalInterviews"][0]
    add0["ModelAnswer"] = must_replace(
        add0["ModelAnswer"],
        "اگر خود record باید برابری محتوایی داشته باشد، قواعد Equals و GetHashCode را با هم به‌شکل محتوایی تعریف کن و یک کپی پایدار از اعضا نگه دار.",
        "اگر خود `record` باید برابری محتوایی داشته باشد، توجه کن در `record` نمی‌توان `Equals(object?)` را override کرد (مهروموم است و خطای `CS0239` می‌دهد)؛ بنابراین باید نسخهٔ تایپ‌شدهٔ `public bool Equals(TicketBatch? other)` (همراه با `SequenceEqual`) و `public override int GetHashCode()` را با هم تعریف و یک کپی پایدار از اعضا نگه داری.",
        "CSJ02.AddIv0.SealedRecordEquals",
    )
    add0["Rubric"][1]["Criterion"] = (
        "تعریف `public bool Equals(TicketBatch? other)` (نکته: `Equals(object?)` در record قابل override نیست) همراه `SequenceEqual` و `override int GetHashCode()`"
    )


def _patch_csj03(csj03: dict) -> None:
    jr = csj03["JobReady"]
    jr["EssentialPrerequisitesNote"] = "شناخت Reference Type، Heap و ارزش/برابری از CSJ01 و CSJ02."
    jr["Interview"]["ModelAnswer"] = must_replace(
        jr["Interview"]["ModelAnswer"],
        "`$'{a}-{b}'`",
        "`$\"{a}-{b}\"`",
        "CSJ03.Interview.SingleQuoteFix",
    )

    add1 = jr["AdditionalInterviews"][1]
    add1["ModelAnswer"] = must_replace(
        add1["ModelAnswer"],
        "حرف بزرگِ `i` کوچک، `I` نقطه‌دار ترکی است و با `I` انگلیسی برابر نیست",
        "حرف بزرگِ `i` کوچک، `İ` نقطه‌دار ترکی است و با `I` انگلیسی برابر نیست",
        "CSJ03.AddIv1.TurkishDottedI",
    )
    # Rebalance AddIv1 weights cleanly: 50% culture/OrdinalIgnoreCase + 25% StringBuilder/allocation + 25% Span/string.Create preview
    add1["Rubric"] = [
        {
            "Criterion": "انتخاب `StringComparison.OrdinalIgnoreCase` برای کلیدها/شناسه‌ها و شناخت باگ وابستگی به Culture (`Turkish-I`)",
            "Weight": 50,
            "RedFlagHint": "پیشنهاد `.ToLower()` + `==` به جای `StringComparison.OrdinalIgnoreCase`",
        },
        {
            "Criterion": "کاهش Allocation رشته‌های میانی با انتخاب درست میان Interpolation، `StringBuilder` یا `AsSpan()`",
            "Weight": 25,
            "RedFlagHint": "استفادهٔ مداوم از `Split()` و آرایه‌سازی در حلقهٔ داغ پارسینگ",
        },
        {
            "Criterion": "آشنایی مقدماتی با `ReadOnlySpan<char>` / `MemoryExtensions.Split` / `string.Create` (تکمیل در CSJ24)",
            "Weight": 25,
            "RedFlagHint": "",
        },
    ]

    for act in csj03["Activities"]:
        if act["Id"] == "nrt-explain":
            act["Solution"] = must_replace(
                act["Solution"],
                "با DataAnnotations یا ArgumentNullException.ThrowIfNull نگهبانی کرد.",
                "با اعتبارسنجی صریح ورودی (Validation در مرز API) یا ArgumentNullException.ThrowIfNull نگهبانی کرد.",
                "CSJ03.nrt-explain.Solution",
            )


def _patch_csj04(csj04: dict, sa: list) -> None:
    s1 = csj04["Sessions"][1]
    s1["Text"] = must_replace(
        s1["Text"],
        "کلاس انتزاعی داخلی **`TimeProvider`** (مثل `TimeProvider.System` در اجرا و `FakeTimeProvider` از پکیج `Microsoft.Extensions.TimeProvider.Testing` در تست) را تزریق کن",
        "نوع پایهٔ قابل‌جایگزینی **`TimeProvider`** (مثل `TimeProvider.System` در اجرا و `FakeTimeProvider` در تست) را به‌عنوان ورودی به سازنده پاس بده (تزریق کن)",
        "CSJ04.S1.TimeProviderNovice",
    )

    jr = csj04["JobReady"]
    jr["WhenNotToUse"] = must_replace(
        jr["WhenNotToUse"],
        "از `Stopwatch.GetTimestamp()` استفاده کن.",
        "از `Stopwatch.GetTimestamp()` به همراه `Stopwatch.GetElapsedTime(start)` استفاده کن.",
        "CSJ04.JR.StopwatchElapsedTime",
    )
    jr["ProjectChecklist"][1] = must_replace(
        jr["ProjectChecklist"][1],
        "بدون کوچک‌ترین `Task.Delay` بنویس.",
        "بدون کوچک‌ترین تأخیر یا صبر واقعی بنویس.",
        "CSJ04.JR.NoTaskDelayJargon",
    )

    sa[1][1]["AcceptedAnswers"] = _add_unique(
        sa[1][1].get("AcceptedAnswers", []),
        [
            'decimal amount = decimal.Parse("12.50", NumberStyles.Number, CultureInfo.InvariantCulture);',
            'decimal.Parse("12.50", NumberStyles.Number, CultureInfo.InvariantCulture)',
        ],
    )


def _patch_csj05(csj05: dict, sa: list) -> None:
    s0 = csj05["Sessions"][0]
    s0["Text"] = must_replace(
        s0["Text"],
        "سازندهٔ `static` توسط CLR دقیقاً **یک بار پیش از اولین ارجاع به کلاس** به صورت Thread-Safe",
        "سازندهٔ `static` توسط CLR دقیقاً **یک بار پیش از اولین دسترسی زمان اجرا به اعضای غیر-const کلاس** (خواندن `public const` در کامپایل کپی شده و آن را بیدار نمی‌کند) به‌صورت Thread-Safe",
        "CSJ05.S0.StaticCtorNonConst",
    )

    s1 = csj05["Sessions"][1]
    s1["Text"] = must_replace(
        s1["Text"],
        "SetsRequiredMembers به کامپایلر اعلام می‌کند سازنده اعضای اجباری را پر می‌کند. خودِ سازنده باید این قول را عملی کند.",
        "`[SetsRequiredMembers]` یک Attribute (برچسبِ راهنمای کامپایلر درون `[...]`) است که به کامپایلر اعلام می‌کند سازنده اعضای اجباری را پر کرده است؛ خودِ سازنده باید این قول را عملی کند.",
        "CSJ05.S1.AttributeGloss",
    )
    s1["Text"] = must_replace(
        s1["Text"],
        "public sealed class TicketPolicy",
        "public class TicketPolicy",
        "CSJ05.S1.RemoveSealed",
    )

    sa[0][0]["OptionHints"][3] = (
        "`const` صرفاً برای انواع عددی پایه (از جمله `decimal`)، `bool`، `char`، `enum`، `string` و مقدار `null` مجاز است و شیء زمان اجرا را نمی‌پذیرد."
    )
    sa[2][1]["AcceptedAnswers"] = _add_unique(
        sa[2][1].get("AcceptedAnswers", []),
        [
            "_tags.AsReadOnly()",
            "_tags.AsReadOnly();",
            "=> _tags.AsReadOnly();",
            "=> _tags.AsReadOnly()",
            "public IReadOnlyList<string> GetTags() => _tags.AsReadOnly()",
        ],
    )
    sa[4][1]["AcceptedAnswers"] = [
        "public required string TenantCode { get; init; }",
        "required string TenantCode { get; init; }",
        "public required string TenantCode { get; init; };",
        "required string TenantCode { get; init; };",
    ]


def _patch_csj06(csj06: dict) -> None:
    s0 = csj06["Sessions"][0]
    s0["Text"] = must_replace(
        s0["Text"],
        "تا اصل **YAGNI** حفظ شود",
        "تا اصل **YAGNI** (تا واقعاً نیاز نشده، پیچیدگی اضافه نساز) حفظ شود",
        "CSJ06.S0.YagniExpand",
    )

    s2 = csj06["Sessions"][2]
    s2["Text"] = must_replace(
        s2["Text"],
        "کافی است در `.csproj` یا `AssemblyInfo.cs` بنویسی `[assembly: InternalsVisibleTo(\"Ticketing.Tests\")]` تا فقط پروژهٔ تست (نه ماژول‌های همسایه) به اعضای `internal` دست داشته باشد.",
        "کافی است در فایل پروژهٔ `.csproj` تگ `<InternalsVisibleTo />` بگذاری یا معادل متنی‌اش یعنی صفت سطح اسمبلی `[assembly: InternalsVisibleTo(\"Ticketing.Tests\")]` را بنویسی تا فقط پروژهٔ تست (نه ماژول‌های همسایه) به اعضای `internal` دست داشته باشد.",
        "CSJ06.S2.InternalsVisibleGloss",
    )

    csj06["JobReady"]["Interview"]["Rubric"][0]["RedFlagHint"] = must_replace(
        csj06["JobReady"]["Interview"]["Rubric"][0]["RedFlagHint"],
        "توصور اینکه new",
        "تصور اینکه new",
        "CSJ06.Interview.TypoFix",
    )


def _patch_csj07(csj07: dict, sa: list) -> None:
    s0 = csj07["Sessions"][0]
    s0["Text"] = must_replace(
        s0["Text"],
        "- **خط قرمز Service Locator:** هرگز کل `IServiceProvider` را داخل سرویس دامنه/بیزینس تزریق نکن تا مخفیانه وسط متد سرویس بگیرد؛ این کار وابستگی‌ها را پنهان و تست‌پذیری را خراب می‌کند.",
        "- **تزریق `IEnumerable<IStrategy>` در برابر `Keyed Services`:** اگر تمام استراتژی‌ها را با `IEnumerable<INotificationChannel>` تزریق کنی، DI همهٔ پیاده‌سازی‌های ثبت‌شده را یکجا می‌سازد تا در لیست بگردی؛ اما **`Keyed Services`** مستقیماً در زمان `O(1)` فقط همان سرویسِ خواسته‌شده را می‌سازد و تحویل می‌دهد!\n"
        "- **خط قرمز Service Locator:** هرگز کل `IServiceProvider` را داخل سرویس دامنه/بیزینس تزریق نکن تا مخفیانه وسط متد سرویس بگیرد؛ این کار وابستگی‌ها را پنهان و تست‌پذیری را خراب می‌کند.",
        "CSJ07.S0.IEnumerableVsKeyed",
    )

    s2 = csj07["Sessions"][2]
    s2["Practice"]["Prompt"] = (
        "کلاس پرداخت زیر یک `switch` بزرگ روی نوع درگاه دارد و مستقیم درگاه را می‌سازد (نقض OCP و DIP). در فعالیت زیر آن را به قرارداد تمیز `IPaymentChannel` با تزریق مستقیم وابستگی اصلاح کن."
    )

    sa[2][1]["Prompt"] = "این امضای وابسته به پیاده‌سازی مشخص دیتابیس را بر اساس DIP اصلاح کن تا فقط انتزاع `ITicketStore` دریافت کند."
    sa[2][1]["AcceptedAnswers"] = _add_unique(
        sa[2][1].get("AcceptedAnswers", []),
        [
            "ITicketStore",
            "public sealed class TicketCloser(ITicketWriter store)",
            "public sealed class TicketCloser(ITicketCommands store)",
            "ITicketCommands",
            "ITicketRepository",
            "public sealed class TicketCloser(ITicketRepository store)",
        ],
    )


def _patch_csj08(csj08: dict, sa: list) -> None:
    csj08["Prerequisites"] = ["CSJ01", "CSJ02", "CSJ06"]

    s0 = csj08["Sessions"][0]
    s0["Text"] = must_replace(
        s0["Text"],
        "دریافت `dynamic payload` در Endpoint سه مشکل فوری می‌آورد: از دست رفتن **Swagger Schema**، شکست **`DataAnnotations` / `ModelState` Validation** و خطر **`RuntimeBinderException`** یا **`NullReferenceException`** روی تایپوی یک نام فیلد! راه‌حل مدرن استفاده از DTO یا **`JsonElement`** (مثل `payload.GetProperty(\"code\").GetString()`) و **`JsonNode`** است.",
        "دریافت `dynamic payload` در Endpoint سه مشکل فوری می‌آورد: از دست رفتن مستندات خودکار **Swagger Schema**، شکست اعتبارسنجی ورودی (**`DataAnnotations` / `ModelState`**) و خطر **`RuntimeBinderException`** یا **`NullReferenceException`** روی تایپوی نام فیلد!\n\n"
        "راه‌حل مدرن استفاده از DTO یا **`JsonElement`** و **`JsonNode`** (ساختارهای امن خواندن JSON در `System.Text.Json` — فصل ۱۵، مثل `payload.GetProperty(\"code\").GetString()`) است.",
        "CSJ08.S0.DynamicAndJsonGloss",
    )

    jr = csj08["JobReady"]
    jr["Interview"]["MainQuestion"] = must_replace(
        jr["Interview"]["MainQuestion"],
        "ولی غیرایستا نه تنها سرعت",
        "ولی تغییرپذیر (غیر-`readonly`) نه تنها سرعت",
        "CSJ08.Interview.MutableTerm",
    )
    jr["AdditionalInterviews"][0]["ModelAnswer"] = must_replace(
        jr["AdditionalInterviews"][0]["ModelAnswer"],
        "`List Pattern` روی آرایه‌ها و `Span`/`IList` از چپ و راست طول و اعضای دقیق را در زمان کامپایل می‌سنجد",
        "`List Pattern` روی آرایه‌ها، `Span` و هر نوعِ دارای `Length`/`Count` و ایندکس‌گذار (مثل `IReadOnlyList`، `IList` یا `string`) الگوی طول و اعضا را به بررسی‌های دقیق زمان اجرا تبدیل می‌کند",
        "CSJ08.AddIv0.ListPatternRuntime",
    )

    sa[4][1]["AcceptedAnswers"] = [
        "bool TryParseStatus(out int code)",
        "out int code",
        "bool TryParseStatus(out int code) { code = 200; return true; }",
    ]


def _patch_csj09(csj09: dict) -> None:
    s0 = csj09["Sessions"][0]
    s0["Text"] = must_replace(
        s0["Text"],
        "همیشه در خطایابی برنامه‌های سرور از رویداد `TaskScheduler.UnobservedTaskException` برای رصد تسک‌های گم‌شدهٔ فایرشده بهره ببر تا هیچ شکست پس‌زمینه‌ای از دید لاگ پنهان نماند.",
        "در برنامه‌های ناهمزمان (فصل ۱۹–۲۰)، خط دوم دفاعیِ لاگ‌برداری رویداد `TaskScheduler.UnobservedTaskException` است؛ با این حال یادت باشد این رویداد تنها زمان آزادسازی GC (به‌صورت غیرقطعی) صدا می‌خورد و محافظ اصلی همیشه `await` یا `try/catch` صریح دور کار پس‌زمینه است.",
        "CSJ09.S0.UnobservedTaskQualifier",
    )

    jr = csj09["JobReady"]
    jr["ProjectChecklist"][1] = must_replace(
        jr["ProjectChecklist"][1],
        "الگوی `Result<T>` به همراه `TypedResults.Problem` (`ProblemDetails`) و یک `IExceptionHandler` مرکزی برای 500 پیاده کن.",
        "الگوی `Result<T>` به همراه پاسخ خطای استاندارد API (`ProblemDetails`) و مدیریت مرکزی خطاهای 500 پیاده کن.",
        "CSJ09.JR.ChecklistNoTypedResults",
    )

    add1 = jr["AdditionalInterviews"][1]
    add1["FollowUps"][0] = (
        "اگر یک `Task` فراموش‌شده (Fire-and-Forget) بدون `await` یا `try/catch` استثنا پرتاب کند، در `.NET` مدرن چه اتفاقی برای آن استثنا و فرآیند می‌افتد؟"
    )
    add1["ModelAnswer"] = must_replace(
        add1["ModelAnswer"],
        "در کارهای پس‌زمینه نیز باید استثناها یا `await` شوند یا درون `TaskScheduler.UnobservedTaskException` / wrapper با لاگ کنترل گردند.",
        "دربارهٔ `Task` فراموش‌شده (فصل ۱۹)، از `.NET 4.5` تا `.NET 9/10` استثنای دیده‌نشده داخل `Task` برخلاف استثنای مدیریت‌نشده روی یک `Thread` خام فرآیند سرور را ساقط نمی‌کند و بی‌صدا در آن شیء ذخیره می‌ماند مگر `await` یا هنگام GC با `TaskScheduler.UnobservedTaskException` ثبت شود؛ پس همیشه `await` کن یا `try/catch` بگذار.",
        "CSJ09.AddIv1.UnobservedTaskRuntime",
    )

    # Convert CSJ09 workshop cleanly to synchronous Result<bool> (no async/Task 10 chapters early!)
    for act in csj09["Activities"]:
        if act["Id"] == "workshop":
            act["Prompt"] = (
                "در پروژهٔ کنسول این کارگاه، شناسهٔ ۱ ذخیره می‌شود، ۹۹ وجود ندارد و مخزن هنگام ذخیرهٔ شناسهٔ ۲ عمداً خطا می‌دهد. "
                "CloseTicket را طوری اصلاح کن که نبودن تیکت را به Result شکست تبدیل کند و مسیر استثنای غیرمنتظره را پس از ثبت حفظ کند."
            )
            sync_broken = (
                "public static class CloseTicketHandler\n"
                "{\n"
                "    public static Result<bool> CloseTicket(TicketRepository repo, int id)\n"
                "    {\n"
                "        try\n"
                "        {\n"
                "            var ticket = repo.Find(id)\n"
                "                ?? throw new InvalidOperationException(\"Ticket.NotFound\");\n"
                "            repo.SaveClose(ticket);\n"
                "            return Result<bool>.Ok(true);\n"
                "        }\n"
                "        catch (Exception ex)\n"
                "        {\n"
                "            Console.Error.WriteLine(ex);\n"
                "            throw ex;\n"
                "        }\n"
                "    }\n"
                "}"
            )
            sync_solution = (
                "public static class CloseTicketHandler\n"
                "{\n"
                "    public static Result<bool> CloseTicket(TicketRepository repo, int id)\n"
                "    {\n"
                "        try\n"
                "        {\n"
                "            var ticket = repo.Find(id);\n"
                "            if (ticket is null)\n"
                "                return Result<bool>.Fail(new(\"Ticket.NotFound\", \"تیکت پیدا نشد\", ErrorKind.NotFound));\n"
                "            repo.SaveClose(ticket);\n"
                "            return Result<bool>.Ok(true);\n"
                "        }\n"
                "        catch (Exception ex)\n"
                "        {\n"
                "            Console.Error.WriteLine(ex);\n"
                "            throw;\n"
                "        }\n"
                "    }\n"
                "}"
            )
            act["Code"] = sync_broken
            act["SolutionCode"] = sync_solution
            act["ReferenceFiles"] = {
                "Result.cs": act["ReferenceFiles"]["Result.cs"],
                "CloseTicketHandler.cs": sync_broken,
                "Program.cs": (
                    "var repo = new TicketRepository();\n"
                    "foreach (int id in new[] { 1, 99, 2 })\n"
                    "{\n"
                    "    try\n"
                    "    {\n"
                    "        var result = CloseTicketHandler.CloseTicket(repo, id);\n"
                    "        Console.WriteLine(result.IsSuccess ? $\"Closed={id}\" : $\"Error={result.Error?.Code}\");\n"
                    "    }\n"
                    "    catch (Exception ex)\n"
                    "    {\n"
                    "        Console.WriteLine($\"Unexpected={ex.GetType().Name}\");\n"
                    "    }\n"
                    "}"
                ),
                "TicketRepository.cs": (
                    "public sealed record Ticket(int Id);\n\n"
                    "public sealed class TicketRepository\n"
                    "{\n"
                    "    public Ticket? Find(int id) => id is 1 or 2 ? new Ticket(id) : null;\n\n"
                    "    public void SaveClose(Ticket ticket)\n"
                    "    {\n"
                    "        if (ticket.Id == 2) throw new InvalidOperationException(\"Store offline\");\n"
                    "    }\n"
                    "}"
                ),
            }


def _patch_csj10(csj10: dict) -> None:
    csj10["Objective"] = "حذف Boxing با ژنریک‌ها، پرهیز از محدودیت سازندهٔ خالی `new()` در طراحی دامنه و حل معماهای مصاحبه‌ای `out`/`in` و آرایه"

    s0 = csj10["Sessions"][0]
    s0["Goal"] = "فهم تخصصی‌سازی کد ماشین توسط JIT، حذف Boxing با قید ساختار و مقایسهٔ قید `where T : new()` با کارخانه (`Func<T>`)"
    s0["CommonMistake"] = "اجبار بی‌دلیل کلاس دامین به داشتن سازندهٔ عمومیِ بدون پارامتر برای `where T : new()` یا قضاوت مطلق دربارهٔ سرعت `Activator.CreateInstance<T>()` بدون اندازه‌گیری."
    s0["Text"] = must_replace(
        s0["Text"],
        "| `where T : class` / `where T : struct` | فقط نوع مرجعی / فقط نوع مقداری غیرnullable (مثل `int`, `Point`) |\n"
        "| `where T : notnull` | هر نوع غیرقابل-null (مناسب کلید `Dictionary`) |",
        "| `where T : class` / `where T : struct` | فقط نوع مرجعی غیرnullable (در NRT؛ برای مجازبودن null از `class?`) / فقط نوع مقداری غیرnullable |\n"
        "| `where T : unmanaged` | نوع مقداری ساده بدون فیلد مرجعی (مثل `int`, `Guid`) — زیرمجموعهٔ سخت‌گیرانهٔ `struct` |\n"
        "| `where T : notnull` | هر نوع غیرقابل-null (مناسب کلید `Dictionary`) |",
        "CSJ10.S0.ConstraintsTable",
    )
    s0["Text"] = must_replace(
        s0["Text"],
        "**JIT برای هر نوع یک معمولاً نسخهٔ تخصصی کد ماشین** تولید می‌کند",
        "**JIT معمولاً برای هر نوع یک نسخهٔ تخصصی کد ماشین** تولید می‌کند",
        "CSJ10.S0.WordOrderTypo",
    )

    s1 = csj10["Sessions"][1]
    s1["Text"] = must_replace(
        s1["Text"],
        "| **Contravariance (`in`)** | `Action<in T>` (نمایندهٔ بدون خروجی — فصل ۱۱) | کلی‌تر -> جزئی‌تر (`Action<TicketBase>` به `Action<UrgentTicket>`) | مصرف‌کننده‌ای که هر پایه‌ای را می‌فهمد، از پس فرزند هم برمی‌آید |",
        "| **Contravariance (`in`)** | `Action<in T>` | کلی‌تر -> جزئی‌تر (`Action<TicketBase>` به `Action<UrgentTicket>`) | مصرف‌کننده‌ای که هر پایه‌ای را می‌فهمد، از پس فرزند هم برمی‌آید |\n\n"
        "> **پیش‌نمایش فوری `Action<T>` و Lambda (فصل ۱۱):** `Action<TicketBase>` نوع آمادهٔ یک **متدِ بدون مقدار بازگشتی** است و `t => Console.WriteLine(t.Id)` یک تابع کوتاه بی‌نام برای پرکردن آن.",
        "CSJ10.S1.ActionLambdaPreview",
    )

    jr = csj10["JobReady"]
    jr["ProblemSolved"] = "حذف Boxing با قیدهای ژنریک، طراحی قراردادهای منعطف با `out`/`in` و پرهیز از تحمیل سازندهٔ خالیِ `where T : new()` به مدل دامنه."
    jr["AdditionalInterviews"][0]["MainQuestion"] = (
        "چرا ساخت `List<int>` در مقایسه با `List<string>` در سطح کد ماشین تولیدشده توسط JIT متفاوت رفتار می‌کند؟ و چه اشکال طراحی یا کارایی‌ای در تحمیل قید ژنریک `where T : new()` وجود دارد؟"
    )


def _patch_csj11(csj11: dict, sa: list) -> None:
    s1 = csj11["Sessions"][1]
    s1["Text"] = must_replace(
        s1["Text"],
        "حتی در حالت **Cache Hit** متد `ConcurrentDictionary.GetOrAdd` هم تخصیص حافظه می‌دهد!",
        "حتی در حالت **Cache Hit** متد `ConcurrentDictionary.GetOrAdd` (ساختار دیکشنری هم‌زمان، فصل ۲۳) هم تخصیص حافظه می‌دهد!",
        "CSJ11.S1.ConcurrentDictGloss",
    )

    s2 = csj11["Sessions"][2]
    s2["Text"] = must_replace(
        s2["Text"],
        "Console.WriteLine($\"Bad={string.Concat(bad.Select(f => f()))}, Good={string.Concat(good.Select(f => f()))}\");",
        "// .Select (فصل ۱۶) هر تابع لیست را صدا می‌زند تا خروجی‌ها به هم بچسبند:\nConsole.WriteLine($\"Bad={string.Concat(bad.Select(f => f()))}, Good={string.Concat(good.Select(f => f()))}\");",
        "CSJ11.S2.SelectGloss",
    )

    add0 = csj11["JobReady"]["AdditionalInterviews"][0]
    add0["ModelAnswer"] = must_replace(
        add0["ModelAnswer"],
        "در مقابل، لامبدای فاقد متغیر بیرونی کش‌شده و تخصیص مکرر ندارد و با افزودن **`static t => ...`** (از C# 9) کامپایلر خطا می‌دهد اگر به اشتباه متغیر بیرونی را Capture کنیم!",
        "دقت کن متد `Enumerable.Count` اضافه‌بار پذیرندهٔ `TArg` ندارد (پس با گذاشتن `static` ساده اینجا خطای کامپایل می‌گیری)؛ برای صفر کردن تخصیص در `CountMatching` حلقهٔ سادهٔ `foreach` می‌نویسیم، و برای APIهایی مثل `ConcurrentDictionary.GetOrAdd` یا مسیرهای داغِ بدون متغیر بیرونی از **`static (k, arg) => ...`** (C# 9+) کمک می‌گیریم تا هرگونه Capture اتفاقی در کامپایل گرفته شود!",
        "CSJ11.AddIv0.EnumerableCountNoTArg",
    )

    sa[2][1]["Prompt"] = (
        "بدنهٔ این حلقهٔ `for` را با تعریف کپی محلی (مثل `int copy = i;` یا `int local = i;`) اصلاح کن تا هر تابع مقدار همان دور را چاپ کند."
    )
    sa[2][1]["AcceptedAnswers"] = _add_unique(
        sa[2][1].get("AcceptedAnswers", []),
        [
            "for (int i = 0; i < 3; i++)\n{\n    int local = i;\n    printers.Add(() => local);\n}",
            "for (int i = 0; i < 3; i++) { int local = i; printers.Add(() => local); }",
            "for (int i = 0; i < 3; i++) { var copy = i; printers.Add(() => copy); }",
            "for (int i = 0; i < 3; i++)\n{\n    int index = i;\n    printers.Add(() => index);\n}",
            "for (int i = 0; i < 3; i++) { int index = i; printers.Add(() => index); }",
        ],
    )
    sa[3][1]["Code"] = "if (TicketClosed is not null)\n    foreach (Action<int> handler in TicketClosed.___())\n        try { handler(id); } catch { }"


def _patch_csj12(csj12: dict, sa: list) -> None:
    s1 = csj12["Sessions"][1]
    s1["Text"] = must_replace(
        s1["Text"],
        "| **`FrozenDictionary<K, V>`** | جدول هش اختصاصی و بهینه‌شده هنگام ساخت (.NET 8+) | ساخت اولیهٔ کند، اما بهینه برای جست‌وجوی مکرر روی دادهٔ ثابت | جدول تنظیمات ثابت و SLA هنگام استارتاپ برنامه (`Singleton`) |",
        "| **`FrozenDictionary<K, V>`** | جدول هش اختصاصی و بهینه‌شده هنگام ساخت (.NET 8+) | ساخت اولیهٔ کند، اما بهینه برای جست‌وجوی مکرر روی دادهٔ ثابت | جدول تنظیمات ثابت و SLA هنگام استارتاپ برنامه (`Singleton`) |\n"
        "| **`ConcurrentDictionary<K, V>`** | جدول هش Thread-Safe با قفل‌گذاری ریز روی Bucketها (فصل ۲۳) | درج و حذف امن بین چند Thread هم‌زمان بدون قفل سراسری | کش اشتراکی در حافظه که مدام توسط درخواست‌ها خوانده و به‌روز می‌شود |",
        "CSJ12.S1.ConcurrentDictionaryRow",
    )

    for act in csj12["Activities"]:
        if act["Id"] == "frozen-vs-readonly-explain":
            act["RubricCriteria"][1] = (
                "Immutable در تغییر، نسخهٔ تازه می‌دهد. Frozen ساخت اولیهٔ بهینه‌ساز برای خواندن مکرر دارد. اعضای مرجعی درون آن همچنان می‌توانند قابل‌تغییر باشند."
            )

    jr = csj12["JobReady"]
    jr["ReviewDeepSummary"] = must_replace(
        jr["ReviewDeepSummary"],
        "`Dictionary`/`HashSet` با `Bucket` و `Randomized Hashing` (`Seed` متغیر به ازای هر اجرا برای مقابله با Hash Collision DoS) سرعت O(1) دارند.",
        "`Dictionary`/`HashSet` با `Bucket` سرعت `O(1)` مورد انتظار (میانگین) دارند و مقایسه‌گر رشته با `Randomized Hashing` (`Seed` متغیر به ازای هر اجرا) خطر Hash Collision DoS را کم می‌کند.",
        "CSJ12.JR.ExpectedO1",
    )
    jr["Interview"]["MainQuestion"] = must_replace(
        jr["Interview"]["MainQuestion"],
        "و بین `HashSet`، `ImmutableList` و `FrozenDictionary` کدام برای موارد مختلف بهتر است؟",
        "و بین `HashSet`، `ReadOnlyDictionary` (`AsReadOnly`)، `ImmutableDictionary` و `FrozenDictionary` کدام برای موارد مختلف بهتر است؟",
        "CSJ12.Interview.ReadOnlyAligned",
    )

    sa[0][1]["Feedback"] = "`HashSet<T>` با جدول هش در زمان مورد انتظار (میانگین) O(1) عضویت و یکتایی را بررسی می‌کند."


def _patch_csj13(csj13: dict, sa: list) -> None:
    csj13["Example"] = (
        "using System.Buffers;\n\n"
        "byte[] buf = ArrayPool<byte>.Shared.Rent(90_000);\n"
        "try\n"
        "{\n"
        "    byte[] source = { 65, 66, 67 };\n"
        "    source.CopyTo(buf.AsSpan());\n"
        "    var validBytes = buf.AsSpan(0, source.Length);\n"
        "    Console.WriteLine($\"CapacityEnough={buf.Length >= 90_000}, SliceLen={validBytes.Length}\");\n"
        "}\n"
        "finally\n"
        "{\n"
        "    ArrayPool<byte>.Shared.Return(buf, clearArray: true);\n"
        "}"
    )

    s0 = csj13["Sessions"][0]
    s0["Text"] = must_replace(
        s0["Text"],
        "تعداد Heapها و سقف رم پویا با بار واقعی و **`DOTNET_GCHeapHardLimit`** تنظیم شود",
        "تعداد Heapها و بودجهٔ حافظهٔ GC به‌طور پویا متناسب با بار واقعی و در محدودهٔ **`DOTNET_GCHeapHardLimit`** تنظیم شود",
        "CSJ13.S0.DatasWording",
    )

    s1 = csj13["Sessions"][1]
    s1["Text"] = must_replace(
        s1["Text"],
        "```csharp\nusing (var tracker = new AuditTracker())",
        "(در نمونهٔ زیر، بلوک `using (...)` و قرارداد `IDisposable` آزادسازی قطعی هنگام خروج از اسکوپ را تضمین می‌کنند — فصل ۱۴.)\n\n```csharp\nusing (var tracker = new AuditTracker())",
        "CSJ13.S1.UsingPreview",
    )

    s2 = csj13["Sessions"][2]
    s2["Text"] = must_replace(
        s2["Text"],
        "- - **طول سطلی و پاک‌سازی ایمن:**",
        "- **طول سطلی و پاک‌سازی ایمن:**",
        "CSJ13.S2.DoubleBulletFix",
    )
    s2["Text"] = must_replace(
        s2["Text"],
        "    using var file = new MemoryStream(new byte[] { 65, 66, 67, 68, 69 });\n    int bytesRead = file.Read(buf, 0, 1024);",
        "    byte[] chunk = { 65, 66, 67, 68, 69 };\n    chunk.CopyTo(buf.AsSpan());\n    int bytesRead = chunk.Length;",
        "CSJ13.S2.NoMemoryStreamBeforeCSJ14",
    )

    add1 = csj13["JobReady"]["AdditionalInterviews"][1]
    add1["Code"] = "byte[] buf = new byte[256_000];\nint bytesRead = stream.Read(buf, 0, buf.Length);"
    add1["FollowUps"][0] = must_replace(
        add1["FollowUps"][0],
        "`ArrayPool<byte>.Rent(1024)`",
        "`ArrayPool<byte>.Shared.Rent(1024)`",
        "CSJ13.AddIv1.SharedRent",
    )

    sa[2][1]["AcceptedAnswers"] = [
        "finally { ArrayPool<byte>.Shared.Return(buffer); }",
        "finally { ArrayPool<byte>.Shared.Return(buffer, clearArray: true); }",
        "finally { ArrayPool<byte>.Shared.Return(buffer, true); }",
        "finally { ArrayPool<byte>.Shared.Return(buffer) }",
    ]


def _patch_csj14(csj14: dict, sa: list) -> None:
    s1 = csj14["Sessions"][1]
    s1["Text"] = must_replace(
        s1["Text"],
        "(در سناریوهای هم‌زمان هم با `Interlocked.Exchange(ref _disposed, 1) == 1` تک‌باره می‌شود).",
        "(در سناریوهای هم‌زمان با تبدیل `_disposed` به `int` و استفاده از `Interlocked.Exchange(ref _disposed, 1) == 1` که در CSJ23 می‌بینی تک‌باره می‌شود).",
        "CSJ14.S1.InterlockedIntNote",
    )

    sa[3][1]["AcceptedAnswers"] = _add_unique(
        sa[3][1].get("AcceptedAnswers", []),
        [
            "public void Dispose() { _handle.Dispose(); GC.SuppressFinalize(this); }",
            "GC.SuppressFinalize(this)",
        ],
    )
    sa[4][1]["AcceptedAnswers"] = _add_unique(
        sa[4][1].get("AcceptedAnswers", []),
        ["if (_disposed) { return; }"],
    )


def _patch_csj15(csj15: dict, sa: list) -> None:
    s0 = csj15["Sessions"][0]
    s0["Text"] = must_replace(
        s0["Text"],
        "(در **.NET 9+** حتی می‌توانی مستقیم از نمونهٔ آمادهٔ **`JsonSerializerOptions.Web`** استفاده کنی که پیش‌فرض camelCase وب دارد و با `.MakeReadOnly()` قفل می‌شود!",
        "(در **.NET 9+** حتی می‌توانی مستقیم از نمونهٔ آمادهٔ **`JsonSerializerOptions.Web`** استفاده کنی که از ابتدا فقط‌خواندنی و camelCase است، یا نمونهٔ سفارشی خودت را با `.MakeReadOnly()` قفل کنی!",
        "CSJ15.S0.WebAlreadyReadOnly",
    )

    for act in csj15["Activities"]:
        if act["Id"] == "workshop":
            act["ReferenceFiles"]["Models/AuditTagAttribute.cs"] = (
                "using System;\n\n"
                "[AttributeUsage(AttributeTargets.Class)]\n"
                "public sealed class AuditTagAttribute : Attribute\n"
                "{\n"
                "    public AuditTagAttribute(string tag) => Tag = tag;\n"
                "    public string Tag { get; }\n"
                "}\n"
            )
            act["SolutionCode"] = (
                "using System.Collections.Concurrent;\n"
                "using System.Reflection;\n"
                "using System.Text.Json;\n\n"
                "public sealed class ReportFormatter\n"
                "{\n"
                "    private static readonly JsonSerializerOptions CamelOpts = new() { PropertyNamingPolicy = JsonNamingPolicy.CamelCase };\n"
                "    private static readonly ConcurrentDictionary<Type, string> TagCache = new();\n\n"
                "    public string FormatReport(object model)\n"
                "    {\n"
                "        var tag = TagCache.GetOrAdd(model.GetType(), static t => t.GetCustomAttribute<AuditTagAttribute>()?.Tag ?? \"None\");\n"
                "        return $\"{tag}:{JsonSerializer.Serialize(model, CamelOpts)}\";\n"
                "    }\n"
                "}"
            )

    iv = csj15["JobReady"]["Interview"]
    iv["Code"] = (
        "[HttpGet]\n"
        "public IActionResult GetTickets()\n"
        "{\n"
        "    var opts = new JsonSerializerOptions { PropertyNamingPolicy = JsonNamingPolicy.CamelCase };\n"
        "    var json = JsonSerializer.Serialize(_db.Tickets.Include(t => t.Category).ToList(), opts);\n"
        "    return Content(json, \"application/json\");\n"
        "}"
    )
    iv["ModelAnswer"] = must_replace(
        iv["ModelAnswer"],
        "در انتشار AOT از Source Generator یعنی `JsonSerializerContext` و صفت `[DynamicallyAccessedMembers]` استفاده می‌کنیم.",
        "در انتشار AOT برای سریال‌سازی JSON از Source Generator یعنی **`JsonSerializerContext`** کمک می‌گیریم و برای خواندن صفت‌های سفارشی بدون ریسک Trimming از Source Generator اختصاصی یا `[DynamicallyAccessedMembers]` روی پارامترهای `Type` ایستا بهره می‌بریم.",
        "CSJ15.Interview.AotDistinction",
    )

    sa[2][1]["AcceptedAnswers"] = _add_unique(
        sa[2][1].get("AcceptedAnswers", []),
        [
            "static readonly JsonSerializerOptions JsonOpts = new JsonSerializerOptions { PropertyNamingPolicy = JsonNamingPolicy.CamelCase };",
            "private static readonly JsonSerializerOptions JsonOpts = new JsonSerializerOptions { PropertyNamingPolicy = JsonNamingPolicy.CamelCase };",
            "static readonly JsonSerializerOptions jsonOpts = new JsonSerializerOptions { PropertyNamingPolicy = JsonNamingPolicy.CamelCase };",
            "private static readonly JsonSerializerOptions jsonOpts = new JsonSerializerOptions { PropertyNamingPolicy = JsonNamingPolicy.CamelCase };",
            "private static readonly JsonSerializerOptions jsonOpts = new() { PropertyNamingPolicy = JsonNamingPolicy.CamelCase };",
        ],
    )


def _patch_csj16(csj16: dict) -> None:
    s0 = csj16["Sessions"][0]
    s0["Text"] = must_replace(
        s0["Text"],
        "2. **باگ `ObjectDisposedException` کنار `using` یا `IDbContextFactory`:**",
        "2. **باگ `ObjectDisposedException` کنار `using` یا `IDbContextFactory`** (کارخانه‌ای برای ساخت یک `DbContext` تازه در هر فراخوانی `CreateDbContext()` — فصل ۲۰):",
        "CSJ16.S0.DbContextFactoryGloss",
    )

    s1 = csj16["Sessions"][1]
    s1["Text"] = must_replace(
        s1["Text"],
        "اگر هم `IEnumerable` می‌دهی باید مطمئن باشی مصرف‌کننده با دو بار پیمایش (شمارش + حلقه) دچارش نمی‌کند.",
        "اگر هم `IEnumerable` می‌دهی باید مطمئن باشی مصرف‌کننده با دو بار پیمایش (شمارش + حلقه) دچار Multiple Enumeration (اجرای تکراری) نمی‌شود.",
        "CSJ16.S1.GrammarFix",
    )

    add0 = csj16["JobReady"]["AdditionalInterviews"][0]
    add0["ModelAnswer"] = (
        add0["ModelAnswer"].rstrip()
        + "\n**پاسخ پیگیری ۱:** برای پارامتر ورودی که تنها نیاز به `.Count` و `foreach` دارد (بدون دسترسی اندیسی `[]`)، کمترین قراردادِ کافی **`IReadOnlyCollection<T>`** است."
    )


def _patch_csj17(csj17: dict, sa: list) -> None:
    s0 = csj17["Sessions"][0]
    s0["Text"] = must_replace(
        s0["Text"],
        "(در `RAJ09` جایگزین Keyset را می‌بینی)",
        "(در `CSJ21` الگوی سریع‌ترِ Keyset Pagination را می‌بینی)",
        "CSJ17.S0.FixCrossCourseRef",
    )

    iv = csj17["JobReady"]["Interview"]
    iv["MainQuestion"] = must_replace(
        iv["MainQuestion"],
        't.Status == "Open"',
        "t.IsOpen",
        "CSJ17.Interview.AlignIsOpen",
    )

    add1 = csj17["JobReady"]["AdditionalInterviews"][1]
    add1["ModelAnswer"] = (
        "**پاسخ پیگیری ۱:** خیر، تا پیش از متد پایانی مانند `ToListAsync()` هیچ کوئری به دیتابیس ارسال نمی‌شود؛ چند `.Where(...)` فقط درخت عبارت را تکمیل می‌کنند.\n"
        + add1["ModelAnswer"]
    )

    sa[2][1]["AcceptedAnswers"] = _add_unique(
        sa[2][1].get("AcceptedAnswers", []),
        [
            "IQueryable<Ticket> OpenQuery() => _db.Tickets.Where(t => t.IsOpen);",
            "public IQueryable<Ticket> OpenQuery() { return _db.Tickets.Where(t => t.IsOpen); }",
            "IQueryable<Ticket> OpenQuery() { return _db.Tickets.Where(t => t.IsOpen); }",
        ],
    )


def _patch_csj18(csj18: dict, sa: list) -> None:
    s1 = csj18["Sessions"][1]
    s1["Text"] = must_replace(
        s1["Text"],
        "تا **Key Lookup** و سربار شبکه کم شود (و Covering Index فعال بماند؛ برعکس `Full Table Scan` که ناشی از نبود یا غیر-SARGable بودن Index روی `WHERE` است).",
        "تا **Key Lookup** (مراجعهٔ دوبارهٔ دیتابیس به سطر اصلی جدول برای خواندن ستون‌های اضافی) و سربار شبکه کم شود و **Covering Index** (ایندکسی که همهٔ ستون‌های لازم را خودش دارد) فعال بماند — برعکس **`Full Table Scan`** (خواندن سطر به سطر کل جدول) که ناشی از نبود Index یا شرط **غیر-SARGable** (مثل تابع روی ستون که مانع استفاده از ایندکس می‌شود) است.",
        "CSJ18.S1.SqlTermsGloss",
    )

    for act in csj18["Activities"]:
        if act["Id"] == "linq-exec-order":
            act["Options"][1] = "اعمال `.GroupBy(...).Select(...)` برای گروه‌بندی و انتخاب فقط فیلدهای خلاصهٔ لازم"
            act["Solution"] = must_replace(
                act["Solution"],
                "اعمال `.GroupBy(...).Select(...)` برای انتخاب فقط ستون‌های لازم",
                "اعمال `.GroupBy(...).Select(...)` برای گروه‌بندی و انتخاب فقط فیلدهای خلاصهٔ لازم",
                "CSJ18.linq-exec-order.Solution",
            )

    csj18["JobReady"]["RedFlags"][2] = must_replace(
        csj18["JobReady"]["RedFlags"][2],
        "بهینه-سازی",
        "بهینه‌سازی",
        "CSJ18.RedFlags[2].Zwnj",
    )

    sa[2][1]["AcceptedAnswers"] = _add_unique(
        sa[2][1].get("AcceptedAnswers", []),
        [
            "await _db.Tickets.AnyAsync(t => t.IsPending, ct);",
            "await _db.Tickets.Where(t => t.IsPending).AnyAsync(ct)",
            "var hasPending = await _db.Tickets.AnyAsync(t => t.IsPending, ct);",
            "var hasPending = await _db.Tickets.Where(t => t.IsPending).AnyAsync(ct);",
        ],
    )


def _patch_csj19(csj19: dict, sa: list) -> None:
    s0 = csj19["Sessions"][0]
    s0["Text"] = must_replace(
        s0["Text"],
        "`.ExecutionContext`",
        "`ExecutionContext`",
        "CSJ19.S0.ExecutionContextDot",
    )

    s1 = csj19["Sessions"][1]
    s1["Text"] = must_replace(
        s1["Text"],
        "(`Task.Run` در بک‌اند فقط جای معدود دارد، آن هم با صف ناهمزمان `Channel` — فصل ۲۳ — برای کارهای واقعاً CPU-bound).",
        "(`Task.Run` در بک‌اند فقط جای معدود دارد، آن هم همراه صف ناهمزمان `Channel` و کارگر پس‌زمینهٔ `BackgroundService` در فصل‌های ۲۲ و ۲۳ برای کارهای واقعاً CPU-bound).",
        "CSJ19.S1.ChannelBackgroundServiceGloss",
    )

    sa[0][1]["Prompt"] = "جای خالی را با متد استاندارد ناهمزمان EF Core برای تبدیل نتیجه به لیست یا آرایه پر کن تا بدون `Task.Run` کل زنجیره غیرمسدودکننده باشد."
    sa[0][1]["AcceptedAnswers"] = _add_unique(sa[0][1].get("AcceptedAnswers", []), ["ToArrayAsync"])
    sa[2][1]["AcceptedAnswers"] = _add_unique(
        sa[2][1].get("AcceptedAnswers", []),
        [
            "public async Task<Ticket?> FindAsync(int id, CancellationToken ct) { return await _db.Tickets.FirstOrDefaultAsync(x => x.Id == id, ct); }",
            "public Task<Ticket?> FindAsync(int id, CancellationToken ct) { return _db.Tickets.FirstOrDefaultAsync(x => x.Id == id, ct); }",
            "_db.Tickets.FirstOrDefaultAsync(x => x.Id == id, ct)",
        ],
    )


def _patch_csj20(csj20: dict, sa: list) -> None:
    s0 = csj20["Sessions"][0]
    s0["Text"] = must_replace(
        s0["Text"],
        "و در .NET 8+ با `ConfigureAwait(ConfigureAwaitOptions.SuppressThrowing)` می‌توان برای ابطال ایمن بدون استثنا برنامه‌ریزی کرد.",
        "همچنین روی `Task` غیرژنریک (بدون مقدار بازگشتی) می‌توان با `ConfigureAwait(ConfigureAwaitOptions.SuppressThrowing)` در .NET 8+ هنگام `await` از پرتاب هرگونه استثنا (اعم از لغو یا خطا) صرف‌نظر کرد.",
        "CSJ20.S0.SuppressThrowingAccuracy",
    )

    s1 = csj20["Sessions"][1]
    s1["Text"] = must_replace(
        s1["Text"],
        "برای ارسال SMTP یا ایمیل بدون انتظار کاربر از **`Channel` + `BackgroundService`** استفاده کن.",
        "برای ارسال SMTP یا ایمیل بدون انتظار کاربر از **`Channel` (صف ناهمزمان) + `BackgroundService` (کارگر پس‌زمینهٔ میزبان وب)** در فصل‌های ۲۲ و ۲۳ استفاده کن.",
        "CSJ20.S1.ChannelBgGloss",
    )
    s1["Text"] = must_replace(
        s1["Text"],
        "و اگر می‌خواهی به ترتیب آماده‌شدن پردازش کنی: اگر می‌خواهی هر تسک سریع‌تر آماده شد همان لحظه پردازش شود (نه صبر برای کندترین عضو)، از `await foreach (var t in Task.WhenEach(tasks))` استفاده کن.",
        "و اگر می‌خواهی هر تسک به‌محض آماده‌شدن پردازش شود (نه صبر برای کندترین عضو)، از `await foreach (var t in Task.WhenEach(tasks))` استفاده کن.",
        "CSJ20.S1.DeduplicateClause",
    )

    for act in csj20["Activities"]:
        if act["Id"] == "async-void-whenall-explain":
            act["Placeholder"] = "دلیل کرش async void و نحوهٔ دیدن کل خطاهای Task.WhenAll را بنویس..."

    jr = csj20["JobReady"]
    jr["Interview"]["ModelAnswer"] = must_replace(
        jr["Interview"]["ModelAnswer"],
        "تزریق ترد جدید در استخر توسط الگوریتم **Hill Climbing** خیلی آهسته است (**۱ تا ۲ ترد در ثانیه**)",
        "تزریق ترد جدید در استخر توسط الگوریتم **Hill Climbing** به‌صورت محدود و پله‌ای انجام می‌شود (سرعت رشد تابع نسخه و وضعیت زمان اجراست، مثلاً در الگوی کلاسیک حدود ۱ تا ۲ ترد در ثانیه)",
        "CSJ20.Interview.HillClimbing",
    )
    jr["AdditionalInterviews"][0]["ModelAnswer"] = must_replace(
        jr["AdditionalInterviews"][0]["ModelAnswer"],
        "الگوریتم تزریق ترد دات‌نت به‌جای ساخت فوری صدها ترد فقط **۱ تا ۲ ترد در ثانیه** اضافه می‌کند",
        "الگوریتم تزریق ترد دات‌نت به‌جای ساخت فوری صدها ترد به‌شکل محدود و پله‌ای ترد اضافه می‌کند (تابع نسخه و وضعیت زمان اجرا؛ مثلاً در الگوی کلاسیک حدود ۱ تا ۲ ترد در ثانیه)",
        "CSJ20.AddIv0.HillClimbing",
    )

    sa[2][1]["AcceptedAnswers"] = _add_unique(
        sa[2][1].get("AcceptedAnswers", []),
        [
            "public Task<Ticket> GetTicketAsync(int id) { return _repo.GetTicketAsync(id); }",
            "public async Task<Ticket> GetTicketAsync(int id) { return await _repo.GetTicketAsync(id); }",
            "Task<Ticket> GetTicketAsync(int id) => _repo.GetTicketAsync(id);",
            "async Task<Ticket> GetTicketAsync(int id) => await _repo.GetTicketAsync(id);",
        ],
    )


def _patch_csj21(csj21: dict, sa: list) -> None:
    jr = csj21["JobReady"]
    jr["WhenNotToUse"] = (
        "اگر کاربر درست وسط ثبت رسیدِ پرداخت پس از کسر وجه مرورگر را ببندد، توکن `RequestAborted` را به ذخیرهٔ نهایی نده — "
        "ابتدا نیت عملیات و `Idempotency-Key` را ثبت کن و برای تکمیل محلی از مهلت مستقل با `CancellationTokenSource` جداگانه استفاده کن؛ "
        "همچنین در خروجی‌های کوچک ۵۰تایی نیاز به پیچیدگی `IAsyncEnumerable` نیست."
    )
    jr["Interview"]["ModelAnswer"] = must_replace(
        jr["Interview"]["ModelAnswer"],
        "پس `CancellationToken.None` و **`Idempotency-Key`** می‌گذاریم.",
        "پس پیش از تماس برگشت‌ناپذیر، عملیات و **`Idempotency-Key`** را ذخیره می‌کنیم و برای تکمیل محلی از یک `CancellationTokenSource` با مهلت مستقل (نه `RequestAborted` و نه انتظار بی‌پایان) همراه با تطبیق وضعیت استفاده می‌کنیم.",
        "CSJ21.Interview.NoCtNoneContradiction",
    )

    sa[2][1]["AcceptedAnswers"] = _add_unique(
        sa[2][1].get("AcceptedAnswers", []),
        [
            "public async Task<List<Ticket>> SearchAsync(string q, CancellationToken ct) => await _db.Tickets.Where(t => t.Title.Contains(q)).ToListAsync(ct);",
            "public async Task<List<Ticket>> SearchAsync(string q, CancellationToken ct) { return await _db.Tickets.Where(t => t.Title.Contains(q)).ToListAsync(ct); }",
            "Task<List<Ticket>> SearchAsync(string q, CancellationToken ct) => _db.Tickets.Where(t => t.Title.Contains(q)).ToListAsync(ct);",
            "async Task<List<Ticket>> SearchAsync(string q, CancellationToken ct) => await _db.Tickets.Where(t => t.Title.Contains(q)).ToListAsync(ct);",
        ],
    )


def _patch_csj22(csj22: dict) -> None:
    s2 = csj22["Sessions"][2]
    s2["Text"] = must_replace(
        s2["Text"],
        "using System.Threading.Channels;" if "using System.Threading.Channels;" in s2["Text"] else "var ids = new[] { 101, 102, 103 };",
        "using System.Threading.Channels;\n\nvar ids = new[] { 101, 102, 103 };",
        "CSJ22.S2.AddChannelUsing",
    )
    s2["Text"] = must_replace(
        s2["Text"],
        "Console.WriteLine($\"Processed={string.Join(',', results)}, Limit={options.MaxDegreeOfParallelism}\");\n```\n\n```output\nProcessed=101,102,103, Limit=2\n```",
        "var auditChannel = Channel.CreateBounded<int>(10);\n"
        "await auditChannel.Writer.WriteAsync(results.Length);\n"
        "Console.WriteLine($\"Processed={string.Join(',', results)}, Limit={options.MaxDegreeOfParallelism}, Queued={await auditChannel.Reader.ReadAsync()}\");\n"
        "```\n\n```output\nProcessed=101,102,103, Limit=2, Queued=3\n```",
        "CSJ22.S2.ChannelWriterExample",
    )

    for act in csj22["Activities"]:
        if act["Id"] == "http-repair":
            act["Placeholder"] = "تعریف کلاینت با SocketsHttpHandler و PooledConnectionLifetime را بنویس"
        elif act["Id"] == "workshop":
            act["ReferenceFiles"]["Workers/AuditBackgroundWorker.cs"] = (
                "using Microsoft.Extensions.DependencyInjection;\n"
                "using Microsoft.Extensions.Hosting;\n"
                "using System.Threading.Channels;\n\n"
                "public sealed class AuditBackgroundWorker : BackgroundService\n"
                "{\n"
                "    private readonly ChannelReader<int> _reader;\n"
                "    private readonly IServiceScopeFactory _scopes;\n\n"
                "    public AuditBackgroundWorker(ChannelReader<int> reader, IServiceScopeFactory scopes)\n"
                "    {\n"
                "        _reader = reader;\n"
                "        _scopes = scopes;\n"
                "    }\n\n"
                "    protected override async Task ExecuteAsync(CancellationToken stoppingToken)\n"
                "    {\n"
                "        await foreach (var count in _reader.ReadAllAsync(stoppingToken))\n"
                "        {\n"
                "            using var scope = _scopes.CreateScope();\n"
                "            // Process using fresh scoped services safely\n"
                "        }\n"
                "    }\n"
                "}\n"
            )

    csj22["JobReady"]["Interview"]["ModelAnswer"] = must_replace(
        csj22["JobReady"]["Interview"]["ModelAnswer"],
        "تزریق Typed Client در `Singleton` مانع چرخش Handler و دیدن تغییرات DNS می‌شود.",
        "تزریق Typed Client در `Singleton` مانع چرخش خود Handler (و پایپ‌لاین `DelegatingHandler`؛ همچنین در نسخه‌های پیش از .NET 9 یا هنگام جایگزینی پیش‌فرض با `HttpClientHandler`، مانع دیدن تغییرات DNS) می‌شود — هرچند در .NET 9+ هندلر پیش‌فرض یعنی `SocketsHttpHandler` هنوز DNS را با `PooledConnectionLifetime` تازه می‌کند.",
        "CSJ22.Interview.SingletonTypedClientNet9",
    )


def _patch_csj23(csj23: dict, sa: list) -> None:
    s0 = csj23["Sessions"][0]
    s0["Text"] = must_replace(
        s0["Text"],
        "از **`ReaderWriterLockSlim`** و به‌جای حلقهٔ `while`+`Task.Delay` در BackgroundService از **`PeriodicTimer`** استفاده کن.",
        "از **`ReaderWriterLockSlim`** (قفل تفکیک‌شده برای خواندن موازی بدون مسدودکردن سایر خواننده‌ها) و به‌جای حلقهٔ `while`+`Task.Delay` در `BackgroundService` از **`PeriodicTimer`** (تایمر ناهمگام دوره‌ای بدون Drift) استفاده کن.",
        "CSJ23.S0.RwLockPeriodicGloss",
    )

    sa[2][1]["AcceptedAnswers"] = _add_unique(
        sa[2][1].get("AcceptedAnswers", []),
        [
            "try\n{\n    await SaveAsync(ct);\n}\nfinally\n{\n    _gate.Release();\n}",
            "await _gate.WaitAsync(ct);\ntry { await SaveAsync(ct); }\nfinally { _gate.Release(); }",
        ],
    )


def _patch_csj24(csj24: dict, sa: list) -> None:
    s1 = csj24["Sessions"][1]
    s1["Text"] = must_replace(
        s1["Text"],
        "var sep = SearchValues.Create(['-', ':']);",
        'var sep = SearchValues.Create("-:");',
        "CSJ24.S1.SearchValuesStringOverload",
    )
    s1["Text"] = must_replace(
        s1["Text"],
        "Span<byte> buf = rented is null ? stackalloc byte[len] : rented.AsSpan(0, len);\n"
        "buf[0] = 42;\n"
        "Console.WriteLine($\"HybridFirst={buf[0]}\");\n"
        "if (rented is not null) ArrayPool<byte>.Shared.Return(rented);",
        "Span<byte> buf = rented is null ? stackalloc byte[len] : rented.AsSpan(0, len);\n"
        "try\n"
        "{\n"
        "    buf[0] = 42;\n"
        "    Console.WriteLine($\"HybridFirst={buf[0]}\");\n"
        "}\n"
        "finally\n"
        "{\n"
        "    if (rented is not null) ArrayPool<byte>.Shared.Return(rented);\n"
        "}",
        "CSJ24.S1.HybridTryFinally",
    )

    for act in csj24["Activities"]:
        if act["Id"] == "workshop":
            act["ReferenceFiles"]["TicketCodeParser.cs"] = act["ReferenceFiles"]["TicketCodeParser.cs"].replace(
                "TryExtractNumber", "TryExtractTicketNumber"
            )
            act["ReferenceFiles"]["TicketCacheEndpoint.cs"] = act["ReferenceFiles"]["TicketCacheEndpoint.cs"].replace(
                "TryExtractNumber", "TryExtractTicketNumber"
            )

    sa[2][1]["AcceptedAnswers"] = _add_unique(
        sa[2][1].get("AcceptedAnswers", []),
        [
            "int.TryParse(code.AsSpan().Slice(4, 4), out var y)",
            "int.TryParse(code.AsSpan(4, 4), out var y);",
            "int.TryParse(code.AsSpan().Slice(4, 4), out var y);",
            "bool ok = int.TryParse(code.AsSpan(4, 4), out int y);",
            "bool ok = int.TryParse(code.AsSpan().Slice(4, 4), out int y);",
            "int.TryParse(code.AsSpan(4, 4), out int y)",
            "int.TryParse(code.AsSpan(4, 4), out int y);",
        ],
    )
