"""Pass 4 Part 1: Zero-beginner, technical accuracy, and .NET 10 depth fixes for PQ1..PQ12 and CSJ00..CSJ12."""
from patches_pass2 import must_replace, _add_unique


def apply(course: dict, by_id: dict[str, dict], assess: dict[str, list]) -> None:
    _patch_placement(course)
    _patch_csj00(by_id["CSJ00"], assess["CSJ00"])
    _patch_csj01(by_id["CSJ01"], assess["CSJ01"])
    _patch_csj02(by_id["CSJ02"], assess["CSJ02"])
    _patch_csj03(by_id["CSJ03"], assess["CSJ03"])
    _patch_csj04(by_id["CSJ04"], assess["CSJ04"])
    _patch_csj05(by_id["CSJ05"], assess["CSJ05"])
    _patch_csj06(by_id["CSJ06"])
    _patch_csj07(by_id["CSJ07"])
    _patch_csj08(by_id["CSJ08"], assess["CSJ08"])
    _patch_csj09(by_id["CSJ09"])
    _patch_csj10(by_id["CSJ10"])
    _patch_csj11(by_id["CSJ11"], assess["CSJ11"])
    _patch_csj12(by_id["CSJ12"], assess["CSJ12"])


def _patch_placement(course: dict) -> None:
    pqs = course["PlacementQuestions"]
    pqs[4]["OptionHints"][1] = (
        "کامپایل بدون خطا و بدون هیچ هشداری انجام می‌شود، چون کلیدواژهٔ `new` عمداً هشدار مخفی‌سازی `CS0108` را خاموش می‌کند؛ و همین منبع باگ‌های پنهان است."
    )


def _patch_csj00(csj00: dict, sa: list) -> None:
    # Session 1: Program.cs replacement, arithmetic/integer division, !=, double/char, else if
    s0 = csj00["Sessions"][0]
    s0["Text"] = must_replace(
        s0["Text"],
        "فرمان `dotnet new console` پوشهٔ پروژه و فایل `Program.cs` را می‌سازد و `dotnet run` برنامه را می‌سازد و اجرا می‌کند.",
        "فرمان `dotnet new console` پوشهٔ پروژه و فایل `Program.cs` را می‌سازد.\n\nفایل `Program.cs` را در ویرایشگر (مثل `VS Code`، `Visual Studio` یا `Rider`) باز کن، متن پیش‌فرض `Hello, World!` را با کد خودت جایگزین و ذخیره کن و سپس `dotnet run` را بزن تا برنامه ساخته و اجرا شود.",
        "CSJ00.S1.ProgramCsStep",
    )
    s0["Text"] = must_replace(
        s0["Text"],
        "- **`bool`:** فقط `true` (درست) یا `false` (نادرست) می‌گیرد؛ مقایسه‌هایی مثل `id > 0` یا `status == \"Open\"` نتیجهٔ `bool` می‌دهند.",
        "- **`double` و `char`:** نوع `double` برای اعداد اعشاری علمی (غیرمالی) است و `char` فقط یک کاراکتر تکی میان تک‌گیومه نگه می‌دارد (`'A'`).\n- **`bool`:** فقط `true` (درست) یا `false` (نادرست) می‌گیرد؛ مقایسه‌هایی مثل `id > 0`، `status == \"Open\"` یا نامساوی `status != \"Closed\"` نتیجهٔ `bool` می‌دهند.",
        "CSJ00.S1.Types",
    )
    s0["Text"] = must_replace(
        s0["Text"],
        "عملگر `&&` یعنی «و» (هر دو طرف درست باشند)، `||` یعنی «یا» (دست‌کم یک طرف درست باشد) و `!` مقدار درست/نادرست را برعکس می‌کند. علامت `=` مقداردهی است ولی `==` مقایسهٔ برابری!",
        "عملگرهای حسابی `+`، `-`، `*`، `/` و باقیماندهٔ `%` روی اعداد کار می‌کنند؛ نکتهٔ حیاتی اینکه تقسیم دو عدد صحیح همیشه بخش اعشار را دور می‌ریزد (`5 / 2 == 2`، ولی `5.0 / 2 == 2.5`)! عملگر `&&` یعنی «و» (هر دو طرف درست باشند)، `||` یعنی «یا» (دست‌کم یک طرف درست باشد) و `!` مقدار درست/نادرست را برعکس می‌کند. علامت `=` مقداردهی است، `==` مقایسهٔ برابری و `!=` مقایسهٔ نابرابری است!",
        "CSJ00.S1.Operators",
    )
    s0["Text"] = must_replace(
        s0["Text"],
        "شرط `if (...)` درستی عبارت را می‌سنجد و در صورت درست‌بودن بدنهٔ `{ ... }` اول وگرنه شاخهٔ `else` را اجرا می‌کند (مثال ساده پایین). برای شرط تک‌خطی از `شرط ? درست : نادرست` بهره ببر، و برای چند وضعیت ثابت **`enum`** بساز تا نام‌های خوانا پشت صحنه به عدد (`0, 1, 2`) وصل شوند:",
        "شرط `if (...)` درستی عبارت را می‌سنجد؛ برای حالت‌های متوالی می‌توانی `else if (...)` اضافه کنی تا در پایان به شاخهٔ پیش‌فرض `else` برسی (در مثال دوم پایین می‌بینی چطور `switch` همین زنجیره را کوتاه‌تر می‌کند). برای شرط تک‌خطی از `شرط ? درست : نادرست` بهره ببر، و برای چند وضعیت ثابت **`enum`** بساز تا نام‌های خوانا پشت صحنه به عدد (`0, 1, 2`) وصل شوند:",
        "CSJ00.S1.ElseIf",
    )
    s0["Text"] = must_replace(
        s0["Text"],
        "if (hoursLeft <= 4)\n{\n    Console.WriteLine(\"فوری\");\n}\nelse\n{\n    Console.WriteLine(\"عادی\");\n}",
        "if (hoursLeft <= 4)\n{\n    Console.WriteLine(\"فوری\");\n}\nelse if (hoursLeft <= 24)\n{\n    Console.WriteLine(\"بالا\");\n}\nelse\n{\n    Console.WriteLine(\"عادی\");\n}",
        "CSJ00.S1.ElseIfCode",
    )

    # Session 2: block-body method before =>, ++, braceless {}, runnable foreach, break/continue
    s1 = csj00["Sessions"][1]
    s1["Text"] = must_replace(
        s1["Text"],
        "متد قطعه‌ای نام‌دار از کد است که ورودی می‌گیرد، کاری انجام می‌دهد و نتیجه را با `return` برمی‌گرداند. اگر متد فقط کاری مثل چاپ انجام دهد و چیزی برنگرداند، نوع خروجی‌اش **`void`** است. برای متدهای تک‌عبارتی به‌جای `{ return ...; }` از پیکان `=>` استفاده می‌کنیم.",
        "متد قطعه‌ای نام‌دار از کد است که ورودی می‌گیرد، کاری انجام می‌دهد و در شکل استاندارد داخل `{ ... }` با **`return`** نتیجه را برمی‌گرداند (مثل `static string FormatCode(int id) { return $\"TKT-{id}\"; }`). وقتی متد فقط یک عبارت کوتاه دارد می‌توانی به‌جای `{ return ...; }` از شکل مختصر `=>` استفاده کنی. اگر متد فقط کاری مثل چاپ انجام دهد و خروجی ندهد، نوع بازگشتی‌اش **`void`** است.",
        "CSJ00.S2.BlockMethod",
    )
    s1["Text"] = must_replace(
        s1["Text"],
        "static void PrintBadge(int id) => Console.WriteLine(FormatCode(id));\nstatic string FormatCode(int id) => $\"TKT-{id}\";",
        "static void PrintBadge(int id)\n{\n    Console.WriteLine(FormatCode(id));\n}\nstatic string FormatCode(int id) => $\"TKT-{id}\";",
        "CSJ00.S2.BlockMethodCode",
    )
    s1["Text"] = must_replace(
        s1["Text"],
        "- **`while`:** تا وقتی شرطی برقرار است تکرار می‌شود (مثلاً تلاش دوباره یا پیمایش تا رسیدن به شرط توقف).",
        "- **`while`:** تا وقتی شرطی برقرار است تکرار می‌شود؛ عبارت `attempt++` مقدار `attempt` را یک واحد زیاد می‌کند (اگر بدنهٔ `if`/`for` فقط یک دستور باشد می‌توان آکولاد `{ }` را حذف کرد، ولی برای خوانایی تازهکارها `{ }` روشن‌تر است). دستور **`break`** حلقه را فوراً می‌شکند و **`continue`** به تکرار بعدی می‌پرد.",
        "CSJ00.S2.LoopsBreak",
    )
    s1["Text"] = must_replace(
        s1["Text"],
        "int attempt = 0;\nwhile (attempt < queue.Count)\n{\n    Console.WriteLine($\"While#{queue[attempt]}\");\n    attempt++;\n}\n```\n\n```output\nIndex[0]=101\nIndex[1]=102\nWhile#101\nWhile#102\n```",
        "foreach (int item in queue)\n{\n    Console.WriteLine($\"Item={item}\");\n}\n\nint attempt = 0;\nwhile (attempt < queue.Count)\n{\n    Console.WriteLine($\"While#{queue[attempt]}\");\n    attempt++;\n}\n```\n\n```output\nIndex[0]=101\nIndex[1]=102\nItem=101\nItem=102\nWhile#101\nWhile#102\n```",
        "CSJ00.S2.ForeachCode",
    )

    # Session 4: classic constructor side-by-side + namespace & multi-file projects
    s3 = csj00["Sessions"][3]
    s3["Text"] = must_replace(
        s3["Text"],
        "- **سازنده (`Constructor`):** متدی هم‌نام کلاس که هنگام `new` برای آماده‌سازی اولیه اجرا می‌شود؛ در **C# 12+** می‌توانی سازندهٔ کوتاه‌تر (**Primary Constructor**) را مستقیم کنار نام کلاس بنویسی (مثل `class Badge(string code)`).",
        "- **سازنده (`Constructor`):** متدی هم‌نام کلاس و بدون نوع خروجی که هنگام `new` اجرا می‌شود؛ شکل کلاسیک داخل بدنه (`public TicketCard(int id) { Id = id; }`) و شکل فشردهٔ **C# 12+** (**Primary Constructor** کنار نام کلاس مثل `class TicketCard(int id)`) هر دو یک هدف دارند.",
        "CSJ00.S4.ClassicCtor",
    )
    s3["Text"] = must_replace(
        s3["Text"],
        "public class TicketCard(int id) // نمونهٔ سادهٔ Primary Constructor در C# 12+\n{\n    public static string DefaultLabel => \"Ticket\";\n    public int Id { get; } = id;\n    public string Status { get; set; } = \"نامشخص\";\n}",
        "public class TicketCard // شکل کلاسیک سازنده + معادل کوتاه Primary Constructor\n{\n    public TicketCard(int id) { Id = id; }\n    public static string DefaultLabel => \"Ticket\";\n    public int Id { get; }\n    public string Status { get; set; } = \"نامشخص\";\n}",
        "CSJ00.S4.ClassicCtorCode",
    )
    s3["Text"] = must_replace(
        s3["Text"],
        "### پایهٔ `object`، تبدیل نوع (Cast) و تصویر سادهٔ `Stack` در برابر `Managed Heap`",
        "### `namespace` و پروژه‌های چندفایلی (`.cs` + `.csproj`)\n\nدر پروژه‌های واقعی همهٔ کدها داخل `Program.cs` نمی‌مانند؛ هر `class` معمولاً در فایل `.cs` خودش قرار می‌گیرد و یک فایل `.csproj` فهرست پکیج‌ها و نسخهٔ دات‌نت (`net10.0`) کل پروژه را نگه می‌دارد. بالای فایل‌های مجزا معمولاً یک نام گروه (`namespace Ticketing.Domain;`) می‌آید و فایل‌های دیگر با `using Ticketing.Domain;` به کلاس‌های آن دست پیدا می‌کنند.\n\n### پایهٔ `object`، تبدیل نوع (Cast) و تصویر سادهٔ `Stack` در برابر `Managed Heap`",
        "CSJ00.S4.Namespace",
    )

    # Set4.Q2 prompt clarity
    sa[3][1]["Prompt"] = (
        "عبارت بعد از `return` را با عملگر `??` طوری اصلاح کن که اگر `status` مقدار `null` بود رشتهٔ `\"Pending\"` برگردد."
    )


def _patch_csj01(csj01: dict, sa: list) -> None:
    s0 = csj01["Sessions"][0]
    s0["Text"] = must_replace(
        s0["Text"],
        "### ساخت اولین نوع دادهٔ خودت\n\nنوع‌هایی مثل `int` و `string` از قبل وجود دارند. با `class` یا `struct` می‌توان نوع تازه‌ای تعریف کرد. در برنامهٔ کنسول، دستورهای اجراشدنی را پیش از تعریف این نوع‌ها بنویس. فیلد متغیری است که داخل نوع تعریف می‌شود. `public int X;` یعنی فیلد عددی `X` از بیرون نوع هم قابل دسترسی است. `new TicketPoint { X = 10 }` یک نمونه می‌سازد و فیلدش را مقدار می‌دهد.\n\nنقطهٔ `.` برای دسترسی به عضو یک نمونه است. ویژگی یا property مثل `public int Id { get; }` راه دسترسی کنترل‌شده‌ای به داده است. `get` اجازهٔ خواندن می‌دهد. سازنده متدی هم‌نام نوع و بدون نوع بازگشتی است که برای آماده‌کردن نمونهٔ جدید اجرا می‌شود.\n\nپیش از اجرا پیش‌بینی کن که تغییر `classCopy.X` و `structCopy.X` چه اثری روی مقدار اول دارند.",
        "### ساخت اولین مقایسهٔ `class` و `struct`\n\nدر فصل `CSJ00` ساختار `class`، ویژگی‌ها و سازنده را دیدی؛ در این فصل همان‌ها را با **`struct`** مقایسه می‌کنیم (دقت کن در برنامهٔ کنسول، دستورهای اجراشدنی باید بالای تعریف کلاس‌ها و ساختارها نوشته شوند). پیش از اجرا پیش‌بینی کن که تغییر `classCopy.X` و `structCopy.X` چه اثری روی مقدار اول دارند.",
        "CSJ01.S1.TrimCSJ00Repeat",
    )

    s1 = csj01["Sessions"][1]
    s1["Text"] = must_replace(
        s1["Text"],
        "- فراخوانی `Equals(object)` (متد مقایسهٔ پیش‌فرض — فصل ۲) روی یک `struct` بدون پیاده‌سازی **`IEquatable<T>`**: درون `HashSet`/`Dictionary` (کالکشن‌های جست‌وجوی سریع بر پایهٔ هش — فصل ۱۲) پارامتر دوم (و اگر `Equals(object)` هم بازنویسی نشده باشد حتی خودِ شیء اول با خطر Reflection) Box می‌شود!",
        "- فراخوانی `Equals(object)` (متد مقایسهٔ پیش‌فرض — فصل ۲) روی یک `struct` بدون پیاده‌سازی **`IEquatable<T>`**: درون `HashSet`/`Dictionary` (کالکشن‌های جست‌وجوی سریع بر پایهٔ هش — فصل ۱۲) پارامتر دوم (و اگر `Equals(object)` هم بازنویسی نشده باشد حتی خودِ شیء اول از راه **Reflection** یعنی بررسی نوع در زمان اجرا — فصل ۱۵) Box می‌شود!",
        "CSJ01.S2.ReflectionGloss",
    )
    s1["Text"] = must_replace(
        s1["Text"],
        "var set = new HashSet<TenantKey> { new(1, 7) };\nConsole.WriteLine(set.Contains(new TenantKey(1, 7))); // صفر باکسینگ!\n\npublic readonly struct TenantKey(int orgId, int userId) : IEquatable<TenantKey>\n{\n    public int OrgId { get; } = orgId;\n    public int UserId { get; } = userId;\n\n    public bool Equals(TenantKey other) => OrgId == other.OrgId && UserId == other.UserId;\n    public override bool Equals(object? obj) => obj is TenantKey other && Equals(other);\n    public override int GetHashCode() => HashCode.Combine(OrgId, UserId);\n}",
        "// new(1, 7) شکل کوتاهِ new TenantKey(1, 7) است وقتی نوع مقصد معلوم است:\nvar set = new HashSet<TenantKey> { new(1, 7) };\nConsole.WriteLine(set.Contains(new TenantKey(1, 7))); // صفر باکسینگ!\n\npublic readonly struct TenantKey(int orgId, int userId) : IEquatable<TenantKey>\n{\n    public int OrgId { get; } = orgId;\n    public int UserId { get; } = userId;\n\n    public bool Equals(TenantKey other) => OrgId == other.OrgId && UserId == other.UserId;\n    // obj is TenantKey other نوع را چک می‌کند و در صورت تطابق، مقدار را درون متغیر other می‌ریزد:\n    public override bool Equals(object? obj) => obj is TenantKey other && Equals(other);\n    // HashCode.Combine چند فیلد را استاندارد با هم به یک عدد هش ترکیب می‌کند:\n    public override int GetHashCode() => HashCode.Combine(OrgId, UserId);\n}",
        "CSJ01.S2.SyntaxComments",
    )

    acts = {a["Id"]: a for a in csj01["Activities"]}
    acts["struct-in-fillblank"]["AcceptedAnswers"] = _add_unique(
        acts["struct-in-fillblank"].get("AcceptedAnswers", []),
        ["in", "ref readonly"],
    )
    acts["boxing-explain"]["Solution"] = must_replace(
        acts["boxing-explain"]["Solution"],
        "LoggerMessage منبع‌تولیدشده",
        "متد لاگ تایپ‌شدهٔ `LoggerMessage` (تولیدشده هنگام کامپایل)",
        "CSJ01.BoxingExplain.LoggerMessageGloss",
    )
    sa[0][1]["AcceptedAnswers"] = _add_unique(sa[0][1].get("AcceptedAnswers", []), ["in", "ref readonly"])


def _patch_csj02(csj02: dict, sa: list) -> None:
    s0 = csj02["Sessions"][0]
    s0["Text"] = must_replace(
        s0["Text"],
        "اگر هر دو نسخه به یک لیست برسند، تغییر لیست از هر دو طرف دیده می‌شود. DTO داده‌ای است که برای انتقال بین دو بخش برنامه شکل داده‌ایم. EF Core ابزار دسترسی برنامه به پایگاه داده و پیگیری تغییرات موجودیت‌هاست.",
        "اگر هر دو نسخه به یک لیست برسند، تغییر لیست از هر دو طرف دیده می‌شود.\n\nDTO داده‌ای است که برای انتقال بین دو بخش برنامه شکل داده‌ایم، **Value Object** مدلی است که هویتش دقیقاً همین داده‌هایش است (نه شناسهٔ پایگاه داده)، **Navigation Property** ویژگی اتصال بین دو جدول در **EF Core** (ابزار دسترسی برنامه به پایگاه داده) است و کلیدواژهٔ **`sealed`** یعنی کلاس دیگری نمی‌تواند از این کلاس/رکورد ارث ببرد (جزئیات در فصل ۶).",
        "CSJ02.S1.JargonGlosses",
    )

    # CRITICAL 1: CSJ02 Set4.Q2 false premise fix
    q31 = sa[3][1]
    q31["Code"] = (
        "public override bool Equals(object? o) => o is TenantTicketKey k && OrgId == k.OrgId && Number == k.Number;\n"
        "public override int GetHashCode() => base.GetHashCode();"
    )

    # CRITICAL 2: CSJ02 IV Extra#1 wrong CS0239 -> CS0111 and virtual Equals / sealed record for CS8872
    extra1 = csj02["JobReady"]["AdditionalInterviews"][0]
    extra1["ModelAnswer"] = (
        "record اعضای خود را با مقایسه‌گر پیش‌فرض هر نوع مقایسه می‌کند. دو نمونهٔ جداگانهٔ List<string> همان متن را دارند اما با برابری پیش‌فرض همان شیء محسوب نمی‌شوند. SequenceEqual برابری ترتیب و عناصر را بررسی می‌کند. اگر خود `record` باید برابری محتوایی داشته باشد، توجه کن در `record` نمی‌توان `Equals(object?)` را override کرد (خود کامپایلر آن را می‌سازد و تعریف دوباره‌اش خطای **`CS0111`** می‌دهد)؛ بنابراین باید یا خود رکورد را `sealed record` کنی و `public bool Equals(TicketBatch? other)` بنویسی، یا روی رکورد غیر-`sealed` نسخهٔ تایپ‌شدهٔ **`public virtual bool Equals(TicketBatch? other)`** (بدون `virtual` خطای **`CS8872`** می‌گیری) را همراه با `SequenceEqual` و `public override int GetHashCode()` با هم تعریف و یک کپی پایدار از اعضا نگه داری. `record class` نوع مرجعی روی Heap است و `readonly record struct` نوع مقداری تغییرناپذیر."
    )
    extra1["Rubric"][1]["Criterion"] = (
        "تعریف `public virtual bool Equals(TicketBatch? other)` (یا `sealed` کردن record تا `CS8872` رخ ندهد؛ نکته: `Equals(object?)` با `CS0111` رد می‌شود) همراه `SequenceEqual` و `override int GetHashCode()`"
    )


def _patch_csj03(csj03: dict, sa: list) -> None:
    s0 = csj03["Sessions"][0]
    s0["Text"] = must_replace(
        s0["Text"],
        "// فقط درون حلقه یا تعداد قطعات نامشخص/زیاد:\nvar sb = new StringBuilder(capacity: 256);",
        "// فقط درون حلقه یا تعداد قطعات نامشخص/زیاد (capacity: 256 آرگومان نام‌دار برای تعیین ظرفیت اولیه است):\nvar sb = new StringBuilder(capacity: 256);",
        "CSJ03.S1.NamedArgGloss",
    )
    s1 = csj03["Sessions"][1]
    s1["Text"] = must_replace(
        s1["Text"],
        "در لایهٔ مرز سیستم (کنترلرهای JSON، Deserializer یا **Reflection** یعنی خواندن ساختار نوع‌ها در زمان اجرا — فصل ۱۵)،",
        "در لایهٔ مرز سیستم (ورودی‌های **JSON** یعنی قالب متنی استاندارد تبادل داده، **Deserializer** یعنی تبدیل‌کنندهٔ متن به شیء `#C`، یا **Reflection** یعنی خواندن ساختار نوع‌ها در زمان اجرا — فصل ۱۵)،",
        "CSJ03.S2.JsonGloss",
    )

    q31 = sa[3][1]
    q31["AcceptedAnswers"] = _add_unique(
        q31.get("AcceptedAnswers", []),
        [
            "if (string.Equals(\"urgent\", ticket.Tag, StringComparison.OrdinalIgnoreCase))",
            "string.Equals(\"urgent\", ticket.Tag, StringComparison.OrdinalIgnoreCase)",
            "\"urgent\".Equals(ticket.Tag, StringComparison.OrdinalIgnoreCase)",
            "if (\"urgent\".Equals(ticket.Tag, StringComparison.OrdinalIgnoreCase))",
        ],
    )


def _patch_csj04(csj04: dict, sa: list) -> None:
    s1 = csj04["Sessions"][1]
    s1["Text"] = must_replace(
        s1["Text"],
        "در کانتینر Docker لینوکس ساعت پیش‌فرض UTC است",
        "در کانتینر **Docker** (محیط بسته‌بندی و اجرای سرور روی لینوکس) ساعت پیش‌فرض UTC است",
        "CSJ04.S2.DockerGloss",
    )
    s1["Text"] = must_replace(
        s1["Text"],
        "پشتیبانی‌شده با ICU در ویندوز/لینوکس از .NET 6+",
        "پشتیبانی‌شده با پایگاه‌دادهٔ استاندارد فرهنگ‌ها و مناطق زمانی **ICU** در ویندوز/لینوکس از .NET 6+",
        "CSJ04.S2.IcuGloss",
    )
    s1["Text"] = must_replace(
        s1["Text"],
        "نوع پایهٔ قابل‌جایگزینی **`TimeProvider`** (مثل `TimeProvider.System` در اجرا و `FakeTimeProvider` در تست) را به‌عنوان ورودی به سازنده پاس بده",
        "نوع پایهٔ قابل‌جایگزینی **`TimeProvider`** (مثل `TimeProvider.System` در اجرا و `FakeTimeProvider` از بستهٔ NuGet رسمی `Microsoft.Extensions.TimeProvider.Testing` در تست) را به‌عنوان ورودی به سازنده پاس بده",
        "CSJ04.S2.FakeTimeProviderPkg",
    )
    s1["Text"] = must_replace(
        s1["Text"],
        "Console.WriteLine($\"UTC Target={utcTarget:O}\");",
        "Console.WriteLine($\"UTC Target={utcTarget:O}\"); // قالب :O استاندارد متنی ISO 8601 با دقت کامل است",
        "CSJ04.S2.FormatOGloss",
    )
    sa[1][1]["AcceptedAnswers"] = _add_unique(
        sa[1][1].get("AcceptedAnswers", []),
        [
            "decimal.Parse(\"12.50\", CultureInfo.InvariantCulture);",
            "decimal.Parse(\"12.50\", NumberStyles.Number, CultureInfo.InvariantCulture);",
        ],
    )


def _patch_csj05(csj05: dict, sa: list) -> None:
    s0 = csj05["Sessions"][0]
    s0["Text"] = must_replace(
        s0["Text"],
        "public static class ContractConfig",
        "public static class ContractConfig // static class یعنی نمی‌توان از آن new گرفت و همهٔ اعضایش static هستند",
        "CSJ05.S1.StaticClassGloss",
    )
    sa[0][0]["Feedback"] = must_replace(
        sa[0][0]["Feedback"],
        "و فقط در انواع غیرابتدایی نیز قابل تعریف است.",
        "و برخلاف `const`، در انواع غیرابتدایی نیز قابل تعریف است.",
        "CSJ05.Set1Q1.ContradictionFix",
    )
    sa[4][1]["AcceptedAnswers"] = _add_unique(
        sa[4][1].get("AcceptedAnswers", []),
        [
            "required public string TenantCode { get; init; }",
            "required public string TenantCode { get; init; };",
        ],
    )


def _patch_csj06(csj06: dict) -> None:
    s0 = csj06["Sessions"][0]
    s0["Text"] = must_replace(
        s0["Text"],
        "public abstract class TicketHandlerBase(TimeProvider clock)\n{\n    protected readonly TimeProvider Clock = clock;\n    public virtual string FormatStamp() => Clock.GetUtcNow().ToString(\"O\");\n}",
        "public abstract class TicketHandlerBase(TimeProvider clock)\n{\n    protected readonly TimeProvider Clock = clock;\n    public virtual string FormatStamp() => Clock.GetUtcNow().ToString(\"O\");\n}\n// اگر سازندهٔ پایه پارامتر بگیرد، کلاس فرزند با : base(...) آرگومان آن را به پایه می‌فرستد:\npublic sealed class SlaTicketHandler(TimeProvider clock) : TicketHandlerBase(clock)\n{\n    public string Stamp => base.FormatStamp();\n}",
        "CSJ06.S1.BaseChaining",
    )

    s1 = csj06["Sessions"][1]
    s1["Text"] = must_replace(
        s1["Text"],
        "1. فیلدهای اولیهٔ فرزند با مقادیر پیش‌فرض (صفر یا `null`) آماده می‌شوند.\n2. **ابتدا Constructor کلاس پایه اجرا می‌گردد** — قبل از آنکه بدنهٔ سازندهٔ فرزند فرصت مقداردهی داشته باشد!",
        "1. فیلدهای فرزند ابتدا صفر/`null` می‌شوند و اگر مقداردهندهٔ inline روی تعریف فیلد نوشته باشی قبل از سازندهٔ پایه پر می‌شوند، **اما بدنهٔ سازندهٔ فرزند هنوز اجرا نشده است**.\n2. **ابتدا بدنهٔ Constructor کلاس پایه اجرا می‌گردد**؛ بنابراین هر فیلدی که در بدنهٔ سازندهٔ فرزند مقدار می‌گیرد هنوز `null` است!",
        "CSJ06.S2.Ca2214Order",
    )

    s2 = csj06["Sessions"][2]
    s2["Text"] = must_replace(
        s2["Text"],
        "### تفاوت ۶ سطح دسترسی در طراحی ماژولار .NET (از بسته تا باز)\n\n| سطح دسترسی | دامنهٔ دقیق مجاز | نکتهٔ کلیدی |\n| --- | --- | --- |",
        "### تفاوت ۷ سطح دسترسی در طراحی ماژولار .NET (از بسته تا باز)\n\n| سطح دسترسی | دامنهٔ دقیق مجاز | نکتهٔ کلیدی |\n| --- | --- | --- |\n| `public` | تمام پروژه‌ها و اسمبلی‌های مصرف‌کننده | قرارداد بیرونیِ ماژول یا پکیج |",
        "CSJ06.S3.AccessModifiers7",
    )


def _patch_csj07(csj07: dict) -> None:
    s0 = csj07["Sessions"][0]
    s0["Text"] = must_replace(
        s0["Text"],
        "برای اجرای مثال Keyed Services در پروژهٔ کنسول، این سطر را در یک ItemGroup در فایل پروژه قرار بده تا کتابخانهٔ DI در دسترس باشد. `<FrameworkReference Include=\"Microsoft.AspNetCore.App\" />`. Container .NET همین ساختن و کنار هم گذاشتن وابستگی‌ها را طبق ثبت‌ها انجام می‌دهد.",
        "توجه برای اجرای مثال اول فصل و کدهای این بخش در پروژهٔ کنسول خالی (`dotnet new console`): پکیج DI به‌صورت پیش‌فرض در کنسول نیست؛ پس یا بستهٔ `dotnet add package Microsoft.Extensions.DependencyInjection` را اضافه کن یا سطر `<FrameworkReference Include=\"Microsoft.AspNetCore.App\" />` را درون `<ItemGroup>` فایل `.csproj` بگذار. همچنین `await using` (و `using var`) تضمین می‌کند در پایان متد منابع Container خودکار آزاد شوند (فصل ۱۴ و ۲۱).",
        "CSJ07.S1.ConsoleDiSetupAndAwaitUsing",
    )
    s0["Text"] = must_replace(
        s0["Text"],
        "// ثبت در DI:\n// builder.Services.AddKeyedScoped<INotificationChannel, EmailChannel>(\"email\");\n// یا AddKeyedSingleton / AddKeyedTransient بسته به عمر کانال\nConsole.WriteLine(\"Registered Keyed Strategy cleanly\");",
        "// اجرای واقعی سرویسِ ثبت‌شده با Keyed DI:\nusing Microsoft.Extensions.DependencyInjection;\nvar sc = new ServiceCollection();\nsc.AddKeyedScoped<INotificationChannel, EmailChannel>(\"email\");\nawait using var sp = sc.BuildServiceProvider();\nvar emailCh = sp.GetRequiredKeyedService<INotificationChannel>(\"email\");\nawait emailCh.SendAsync(42, \"SLA Warning\", CancellationToken.None);\nConsole.WriteLine($\"Dispatched={emailCh.GetType().Name}\");",
        "CSJ07.S1.RunnableKeyedService",
    )
    s0["Text"] = must_replace(
        s0["Text"],
        "public Task SendAsync(int ticketId, string text, CancellationToken ct) => Task.CompletedTask;",
        "public Task SendAsync(int ticketId, string text, CancellationToken ct) { Console.WriteLine($\"Email#{ticketId}:{text}\"); return Task.CompletedTask; }",
        "CSJ07.S1.EmailOutput",
    )
    s0["Text"] = must_replace(
        s0["Text"],
        "```output\nRegistered Keyed Strategy cleanly\n```",
        "```output\nEmail#42:SLA Warning\nDispatched=EmailChannel\n```",
        "CSJ07.S1.RunnableOutput",
    )

    s1 = csj07["Sessions"][1]
    s1["Text"] = must_replace(
        s1["Text"],
        "لایهٔ دامنه نباید مستقیماً `new NpgsqlConnection()` یا کلاینت پیامک بسازد؛ باید به یک قرارداد (`INotificationSender`) تکیه کند و زیرساخت آن را پیاده نماید.\n\n```csharp\nConsole.WriteLine(\"ISP + DIP applied cleanly\");",
        "لایهٔ دامنه نباید مستقیماً `new NpgsqlConnection()` (درایور اتصال به PostgreSQL) یا کلاینت پیامک بسازد؛ باید به یک قرارداد (`INotificationSender`) تکیه کند و زیرساخت آن را پیاده نماید.\n\n```csharp\nvar fakeSender = new InMemoryNotificationSender();\nvar svc = new TicketEscalationService(fakeSender);\nawait svc.EscalateAsync(101, CancellationToken.None);\nConsole.WriteLine($\"Sent={fakeSender.LastMessage}\");\n\npublic sealed class InMemoryNotificationSender : INotificationSender\n{\n    public string LastMessage { get; private set; } = \"\";\n    public Task SendAsync(int ticketId, string message, CancellationToken ct) { LastMessage = $\"#{ticketId}:{message}\"; return Task.CompletedTask; }\n}",
        "CSJ07.S2.RunnableDip",
    )
    s1["Text"] = must_replace(
        s1["Text"],
        "```output\nISP + DIP applied cleanly\n```",
        "```output\nSent=#101:فوری\n```",
        "CSJ07.S2.RunnableDipOut",
    )

    s2 = csj07["Sessions"][2]
    s2["Text"] = must_replace(
        s2["Text"],
        "تست‌پذیریِ کوئری با دیتابیس واقعی یا SQLite/Testcontainers قابل اعتمادتر از Mock کردن یک Repository مصنوعی است.",
        "تست‌پذیریِ کوئری با دیتابیس واقعی یا SQLite/`Testcontainers` (اجرای دیتابیس واقعی درون Docker برای تست) قابل اعتمادتر از **Mock کردن** (ساخت شیء بدلی در حافظه برای تقلید رفتار وابستگی) یک Repository مصنوعی است.",
        "CSJ07.S3.TestcontainersMockGloss",
    )

    extra2 = csj07["JobReady"]["AdditionalInterviews"][1]
    extra2["Rubric"][1]["RedFlagHint"] = must_replace(
        extra2["Rubric"][1]["RedFlagHint"],
        "مادی‌سازی کامل موجودیت‌ها",
        "بارگذاری کامل موجودیت‌ها در حافظه (Materialization)",
        "CSJ07.Extra2.MaterializationFix",
    )
    extra2["Rubric"][2]["Criterion"] = must_replace(
        extra2["Rubric"][2]["Criterion"],
        "خروجی مادی‌شده",
        "خروجی DTO آماده",
        "CSJ07.Extra2.CriterionFix",
    )

    extra3 = csj07["JobReady"]["AdditionalInterviews"][2]
    extra3["ModelAnswer"] = must_replace(
        extra3["ModelAnswer"],
        "این نمونه در پروژهٔ ASP.NET Core یا پروژه‌ای با بستهٔ `Microsoft.Extensions.DependencyInjection` قابل اجراست.",
        "عبارت `using var` در انتهای بلوک خودکار منبع را آزاد می‌کند. این نمونه در پروژهٔ ASP.NET Core یا پروژه‌ای با بستهٔ `Microsoft.Extensions.DependencyInjection` قابل اجراست.",
        "CSJ07.Extra3.UsingVarGloss",
    )


def _patch_csj08(csj08: dict, sa: list) -> None:
    s0 = csj08["Sessions"][0]
    s0["Text"] = must_replace(
        s0["Text"],
        "**تلهٔ پنهان:** اگر `in` را روی یک `struct` تغییرپذیر بگذاری، کامپایلر برای پیشگیری از دستکاری مخفی مجبور می‌شود یک **کپی دفاعی (Defensive Copy)** بسازد و کل مزیت کارایی از بین می‌رود! پس `in` را فقط همراه با `readonly struct` بنویس.",
        "**یادآوری از `CSJ01`:** همان‌طور که در فصل ۱ دیدیم، `in` بدون `readonly struct` باعث کپی دفاعی (Defensive Copy) می‌شود؛ از **C# 12+** اصلاحگر **`ref readonly`** قصد ارجاع خواندنیِ بدون دریافت مقدار موقت رهاشده را صریح‌تر بیان می‌کند.",
        "CSJ08.S1.TrimDup",
    )
    s0["Text"] = must_replace(
        s0["Text"],
        "| **`dynamic`** | زمان اجرا (`DLR`) | چک در اجرا؛ در نبود فیلد `RuntimeBinderException` می‌دهد! | در API مدرن اصلاً استفاده نکن |",
        "| **`dynamic`** | زمان اجرا (`DLR` یا موتور پویا) | چک در اجرا؛ در نبود فیلد `RuntimeBinderException` می‌دهد! | در API مدرن اصلاً استفاده نکن |",
        "CSJ08.S1.DlrGloss",
    )
    s0["Text"] = must_replace(
        s0["Text"],
        "دریافت `dynamic payload` در Endpoint سه مشکل فوری می‌آورد: از دست رفتن مستندات خودکار **Swagger Schema**، شکست اعتبارسنجی ورودی (**`DataAnnotations` / `ModelState`**) و خطر **`RuntimeBinderException`** یا **`NullReferenceException`** روی تایپوی نام فیلد!",
        "دریافت `dynamic payload` در Endpoint وب سه مشکل فوری می‌آورد: از دست رفتن مستندات خودکار API (**Swagger / OpenAPI**)، شکست اعتبارسنجی ورودی (**`DataAnnotations` / `ModelState`** یعنی مدل بررسی درستی فیلدها) و خطر **`RuntimeBinderException`** یا **`NullReferenceException`** روی تایپوی نام فیلد!",
        "CSJ08.S1.SwaggerModelStateGloss",
    )

    s1 = csj08["Sessions"][1]
    s1["Text"] = must_replace(
        s1["Text"],
        "- **`List Pattern` و `Slice` (`..`):** تطبیق ساختار آرایه یا لیست (مثل `tokens is [\"TICKET\", var id, ..]`) برای پارس سریع دستورهای متنی.\n\n### قواعد ساختار و اولویت `Extension Methods`",
        "- **`List Pattern` و `Slice` (`..`):** تطبیق ساختار آرایه یا لیست (مثل `tokens is [\"TICKET\", var id, ..]`) برای پارس سریع دستورهای متنی.\n- **ترکیبگرها (`and`، `or`، `not`) و نگهبان `when`:** ترکیب چند شرط خوانا (مثل `Priority: >= 3 and <= 5`) و استفاده از شرط تکمیلی `when` کنار الگو یا تطبیق چندتایی با تاپل `(a, b) switch { ... }`.\n- **ارسال متغیر بدون آرایه‌سازی (`params ReadOnlySpan<T>` در C# 13+):** می‌توانی پیش از `ReadOnlySpan<T>` کلیدواژهٔ `params` بگذاری تا `Tag(\"a\", \"b\")` بدون ساخت آرایه روی Heap کار کند.\n\n### قواعد کلاسیک + ویژگی مدرن `extension(...)` در C# 14 (.NET 10)\n\nدر **C# 14 (.NET 10)** افزون بر شکل کلاسیک (`this string? raw`)، می‌توانی با بلوک جدید **`extension(string? raw)`** حتی **Extension Property** (مثل `raw.HasValue`) و اعضای ایستا را تمیزتر درون یک کلاس `static` تعریف کنی (مثال زنده پایین).",
        "CSJ08.S2.CSharp14ExtensionAndPatterns",
    )
    s1["Text"] = must_replace(
        s1["Text"],
        "Console.WriteLine(\"vip-urgent\".NormalizeSlug());\n\nstatic class SlugExtensions\n{\n    public static string NormalizeSlug(this string? raw) =>\n        string.IsNullOrWhiteSpace(raw) ? \"empty\" : raw.Trim().ToUpperInvariant();\n}\n```\n\n```output\nVIP-URGENT\n```",
        "Console.WriteLine(\"vip-urgent\".NormalizeSlug());\nConsole.WriteLine(((string?)null).NormalizeSlug()); // متد static الحاقی روی null هم کرش نمی‌کند!\nConsole.WriteLine($\"HasVal={\"hi\".HasText} | Empty={((string?)null).HasText}\");\n\nstatic class SlugExtensions\n{\n    public static string NormalizeSlug(this string? raw) =>\n        string.IsNullOrWhiteSpace(raw) ? \"empty\" : raw.Trim().ToUpperInvariant();\n\n    // C# 14 (.NET 10): تعریف Extension Property بدون نیاز به کپسوله‌سازی دستی\n    extension(string? text)\n    {\n        public bool HasText => !string.IsNullOrWhiteSpace(text);\n    }\n}\n```\n\n```output\nVIP-URGENT\nempty\nHasVal=True | Empty=False\n```",
        "CSJ08.S2.RunnableNullAndCSharp14",
    )

    sa[0][0]["Prompt"] = (
        "چه اتفاقی می‌افتد اگر پارامتر `in MyBigStruct value` را تعریف کنیم ولی `MyBigStruct` کلیدواژهٔ `readonly` نداشته باشد و درون متد یک متد غیر-`readonly` (یا پراپرتی محاسباتی بدون `readonly`) آن را صدا بزنیم؟"
    )
    sa[0][1]["AcceptedAnswers"] = _add_unique(sa[0][1].get("AcceptedAnswers", []), ["in", "ref readonly"])


def _patch_csj09(csj09: dict) -> None:
    s0 = csj09["Sessions"][0]
    s0["Text"] = must_replace(
        s0["Text"],
        "### بسته‌بندی استثنا (`InnerException`) و سه قاعدهٔ بازپرتاب",
        "### پایهٔ `try/catch/finally`، ترتیب `catch`ها و استثناهای استاندارد\n\nبلوک `try` کد حساس را اجرا می‌کند. اگر بیش از یک `catch` بنویسی، همیشه نوع **خاص‌تر** را بالاتر بگذار (مثلاً `FormatException` یا `KeyNotFoundException` پیش از `Exception` عمومی، وگرنه کامپایلر خطای ترتیب `CS0160` می‌دهد). بلوک **`finally`** چه خطا بیفتد و چه موفق شود، همیشه اجرا می‌شود تا منابع را ببندد.\n\nاستثناهای استاندارد `.NET` مانند `ArgumentException` (ورودی نامعتبر)، `InvalidOperationException` (وضعیت غیرمجاز شیء) و `KeyNotFoundException`، و ساخت استثنای سفارشی به‌سادگی `public sealed class TicketSaveException(string msg, Exception inner) : Exception(msg, inner);` تعریف می‌شوند.\n\n```csharp\ntry\n{\n    _ = int.Parse(\"abc\");\n}\ncatch (FormatException ex)\n{\n    Console.WriteLine($\"Specific={ex.GetType().Name}\");\n}\ncatch (Exception)\n{\n    Console.WriteLine(\"GeneralFallback\");\n}\nfinally\n{\n    Console.WriteLine(\"CleanupRan\");\n}\n```\n\n```output\nSpecific=FormatException\nCleanupRan\n```\n\n### بسته‌بندی استثنا (`InnerException`) و سه قاعدهٔ بازپرتاب",
        "CSJ09.S1.TryCatchFinallyPrimer",
    )

    s1 = csj09["Sessions"][1]
    s1["Text"] = must_replace(
        s1["Text"],
        "public static Result<T> Fail(AppError err) => new(default, err);",
        "public static Result<T> Fail(AppError err) => new(default, err); // default مقدار پیش‌فرض نوع T است (صفر یا null؛ ژنریک <T> در فصل ۱۰)",
        "CSJ09.S2.DefaultGloss",
    )

    extra1 = csj09["JobReady"]["AdditionalInterviews"][0]
    extra1["ModelAnswer"] = must_replace(
        extra1["ModelAnswer"],
        "ساخت و پرتاب `Exception` شامل جمع‌آوری کل Call Stack (`StackTrace`)",
        "(در نمونه کد بالا، `_repo.Find(id) is { } t` الگویی است که اگر خروجی `null` نبود آن را درون `t` می‌ریزد.) ساخت و پرتاب `Exception` شامل جمع‌آوری کل Call Stack (`StackTrace`)",
        "CSJ09.Extra1.IsBraceGloss",
    )


def _patch_csj10(csj10: dict) -> None:
    csj10["Example"] = must_replace(
        csj10["Example"],
        "Action<object> logObj = o => Console.WriteLine(o);",
        "// Action<T> متد بدون خروجی و o => ... یک تابع بی‌نام (لامبدا؛ جزئیات کامل در فصل ۱۱) است:\nAction<object> logObj = o => Console.WriteLine(o);",
        "CSJ10.Example.ActionComment",
    )
    s0 = csj10["Sessions"][0]
    s0["Text"] = must_replace(
        s0["Text"],
        "| `where T : ISomeInterface` | پیاده‌کنندهٔ یک قرارداد مشخص |",
        "| `where T : BaseClass` | نوع `T` خودش یا فرزندِ یک کلاس پایهٔ مشخص باشد |\n| `where T : ISomeInterface` | پیاده‌کنندهٔ یک قرارداد مشخص |\n| `where T : allows ref struct` (C# 13+) | اجازه می‌دهد `Span<T>` و انواع `ref struct` (فصل ۲۴) نیز به‌عنوان `T` پاس داده شوند |",
        "CSJ10.S1.MoreConstraints",
    )


def _patch_csj11(csj11: dict, sa: list) -> None:
    # Make Main Example beginner-clean (Func/Action/lambda); keep ConcurrentDictionary in S2
    csj11["Example"] = (
        "Func<string, int, string> formatTag = static (prefix, id) => $\"{prefix}-{id}\";\n"
        "Action<string> emit = msg => Console.WriteLine($\"Code={msg}\");\n"
        "emit(formatTag(\"ACME\", 7));"
    )
    csj11["ExampleOutput"] = "Code=ACME-7"

    s0 = csj11["Sessions"][0]
    s0["Text"] = must_replace(
        s0["Text"],
        "`Delegate` نوعی است که می‌تواند آدرس یا مرجع یک متد با امضای مشخص را درون متغیر نگه دارد و بعداً اجرا کند. به‌جای تعریف دستی `delegate` جدید در اکثر کدهای .NET از دو نوع آماده استفاده می‌کنیم:",
        "`Delegate` نوعی است که می‌تواند مرجع یک متد با امضای مشخص را درون متغیر نگه دارد و بعداً اجرا کند (برای تعریف قرارداد اختصاصی می‌توانی بنویسی `public delegate void TicketAlert(int id);`، اما در اکثر کدهای .NET به‌جای ساخت delegate جدید از دو نوع آماده استفاده می‌کنیم):",
        "CSJ11.S1.CustomDelegateSyntax",
    )

    s1 = csj11["Sessions"][1]
    s1["Text"] = must_replace(
        s1["Text"],
        "2. **قطع شدن `MulticastDelegate` وسط زنجیره:** وقتی روی رویداد چند مشترک ثبت شده و مشترک دوم Exception پرتاب کند، بقیهٔ مشترک‌ها اصلاً صدا زده نمی‌شوند (و اگر از `Multicast` با `Func<T>` خروجی بگیری، تنها نتیجهٔ **آخرین** مشترک برمی‌گردد!). برای اجرای مستقل همهٔ مشترک‌ها یا گرفتن تک‌تک خروجی‌ها باید روی `GetInvocationList()` حلقه بزنی و `try/catch` بگذاری.",
        "2. **قطع شدن `MulticastDelegate` وسط زنجیره:** وقتی روی رویداد چند مشترک ثبت شده و مشترک دوم Exception پرتاب کند، بقیهٔ مشترک‌ها اصلاً صدا زده نمی‌شوند (و اگر از `Multicast` با `Func<T>` خروجی بگیری، تنها نتیجهٔ **آخرین** مشترک برمی‌گردد!). برای اجرای مستقل همهٔ مشترک‌ها باید **اول مرجع رویداد را در متغیر محلی ذخیره (Snapshot)** کنی تا وسط حلقه دچار Race Condition نشوی و سپس روی `snapshot.GetInvocationList()` با `try/catch` حلقه بزنی (در **.NET 9+** متد جدید `Delegate.EnumerateInvocationList` همین پیمایش را بدون تخصیص آرایه انجام می‌دهد).",
        "CSJ11.S2.SnapshotAndNet9",
    )
    s1["Text"] = must_replace(
        s1["Text"],
        "راه‌حل: **`static lambda`** همراه با پاس‌دادن State از طریق `TArg`.",
        "راه‌حل: **`static lambda`** همراه با پاس‌دادن State از طریق `TArg`. (نکته: `EventHandler<int>` قرارداد آماده با دو ورودی `(object? sender, int e)` است؛ علامت `_` یعنی پارامتر `sender` را نادیده می‌گیریم و `this` یعنی همین شیءِ فعلی را به‌عنوان فرستنده می‌فرستیم).",
        "CSJ11.S2.EventHandlerThisDiscardGloss",
    )
    s1["Text"] = must_replace(
        s1["Text"],
        "    public void RaiseSafely(int id)\n    {\n        if (Escalated is null) return;\n        foreach (EventHandler<int> handler in Escalated.GetInvocationList())\n        {\n            try { handler(this, id); }",
        "    public void RaiseSafely(int id)\n    {\n        if (Escalated is not { } snapshot) return; // کپی اتمیک مرجع پیش از پیمایش\n        foreach (EventHandler<int> handler in snapshot.GetInvocationList())\n        {\n            try { handler(this, id); }",
        "CSJ11.S2.RaiseSafelySnapshot",
    )

    sa[2][1]["AcceptedAnswers"] = _add_unique(
        sa[2][1].get("AcceptedAnswers", []),
        [
            "for (int i = 0; i < 3; i++) { int copy = i; printers.Add(() => copy); }",
            "for (int i = 0; i < 3; i++)\n{\n    int copy = i;\n    printers.Add(() => copy);\n}",
            "for (int i = 0; i < 3; i++)\n{\n  int copy = i;\n  printers.Add(() => copy);\n}",
        ],
    )
    sa[3][1]["Code"] = (
        "if (TicketClosed is { } snapshot)\n"
        "    foreach (Action<int> handler in snapshot.___())\n"
        "        try { handler(id); } catch (Exception ex) { Log(ex); }"
    )


def _patch_csj12(csj12: dict, sa: list) -> None:
    s0 = csj12["Sessions"][0]
    s0["Text"] = must_replace(
        s0["Text"],
        "var tickets = new[] { (Id: 1, Title: \"Login\"), (Id: 2, Title: \"Pay\") };",
        "// (Id: 1, Title: \"Login\") یک ValueTuple نام‌دار برای بسته‌بندی موقت چند فیلد بدون ساخت class است:\nvar tickets = new[] { (Id: 1, Title: \"Login\"), (Id: 2, Title: \"Pay\") };",
        "CSJ12.S1.ValueTupleGloss",
    )

    s1 = csj12["Sessions"][1]
    s1["Text"] = must_replace(
        s1["Text"],
        "یادت باشد از `FrozenDictionary` برای کشی که مدام آیتم جدید واردش می‌شود استفاده نکن؛ چون با هر تغییر کل جدول باید از نو ساخته شود!",
        "یادت باشد از `FrozenDictionary` برای کشی که مدام آیتم جدید واردش می‌شود استفاده نکن؛ چون با هر تغییر کل جدول باید از نو ساخته شود! همچنین هنگام تبدیل با `dict.ToFrozenDictionary(...)` **حتماً `StringComparer` منبع را دوباره پاس بده**؛ فراخوانی بدون آرگومانِ `.ToFrozenDictionary()` به‌جای ارث‌بردن، Comparer دیکشنری مبدا را بی‌صدا حذف می‌کند!",
        "CSJ12.S2.FrozenComparerTrap",
    )

    sa[2][1]["Prompt"] = (
        "ساخت لیست زیر برای نگاشت لیست `tickets` را طوری اصلاح کن که با دانستن تعداد اولیه از آرایه‌سازی‌های مکرر وسط کار جلوگیری شود."
    )


def _patch_round2_p0_p2(by_id: dict[str, dict], assess: dict[str, list]) -> None:
    # 1) CSJ00: zero-beginner clarity fixes (Title, Offset, static local func, new/<T>/{[101]=...}, distractor, ModelAnswer)
    csj00 = by_id["CSJ00"]
    s00 = csj00["Sessions"][0]
    s00["Title"] = "اولین برنامهٔ C#، انواع پایه، عملگرها و شرط"
    s00["Text"] = must_replace(
        s00["Text"],
        "- **`DateTimeOffset`:** نوع ثبت زمان با آفست دقیق؛ برای زمان لحظه‌ای سرور از `DateTimeOffset.UtcNow` (زمان جهانی UTC مستقل از ساعت محلی سرور یا سرور دیگر) استفاده کن.",
        "- **`DateTimeOffset`:** نوع ثبت زمان با **آفست (Offset: اختلاف ساعتی با زمان مرجع جهانی مثل `+03:30`)** دقیق؛ برای زمان لحظه‌ای سرور از `DateTimeOffset.UtcNow` (زمان جهانی UTC مستقل از ساعت محلی سرور یا سرور دیگر) استفاده کن.",
        "CSJ00.S0.OffsetGloss",
    )

    s01 = csj00["Sessions"][1]
    s01["Text"] = must_replace(
        s01["Text"],
        "کلیدواژهٔ `static` در متدهای سادهٔ `Program.cs` اجازه می‌دهد متد را بی‌نیاز از ساخت شیء مستقیم صدا بزنی. متد `int.TryParse(raw, out var id)` موفقیت تبدیل را به شکل `bool` برمی‌گرداند و عدد تبدیل‌شده را از راه پارامتر خروجی `out` به تو تحویل می‌دهد.",
        "متدهای محلیِ داخل `Program.cs` به‌خودی‌خود بی‌نیاز از ساخت شیء صدا زده می‌شوند؛ اما گذاشتن `static` جلوی قاپیدن تصادفی متغیرهای بیرونی را می‌گیرد (کاربرد `static` در کلاس‌ها را در جلسهٔ ۴ می‌بینی). متد `int.TryParse(raw, out var id)` موفقیت تبدیل را به شکل `bool` برمی‌گرداند و عدد تبدیل‌شده را از راه پارامتر خروجی `out` به تو تحویل می‌دهد.",
        "CSJ00.S1.StaticLocalFuncAccuracy",
    )
    s01["Text"] = must_replace(
        s01["Text"],
        "آرایه چند مقدار هم‌نوع را با طول ثابت نگه می‌دارد و اولین خانه اندیس `0` دارد (`ids.Length` طول آن است). `List<T>` فهرستی با طول پویا است که با `.Add(...)` رشد می‌کند و در C# 12+ می‌توانی با شکل سادهٔ `[\"a\", \"b\"]` هم مقدارش بدهی (شمارش اعضایش `.Count` است).",
        "آرایه چند مقدار هم‌نوع را با طول ثابت نگه می‌دارد و اولین خانه اندیس `0` دارد (`ids.Length` طول آن است). `List<T>` فهرستی با طول پویا است که با `.Add(...)` رشد می‌کند و در C# 12+ می‌توانی با شکل سادهٔ `[\"a\", \"b\"]` هم مقدارش بدهی (شمارش اعضایش `.Count` است).\n\nعبارت `new List<int> { ... }` نمونهٔ تازه‌ای در حافظه می‌سازد و علامت `<int>` (به جای `<T>`) نوعِ داده‌های درون آن مجموعه را مشخص می‌کند؛ مفهوم `new` و کلاس‌ها را در جلسهٔ ۴ عمیق می‌بینیم.",
        "CSJ00.S1.NewAndGenericGloss",
    )

    s02 = csj00["Sessions"][2]
    s02["Text"] = must_replace(
        s02["Text"],
        "خواندن مستقیم با `map[999]` برای کلید غایب برنامه را با خطا (**Exception**: خطای زمان اجرا که جریان عادی را متوقف می‌کند) یعنی `KeyNotFoundException` متوقف می‌نماید؛ راه‌حل همیشه `TryGetValue` است.",
        "عبارت `new Dictionary<int, string> { [101] = \"باز\" }` هنگام ساخت جدول، کلید `101` را مستقیم به مقدار «باز» وصل می‌کند.\n\nخواندن مستقیم با `map[999]` برای کلید غایب برنامه را با خطا (**Exception**: خطای زمان اجرا که جریان عادی را متوقف می‌کند) یعنی `KeyNotFoundException` متوقف می‌نماید؛ راه‌حل همیشه `TryGetValue` است.",
        "CSJ00.S2.DictInitializerGloss",
    )

    for act in csj00["Activities"]:
        if act["Id"] == "primer-class-stack-choice":
            act["Options"][3] = "مقدار داخل `{ Status = \"باز\" }` تنها زمانی ست می‌شود که فیلد `Status` به‌شکل `static` نوشته شده باشد"
            act["OptionHints"][3] = "عبارت `{ Status = \"باز\" }` یک Object Initializer است که روی ویژگیِ نمونه (غیر-`static`) کار می‌کند."

    csj00["JobReady"]["Interview"]["ModelAnswer"] = (
        "ابتدا خالی بودن آرایه را بررسی کن تا خواندن خانهٔ اول خطا ندهد. سپس بیشینه را با اولین عدد واقعی مقداردهی کن و در یک پیمایش، هر عدد بزرگ‌تر را جایگزین کن. صفر جواب معتبر است و با `null` یکی نیست. برای کمینه، عملگر `>` به `<` تبدیل می‌شود.\n\n"
        "```csharp\n"
        "Console.WriteLine(MaxOrMissing([-5, -2, -9]));\n"
        "Console.WriteLine(MaxOrMissing([])?.ToString() ?? \"empty\");\n"
        "Console.WriteLine(MaxOrMissing([0]));\n\n"
        "static int? MaxOrMissing(int[] numbers)\n"
        "{\n"
        "    if (numbers.Length == 0)\n"
        "    {\n"
        "        return null;\n"
        "    }\n\n"
        "    int max = numbers[0];\n"
        "    foreach (int number in numbers)\n"
        "    {\n"
        "        if (number > max)\n"
        "        {\n"
        "            max = number;\n"
        "        }\n"
        "    }\n\n"
        "    return max;\n"
        "}\n"
        "```\n\n"
        "خروجی به‌ترتیب `-2`، `empty` و `0` است. در نمونهٔ چاپ، `?.` فقط وقتی عددی پیدا شده باشد `ToString()` (تبدیل عدد به متن) را اجرا می‌کند و `??` برای نتیجهٔ `null` متن `empty` را نمایش می‌دهد."
    )

    # 2) CSJ07: fix KeyedScoped resolution outside scope (CreateAsyncScope + ValidateScopes) & gloss Task.CompletedTask
    csj07 = by_id["CSJ07"]
    s07 = csj07["Sessions"][0]
    s07["Text"] = must_replace(
        s07["Text"],
        "await using var sp = sc.BuildServiceProvider();\nvar emailCh = sp.GetRequiredKeyedService<INotificationChannel>(\"email\");",
        "await using var sp = sc.BuildServiceProvider(new ServiceProviderOptions { ValidateScopes = true, ValidateOnBuild = true });\nawait using var scope = sp.CreateAsyncScope(); // سرویس Scoped حتماً باید از داخل Scope حل شود\nvar emailCh = scope.ServiceProvider.GetRequiredKeyedService<INotificationChannel>(\"email\");",
        "CSJ07.S0.KeyedScopedInScope",
    )
    s07["Text"] = must_replace(
        s07["Text"],
        "public Task SendAsync(int ticketId, string text, CancellationToken ct) { Console.WriteLine($\"Email#{ticketId}:{text}\"); return Task.CompletedTask; }",
        "// Task.CompletedTask یک تسکِ ازپیش‌تکمیل‌شده برای پیاده‌سازی همگام قرارداد async برمی‌گرداند (جزئیات Task در فصل ۱۹)\n    public Task SendAsync(int ticketId, string text, CancellationToken ct) { Console.WriteLine($\"Email#{ticketId}:{text}\"); return Task.CompletedTask; }",
        "CSJ07.S0.TaskCompletedTaskGloss",
    )

    # 3) CSJ08: remove duplicate ref readonly + fix heading + align HasText + unify 4 extension rules cleanly
    csj08 = by_id["CSJ08"]
    csj08["Sessions"][0]["Text"] = must_replace(
        csj08["Sessions"][0]["Text"],
        "### مقایسهٔ `var`، `object` و `dynamic` و `ref readonly`\n\n| کلیدواژه",
        "### مقایسهٔ `var`، `object` و `dynamic`\n\n| کلیدواژه",
        "CSJ08.S0.DropRefReadonlyFromHeading",
    )
    csj08["Sessions"][0]["Text"] = must_replace(
        csj08["Sessions"][0]["Text"],
        "| **`dynamic`** | زمان اجرا (`DLR` یا موتور پویا) | چک در اجرا؛ در نبود فیلد `RuntimeBinderException` می‌دهد! | در API مدرن اصلاً استفاده نکن |\n\nدر C# 12+ اصلاحگر **`ref readonly`** در کنار `in` به متد کمک می‌کند اگر نیاز به ارجاع خواندنی دارد ولی نباید مقدار موقت رهاشده بسازد، قصد خود را دقیق‌تر بگوید.\n\n### چرا `dynamic` در کنترلر ASP.NET Core خطرناک است؟",
        "| **`dynamic`** | زمان اجرا (`DLR` یا موتور پویا) | چک در اجرا؛ در نبود فیلد `RuntimeBinderException` می‌دهد! | در API مدرن اصلاً استفاده نکن |\n\n### چرا `dynamic` در کنترلر ASP.NET Core خطرناک است؟",
        "CSJ08.S0.DropDuplicateRefReadonly",
    )
    csj08["Sessions"][1]["Text"] = must_replace(
        csj08["Sessions"][1]["Text"],
        "در **C# 14 (.NET 10)** افزون بر شکل کلاسیک (`this string? raw`)، می‌توانی با بلوک جدید **`extension(string? raw)`** حتی **Extension Property** (مثل `raw.HasValue`) و اعضای ایستا را تمیزتر درون یک کلاس `static` تعریف کنی (مثال زنده پایین).\n\nمتد الحاقی به تو اجازه می‌دهد متدی را به یک نوع آماده (مثل `string`) اضافه کنی؛ با گذاشتن کلمهٔ **`this`** پیش از اولین پارامتر، مثل `this string? raw`، آن متد روی هر رشته با `.NormalizeSlug()` قابل صدا زدن است، اما سه محدودیت دارد:\n\n- باید درون یک **کلاس `static` غیرژنریک در سطح بالا (Top-Level)** تعریف شود.\n- تنها به اعضای `public`/`internal` (هم‌اسمبلی) دست دارد و هرگز اعضای `private` را نمی‌بیند؛ چون در اصل همان Syntactic Sugar متد `static` است و قابلیت `override` شدن ندارد.\n\n\n1. متد افزونه یک متد `static` در کلاسی `static` است؛ پس حتی اگر روی مقدار **`null`** صدا زده شود بلافاصله کرش نمی‌کند مگر داخل بدنه مستقیم روی پارامتر اول عملیات انجام دهی!\n2. اگر روزی کلاس اصلی یک متد **`Instance`** هم‌نام و هم‌امضا اضافه کند، در نبرد اولویت همیشه متد خود **Instance** برنده است و Extension Method بدون هیچ خطایی کنار گذاشته می‌شود.",
        "در **C# 14 (.NET 10)** افزون بر شکل کلاسیک (`this string? raw`)، می‌توانی با بلوک جدید **`extension(string? raw)`** حتی **Extension Property** (مثل `raw.HasText`) و اعضای ایستا را تمیزتر درون یک کلاس `static` تعریف کنی (مثال زنده پایین).\n\nمتد الحاقی به تو اجازه می‌دهد متدی را به یک نوع آماده (مثل `string`) اضافه کنی (مثلاً `this string? raw` پیش از پارامتر اول تا روی رشته `.NormalizeSlug()` صدا بخورد)؛ اما ۴ محدودیت و قاعدهٔ کلیدی دارد:\n\n- باید درون یک **کلاس `static` غیرژنریک در سطح بالا (Top-Level)** تعریف شود.\n- تنها به اعضای `public`/`internal` (هم‌اسمبلی) دست دارد و اعضای `private` را نمی‌بیند؛ چون در اصل Syntactic Sugar متد `static` است و قابلیت `override` شدن ندارد.\n- چون پشت‌صحنه یک متد `static` است، صدا زدن آن روی مقدار **`null`** بلافاصله کرش نمی‌کند مگر داخل بدنه مستقیم روی پارامتر اول عملیات بزنی!\n- اگر کلاس اصلی روزی متد **`Instance`** هم‌نام و هم‌امضا اضافه کند، در نبرد اولویت همیشه متد خود **Instance** برنده است و متد الحاقی بی‌خطا کنار گذاشته می‌شود.",
        "CSJ08.S1.UnifyExtensionRules",
    )

    # 4) CSJ09: move orphan workshop paragraph from S1 to Act workshop + clarify AppError/ErrorKind
    csj09 = by_id["CSJ09"]
    csj09["Sessions"][1]["Text"] = must_replace(
        csj09["Sessions"][1]["Text"],
        "```output\nHandledError=Ticket.NotFound\n```\nمخزن نمونه عمداً حافظه‌ای است و خواندن یا نوشتن واقعی در شبکه ندارد. تمرکز کارگاه روی سه مسیر نتیجه و استثنا است.",
        "```output\nHandledError=Ticket.NotFound\n```",
        "CSJ09.S1.RemoveOrphanWorkshopNote",
    )
    for act in csj09["Activities"]:
        if act["Id"] == "workshop":
            act["Prompt"] = (
                "در پروژهٔ کنسول این کارگاه (با مخزن حافظه‌ای)، شناسهٔ ۱ ذخیره می‌شود، ۹۹ وجود ندارد و مخزن هنگام ذخیرهٔ شناسهٔ ۲ عمداً خطا می‌دهد. "
                "در فایل‌های کمکی کارگاه نوع `AppError(string Code, string Message, ErrorKind Kind)` با `ErrorKind.NotFound` آماده شده است؛ "
                "متد `CloseTicket` را طوری اصلاح کن که نبودن تیکت را به `Result<bool>.Fail(...)` شکست تبدیل کند و استثنای غیرمنتظره را پس از ثبت حفظ کند."
            )
            act["Hint"] = "نبود تیکت یک جریان عادی است (`Result<bool>.Fail(new(\"Ticket.NotFound\", \"تیکت پیدا نشد\", ErrorKind.NotFound))`)؛ و در بلوک `catch` خطاهای پیش‌بینی‌نشده را با `throw;` رها کن."

    # 5) CSJ12: fix dangling colon after GetAlternateLookup<ReadOnlySpan<char>>() with live runnable snippet
    csj12 = by_id["CSJ12"]
    csj12["Sessions"][0]["Text"] = must_replace(
        csj12["Sessions"][0]["Text"],
        "متد **`GetAlternateLookup<ReadOnlySpan<char>>()`** معرفی شده است:",
        "متد **`GetAlternateLookup<ReadOnlySpan<char>>()`** معرفی شده است (نمای `ReadOnlySpan<char>` پنجرهٔ متن بدون ساخت رشته روی Heap است — فصل ۲۴):\n\n```csharp\nvar codeMap = new Dictionary<string, int>(StringComparer.OrdinalIgnoreCase) { [\"VIP\"] = 1 };\nvar lookup = codeMap.GetAlternateLookup<ReadOnlySpan<char>>();\nConsole.WriteLine($\"AltHit={lookup[\"vip\".AsSpan()]}\");\n```\n\n```output\nAltHit=1\n```",
        "CSJ12.S0.GetAlternateLookupDemo",
    )


_apply_v4_p0_p2 = apply


def apply(course: dict, by_id: dict[str, dict], assess: dict[str, list]) -> None:
    _apply_v4_p0_p2(course, by_id, assess)
    _patch_round2_p0_p2(by_id, assess)
