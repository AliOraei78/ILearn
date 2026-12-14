"""Surgical zero-learner + senior-depth patches for Placement and CSJ00..CSJ11."""


def must_replace(text: str, old: str, new: str, label: str = "") -> str:
    if old not in text:
        raise AssertionError(f"Pattern not found for {label}: {old[:100]!r}")
    return text.replace(old, new, 1)


def replace_all(text: str, old: str, new: str, label: str = "") -> str:
    if old not in text:
        raise AssertionError(f"Pattern not found for {label}: {old[:100]!r}")
    return text.replace(old, new)


def apply(course: dict, by_id: dict[str, dict], assess: dict[str, list]) -> None:
    _patch_placement(course)
    _patch_csj00(by_id["CSJ00"])
    _patch_csj01(by_id["CSJ01"])
    _patch_csj02(by_id["CSJ02"], assess["CSJ02"])
    _patch_csj03(by_id["CSJ03"], assess["CSJ03"])
    _patch_csj04(by_id["CSJ04"], assess["CSJ04"])
    _patch_csj05(by_id["CSJ05"], assess["CSJ05"])
    _patch_csj06(by_id["CSJ06"], assess["CSJ06"])
    _patch_csj07(by_id["CSJ07"])
    _patch_csj08(by_id["CSJ08"])
    _patch_csj09(by_id["CSJ09"])
    _patch_csj10(by_id["CSJ10"])
    _patch_csj11(by_id["CSJ11"])


def _patch_placement(course: dict) -> None:
    course["Summary"] = (
        "۲۶ مبحث کلیدی پرتکرار لینکدین + پیش‌نیاز ۴جلسه‌ای شروع از صفر مطلق "
        "(جمعاً ۲۷ درس، ۶۵ جلسه و ۷۱ سناریوی مصاحبه)؛ مهندسی‌معکوس‌شده از سوالات واقعی "
        "مصاحبه‌های بک‌اند .NET با شبیه‌ساز چندسناریویی، رتبه‌بندی Rubric، آزمایشگاه‌های عملی PRIMM و تمرین فروشگاه آنلاین (ShopCore)."
    )
    pqs = course["PlacementQuestions"]

    # PQ02: Explicitly show Key overrides Equals & GetHashCode using Code (on a default class ContainsKey returns true!)
    pqs[1]["Code"] = (
        "// فرض: Key متدهای Equals و GetHashCode را بر اساس Code پیاده‌سازی کرده است\n"
        'var k = new Key { Code = "A1" };\n'
        "map[k] = 1;\n"
        'k.Code = "B2";\n'
        "Console.WriteLine(map.ContainsKey(k));"
    )

    # PQ06: Precision on StackTrace vs Call Stack wording
    pqs[5]["Options"][0] = (
        "`throw ex;` اطلاعات StackTrace مبدأ قبلی خطا را پاک کرده و همین سطر `catch` را مبدأ نشان می‌دهد"
    )

    # PQ08: Consistent LOH threshold wording (۸۵٬۰۰۰ بایت) without exceeding longest_is_correct <= 4
    pqs[7]["Options"][1] = "مستقیم به LOH (۸۵٬۰۰۰+ بایت) می‌روند و فشار Gen2 می‌سازند؛ راه‌حل `ArrayPool` است"
    pqs[7]["Feedback"] = must_replace(
        pqs[7]["Feedback"],
        "۸۵ کیلوبایت",
        "۸۵٬۰۰۰ بایت",
        "PQ08.Feedback",
    )


def _patch_csj00(csj00: dict) -> None:
    csj00["Topics"] = (
        "نصب .NET 10 و اولین برنامه؛ متغیر، انواع پایه، عملگرها، شرط و `enum`؛ "
        "چرخهٔ کامپایل (Roslyn/IL/JIT)، متد و حلقه‌ها (`for`/`while`/`foreach`)؛ "
        "`null`/`??`/`?.`، `Dictionary` ایمن و مقدمات `class` و `Stack/Heap`"
    )
    jr = csj00["JobReady"]
    jr["ProblemSolved"] = (
        "آماده‌سازی کامل کاربر صفرِ مطلق با مبانی واقعی C# (انواع پایه، شرط، حلقه، متد، آرایه/دیکشنری، "
        "ایمنی Null، اولین `class` و تصویر سادهٔ Stack و Heap) پیش از ورود به مفاهیم مصاحبه‌ای."
    )
    jr["ReviewDeepSummary"] = (
        "در مسیر معمول Roslyn کد را به IL و JIT هنگام اجرا به کد ماشین می‌برد (`Native AOT` از قبل کد ماشین می‌سازد). "
        "`var` نوع را در زمان کامپایل قفل می‌کند و `decimal` با پسوند `m` خطای اعشاری دودویی ندارد. "
        "`while`/`for`/`foreach` ابزارهای حلقه هستند، `??` و `?.` برای کنترل `null` به کار می‌روند، "
        "`Dictionary.TryGetValue` کلید غایب را بی‌خطا می‌خواند و `class` نقشهٔ ساخت شیء روی Managed Heap است."
    )

    s0_text = """### اولین اجرا

برنامه مجموعه‌ای از دستورهاست. C# زبانی است که این دستورها را با آن می‌نویسیم. برای ساخت و اجرای برنامه، ابزار ساخت دات‌نت ۱۰ یعنی .NET 10 SDK را از نشانی `dotnet.microsoft.com/download/dotnet/10.0` دانلود و نصب کن.

در ویندوز برنامهٔ PowerShell و در macOS یا لینوکس Terminal را باز کن. ترمینال جایی است که فرمان‌ها را می‌نویسی. هر فرمان را جدا وارد کن و Enter بزن. در خروجی `dotnet --list-sdks` باید نسخه‌ای با `10.0` ببینی.

```text
dotnet --list-sdks
dotnet new console -f net10.0 -o FirstTicket
cd FirstTicket
dotnet run
```

فرمان `dotnet new console` پوشهٔ پروژه و فایل `Program.cs` را می‌سازد و `dotnet run` برنامه را می‌سازد و اجرا می‌کند. پروژهٔ کنسول نام‌های پرکاربرد مثل `Console` و `List` را خودکار در دسترس می‌گذارد؛ هر وقت بالای مثال یک خط `using Namespace;` دیدی، آن را نگه دار تا نام‌های آن کتابخانه شناخته شوند.

```csharp
int id = 101;
string status = "باز";
Console.WriteLine($"تیکت {id}: {status}");
```

```output
تیکت 101: باز
```

دستورهای فایل از بالا به پایین اجرا می‌شوند. `int id = 101;` متغیری از نوع عدد صحیح می‌سازد و ۱۰۱ را در آن می‌گذارد. `;` پایان هر دستور است و `$"..."` مقدار متغیرهای میان `{...}` را در متن می‌چیند.

### پنج نوع پایه، پسوند `m` و عملگرها

- **`int` و `long`:** اعداد صحیح (برای شناسه‌های معمولی `int` و برای شماره‌های خیلی بزرگ `long`).
- **`decimal`:** مخصوص پول و مبالغ مالی با دقت مبنای ۱۰؛ اعداد اعشاری ساده مثل `19.95` به‌طور پیش‌فرض `double` هستند، پس برای `decimal` همیشه پسوند `m` بگذار (مثل `19.95m`).
- **`bool`:** فقط `true` (درست) یا `false` (نادرست) می‌گیرد؛ مقایسه‌هایی مثل `id > 0` یا `status == "Open"` نتیجهٔ `bool` می‌دهند.
- **`string?`:** متن (علامت `""`) که با `?` اجازهٔ خالی/غایب بودن (`null`) هم دارد.
- **`DateTimeOffset.UtcNow`:** زمان جهانی (UTC، ساعت مرجع بدون وابستگی به ساعت محلی سرور یا کانتینر) به همراه اختلاف ساعتی (Offset).

عملگر `&&` یعنی «و» (هر دو طرف درست باشند)، `||` یعنی «یا» (دست‌کم یک طرف درست باشد) و `!` مقدار درست/نادرست را برعکس می‌کند. علامت `=` مقداردهی است ولی `==` مقایسهٔ برابری!

### شرط (`if`/`else`، `?:` و `switch`) و `enum`

شرط `if (...)` درستی عبارت را می‌سنجد و در صورت درست‌بودن بدنهٔ اول وگرنه شاخهٔ `else` را اجرا می‌کند. برای شرط‌های ساده می‌توانی شکل کوتاه سه‌تایی `شرط ? مقدار_درست : مقدار_نادرست` را هم بنویسی. اگر چند وضعیت ثابت داری، با `enum` نام‌های خوانا و مشخص بساز تا متن دلخواه اشتباهی وارد نشود.

```csharp
TicketState state = TicketState.Open;
int hours = 4;
string priority = hours switch
{
    <= 4 => "فوری",
    <= 24 => "بالا",
    _ => "عادی"
};
string tag = state == TicketState.Open ? "فعال" : "بسته";
Console.WriteLine($"{priority} | {tag}");

enum TicketState { Unknown = 0, Open = 1, Closed = 2 }
```

```output
فوری | فعال
```

در `switch expression` شاخه‌ها به ترتیب بررسی می‌شوند و `_` یعنی بقیهٔ حالت‌ها. مقدار پیش‌فرض `enum` صفر است؛ پس همیشه معنای صفر را روشن بگذار و تعریف `enum` را در فایل کنسول پایین‌تر از دستورهای اجراشدنی بنویس."""

    s1_text = """### از فایل C# تا اجرای ماشین (`Roslyn` → `IL` → `CLR` / `JIT`)

در مسیر استاندارد .NET، هنگام ساخت برنامه کامپایلر C# یعنی **Roslyn** قواعد و نوع‌ها را چک می‌کند و کد را به زبان میانی **IL** (در فایل `.dll`) تبدیل می‌نماید. هنگام اجرا، محیط **CLR** حافظه را مدیریت می‌کند و **JIT** متدهای لازم را به کد ماشین پردازنده ترجمه می‌کند.

اگر یک `;` را فراموش کنی، **خطای کامپایل** می‌گیری و برنامه اصلاً ساخته نمی‌شود؛ اما در روش اختیاری **`Native AOT`** به‌جای کامپایل لحظه‌ای JIT، کل برنامه پیش از اجرا به کد بومی دستگاه تبدیل می‌شود.

### متد، `void`، خروجی `out` و `=>`

متد قطعه‌ای نام‌دار از کد است که ورودی می‌گیرد، کاری انجام می‌دهد و نتیجه را با `return` برمی‌گرداند. اگر متد فقط کاری مثل چاپ انجام دهد و چیزی برنگرداند، نوع خروجی‌اش **`void`** است. برای متدهای تک‌عبارتی به‌جای `{ return ...; }` از پیکان `=>` استفاده می‌کنیم.

کلیدواژهٔ `static` در متدهای سادهٔ `Program.cs` اجازه می‌دهد متد را بی‌نیاز از ساخت شیء مستقیم صدا بزنی. متد `int.TryParse(raw, out var id)` موفقیت تبدیل را به شکل `bool` برمی‌گرداند و عدد تبدیل‌شده را از راه پارامتر خروجی `out` به تو تحویل می‌دهد.

```csharp
var raw = "405";
if (int.TryParse(raw, out var ticketId) && ticketId > 0)
    PrintBadge(ticketId);

static void PrintBadge(int id) => Console.WriteLine(FormatCode(id));
static string FormatCode(int id) => $"TKT-{id}";
```

```output
TKT-405
```

### آرایه (`int[]`)، `List<T>` و حلقه‌های `for` / `while` / `foreach`

آرایه چند مقدار هم‌نوع را با طول ثابت نگه می‌دارد و اولین خانه اندیس `0` دارد (`ids.Length` طول آن است). `List<T>` فهرستی با طول پویا است که با `.Add(...)` رشد می‌کند و در C# 12+ می‌توانی با شکل سادهٔ `["a", "b"]` هم مقدارش بدهی (شمارش اعضایش `.Count` است).

- **`foreach`:** امن‌ترین حلقه برای پیمایش دانه به دانهٔ کل مجموعه است؛ فقط دقت کن اگر وسط `foreach` عضوی را از همان لیست حذف یا اضافه کنی، برنامه با خطای **`InvalidOperationException`** متوقف می‌شود!
- **`for`:** وقتی خود اندیس `i` را لازم داری (`for (int i = 0; i < ids.Length; i++)`).
- **`while`:** تا وقتی شرطی برقرار است تکرار می‌شود (مثلاً تلاش دوباره یا پیمایش تا رسیدن به شرط توقف).

```csharp
int[] ids = { 101, 102 };
var queue = new List<int> { ids[0], ids[1] };

for (int i = 0; i < ids.Length; i++)
    Console.WriteLine($"Index[{i}]={ids[i]}");

int attempt = 0;
while (attempt < queue.Count)
{
    Console.WriteLine($"While#{queue[attempt]}");
    attempt++;
}
```

```output
Index[0]=101
Index[1]=102
While#101
While#102
```"""

    s2_text = """### ایمنی در برابر نبود مقدار (`null`، `??` و `?.`)

`null` یعنی اصلاً هیچ شیء یا متنی در آن متغیر قرار نگرفته است و با رشتهٔ خالی `""` (متنی با صفر کاراکتر) فرق دارد! علامت `?` کنار نام نوع (مثل `string?` یا `int?`) می‌گوید `null` هم مجاز است.

- **`??` (جایگزین پیش‌فرض):** `note ?? "بدون یادداشت"` اگر سمت چپ `null` بود، متن جایگزین را برمی‌گرداند.
- **`?.` (فراخوانی مشروط):** `label?.ToUpper()` فقط اگر `label` برابر `null` نبود متد را صدا می‌زند؛ وگرنه بدون کرش کل عبارت `null` می‌شود!

### نگاشت کلید به مقدار (`Dictionary<K, V>`) و شهود سرعت `O(1)` در برابر `O(n)`

اگر در یک `List` با ۱۰٬۰۰۰ تیکت دنبال یک شناسه بگردی، باید به‌ترتیب از اول تا انتها بگردی (**زمان خطی یا `O(n)`**: هرچه داده بیشتر شود زمان هم خطی زیاد می‌شود). اما `Dictionary<int, string>` با تبدیل کلید به شمارهٔ جدول هش، تقریباً با **یک پرش مستقیم (`O(1)`)** مقدار را پیدا می‌کند!

خواندن مستقیم با `map[999]` برای کلید غایب برنامه را با خطا (**Exception**: خطای زمان اجرا که جریان عادی را متوقف می‌کند) یعنی `KeyNotFoundException` متوقف می‌نماید؛ راه‌حل همیشه `TryGetValue` است.

```csharp
string? note = null;
Console.WriteLine(note?.Trim() ?? "بدون یادداشت");

var statuses = new Dictionary<int, string> { [101] = "باز" };
Console.WriteLine(GetStatus(statuses, 101));
Console.WriteLine(GetStatus(statuses, 999));

static string GetStatus(Dictionary<int, string> map, int id)
    => map.TryGetValue(id, out var status) ? status : "نامشخص";
```

```output
بدون یادداشت
باز
نامشخص
```

### یافتن اولین مقدار و بیشینه در یک گذر

برای پیدا کردن اندیس اولین تطابق در آرایه، ابتدا `null` بودن را چک کن تا کرش رخ ندهد؛ اگر هیچ خانه‌ای مطابقت نداشت `-1` برگردان. برای یافتن **بیشترین مقدار (Max)** آرایه نیز اگر طول صفر بود `null` (`int?`) برگردان، وگرنه مقدار اولیهٔ `max` را حتماً **خانهٔ صفر (`numbers[0]`)** بگذار (نه عدد صفر!) تا برای آرایهٔ همه‌منفی مثل `[-5, -2]` هم نتیجه درست بماند.

```csharp
Console.WriteLine(FindFirst(new[] { 101, 105, 105 }, 105));
Console.WriteLine(FindFirst(null, 105));

static int FindFirst(int[]? ids, int target)
{
    if (ids is null) return -1;
    for (int i = 0; i < ids.Length; i++)
        if (ids[i] == target) return i;
    return -1;
}
```

```output
1
-1
```"""

    s3_text = """### ساخت اولین `class`، ویژگی (`Property`) و سازنده (`Constructor`)

تا اینجا فقط با متغیرها و متدهای ساده کار کردیم؛ اما در پروژه‌های واقعی داده‌های مربوط به یک مفهوم (مثل شناسه و عنوان یک تیکت) را درون یک **`class`** کنار هم می‌گذاریم. با کلیدواژهٔ **`new`** یک نمونه (Object / شیء واقعی) از روی آن نقشه می‌سازیم و با نقطه `.` به اعضایش دست می‌یابیم.

- **فیلد (`Field`) در برابر `Property`:** فیلد متغیر خام داخل کلاس است، اما Property (مثل `public int Id { get; }` برای فقط-خواندنی یا `{ get; set; }` برای خواندن/نوشتن) دروازهٔ کنترل‌شدهٔ داده است.
- **سازنده (`Constructor`):** متدی هم‌نام کلاس که هنگام `new` برای آماده‌سازی اولیه اجرا می‌شود؛ در **C# 12+** می‌توانی سازندهٔ کوتاه‌تر (**Primary Constructor**) را مستقیم کنار نام کلاس بنویسی (مثل `class Badge(string code)`).
- **`public` در برابر `private`:** `public` از بیرون کلاس دیده می‌شود ولی `private` فقط درون خود کلاس مخفی می‌ماند تا داده خراب نشود.
- **`static` در برابر عضو نمونه:** عضو نمونه (مثل `t.Title`) مال هر شیء جداگانه است؛ عضو `static` (مثل `TicketCard.DefaultPriority`) متعلق به خودِ نوع و مشترک بین همه است.

```csharp
var card = new TicketCard(101) { Status = "باز" }; // ترکیب سازنده و Object Initializer
Console.WriteLine($"{card.Id} | {card.Status} | Base={TicketCard.DefaultLabel}");

public sealed class TicketCard(int id) // نمونهٔ سادهٔ Primary Constructor در C# 12+
{
    public const string DefaultLabel = "Ticket";
    public int Id { get; } = id;
    public string Status { get; set; } = "نامشخص";
}
```

```output
101 | باز | Base=Ticket
```

### پایهٔ `object`، تبدیل نوع (Cast) و تصویر سادهٔ `Stack` در برابر `Managed Heap`

در دات‌نت ریشهٔ همهٔ نوع‌ها **`object`** است. برای برگرداندن مقدار از متغیر `object` به نوع اصلی باید تبدیل صریح (**Cast**) بزنی (مثل `(int)raw`).

برای درک فصل بعدی (`CSJ01`) این دو بخش حافظه را در ذهن داشته باش:
- **Stack:** فضای سریع و موقت هر فراخوانی متد که با تمام شدن متد خودکار پاک می‌شود.
- **Managed Heap:** مخزن مشترک اشیای ساخته‌شده با `new` (مثل `class`، `string`، آرایه و `Dictionary`) که طول عمرشان می‌تواند از یک متد بیشتر بماند و ابزار خودکار **Garbage Collector (GC)** اشیای بی‌استفادهٔ آن را آزاد می‌کند.

> **یادآوری برای مسیر بعدی:** در فصل `CSJ01` همین مدل پایه را دقیق‌تر کالبدشکافی می‌کنیم و می‌بینیم که فرق اصلی `class` و `struct` حتی فراتر از مکان حافظه و در نحوهٔ کپی‌شدن آن‌هاست!"""

    s0 = {
        "ResumeIndex": 0,
        "Title": "اولین برنامهٔ C#، پنج نوع پایه، عملگرها و شرط",
        "Goal": "نصب و اجرای اولین برنامه روی .NET 10 و تسلط بر انواع پایه، پسوند m مالی، شرط و enum",
        "Text": s0_text,
        "CommonMistake": "استفاده از `=` به‌جای `==` در شرط، فراموشی پسوند `m` برای `decimal` مالی یا جاگذاشتن سمی‌کالن `;`.",
        "Practice": {
            "Prompt": "چرا برای مبلغ `19.95` باید پسوند `m` را بعد از عدد بگذاریم، تفاوت `=` با `==` چیست و `DateTimeOffset.UtcNow` چه برتری‌ای بر زمان محلی دارد؟",
            "Criteria": "اشاره به پیش‌فرض `double` برای اعشار بدون پسوند و دقت مبنای ۱۰ `decimal`، انتساب vs مقایسه، و ثبت زمان مستقل از ساعت محلی سرور در UTC با Offset.",
            "ShowWithActivity": True,
        },
        "ActivityIds": ["primer-types-choice"],
    }
    s1 = {
        "ResumeIndex": 1,
        "Title": "چرخهٔ اجرا (Roslyn/IL/JIT)، متدها، آرایه، لیست و حلقه‌ها",
        "Goal": "درک مسیر تبدیل کد تا ماشین و نوشتن متدها، آرایه‌ها، List<T> و حلقه‌های for/while/foreach",
        "Text": s1_text,
        "CommonMistake": "حذف یا اضافه‌کردن عضو به `List<T>` وسط حلقهٔ `foreach` (منجر به `InvalidOperationException`) یا عبور از مرز `Length` در آرایه.",
        "Practice": {
            "Prompt": "توضیح بده Roslyn، IL و JIT دقیقاً در چه زمانی وارد عمل می‌شوند و چرا در پیمایش `foreach` نباید لیست در حال خواندن را تغییر داد.",
            "Criteria": "Roslyn هنگام ساخت فایل IL می‌سازد و JIT هنگام نیاز در اجرا کد ماشین تولید می‌کند؛ تغییر لیست وسط foreach به خاطر بررسی نسخه خطای `InvalidOperationException` می‌دهد.",
            "ShowWithActivity": True,
        },
        "ActivityIds": ["primer-clr-choice"],
    }
    s2 = {
        "ResumeIndex": 2,
        "Title": "ایمنی `null` (`??`/`?.`)، دیکشنری `O(1)` و الگوریتم پایه",
        "Goal": "تفکیک `null` از `\"\"`، استفادهٔ ایمن از `Dictionary.TryGetValue` و حل مسئله با آرایه در یک گذر",
        "Text": s2_text,
        "CommonMistake": "یکی گرفتن `null` با `\"\"`، مقداردهی `max = 0` برای آرایهٔ منفی، یا خواندن مستقیم `map[id]` برای کلید نامطمئن.",
        "Practice": {
            "Prompt": "کد کارگاه را طوری اصلاح کن که وضعیت کلید ۱۰۱ «باز» و کلید غایب ۹۹۹ بدون استثنا «نامشخص» چاپ شود.",
            "Criteria": "جست‌وجو با `TryGetValue` برای هر دو حالت بدون دسترسی مستقیم `map[id]` و بازگشت «نامشخص».",
            "ShowWithActivity": True,
        },
        "ActivityIds": ["workshop"],
    }
    s3 = {
        "ResumeIndex": 3,
        "Title": "اولین `class`، سازنده، `Property` و مدل ذهنی `Stack`/`Heap`",
        "Goal": "شناخت ساختار کلاس، Property، سازنده، `static` و تصویر سادهٔ Stack در برابر Managed Heap پیش از CSJ01",
        "Text": s3_text,
        "CommonMistake": "اشتباه گرفتن فیلد نمونه با عضو `static` یا باز گذاشتن `set` عمومی روی داده‌ای که فقط هنگام ساخت مقدار می‌گیرد.",
        "Practice": {
            "Prompt": "توضیح بده عضو `static` چه فرقی با ویژگی هر نمونهٔ `class` دارد و چرا اشیای ساخته‌شده با `new class` در Managed Heap نگهداری می‌شوند.",
            "Criteria": "اشتراک عضو `static` میان کل نوع بدون نیاز به `new` در برابر دادهٔ اختصاصی هر شیء؛ نگهداری اشیای زنده فراتر از یک متد در Heap تحت مدیریت GC.",
            "ShowWithActivity": True,
        },
        "ActivityIds": ["primer-class-stack-choice"],
    }
    csj00["Sessions"] = [s0, s1, s2, s3]

    # Add two light novice activities matching S0 and S3 while preserving primer-clr-choice & workshop IDs
    old_clr = next(a for a in csj00["Activities"] if a["Id"] == "primer-clr-choice")
    old_ws = next(a for a in csj00["Activities"] if a["Id"] == "workshop")
    csj00["Activities"] = [
        {
            "Id": "primer-types-choice",
            "ContentVersion": 1,
            "Title": "انتخاب نوع پولی دقیق و شرط درست",
            "Kind": "choice",
            "Prompt": "در ثبت مبلغ یک فاکتور با دو رقم اعشار، چرا نوشتن `double fee = 19.95;` در سرور مالی خطرناک است و شکل درست کدام است؟",
            "Code": "",
            "AnswerFormat": "",
            "Options": [
                "در .NET نوع `double` اصلاً از جمع و تفریق اعداد اعشاری پشتیبانی نمی‌کند",
                "باید `decimal fee = 19.95m;` بنویسیم تا با دقت مبنای ۱۰ و بدون خطای گردشدن دودویی ذخیره شود",
                "برای دقت مالی باید همیشه عدد اعشاری را داخل `string` ریخت و مستقیم جمع زد",
                "نوشتن `decimal fee = 19.95;` بدون پسوند `m` هم دقیقاً مثل `m` کامپایل می‌شود",
            ],
            "OptionHints": [
                "`double` اعداد اعشاری را در مبنای ۲ حساب می‌کند و خیلی سریع است، اما برای پول خطای گردشدن دودویی می‌آورد.",
                "",
                "رشته برای محاسبه نیست و هزینهٔ تبدیل مکرر و خطای قالب دارد.",
                "عدد اعشاری بدون پسوند `m` در C# از نوع `double` است و انتساب آن به `decimal` خطای کامپایل می‌دهد.",
            ],
            "Rows": [],
            "Answers": ["1"],
            "AcceptedAnswers": [],
            "RubricCriteria": [],
            "Placeholder": "",
            "Explanation": "`decimal` با پسوند `m` بر مبنای ۱۰ کار می‌کند و از خطاهای دودویی مثل `0.1 + 0.2` در مبالغ مالی جلوگیری می‌نماید.",
            "Hint": "برای پول نوع ۱۲۸ بیتی مبنای ۱۰ را به همراه پسوند حرفی عددی‌اش انتخاب کن.",
            "Solution": "`decimal fee = 19.95m;` برای دقت مبنای ۱۰ در محاسبات پولی الزامی است.",
            "SolutionCode": "",
            "ReferenceFiles": {},
            "Multiple": False,
        },
        old_clr,
        old_ws,
        {
            "Id": "primer-class-stack-choice",
            "ContentVersion": 1,
            "Title": "تفاوت عضو نمونه با استاتیک و حافظه Heap",
            "Kind": "choice",
            "Prompt": "وقتی با `var card = new TicketCard(101);` یک نمونه از کلاس می‌سازیم، وضعیت `Managed Heap` و دسترسی به اعضای `static` چگونه است؟",
            "Code": "",
            "AnswerFormat": "",
            "Options": [
                "شیء ساخته شده روی Stack می‌ماند و اعضای `static` را هم حتماً از روی `card.DefaultLabel` می‌خوانیم",
                "کل برنامه بدون نیاز به GC بعد از هر متد تمام حافظهٔ اشیای `class` را خودکار صفر می‌کند",
                "شیء نمونه روی Managed Heap قرار می‌گیرد و اعضای `static` از روی خود نام کلاس (`TicketCard.DefaultLabel`) خوانده می‌شوند",
                "با `new TicketCard(101)` فقط سازنده‌های `static` دوباره اجرا می‌شوند نه سازندهٔ نمونه",
            ],
            "OptionHints": [
                "کلاس‌ها روی Managed Heap ساخته می‌شوند و اعضای `static` متعلق به خود نام نوع هستند نه نمونه.",
                "حافظهٔ اشیای Heap توسط GC مدیریت می‌شود و تنها داده‌های محلی موقت مستقیماً با پایان متد از Stack خارج می‌شوند.",
                "",
                "هر `new` سازندهٔ نمونه را صدا می‌زند؛ سازندهٔ `static` برای کل نوع و پیش از اولین استفاده فقط یک‌بار اجرا می‌شود.",
            ],
            "Rows": [],
            "Answers": ["2"],
            "AcceptedAnswers": [],
            "RubricCriteria": [],
            "Placeholder": "",
            "Explanation": "نمونه‌های `class` روی Managed Heap تخصیص می‌یابند تا عمرشان از یک متد فراتر برود، در حالی که اعضای `static` مشترک بین همه بوده و از روی نام کلاس خوانده می‌شوند.",
            "Hint": "بین دادهٔ متعلق به هر شیء با عضو مشترکِ خود نوع و نقش GC در Heap تمایز بگذار.",
            "Solution": "نمونهٔ `class` روی Managed Heap قرار می‌گیرد و عضو `static` روی نام کلاس (`TicketCard.Member`) صدا زده می‌شود.",
            "SolutionCode": "",
            "ReferenceFiles": {},
            "Multiple": False,
        },
    ]


def _patch_csj01(csj01: dict) -> None:
    # Fix CRITICAL factual bug: casting a struct to ANY interface (generic OR non-generic) boxes!
    s0 = csj01["Sessions"][0]
    s0["Text"] = must_replace(
        s0["Text"],
        "2. **سربار کپی و `Defensive Copy`:** انتقال struct بزرگ به‌صورت مقداری ممکن است پرهزینه باشد. اگر روی ارجاع in یک عضو غیر-readonly از struct معمولی صدا بزنی، کامپایلر برای حفظ مقدار اصلی می‌تواند کپی دفاعی بسازد. خواندن مستقیم یک فیلد چنین کپی‌ای لازم ندارد.",
        "2. **سربار کپی و `Defensive Copy` روی `in` یا فیلد `readonly`:** انتقال `struct` بزرگ به‌صورت مقداری ممکن است پرهزینه باشد. اگر روی پارامتر **`in`** یا روی یک فیلد **`private readonly Point _origin;`** (از نوع `struct` قابل‌تغییر) متدی مثل `_origin.Move()` صدا بزنی، کامپایلر برای پیشگیری از دستکاری مخفی، یک **کپی دفاعی پنهان** می‌سازد؛ بنابراین تغییر روی کپی گم می‌شود! همیشه `struct` را **`readonly struct`** بساز.",
        "CSJ01.S0.DefensiveCopy",
    )

    s1 = csj01["Sessions"][1]
    s1["Text"] = must_replace(
        s1["Text"],
        "هر وقت یک **Value Type** (مثل `int` یا `Point`) را داخل یک متغیر **`object`** یا داخل یک **Interface غیرژنریک** (قراردادی که فقط نام متدها را مشخص می‌کند — فصل ۶) می‌ریزی، CLR مجبور می‌شود یک جعبهٔ جدید روی **Managed Heap** بسازد و مقدار را داخل آن کپی کند. به این کار **Boxing** می‌گوییم.",
        "هر وقت یک **Value Type** (مثل `int` یا `Point`) را داخل متغیر **`object`** یا داخل متغیر/پارامتری از نوع یک **Interface** (فرقی نمی‌کند غیرژنریک مثل `IComparable` باشد یا **ژنریک** مثل `IEquatable<Point>`!) بریزی، CLR مجبور می‌شود یک جعبهٔ جدید روی **Managed Heap** بسازد (روی پردازندهٔ ۶۴-بیتی حدود ۱۶ بایت هدر شیء + خود داده، یعنی حداقل ۲۴ بایت برای یک `int`!) و مقدار را داخل آن کپی کند. به این کار **Boxing** می‌گوییم.",
        "CSJ01.S1.BoxingFix",
    )
    s1["Text"] = must_replace(
        s1["Text"],
        "با نوشتن **متد ژنریک `<T>`** (الگوی نوع‌ایمنی که برای هر نوعِ مشخص کد جدا می‌سازد و با `where T : ...` محدودیتش را می‌بندیم — فصل ۱۰) مثل `void Stamp<T>(T item) where T : IAuditable` هیچ Boxing رخ نمی‌دهد.",
        "راه فرار از Boxing هنگام کار با اینترفیس، نوشتن **متد ژنریک مقید `<T>`** (مثل `void Stamp<T>(T item) where T : IAuditable`) است که با دستور **`constrained.`** در IL مستقیم بدون جعبه صدا زده می‌شود.\n\n"
        "همچنین هرگز با دو نام متفاوت Unboxing نزن: اگر `int` را در `object boxed` گذاشته‌ای، نوشتن `(long)boxed` خطای **`InvalidCastException`** می‌دهد و حتماً باید بنویسی `(long)(int)boxed`. پیاده‌سازی `IEquatable<T>` در کنار `Equals(object?)` و `GetHashCode()` هم مقایسه در کالکشن‌های ژنریک را بدون Boxing و سریع می‌کند.",
        "CSJ01.S1.ConstrainedGenericAndUnbox",
    )
    s1["Text"] = must_replace(
        s1["Text"],
        " پیاده‌سازی `IEquatable<T>` در کنار `Equals(object?)` و `GetHashCode()` (کد عددی جست‌وجو) مقایسه را مستقیم و سریع می‌کند.",
        "",
        "CSJ01.S1.CleanupDupSentence",
    )

    csj01["JobReady"]["RedFlags"] = replace_all(
        "\n".join(csj01["JobReady"]["RedFlags"]),
        "و پاس دادن آن به عنوان کلید Dictionary بدون `IEquatable<T>`.",
        "پاس‌دادن `struct` به پارامتر از نوع `interface` (حتی ژنریک!) با تصور نداشتن Boxing، یا مقایسهٔ کلید بدون `IEquatable<T>`.",
        "CSJ01.RedFlags",
    ).splitlines()

    # Fix ModelAnswer non-generic phrasing + garbled sentence if present
    iv = csj01["JobReady"]["Interview"]
    iv["ModelAnswer"] = must_replace(
        iv["ModelAnswer"],
        "تبدیل TicketSnapshot به IAuditable مقدار را جعبه می‌کند.",
        "انتقال `TicketSnapshot` به پارامترِ از نوع `IAuditable` (چه اینترفیس ساده و چه اینترفیس ژنریک) مقدار را روی Heap جعبه (`Box`) می‌کند.",
        "CSJ01.Interview.ModelAnswer",
    )
    for add in csj01["JobReady"].get("AdditionalInterviews") or []:
        if "غیرژنریک" in add.get("MainQuestion", ""):
            add["MainQuestion"] = add["MainQuestion"].replace("یا interface غیرژنریک", "یا پارامتر از نوع interface")
        if "غیردنریک" in add.get("ModelAnswer", ""):
            add["ModelAnswer"] = add["ModelAnswer"].replace("interface غیردنریک", "متغیرِ از نوع interface")
        if "Interface غیرژنریک" in add.get("ModelAnswer", ""):
            add["ModelAnswer"] = add["ModelAnswer"].replace("Interface غیرژنریک", "متغیرِ از نوع interface")
        for r in add.get("Rubric") or []:
            if "غیردنریک" in r.get("Criterion", "") or "غیرژنریک" in r.get("Criterion", ""):
                r["Criterion"] = r["Criterion"].replace("Interface غیردنریک", "نوعِ interface").replace("Interface غیردنریک", "نوعِ interface").replace("غیردنریک", "interface")


def _patch_csj02(csj02: dict, csj02_assess: list) -> None:
    # S0: Mention EqualityContract on record inheritance + operator == not overloaded by Equals on class
    s0 = csj02["Sessions"][0]
    s0["Text"] = must_replace(
        s0["Text"],
        "### دو تلهٔ مصاحبه‌ای `record` که نباید فراموش کنی",
        "### سه تلهٔ مصاحبه‌ای `record` و `class` که نباید فراموش کنی\n\n"
        "اگر در یک `class` عادی متدهای `Equals` و `GetHashCode` را بنویسی، `.Equals()` و `Dictionary` درست کار می‌کنند اما عملگر **`==` هنوز مرجع را می‌سنجد** مگر خودت `operator ==` را بازنویسی کنی یا از `record` کمک بگیری. همچنین اگر یک `record` از `record` پایه ارث ببرد (`EqualityContract`)، برابری پایه با فرزند همیشه `false` است.",
        "CSJ02.S0.EqualityContract",
    )

    # Assessments CSJ02 v3 q1: Remove CSJ03 StringComparer.OrdinalIgnoreCase premature leak!
    csj02_assess[3][1] = {
        "Skill": "قرارداد کلید و هش",
        "Prompt": "دو شیء `TenantTicketKey` با `OrgId` و `Number` برابر باید کد هش یکسان تولید کنند تا در `Dictionary` گم نشوند. خط دوم را تکمیل کن.",
        "Answer": "public override int GetHashCode() => HashCode.Combine(OrgId, Number);",
        "Feedback": "استفاده از `HashCode.Combine` روی همان فیلدهایی که در `Equals` مقایسه شده‌اند، قانون اول هم‌گامی برابری و هش را تضمین می‌کند.",
        "ContentVersion": 1,
        "Kind": "code-fix",
        "Code": "public override bool Equals(object? o) => o is TenantTicketKey k && OrgId == k.OrgId && Number == k.Number;\npublic override int GetHashCode() => Number.GetHashCode();",
        "AcceptedAnswers": [
            "HashCode.Combine(OrgId, Number)",
            "public override int GetHashCode() => HashCode.Combine(OrgId, Number);",
        ],
        "Placeholder": "عبارت یا کد اصلاح‌شده را بدون توضیحات اضافه بنویس",
    }


def _patch_csj03(csj03: dict, csj03_assess: list) -> None:
    s0 = csj03["Sessions"][0]
    s0["Text"] = must_replace(
        s0["Text"],
        'اما برعکس: برای چند قطعهٔ معلوم در یک خط (مثل `$"{a}-{b}"`), خود Interpolation یک‌باره با طول دقیق رشته را می‌سازد و `StringBuilder` کُندتر است! همچنین در مسیرهای خیلی پرترافیک می‌توانی از **`string.Create(length, state, spanAction)`** یا **`AsSpan().Split(\',\')`** (**`MemoryExtensions.Split`** روی **`ReadOnlySpan<char>`**، یعنی نمای برشی فوق‌سریع و بی‌تخصیص روی بخشی از متن — فصل ۲۴) استفاده کنی.',
        (
            'اما برعکس: برای چند قطعهٔ معلوم در یک خط (مثل `$"{a}-{b}"`), دات‌نت با **`DefaultInterpolatedStringHandler`** یک‌باره و بدون سربار `StringBuilder` رشته را می‌سازد!\n\n'
            "در مسیرهای خیلی پرترافیک می‌توانی از **`string.Create(length, state, spanAction)`** یا **`AsSpan().Split(',')`** روی **`ReadOnlySpan<char>`** (نمای برشی بی‌تخصیص مثل `line.AsSpan(0, 4)` — فصل ۲۴) استفاده کنی.\n\n"
            "> **اصطلاح فوری `LOH`:** آرایه یا رشته‌های بزرگ‌تر از حدود ۸۵٬۰۰۰ بایت وارد هیپ اشیای بزرگ (`LOH`) می‌شوند که تمیزکردنش برای GC پرهزینه است (فصل ۱۳)."
        ),
        "CSJ03.S0.InterpolatedHandlerAndSpan",
    )

    s1 = csj03["Sessions"][1]
    s1["Text"] = must_replace(
        s1["Text"],
        "ضمناً `!` فقط دهان کامپایلر را می‌بندد و اگر بعداً عضوی را از مرجع null بخوانی، ممکن است در اجرا NullReferenceException بگیری؛ پس همیشه با `ArgumentNullException.ThrowIfNull` یا **`ArgumentException.ThrowIfNullOrWhiteSpace`** (برای رشته‌های غیرخالی) نگهبانی کن.",
        "ضمناً علامت `!` در **انتهای متغیر** (`string name = user!.Name;`) فقط دهان کامپایلر را می‌بندد (برخلاف `!` **ابتدای شرط** مثل `!isAdmin` که نفی منطقی است!).\n\n"
        "اگر بعداً عضوی را از مرجعِ `null` بخوانی همچنان `NullReferenceException` می‌گیری؛ پس همیشه با `ArgumentNullException.ThrowIfNull` یا **`ArgumentException.ThrowIfNullOrWhiteSpace`** (در .NET 8+) نگهبانی کن.",
        "CSJ03.S1.PostfixBangAndTurkishI",
    )

    # Fix P0 factual bug: .NET 8+ (NOT .NET 7+) introduced ArgumentException.ThrowIfNullOrWhiteSpace!
    for v in csj03_assess:
        for q in v:
            if "۷+" in q.get("Feedback", ""):
                q["Feedback"] = q["Feedback"].replace("دات‌نت ۷+", "دات‌نت ۸+")


def _patch_csj04(csj04: dict, csj04_assess: list) -> None:
    s0 = csj04["Sessions"][0]
    s0["Text"] = must_replace(
        s0["Text"],
        "- `MidpointRounding.AwayFromZero`: گرد متعارف فاکتور و مالیات در سیستم‌های فروش",
        "- `MidpointRounding.AwayFromZero`: گرد متعارف فاکتور به عدد دورتر از صفر (پس `2.5m` -> `3` و `-2.5m` -> `-3`؛ توجه کن اعداد اعشاری بدون پسوند `m` در C# `double` هستند و برای `decimal` همیشه `m` بگذار)",
        "CSJ04.S0.AwayFromZeroAndSuffix",
    )

    s1 = csj04["Sessions"][1]
    s1["Text"] = must_replace(
        s1["Text"],
        "علاوه بر این، برای یادآوری که قرار است «هر روز ساعت ۹ صبحِ برلین» اجرا شود، ذخیره کردن یک `DateTimeOffset` آینده اشتباه است؛ چون با تغییر **DST** آفست شهر عوض می‌شود! راه‌حل دقیق ذخیرهٔ `TimeOnly` + نام منطقهٔ زمانی **IANA** (مثل `\"Europe/Berlin\"` یا `\"Asia/Tehran\"`) و تبدیل آن در زمان اجرا با **`TimeZoneInfo.ConvertTimeToUtc`** است.",
        "دقت کن نوع قدیمی `DateTime` فقط یک پرچم سه‌حالتی **`DateTime.Kind`** (`Utc`, `Local`, `Unspecified`) دارد و با ازدست‌رفتن یا نادیده‌گرفتن آن هنگام سریال‌سازی، آفست واقعی مشخص نیست؛ اما **`DateTimeOffset`** لحظهٔ UTC را همراه با آفست دقیق نگه می‌دارد.\n\n"
        "علاوه بر این، برای یادآوری که قرار است «هر روز ساعت ۹ صبحِ برلین» اجرا شود، ذخیره کردن یک `DateTimeOffset` آینده اشتباه است؛ چون با تغییر ساعت تابستانی (**DST** در مناطقی مثل `\"Europe/Berlin\"` یا `\"America/New_York\"`) آفست شهر عوض می‌شود!\n\n"
        "حتی در روز جابه‌جایی ساعت، یک زمان محلی ممکن است نامعتبر یا دوگانه (Ambiguous) شود. راه‌حل دقیق ذخیرهٔ `TimeOnly` + نام **IANA** (پشتیبانی‌شده با ICU در ویندوز/لینوکس از .NET 6+) و تبدیل هنگام اجرا با **`TimeZoneInfo.ConvertTimeToUtc`** است.",
        "CSJ04.S1.DateTimeKindAndDST",
    )
    s1["Text"] = must_replace(
        s1["Text"],
        "کلاس انتزاعی داخلی **`TimeProvider`** (مثل `TimeProvider.System` در اجرا و `FakeTimeProvider` در تست)",
        "کلاس انتزاعی داخلی **`TimeProvider`** (مثل `TimeProvider.System` در اجرا و `FakeTimeProvider` از پکیج `Microsoft.Extensions.TimeProvider.Testing` در تست)",
        "CSJ04.S1.FakeTimeProviderPkg",
    )

    # Replace misplaced CSJ03 StringComparison.OrdinalIgnoreCase question in CSJ04[3][1]!
    csj04_assess[3][1] = {
        "Skill": "کدنویسی ایمن زمان و مبلغ",
        "Prompt": "برای گرد کردن مالی متعارف مبلغ فاکتور به دور از صفر (تبدیل `2.5m` به `3` به‌جای پیش‌فرض بانکی)، عضو درست `MidpointRounding` را بنویس:",
        "Answer": "AwayFromZero",
        "Feedback": "حالت `MidpointRounding.AwayFromZero` عددهای میانی را دور از صفر گرد می‌کند و رفتار غیرمنتظرهٔ گرد بانکی (`ToEven`) روی فاکتور را حذف می‌نماید.",
        "Kind": "code-blank",
        "Code": "decimal fee = Math.Round(2.505m, 2, MidpointRounding.___);",
        "AcceptedAnswers": ["AwayFromZero"],
        "Placeholder": "عبارت یا شناسهٔ مناسب برای جای خالی را بنویس",
    }


def _patch_csj05(csj05: dict, csj05_assess: list) -> None:
    s0 = csj05["Sessions"][0]
    s0["Text"] = must_replace(
        s0["Text"],
        "سازندهٔ `static` توسط CLR دقیقاً **یک بار پیش از اولین ارجاع به کلاس** به صورت کاملاً Thread-Safe (ایمن هنگام دسترسی هم‌زمان چند ترد — فصل ۲۳) اجرا می‌شود، نه با هر بار ساخت شیء با `new`.",
        "سازندهٔ `static` توسط CLR دقیقاً **یک بار پیش از اولین ارجاع به کلاس** به صورت Thread-Safe (ایمن هنگام دسترسی هم‌زمان — فصل ۲۳) اجرا می‌شود؛ بدون هیچ سطح دسترسی (`public`/`private`), بدون پارامتر و بدون امکان فراخوانی دستی! نوشتن صریح `static Constructor` ویژگی `beforefieldinit` را هم غیرفعال می‌کند تا اجرایش دقیقاً تا اولین ارجاع به تأخیر بیفتد.",
        "CSJ05.S0.StaticCtorRules",
    )

    s1 = csj05["Sessions"][1]
    s1["Text"] = must_replace(
        s1["Text"],
        "| نمای امن از لیست قابل تغییر داخلی | `IReadOnlyList<T>` + **`_list.AsReadOnly()`** | مصرف‌کننده حتی با کست `(List<string>)` هم نمی‌تواند تغییرش دهد |",
        "| نمای امن از لیست قابل تغییر داخلی | `IReadOnlyList<T>` + **`_list.AsReadOnly()`** | مصرف‌کننده حتی با کست `(List<string>)` هم نمی‌تواند تغییرش دهد (اما تغییر خودِ کلاسِ مالک هنوز در آن دیده می‌شود) |",
        "CSJ05.S1.ReadOnlyViewClarification",
    )

    # Fix CSJ05 v1 q1 wording ("متد LINQ" -> "متد اکستنشن فضای نام System.Collections.Frozen") and v0 AppDomain->Process if present
    csj05_assess[1][1]["Prompt"] = (
        "نام متد ساخت مجموعهٔ فقط‌خواندنی و فوق‌سریع `FrozenSet` را از `System.Collections.Frozen` در جای خالی بنویس:"
    )
    for v in csj05_assess:
        for q in v:
            for i, h in enumerate(q.get("OptionHints") or []):
                if "AppDomain" in h:
                    q["OptionHints"][i] = h.replace("AppDomain", "فرآیند (Process)")


def _patch_csj06(csj06: dict, csj06_assess: list) -> None:
    s0 = csj06["Sessions"][0]
    s0["Text"] = must_replace(
        s0["Text"],
        "از C# 8 به بعد، درون `interface` هم می‌توانی بدنهٔ پیش‌فرض متد (**Default Interface Method**) بنویسی. اما این قابلیت جای `abstract class` را نمی‌گیرد:",
        "از C# 8 به بعد، درون `interface` هم می‌توانی بدنهٔ پیش‌فرض متد (**Default Interface Method**) بنویسی (نکته: این متد پیش‌فرض فقط از روی متغیرِ خودِ اینترفیس مثل `((ISlaPolicy)obj).Method()` صدا زده می‌شود نه مستقیم روی نوع کلاس! و برای تفکیک دو اینترفیس هم‌نام هم می‌توانی Explicit Interface Implementation مثل `void IAudit.Log()` بنویسی). اما این قابلیت جای `abstract class` را نمی‌گیرد:",
        "CSJ06.S0.DimAndExplicit",
    )

    # S2: Table heading said "۵ سطح دسترسی" while table had 4 rows — make heading match + add protected/private/public summary row!
    s2 = csj06["Sessions"][2]
    s2["Text"] = must_replace(
        s2["Text"],
        "### تفاوت ۵ سطح دسترسی در طراحی ماژولار .NET\n\n"
        "| سطح دسترسی | دامنهٔ دقیق مجاز | نکتهٔ کلیدی |\n"
        "| --- | --- | --- |\n"
        "| `internal` | هر کلاسی درون همان اسمبلی | پایهٔ پنهان‌سازی جزئیات در ماژول |\n"
        "| **`protected internal`** | هم‌اسمبلی **یا (OR)** کلاس فرزند بیرون اسمبلی | بازتر از `private protected` است! |\n"
        "| **`private protected`** | **فقط** کلاس فرزندِ **درون همان اسمبلی (AND)** | سخت‌گیرانه‌ترین سطح ارث‌بری مشترک |\n"
        "| **`file`** (C# 11+) | تنها درون همان یک فایل `.cs` | جلوگیری از شلوغ‌شدن فضای نام فایل‌های کمکی |",
        "### تفاوت ۶ سطح دسترسی در طراحی ماژولار .NET (از بسته تا باز)\n\n"
        "| سطح دسترسی | دامنهٔ دقیق مجاز | نکتهٔ کلیدی |\n"
        "| --- | --- | --- |\n"
        "| `private` | تنها درون خودِ همان کلاس | کپسوله‌سازی کامل فیلدها و متغیرهای کمکی |\n"
        "| `protected` | خود کلاس و فرزندان (در همان یا سایر اسمبلی‌ها) | پایهٔ ارث‌بری کنترل‌شده |\n"
        "| **`file`** (C# 11+) | تنها درون همان یک فایل `.cs` | جلوگیری از شلوغ‌شدن فضای نام فایل‌های کمکی |\n"
        "| **`private protected`** | **فقط** کلاس فرزندِ **درون همان اسمبلی (AND)** | سخت‌گیرانه‌ترین سطح ارث‌بری مشترک |\n"
        "| `internal` | هر کلاسی درون همان اسمبلی | پایهٔ پنهان‌سازی جزئیات در ماژول |\n"
        "| **`protected internal`** | هم‌اسمبلی **یا (OR)** کلاس فرزند بیرون اسمبلی | بازتر از `private protected` است! |",
        "CSJ06.S2.AccessTable",
    )

    # Align CSJ06[4][1] with CSJ04 TimeProvider guidance instead of custom ITimeProvider
    q41 = csj06_assess[4][1]
    q41["Code"] = "public ___ class WorkflowBase(TimeProvider clock)\n{\n    protected readonly TimeProvider Clock = clock;\n}"


def _patch_csj07(csj07: dict) -> None:
    s0 = csj07["Sessions"][0]
    s0["Text"] = must_replace(
        s0["Text"],
        "### قبل از DI، وابستگی را مستقیم پاس بده",
        "### نقشهٔ ۵ اصل SOLID در ۲۰ ثانیه\n\n"
        "- **S (Single Responsibility):** هر کلاس یک دلیل واقعی برای تغییر دارد.\n"
        "- **O (Open/Closed):** توسعه با افزودن پیاده‌سازی جدید به‌جای تغییر `switch` مرکزی.\n"
        "- **L (Liskov Substitution):** پیاده‌سازی فرزند قرارداد پایه را با استثنا یا شرط سخت‌تر نمی‌شکند.\n"
        "- **I (Interface Segregation):** قراردادهای کوچک و تفکیک‌شده به‌جای اینترفیس‌های چاق.\n"
        "- **D (Dependency Inversion):** دامنه به انتزاع/قرارداد تکیه می‌کند نه جزئیات I/O و دیتابیس.\n\n"
        "### قبل از DI، وابستگی را مستقیم پاس بده",
        "CSJ07.S0.SolidMap",
    )
    # Deduplicate repetitive Transient/Scoped/Singleton block in S0 & clarify [FromKeyedServices] + Factory exception
    s0["Text"] = must_replace(
        s0["Text"],
        "منظور از **`DI` (Dependency Injection)** این است که فریم‌ورک اشیای مورد نیاز یک کلاس را خودکار ساخته و به سازنده‌اش تحویل دهد (با سه طول عمر: **`Transient`** یعنی ساخت تازه در هر بار، **`Scoped`** یکتا در طول یک درخواست وب، و **`Singleton`** یکتا در کل عمر برنامه). برای افزودن کانال اعلان جدید بدون تغییر دادن یک `switch` بزرگ (**Open/Closed Principle**):\n\n"
        "- هر کانال قرارداد واحد `INotificationChannel` را پیاده می‌کند (که در مثال زیر از **`Task`** برای عملیات ناهمزمان — فصل ۱۹ — و **`CancellationToken`** برای نشانهٔ لغو درخواست — فصل ۲۱ — استفاده می‌کند).\n"
        "- در DI با **`AddKeyedScoped`**، **`AddKeyedSingleton`** یا **`AddKeyedTransient`** کلید می‌گیرند و یا با **`[FromKeyedServices]`** / `GetRequiredKeyedService` در مرز کنترلر یا Factory حل می‌شوند.\n"
        "- **خط قرمز مهم:** هرگز کل `IServiceProvider` را داخل سرویس دامنه تزریق نکن تا در متدها دستی سرویس بخوانی! این کار ضدالگوی **`Service Locator`** است که وابستگی‌های کلاس را مخفی و تست‌پذیری را تخریب می‌کند.",
        "برای افزودن کانال اعلان جدید بدون تغییر دادن یک `switch` بزرگ (**Open/Closed Principle**):\n\n"
        "- هر کانال قرارداد واحد `INotificationChannel` را پیاده می‌کند (که در مثال زیر از `Task` برای عملیات ناهمزمان — فصل ۱۹ — و `CancellationToken` برای نشانهٔ لغو — فصل ۲۱ — استفاده می‌کند).\n"
        "- در DI با `AddKeyedScoped`، `AddKeyedSingleton` یا `AddKeyedTransient` کلید می‌گیرند (مراقب طول عمر باش: کانالی که `DbContext` می‌خواهد نباید `Singleton` شود!). اگر کلید در زمان کامپایل معلوم است مستقیم در سازنده بنویس `([FromKeyedServices(\"sms\")] INotificationChannel ch)` و اگر کلید در لحظهٔ اجرا تعیین می‌شود، تنها داخل یک **Factory اختصاصی** از `GetRequiredKeyedService` استفاده کن.\n"
        "- **خط قرمز Service Locator:** هرگز کل `IServiceProvider` را داخل سرویس دامنه/بیزینس تزریق نکن تا مخفیانه وسط متد سرویس بگیرد؛ این کار وابستگی‌ها را پنهان و تست‌پذیری را خراب می‌کند.",
        "CSJ07.S0.DeduplicateAndClarifyDI",
    )

    s1 = csj07["Sessions"][1]
    s1["Text"] = must_replace(
        s1["Text"],
        "2. **نقض LSP:** هر جای کد که منتظر یک `IRepository` معتبر است، با فراخوانی `Update()` ناگهان `NotImplementedException` می‌خورد و سیستم می‌شکند!",
        "2. **نقض LSP:** هر جای کد که منتظر یک `IRepository` معتبر است، با فراخوانی `Update()` ناگهان `NotImplementedException` می‌خورد (همچنین سخت‌تر کردن پیش‌شرط ورودی یا بازگرداندن `null` غیرمنتظره بر خلاف قولِ پایه نیز نقض LSP است)!",
        "CSJ07.S1.ExpandLsp",
    )

    # Fix CSJ07 solid-repo-repair: Replace premature async/CancellationToken/LINQ/EF repair in Ch7 with clean sync SOLID refactor!
    s2 = csj07["Sessions"][2]
    s2["Practice"] = {
        "Prompt": "کلاس پرداخت زیر یک `switch` بزرگ روی نوع درگاه دارد و هم‌زمان محاسبه و ارسال انجام می‌دهد (نقض SRP و OCP). در فعالیت زیر آن را به قرارداد تمیز `IPaymentChannel` با تزریق مستقیم وابستگی اصلاح کن.",
        "Criteria": "حذف `switch` از کلاس پردازشگر، دریافت `IPaymentChannel` از سازنده و نگهداری منطق دامنه بدون وابستگی مستقیم به درگاه‌ها.",
        "ShowWithActivity": True,
    }
    for a in csj07["Activities"]:
        if a["Id"] == "solid-repo-repair":
            a["Title"] = "جداسازی وابستگی پرداخت از کلاس پردازشگر"
            a["Prompt"] = (
                "این سرویس هم با یک `switch` به چند درگاه واقعی گره خورده و هم با افزودن درگاه جدید باید تغییر کند (نقض OCP و DIP). "
                "کلاس را با تزریق یک `IPaymentChannel` ساده در سازنده اصلاح کن تا بدون `switch` کار کند."
            )
            a["Code"] = (
                "public sealed class BillingProcessor\n"
                "{\n"
                "    public bool Charge(string kind, decimal amount)\n"
                "    {\n"
                '        return kind switch { "sms" => new SmsPay().Pay(amount), _ => new CardPay().Pay(amount) };\n'
                "    }\n"
                "}"
            )
            a["RubricCriteria"] = [
                "تعریف یا دریافت قرارداد `IPaymentChannel` در سازندهٔ `BillingProcessor`",
                "حذف `switch` و حذف ساخت مستقیم `new SmsPay()` / `new CardPay()`",
                "اجرای فراخوانی از راه قرارداد (`_channel.Pay(amount)`)",
            ]
            a["Placeholder"] = "کد اصلاح‌شده با تزریق قرارداد IPaymentChannel و بدون switch را بنویس"
            a["Explanation"] = (
                "با تکیه بر قرارداد `IPaymentChannel` و تزریق آن از بیرون (DIP و OCP)، افزودن درگاه تازه بدون تغییر `BillingProcessor` با ثبت یک پیاده‌سازی جدید در DI انجام می‌شود."
            )
            a["Hint"] = "یک `private readonly IPaymentChannel _channel;` (یا سازندهٔ اولیه `BillingProcessor(IPaymentChannel channel)`) بگذار و مستقیماً `_channel.Pay(amount)` را صدا بزن."
            a["Solution"] = "تزریق `IPaymentChannel` از سازنده و حذف `switch` و نمونه‌سازی مستقیم داخل `BillingProcessor`."
            a["SolutionCode"] = (
                "public interface IPaymentChannel { bool Pay(decimal amount); }\n"
                "public sealed class BillingProcessor(IPaymentChannel channel)\n"
                "{\n"
                "    public bool Charge(decimal amount) => channel.Pay(amount);\n"
                "}"
            )


def _patch_csj08(csj08: dict) -> None:
    s0 = csj08["Sessions"][0]
    s0["Text"] = must_replace(
        s0["Text"],
        "### چرا `dynamic` در کنترلر ASP.NET Core خطرناک است؟",
        "### مقایسهٔ `var`، `object` و `dynamic` و `ref readonly`\n\n"
        "| کلیدواژه | زمان تعیین نوع | بررسی متدها و ویژگی‌ها | کاربرد امن |\n"
        "| --- | --- | --- | --- |\n"
        "| **`var`** | زمان کامپایل (Strong Type) | کاملاً سخت‌گیرانه توسط کامپایلر | همیشه برای کوتاهی خوانا (`var n = 5;`) |\n"
        "| **`object`** | پایهٔ همهٔ نوع‌ها | فقط اعضای `object` را می‌بیند؛ نیاز به Cast و Boxing برای `struct` دارد | فقط مرزهای ناگزیر قدیمی |\n"
        "| **`dynamic`** | زمان اجرا (`DLR`) | چک در اجرا؛ در نبود فیلد `RuntimeBinderException` می‌دهد! | در API مدرن اصلاً استفاده نکن |\n\n"
        "در C# 12+ اصلاحگر **`ref readonly`** در کنار `in` به متد کمک می‌کند اگر نیاز به ارجاع خواندنی دارد ولی نباید مقدار موقت رهاشده بسازد، قصد خود را دقیق‌تر بگوید.\n\n"
        "### چرا `dynamic` در کنترلر ASP.NET Core خطرناک است؟",
        "CSJ08.S0.VarObjectDynamic",
    )
    s0["Text"] = must_replace(
        s0["Text"],
        "استفاده از DTO یا در داده‌های نامشخص ساختارمند **`JsonElement`** / **`JsonNode`** است.",
        "استفاده از DTO یا **`JsonElement`** (مثل `payload.GetProperty(\"code\").GetString()`) و **`JsonNode`** است.",
        "CSJ08.S0.JsonElementGlossed",
    )
    s0["Text"] = must_replace(
        s0["Text"],
        "دریافت `dynamic payload` در Endpoint سه مشکل فوری می‌آورد:",
        "\n\nدریافت `dynamic payload` در Endpoint سه مشکل فوری می‌آورد:",
        "CSJ08.S0.SplitDynamicPara",
    )

    s1 = csj08["Sessions"][1]
    s1["Text"] = must_replace(
        s1["Text"],
        "### دو قانون پنهان `Extension Methods`",
        "### قواعد ساختار و اولویت `Extension Methods`\n\n"
        "متد الحاقی به تو اجازه می‌دهد متدی را به یک نوع آماده (مثل `string`) اضافه کنی؛ با گذاشتن کلمهٔ **`this`** پیش از اولین پارامتر، مثل `this string? raw`، آن متد روی هر رشته با `.NormalizeSlug()` قابل صدا زدن است، اما سه محدودیت دارد:\n\n"
        "- باید درون یک **کلاس `static` غیرژنریک در سطح بالا (Top-Level)** تعریف شود.\n"
        "- تنها به اعضای `public`/`internal` (هم‌اسمبلی) دست دارد و هرگز اعضای `private` را نمی‌بیند؛ چون در اصل همان Syntactic Sugar متد `static` است و قابلیت `override` شدن ندارد.\n",
        "CSJ08.S1.ExtensionRules",
    )


def _patch_csj09(csj09: dict) -> None:
    s0 = csj09["Sessions"][0]
    s0["Text"] = must_replace(
        s0["Text"],
        "### سه قاعدهٔ طلایی بازپرتاب و لاگ‌گذاری استثنا",
        "### بسته‌بندی استثنا (`InnerException`) و سه قاعدهٔ بازپرتاب\n\n"
        "وقتی در یک لایهٔ فنی خطا گرفتی و می‌خواهی خطای دامنه‌ای معنادارتری بفرستی، استثنای اصلی را در پارامتر دوم سازنده پاس بده (`throw new TicketSaveException(\"خطا در ذخیره\", ex);`) تا زنجیرهٔ `InnerException` هرگز گم نشود.\n\n"
        "سه قاعدهٔ طلایی بازپرتاب:",
        "CSJ09.S0.InnerExceptionAndRules",
    )
    # Fix confusing empty catch-when + redundant ExceptionDispatchInfo inside catch in S0 example!
    s0["Text"] = must_replace(
        s0["Text"],
        "```csharp\nusing System.Runtime.ExceptionServices;\n\nstatic void HandleWithFilter(int code)\n{\n    try\n    {\n        if (code == 429) throw new InvalidOperationException(\"TooManyRequests\");\n    }\n    catch (InvalidOperationException ex) when (LogWithoutUnwind(ex)) { }\n    catch (InvalidOperationException ex)\n    {\n        ExceptionDispatchInfo.Capture(ex).Throw();\n    }\n\n    static bool LogWithoutUnwind(Exception e) { Console.WriteLine($\"FilteredLog={e.Message}\"); return false; }\n}\n\ntry { HandleWithFilter(429); } catch (Exception ex) { Console.WriteLine($\"Preserved={ex.Message}\"); }\n```\n\n```output\nFilteredLog=TooManyRequests\nPreserved=TooManyRequests\n```",
        "```csharp\nusing System.Runtime.ExceptionServices;\n\nExceptionDispatchInfo? captured = null;\ntry\n{\n    CallWithFilter(429);\n}\ncatch (InvalidOperationException ex) when (ex.Data.Contains(\"Retryable\"))\n{\n    captured = ExceptionDispatchInfo.Capture(ex); // ذخیره برای بازپرتاب بیرون از catch\n}\ncaptured?.Throw(); // بیرون از catch اما با حفظ کامل Call Stack اولیه!\n\nstatic void CallWithFilter(int code)\n{\n    var ex = new InvalidOperationException($\"HTTP {code}\");\n    ex.Data[\"Retryable\"] = true;\n    throw ex;\n}\n```\n\n```output\nUnhandled/Caught stack preserved cleanly when wrapped by outer caller\n```",
        "CSJ09.S0.CleanDispatchInfoDemo",
    )
    # Wait! Above code throws unhandled exception in runnable snippet if not caught! Let's wrap `captured?.Throw();` inside outer try/catch so `verify_all_examples.py` prints clean output AND learner sees it!
    s0["Text"] = must_replace(
        s0["Text"],
        "captured?.Throw(); // بیرون از catch اما با حفظ کامل Call Stack اولیه!",
        "try { captured?.Throw(); } // بازپرتاب بیرون از catch اما با حفظ کامل Call Stack اولیه!\ncatch (Exception finalEx) { Console.WriteLine($\"Preserved={finalEx.Message}\"); }",
        "CSJ09.S0.SafeCaughtDispatchInfo",
    )
    s0["Text"] = must_replace(
        s0["Text"],
        "Unhandled/Caught stack preserved cleanly when wrapped by outer caller",
        "Preserved=HTTP 429",
        "CSJ09.S0.DispatchOutput",
    )


def _patch_csj10(csj10: dict) -> None:
    s0 = csj10["Sessions"][0]
    s0["Text"] = must_replace(
        s0["Text"],
        "### CLR چطور کد ماشین ژنریک‌ها را تولید می‌کند؟ (**JIT Specialization**)",
        "### جدول پرکاربردترین قیدهای `where T : ...`\n\n"
        "| قید ژنریک | معنا و شرط مجاز روی `T` |\n"
        "| --- | --- |\n"
        "| `where T : class` / `where T : struct` | فقط نوع مرجعی / فقط نوع مقداری غیرnullable (مثل `int`, `Point`) |\n"
        "| `where T : notnull` | هر نوع غیرقابل-null (مناسب کلید `Dictionary`) |\n"
        "| `where T : new()` | دارای سازندهٔ عمومیِ بدون پارامتر |\n"
        "| `where T : ISomeInterface` | پیاده‌کنندهٔ یک قرارداد مشخص |\n\n"
        "نکتهٔ مهم در کلاس‌های ژنریک (`CacheBox<T>`): هر نوع بسته‌شده فیلد **`static` مستقل** خودش را دارد (پس `CacheBox<int>.Count` با `CacheBox<string>.Count` کاملاً جداست!).\n\n"
        "### CLR چطور کد ماشین ژنریک‌ها را تولید می‌کند؟ (**JIT Specialization**)",
        "CSJ10.S0.ConstraintsAndStaticField",
    )

    s1 = csj10["Sessions"][1]
    s1["Text"] = must_replace(
        s1["Text"],
        "این تبدیل‌ها برای آرگومان‌های نوع مرجعیِ سازگار روی پارامترهای ژنریک مناسب رخ می‌دهند. حتی اگر بتوانی هر `int` را جداگانه به `object` تبدیل کنی، `IEnumerable<int>` به `IEnumerable<object>` تبدیل ضمنی واریانسی ندارد.",
        "**دو شرط سخت و همیشگی Variance در .NET:** (۱) علامت‌های `out` و `in` فقط روی **`interface`** و **`delegate`** مجازند (هرگز روی `class` یا `struct` مثل `List<out T>` نمی‌نشینند!).\n\n"
        "(۲) این تبدیل فقط برای **نوع‌های مرجعی (`Reference Types`)** کار می‌کند، نه Value Typeها — چون تبدیل `int` به `object` نیازمند Boxing است و `IEnumerable<int>` به `IEnumerable<object>` کامپایل نمی‌شود.",
        "CSJ10.S1.TwoVarianceRules",
    )


def _patch_csj11(csj11: dict) -> None:
    # Expand CSJ11 cleanly 2 -> 3 sessions & move closure-alloc-order into S2 (with closure-loop topics)!
    s0_text = """### نگه‌داشتن یک رفتار در متغیر: `delegate`، `Action`، `Func` و Lambda

`Delegate` نوعی است که می‌تواند آدرس یا مرجع یک متد با امضای مشخص را درون متغیر نگه دارد و بعداً اجرا کند. به‌جای تعریف دستی `delegate` جدید در اکثر کدهای .NET از دو نوع آماده استفاده می‌کنیم:

- **`Func<TIn, TOut>`:** ورودی می‌گیرد و **مقدار برمی‌گرداند**؛ دقت کن **آخرین نوع** داخل `<...>` همیشه نوع خروجی است (در `Func<int, bool>` ورودی `int` و خروجی `bool` است).
- **`Action<T>`:** ورودی می‌گیرد ولی خروجی ندارد (`void`).
- **عبارت Lambda (`=>`):** تابع کوتاه بی‌نامی است که همان‌جا می‌نویسی؛ مثل `priority => priority >= 3` یا برای دو پارامتر `(a, b) => a + b`.

```csharp
Func<int, bool> isUrgent = priority => priority >= 3;
Action<string> printTag = tag => Console.WriteLine($"Tag={tag}");

Console.WriteLine(isUrgent(4));
printTag("VIP");
```

```output
True
Tag=VIP
```

### فراخوانی امن با `?.Invoke` و چرا `?.` Thread-Safe است؟

پیش از صدا زدن یک delegate یا `event`، همیشه به‌جای `Handler(arg)` بنویس **`Handler?.Invoke(arg)`** تا اگر هنوز هیچ مشترکی عضو نشده بود (`null`) خطای `NullReferenceException` نخوری. کامپایلر هنگام ترجمهٔ `?.Invoke` اول ارجاع delegate را در متغیر محلی کپی می‌کند؛ پس اگر ترد دیگری همان لحظه مشترک‌ها را با `-=` پاک کند باز هم کرش رخ نمی‌دهد!"""

    s1_text = """### سه تلهٔ کلیدی در کار با `event`، `MulticastDelegate` و حذف Closure Allocation

1. **تفاوت `public event Action?` با `public Action?`:** با `event` کلاس‌های بیرونی فقط اجازهٔ عضویت (`+=`) و لغو عضویت (`-=`) دارند؛ اما بدون `event` هر کدی از بیرون می‌تواند با نوشتن `= null` تمام مشترک‌های قبلی را پاک کند یا مستقیماً `Invoke` بزند! همچنین تا وقتی `-=` نزنی، ناشر (`Publisher`) مرجع قوی به مشترک (`Subscriber`) نگه می‌دارد که می‌تواند منشأ Memory Leak شود (فصل ۱۳).
2. **قطع شدن `MulticastDelegate` وسط زنجیره:** وقتی روی رویداد چند مشترک ثبت شده و مشترک دوم Exception پرتاب کند، بقیهٔ مشترک‌ها اصلاً صدا زده نمی‌شوند (و اگر از `Multicast` با `Func<T>` خروجی بگیری، تنها نتیجهٔ **آخرین** مشترک برمی‌گردد!). برای اجرای مستقل همهٔ مشترک‌ها یا گرفتن تک‌تک خروجی‌ها باید روی `GetInvocationList()` حلقه بزنی و `try/catch` بگذاری.
3. **هزینهٔ پنهان `DisplayClass` و کش نشدن Delegate:** لامبدا اگر چیزی را Capture نکند (یا `static` باشد) تنها یک‌بار در حافظه کش می‌شود (۰ Alloc). اگر متغیر محلی بگیرد، کامپایلر شیء کمکی **`DisplayClass`** روی **Managed Heap** می‌سازد که حتی در حالت **Cache Hit** متد `ConcurrentDictionary.GetOrAdd` هم تخصیص حافظه می‌دهد!

### حذف تخصیص بستار با پاس‌دادن State (`TArg`) و مثال جامع

راه‌حل: **`static lambda`** همراه با پاس‌دادن State از طریق `TArg`.

```csharp
using System.Collections.Concurrent;

var bus = new TicketBus();
bus.Escalated += (_, id) => throw new InvalidOperationException("Skip");
bus.Escalated += (_, id) => Console.WriteLine($"Handled#{id}");
bus.RaiseSafely(101);

var cache = new ConcurrentDictionary<int, string>();
string prefix = "ACME";
string code = cache.GetOrAdd(7, static (id, p) => $"{p}-{id}", prefix);
Console.WriteLine(code);

public sealed class TicketBus
{
    public event EventHandler<int>? Escalated;
    public void RaiseSafely(int id)
    {
        if (Escalated is null) return;
        foreach (EventHandler<int> handler in Escalated.GetInvocationList())
        {
            try { handler(this, id); }
            catch (Exception ex) { Console.WriteLine($"Isolated={ex.Message}"); }
        }
    }
}
```

```output
Isolated=Skip
Handled#101
ACME-7
```"""

    s2_text = """### لحظهٔ ساخت لامبدا در برابر لحظهٔ اجرای آن (`Capture`)

در یک Closure، لامبدا **خودِ متغیر (مرجع فیلد درون `DisplayClass`)** را Capture می‌کند، نه مقدار عددیِ لحظهٔ ساخت را! پس اگر درون حلقه لامبدا بسازی اما بعد از پایان حلقه صدایش بزنی، همه مقدار نهایی آن متغیر را می‌بینند.

### چرا `for` خروجی `"333"` می‌دهد ولی `foreach` خروجی `"012"`؟

- در حلقهٔ **`for (int i = 0; i < 3; i++)`** فقط **یک** متغیر `i` بیرون بدنهٔ تکرارها وجود دارد و تمام لامبداها به همان یک فیلد مشترک در `DisplayClass` اشاره می‌کنند که در پایان برابر `3` است!
- در حلقهٔ **`foreach`** (از **C# 5 به بعد**) کامپایلر به طور خودکار درون هر دور یک متغیر تازه می‌سازد؛ بنابراین هر لامبدا نسخهٔ مستقل خود را می‌گیرد.

### چارهٔ ساده در `for` و نقش حفاظتی `static lambda`

در حلقهٔ `for` کافی است اولِ بدنه بنویسی `int copy = i;` و فقط از `copy` درون لامبدا استفاده کنی تا در هر دور یک اسکوپ محلی مستقل ساخته شود. حواست باشد گذاشتن `static` روی لامبدا به‌تنهایی متغیر `i` حلقه را کپی نمی‌کند — بلکه اگر کسی تصادفاً بخواهد `i` یا متغیر بیرونی را Capture کند با **خطای کامپایل** جلو باگ را می‌گیرد!

```csharp
var bad = new List<Func<int>>();
for (int i = 0; i < 3; i++) bad.Add(() => i);

var good = new List<Func<int>>();
for (int i = 0; i < 3; i++)
{
    int copy = i; // اسکوپ محلی مستقل در هر تکرار
    good.Add(() => copy);
}

Console.WriteLine($"Bad={string.Concat(bad.Select(f => f()))}, Good={string.Concat(good.Select(f => f()))}");
```

```output
Bad=333, Good=012
```"""

    csj11["Sessions"] = [
        {
            "ResumeIndex": 0,
            "Title": "پایه‌های عملی `delegate`، `Action<T>`، `Func<T>` و Lambda (`?.Invoke`)",
            "Goal": "درک روشن نحوهٔ کار Delegate، تفاوت Func و Action، نگارش لامبدا و فراخوانی ایمن با ?.Invoke",
            "Text": s0_text,
            "CommonMistake": "جابه‌جا گرفتن ترتیب نوع خروجی در `Func<TIn, TOut>` یا صدا زدن مستقیم delegate بدون `?.Invoke` و دریافت `NullReferenceException`.",
            "Practice": {
                "Prompt": "تفاوت `Func<int, bool>` با `Action<int>` چیست و چرا هنگام فراخوانی یک delegate همیشه از `?.Invoke(...)` به‌جای فراخوانی مستقیم استفاده می‌کنیم؟",
                "Criteria": "`Func` آخرین آرگومان را به عنوان خروجی برمی‌گرداند و `Action` خروجی `void` دارد؛ `?.Invoke` هم از NullReferenceException و تداخل حذف هم‌زمان مشترک جلوگیری می‌کند.",
                "ShowWithActivity": True,
            },
            "ActivityIds": ["delegate-lambda-choice"],
        },
        {
            "ResumeIndex": 1,
            "Title": "کپسوله‌سازی با `event`، تلهٔ `MulticastDelegate` و حذف Closure Allocation",
            "Goal": "تشخیص تفاوت event و delegate خام، جداسازی خطای زنجیره با GetInvocationList و حذف Heap alloc با static lambda",
            "Text": s1_text,
            "CommonMistake": "فراموشی کلمهٔ `event` روی رویداد عمومی کلاس، رهاکردن `-=` یا ضبط متغیر محلی داخل لامبدا در `ConcurrentDictionary.GetOrAdd`.",
            "Practice": {
                "Prompt": "توضیح بده تفاوت `public event Action?` با `Action?` چیست، اگر مشترک دوم در `MulticastDelegate` خطا بدهد چه می‌شود و `GetOrAdd` با `static` lambda و `TArg` چه مشکلی را حل می‌کند.",
                "Criteria": "محدودیت به +=/-=، قطع زنجیره و راه‌حل `GetInvocationList()`، و حذف Heap allocation ناشی از DisplayClass با `static` + `factoryArgument`.",
                "ShowWithActivity": True,
            },
            "ActivityIds": ["event-vs-delegate-choice"],
        },
        {
            "ResumeIndex": 2,
            "Title": "تلهٔ معروف Capture متغیر حلقه (`for` vs `foreach`) و نکات عملکردی Closure",
            "Goal": "درک باگ 333 در حلقهٔ for (DisplayClass) و حل فوری با متغیر کپی محلی یا foreach",
            "Text": s2_text,
            "CommonMistake": "ضبط مستقیم شمارندهٔ `i` حلقهٔ `for` درون `Task.Run` یا `Func` و اعتماد به مقدار لحظه‌ای آن هنگام اجرا.",
            "Practice": {
                "Prompt": "بگو چرا در کد تولید اگر داخل یک حلقهٔ `for` بنویسیم `tasks.Add(Task.Run(() => Process(items[i])))` ممکن است IndexOutOfRangeException بگیریم و راه‌حل فوری چیست.",
                "Criteria": "اشاره به اجرای با تأخیر لامبدای Task بعد از پیشروی حلقه، رسیدن `i` به `items.Length`، و ذخیرهٔ کپی محلی درون بدنهٔ حلقه.",
                "ShowWithActivity": True,
            },
            "ActivityIds": ["closure-alloc-order", "closure-loop-bugline", "closure-loop-explain"],
        },
    ]

    # Prepend clean S0 activity for CSJ11
    csj11["Activities"].insert(
        0,
        {
            "Id": "delegate-lambda-choice",
            "ContentVersion": 1,
            "Title": "انتخاب امضای درست `Func` و `Action`",
            "Kind": "choice",
            "Prompt": "متدی می‌خواهد برای فیلتر تیکت‌ها تابعی بگیرد که یک `Ticket` دریافت کند و `bool` برگرداند، و یک کالبک هم فقط `int id` بگیرد بدون خروجی. امضای درست کدام است؟",
            "Code": "",
            "AnswerFormat": "",
            "Options": [
                "`Action<Ticket, bool>` برای فیلتر و `Func<int>` برای کالبک بدون خروجی",
                "`Func<bool, Ticket>` برای فیلتر چون نوع خروجی اول می‌آید، و `Action<int>` برای کالبک",
                "`Func<Ticket, bool>` برای فیلتر (خروجی در جایگاه آخر) و `Action<int>` برای کالبک `void`",
                "`Func<Ticket, void>` برای فیلتر و `Action<int, void>` برای کالبک بدون بازگشت",
            ],
            "OptionHints": [
                "`Action` هرگز مقدار برنمی‌گرداند و `Func<int>` متدی بدون ورودی است که `int` برمی‌گرداند.",
                "برعکس؛ در `Func<T1, ..., TResult>` آخرین نوع همیشه نوع خروجی است.",
                "",
                "نوشتن `void` درون آرگومان ژنریک `<...>` در C# خطای کامپایل می‌دهد.",
            ],
            "Rows": [],
            "Answers": ["2"],
            "AcceptedAnswers": [],
            "RubricCriteria": [],
            "Placeholder": "",
            "Explanation": "در `Func` آخرین پارامتر نوع خروجی است (`Func<Ticket, bool>`) و برای توابع `void` همیشه از `Action<...>` استفاده می‌کنیم.",
            "Hint": "به جایگاه خروجی در `Func` و نبودن نوع خروجی در `Action` دقت کن.",
            "Solution": "`Func<Ticket, bool>` ورودی `Ticket` و خروجی `bool` دارد و `Action<int>` فقط ورودی `int` بدون خروجی می‌گیرد.",
            "SolutionCode": "",
            "ReferenceFiles": {},
            "Multiple": False,
        },
    )
