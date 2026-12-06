"""Surgical zero-learner + senior-depth patches for CSJ12..CSJ24."""


def must_replace(text: str, old: str, new: str, label: str = "") -> str:
    if old not in text:
        raise AssertionError(f"Pattern not found for {label}: {old[:100]!r}")
    return text.replace(old, new, 1)


def apply(course: dict, by_id: dict[str, dict], assess: dict[str, list]) -> None:
    _patch_csj12(by_id["CSJ12"], assess["CSJ12"])
    _patch_csj13(by_id["CSJ13"], assess["CSJ13"])
    _patch_csj14(by_id["CSJ14"])
    _patch_csj15(by_id["CSJ15"])
    _patch_csj16(by_id["CSJ16"], assess["CSJ16"])
    _patch_csj17(by_id["CSJ17"])
    _patch_csj18(by_id["CSJ18"])
    _patch_csj19(by_id["CSJ19"], assess["CSJ19"])
    _patch_csj20(by_id["CSJ20"])
    _patch_csj21(by_id["CSJ21"], assess["CSJ21"])
    _patch_csj22(by_id["CSJ22"], assess["CSJ22"])
    _patch_csj23(by_id["CSJ23"], assess["CSJ23"])
    _patch_csj24(by_id["CSJ24"])


def _patch_csj12(csj12: dict, csj12_assess: list) -> None:
    s0 = csj12["Sessions"][0]
    s0["Text"] = must_replace(
        s0["Text"],
        "- اگر اندازهٔ تقریبی را می‌دانی حتماً `new List<T>(capacity)` بده.",
        "- `List<T>` با ظرفیتی مثل `0 -> 4 -> 8 -> 16` رشد می‌کند؛ اگر اندازهٔ تقریبی را می‌دانی حتماً `new List<T>(capacity)` (یا `.EnsureCapacity`) بده تا کپی‌های تکراری و عبور ناخواسته از LOH حذف شود. از **`CollectionsMarshal.AsSpan(list)`** نیز در مسیر داغ بدون تغییر اندازه برای خواندن مستقیم استفاده می‌شود.",
        "CSJ12.S0.ListGrowth",
    )
    s0["Text"] = must_replace(
        s0["Text"],
        "تبدیل جست‌وجوی حلقهٔ تو در تو (`list.Contains` با `O(n*m)`) به **`HashSet<T>`** کل هزینه را خطی و بسیار سریع (`O(1)`) می‌کند. درون دیکشنری کلید به یکی از **Bucket**ها می‌افتد؛ اما یک نکتهٔ مهم امنیتی وجود دارد:",
        "تبدیل جست‌وجوی حلقهٔ تو در تو (`list.Contains` با `O(n*m)`) به **`HashSet<T>`** کل هزینه را خطی و بسیار سریع (`O(1)`) می‌کند.\n\n"
        "درون دیکشنری، آرایهٔ `_buckets` به `_entries` اشاره دارد و تغییر هم‌زمان بدون قفل می‌تواند ساختار زنجیری را خراب و حلقهٔ بی‌نهایت (`CPU 100%`) بسازد! همچنین در `.NET 9+` برای جست‌وجوی متن بدون ساخت رشتهٔ تازه روی کلیدهای رشته‌ای، متد **`GetAlternateLookup<ReadOnlySpan<char>>()`** معرفی شده است:",
        "CSJ12.S0.AlternateLookupAndThreadSafety",
    )

    s1 = csj12["Sessions"][1]
    s1["Text"] = must_replace(
        s1["Text"],
        "| `ImmutableDictionary` / **`IImmutableList`** | ساختار درختی واقعاً تغییرناپذیر (**Persistent Tree**) | هر تغییر نسخهٔ جدید `O(log n)` می‌سازد؛ خواندن کندتر از Dictionary | به اشتراک‌گذاری snapshot بین Threadها با تغییرات متناوب |",
        "| `ImmutableDictionary` / **`IImmutableList`** | ساختار درختی واقعاً تغییرناپذیر (**Persistent AVL Tree**: گره‌های بدون تغییر مشترک می‌مانند) | هر تغییر نسخهٔ جدید `O(log n)` می‌سازد؛ خواندن کندتر از آرایه است (برای دسترسی `O(1)` با تغییر نادر **`ImmutableArray<T>`** انتخاب بهتری است) | به اشتراک‌گذاری snapshot بین Threadها با تغییرات متناوب |",
        "CSJ12.S1.ImmutableAvlAndArray",
    )

    # Fix v1 q0 Option 2/Hint 2 mismatch and v1 q1 sync blockedIds
    csj12_assess[1][0]["OptionHints"][2] = (
        "`Contains` یک متد کاملاً مدیریت‌شده در C# است نه فراخوانی C++؛ مشکل اصلی‌اش جست‌وجوی خطی O(n*m) درون حلقه است."
    )
    csj12_assess[1][1]["Code"] = (
        "List<int> blockedIds = repo.GetBlockedUserIds();\n"
        "var active = new List<Ticket>(tickets.Count);\n"
        "foreach (var t in tickets)\n"
        "    if (!blockedIds.Contains(t.AuthorId))\n"
        "        active.Add(t);"
    )

    # Fix v3 q0 prompt, options, hints & factual feedback accurately
    csj12_assess[3][0] = {
        "Skill": "ساختار داخلی کالکشن‌ها",
        "Prompt": "تفاوت واقعی برگرداندن `ReadOnlyDictionary` (نمای فقط‌خواندنی) با `ImmutableDictionary` (کالکشن تغییرناپذیر) در یک سرویس چیست؟",
        "Answer": "2",
        "Feedback": "نمایی که با `AsReadOnly()` می‌سازی فقط روش تغییر را از روی قرارداد مصرف‌کننده مخفی می‌کند، اما تغییر در دیکشنریِ مالک همچنان دیده می‌شود؛ تنها `Immutable` و `Frozen` واقعاً مستقل و تغییرناپذیرند.",
        "Options": [
            "`ReadOnlyDictionary` برای هر بار اضافه کردن داده کل جدول را از نو می‌سازد",
            "هر دو دقیقاً یکسان‌اند و جلوی تغییر محتوا توسط خود کلاسِ مالک را هم می‌گیرند",
            "`ReadOnly` تنها یک نمای خواندنی روی منبع مالک است؛ `Immutable` با ساختار درختی مستقل تغییرناپذیر می‌ماند",
            "`ImmutableDictionary` نسبت به دیکشنری معمولی همیشه حافظهٔ بسیار کمتری مصرف می‌کند",
        ],
        "Kind": "choice",
        "OptionHints": [
            "ساختن نمای `ReadOnly` اصلاً داده‌ها را کپی نمی‌کند و فقط یک Wrapper سبک روی همان دیکشنری می‌سازد.",
            "نمای `ReadOnlyDictionary` جلوی `.Add` مصرف‌کننده را می‌گیرد، اما خود مالکِ منبع هنوز می‌تواند دادهٔ زیرین را تغییر بدهد.",
            "",
            "`ImmutableDictionary` به دلیل درخت متوازن (`O(log n)`) و گره‌های اضافه هم رم بیشتری می‌برد و هم کندتر از `Dictionary` عادی است.",
        ],
    }


def _patch_csj13(csj13: dict, csj13_assess: list) -> None:
    csj13["Prerequisites"] = ["CSJ01", "CSJ07", "CSJ11", "CSJ12"]
    s0 = csj13["Sessions"][0]
    s0["Text"] = must_replace(
        s0["Text"],
        "با آستانهٔ پیش‌فرض، شیء با اندازهٔ کل **۸۵٬۰۰۰ بایت یا بزرگ‌تر** (`byte[85_000]` یا آرایهٔ **`char[42_500]`**) به‌طور خودکار وارد **LOH (Large Object Heap)** می‌شود که جزئی از نسل ۲ است و به دلیل هزینهٔ جابه‌جایی بلوک‌های بزرگ به صورت عادی **Compact (فشرده)** نمی‌شود! تخصیص پرتکرار بافرهای بزرگ ممکن است فضای آزاد را به حفره‌های کوچک تبدیل کند (**Fragmentation**) و فشار حافظه یا خطر `OutOfMemoryException` را بالا ببرد.",
        "با آستانهٔ پیش‌فرض، شیء با اندازهٔ کل **۸۵٬۰۰۰ بایت یا بزرگ‌تر** (`byte[85_000]` یا آرایهٔ **`char[42_500]`**) به‌طور خودکار وارد **LOH (Large Object Heap)** می‌شود (جزئی از نسل ۲ با عدد نسل `2`؛ چون به چرخهٔ نسل ۲ وصله شده، نسل جداگانهٔ ۳ نداریم!).\n\n"
        "LOH به‌طور عادی **Compact (چسباندن فضاهای آزاد)** نمی‌شود؛ پس حفره‌های تکه‌تکه (**Fragmentation**) جلوی جای‌گرفتن آرایهٔ بزرگ را می‌گیرند و حتی با وجود رم خالی باعث `OutOfMemoryException` می‌شوند (تنها با `CompactOnce` می‌توان فشرده‌سازی خواست). برای بافرهای Pin‌شده هم از .NET 5+ هیپ اختصاصی **POH (`GC.AllocateArray<byte>(len, pinned: true)`)** داریم.",
        "CSJ13.S0.LohGenAndPoh",
    )
    s0["Text"] = must_replace(
        s0["Text"],
        "همچنین اگر بافرهای بومی (مثل Image Processing، Native DLL یا PDF Engine) آزاد نشوند، **Unmanaged Memory** سرور را خارج از کنترل مستقیم GC پر می‌کنند!",
        "### نکتهٔ مدرن `.NET 9/10`: **DATAS** و انتخاب Server vs Workstation GC\n\n"
        "- **Workstation GC** برای اپ‌های تک‌کاربره (وقفهٔ کوتاه) و **Server GC** برای بک‌اند (یک Heap به‌ازای هر هستهٔ CPU برای حداکثر Throughput) است؛ دقت کن در ژنریشن‌های بالا، CLR با جدول نشانگر **Card Table / Write Barrier** بدون اسکن کل نسل ۲ رفرنس‌های نسل ۲ به نسل ۰ را سریع می‌یابد.\n"
        "- در `.NET 9/10` ویژگی **`DATAS` (Dynamic Adaptation To Application Sizes)** به‌صورت پیش‌فرض روی Server GC فعال است تا درون کانتینر **Docker / Kubernetes** تعداد Heapها و سقف رم پویا با بار واقعی و **`DOTNET_GCHeapHardLimit`** تنظیم شود و پاد سرور بی‌مورد **OOMKill** نشود! همچنین بافرهای C++/PDF آزادنشده در **Unmanaged Memory** خارج از کنترل مستقیم GC رم را پر می‌کنند.",
        "CSJ13.S0.DatasAndServerGc",
    )

    s1 = csj13["Sessions"][1]
    s1["Text"] = must_replace(
        s1["Text"],
        "تا وقتی `-=` نزنی یا `Dispose` نکنی، تمام اشیای مشترک برای همیشه در رم می‌مانند!",
        "تا وقتی `-=` نزنی یا `Dispose` نکنی، تمام اشیای مشترک برای همیشه در رم می‌مانند (در طراحی‌های خاص برای پیوند سست بدون نگه‌داشتن مرجع قوی از **`WeakReference`** / الگوی **Weak Event** هم استفاده می‌کنند).",
        "CSJ13.S1.WeakEventGloss",
    )

    s2 = csj13["Sessions"][2]
    s2["Text"] = must_replace(
        s2["Text"],
        "**نکتهٔ حیاتی امنیتی و درستی:** طول آرایهٔ برگشتی از `Rent(1024)` ممکن است **بزرگ‌تر** از ۱۰۲۴ باشد (مثلاً `1024` یا `2048`) و اگر دادهٔ حساس داشته باید هنگام برگشت **`clearArray: true`** بدهی و فقط روی برشِ واقعی **`buf.AsSpan(0, bytesRead)`** (با **`Span<T>`** یا نمای بدون کپی روی بخشی از آرایه — فصل ۲۴) کار کنی!",
        "- **طول سطلی و پاک‌سازی ایمن:** آرایهٔ `Rent(1024)` ممکن است بزرگ‌تر (مثلاً `2048`) و حاوی بایت‌های قبلی باشد؛ پس فقط برشِ **`buf.AsSpan(0, bytesRead)`** را بخوان و اگر دادهٔ حساس داشت با **`clearArray: true`** برگردان.\n"
        "- **خط قرمز `ArrayPool.Shared`:** آرایه را هرگز **دوبار `Return`** نکن و پس از `Return` دوباره به آن دست نزن (منجر به فساد خاموش داده بین دو کاربر هم‌زمان می‌شود!). همچنین درخواست‌های بزرگ‌تر از حدود **۱ مگابایت** در `ArrayPool<byte>.Shared` کش نمی‌شوند و بهتر است با Streaming یا `RecyclableMemoryStream` مدیریت شوند.",
        "CSJ13.S2.ArrayPoolCaveats",
    )

    # Make gc-pool-bugline synchronous (CSJ13 is before CSJ19!)
    for act in csj13["Activities"]:
        if act["Id"] == "gc-pool-bugline":
            act["Code"] = (
                "byte[] buffer = ArrayPool<byte>.Shared.Rent(1024);\n"
                "try {\n"
                "    int read = stream.Read(buffer, 0, 1024);\n"
                "    target.Write(buffer, 0, buffer.Length);\n"
                "} finally {\n"
                "    ArrayPool<byte>.Shared.Return(buffer, clearArray: true);\n"
                "}"
            )
            act["Solution"] = "نوشتن `target.Write(buffer, 0, read);` (یا `buffer.AsSpan(0, read)`) به‌جای ارسال کل `buffer.Length`."

    # Accept Return(buffer, clearArray: true) in CSJ13 v2 q1!
    q21 = csj13_assess[2][1]
    q21["AcceptedAnswers"] = list(
        dict.fromkeys(
            q21.get("AcceptedAnswers", [])
            + [
                "finally { ArrayPool<byte>.Shared.Return(buffer, clearArray: true); }",
                "finally { ArrayPool<byte>.Shared.Return(buffer, true); }",
                "ArrayPool<byte>.Shared.Return(buffer, clearArray: true);",
                "ArrayPool<byte>.Shared.Return(buffer, clearArray: true)",
            ]
        )
    )


def _patch_csj14(csj14: dict) -> None:
    # S0: Clarify using var scope trap + DI external-instance ownership trap + remove premature _cts or clarify
    s0 = csj14["Sessions"][0]
    s0["Text"] = must_replace(
        s0["Text"],
        "**قانون کلیدی با DI:** اگر سرویس `DbContext` را از سازندهٔ DI (`Scoped`) می‌گیری، **هرگز** خودت رویش `using` یا `.Dispose()` نگذار! خود کانتینر DI در پایان درخواست HTTP به موقع آن را Dispose می‌کند.",
        "- **مالکیت واقعی در DI:** اگر سرویس `DbContext` را کانتینر DI می‌سازد (`AddScoped`), خود DI پایان Scope آن را Dispose می‌کند؛ اما **اگر خودت شیئی را با `new` بسازی و به‌شکل `services.AddSingleton(myLogger)` پاس بدهی، کانتینر DI مسئول Dispose کردنش نیست** و خودت هنگام Shutdown باید ببندی!\n"
        "- **تلهٔ `using var` در برابر `using (...) { ... }`:** دستور `using var f = File.OpenRead(...);` منبع را تا **انتهای کل متد/بلاک** باز نگه می‌دارد؛ اگر بعد از خواندن فایل ۲۰ ثانیه پردازش شبکه داری، حتماً از بلاکِ محدود `{ ... }` استفاده کن تا فایل فوری آزاد شود.",
        "CSJ14.S0.DiOwnershipAndUsingScope",
    )

    s1 = csj14["Sessions"][1]
    s1["Text"] = must_replace(
        s1["Text"],
        "3. سرانجام در پایان `Dispose()` عمومی حتماً **`GC.SuppressFinalize(this);`** بزن تا به GC بگویی دیگر نیازی به انتقال این شیء به صف Finalization و نگهداشتنش تا چرخهٔ دوم ندارد!",
        "3. سرانجام در پایان `Dispose()` عمومی در کلاس قابل ارث‌بری حتماً **`GC.SuppressFinalize(this);`** بزن تا اگر زیرکلاسی `~Finalizer` اضافه کرد، شیء به صف Finalization نرود (در کلاس‌های `sealed` بدون Finalizer زدن `SuppressFinalize` بی‌اثر و غیرلازم است!).\n"
        "4. متد `Dispose()` باید **Idempotent** باشد (صدازدن تکراری خطا ندهد) و هم‌زمان متدهای عمومی کلاس پس از بسته شدن با **`ObjectDisposedException.ThrowIf(_disposed, this);`** جلوی استفادهٔ اشتباه را بگیرند (در سناریوهای هم‌زمان هم با `Interlocked.Exchange(ref _disposed, 1) == 1` تک‌باره می‌شود).",
        "CSJ14.S1.ObjectDisposedAndFinalizerNotes",
    )
    # Replace misleading sealed class calling GC.SuppressFinalize with real protected virtual Dispose(bool disposing) + SafeHandle snippet!
    s1["Text"] = must_replace(
        s1["Text"],
        "```csharp\n"
        "using Microsoft.Win32.SafeHandles;\n"
        "using System.Runtime.InteropServices;\n\n"
        "using var holder = new NativeHandleHolder();\n"
        "Console.WriteLine(\"SafeHandleGuardOK\");\n\n"
        "public sealed class NativeHandleHolder : IDisposable\n"
        "{\n"
        "    private readonly SafeHandle _handle = new SafeFileHandle(IntPtr.Zero, ownsHandle: false);\n"
        "    private bool _disposed;\n\n"
        "    public void Dispose()\n"
        "    {\n"
        "        if (_disposed) return;\n"
        "        _handle.Dispose();\n"
        "        GC.SuppressFinalize(this);\n"
        "        _disposed = true;\n"
        "    }\n"
        "}\n"
        "```",
        "```csharp\n"
        "using Microsoft.Win32.SafeHandles;\n"
        "using System.Runtime.InteropServices;\n\n"
        "using var holder = new NativeHandleBase();\n"
        "Console.WriteLine(\"SafeHandleGuardOK\");\n\n"
        "public class NativeHandleBase : IDisposable\n"
        "{\n"
        "    private readonly SafeHandle _handle = new SafeFileHandle(IntPtr.Zero, ownsHandle: false);\n"
        "    private bool _disposed;\n\n"
        "    public void Dispose()\n"
        "    {\n"
        "        Dispose(disposing: true);\n"
        "        GC.SuppressFinalize(this);\n"
        "    }\n\n"
        "    protected virtual void Dispose(bool disposing)\n"
        "    {\n"
        "        if (_disposed) return;\n"
        "        if (disposing) _handle.Dispose(); // تنها هنگام true به اشیای مدیریت‌شده دست بزن\n"
        "        _disposed = true;\n"
        "    }\n\n"
        "    public void Use() => ObjectDisposedException.ThrowIf(_disposed, this);\n"
        "}\n"
        "```",
        "CSJ14.S1.RealDisposeBoolPattern",
    )


def _patch_csj15(csj15: dict) -> None:
    s0 = csj15["Sessions"][0]
    s0["Text"] = must_replace(
        s0["Text"],
        "همیشه یک نمونهٔ **`static readonly`** بساز.",
        "همیشه یک نمونهٔ **`static readonly`** بساز (در **.NET 9+** حتی می‌توانی مستقیم از نمونهٔ آمادهٔ **`JsonSerializerOptions.Web`** استفاده کنی که پیش‌فرض camelCase وب دارد و با `.MakeReadOnly()` قفل می‌شود! همچنین توجه کن چرا **`Newtonsoft` با `TypeNameHandling.All` خطرناک است**: می‌تواند به مهاجم اجازهٔ ساخت اشیای دلخواه و اجرای کد (**RCE**) بدهد؛ درحالی‌که `[JsonDerivedType]` در STJ تنها فهرست سفید صریح را می‌پذیرد).",
        "CSJ15.S0.WebSingletonAndRce",
    )

    s1 = csj15["Sessions"][1]
    s1["Text"] = must_replace(
        s1["Text"],
        "برای کلاس کنسولی، یک نوع مثلاً `TicketDto` را با `[JsonSerializable(typeof(TicketDto))]` در `partial class AppJsonContext : JsonSerializerContext { }` ثبت کن. سپس `JsonSerializer.Serialize(dto, AppJsonContext.Default.TicketDto)` را صدا بزن تا overload دارای متادیتای تولیدشده استفاده شود.",
        "جدای از `JsonDocument` (فقط-خواندنی)، وقتی لازم است JSON پویا را ویرایش یا بسازی از **`JsonNode` / `JsonObject`** استفاده کن. همچنین حواست باشد اگر یک `JsonElement` را از `using var doc` بیرون ببری بدون `.Clone()`، پس از بسته‌شدن بافر کرش می‌کنی!\n\n"
        "برای **Native AOT / Trimming** کانتکست تولید کد منبع را چنین تعریف و با `JsonSerializer.Serialize(dto, AppJsonContext.Default.TicketBrief)` صدا می‌زنی (`JsonStringEnumConverter<TEnum>` نیز نوع AOT-safe برای enum است):\n\n"
        "```csharp\n"
        "using System.Text.Json.Nodes;\n"
        "using System.Text.Json.Serialization;\n\n"
        "var node = JsonNode.Parse(\"{\\\"id\\\":10}\")!.AsObject();\n"
        "node[\"status\"] = \"Open\";\n"
        "Console.WriteLine(node.ToJsonString());\n\n"
        "public sealed record TicketBrief(int Id, string Title);\n\n"
        "[JsonSerializable(typeof(TicketBrief))]\n"
        "internal partial class AppJsonContext : JsonSerializerContext { }\n"
        "```\n\n"
        "```output\n"
        "{\"id\":10,\"status\":\"Open\"}\n"
        "```\n",
        "CSJ15.S1.JsonNodeAndContextCode",
    )

    s2 = csj15["Sessions"][2]
    s2["Text"] = must_replace(
        s2["Text"],
        "فراخوانی تکراری `type.GetCustomAttribute<T>()` یا `PropertyInfo.GetValue()` روی میلیون‌ها درخواست، هم آهسته است و هم کلی شیء میانی تخصیص می‌دهد. علاوه بر این هنگام فعال بودن `PublishTrimmed` یا `Native AOT` اگر Trimmer نبیند کدام نوع را با رفلکشن می‌خوانی، اعضایش را حذف می‌کند؛ اینجا باید با صفت **`[DynamicallyAccessedMembers]`** یا با **Source Generator** کار را پیش ببری.",
        "فراخوانی تکراری `type.GetCustomAttribute<T>()` یا `PropertyInfo.GetValue()` روی میلیون‌ها درخواست، هم آهسته است و هم کلی شیء میانی تخصیص می‌دهد.\n\n"
        "علاوه بر این، در `PublishTrimmed` یا `Native AOT` اگر Trimmer نبیند کدام نوع را با رفلکشن می‌خوانی، اعضایش را حذف می‌کند؛ اینجا با **`[DynamicallyAccessedMembers(DynamicallyAccessedMemberTypes.PublicProperties)]`** به Trimmer خبر بده یا سراغ Source Generator برو (نردبان سرعت: Reflection خام -> کش `PropertyInfo` -> `Delegate.CreateDelegate` -> Source Generator).",
        "CSJ15.S2.DynAccessedCodeAndLadder",
    )

    # Ensure CSJ15 workshop SolutionCode uses static lambda inside GetOrAdd!
    for act in csj15["Activities"]:
        if act["Id"] == "workshop" and "GetOrAdd(type, t =>" in act.get("SolutionCode", ""):
            act["SolutionCode"] = act["SolutionCode"].replace("GetOrAdd(type, t =>", "GetOrAdd(type, static t =>")


def _patch_csj16(csj16: dict, csj16_assess: list) -> None:
    s0 = csj16["Sessions"][0]
    s0["Text"] = must_replace(
        s0["Text"],
        "اگر `using` داخل خود Iterator باشد، باز کردن منبع با شروع پیمایش انجام می‌شود و پایان پیمایش یا `Dispose` شمارشگر آن را می‌بندد. `foreach` حتی پس از `break` شمارشگر را آزاد می‌کند. اگر یک متد معمولی منبع را باز کند و دنبالهٔ تنبل وابسته به آن را پس بدهد، منبع پیش از پیمایش بسته می‌شود.",
        "**تفاوت حیاتی دو محل قرارگیری `using` با `yield return`:** اگر `using var db` درون یک متد معمولی بدون `yield` باشد و سپس دنبالهٔ تنبل را برگردانی (`using var db = ...; return QueryIterator(db);`), `db` قبل از شروع حلقه بسته شده و خطای **`ObjectDisposedException`** می‌گیری!\n\n"
        "اما اگر `using var db` **درون خود متد `yield return`** باشد، کامپایلر آن را در ماشین وضعیت نگه می‌دارد و کرش شروع رخ نمی‌دهد — اما اتصال دیتابیس تا پایان کامل پیمایش قفل می‌ماند! ضمناً درون `try/catch` حق نوشتن `yield return` نداری (فقط `try/finally` مجاز است).",
        "CSJ16.S0.ClearUsingInsideVsOutsideYield",
    )

    s1 = csj16["Sessions"][1]
    s1["Text"] = must_replace(
        s1["Text"],
        "هیچ‌وقت از یک سرویس کوئری یا متد مادی‌شده `List<T>` یا `IList<T>` خام برنگردان که لیست داخلی قابل دستکاری شود؛",
        "**نکتهٔ مهم سلسله‌مراتب .NET:** رابط `IList<T>` از `IReadOnlyList<T>` ارث **نمی‌برد** (اگرچه خود کلاس `List<T>` هر دو را پیاده کرده است!). هیچ‌وقت از یک سرویس کوئری یا متد مادی‌شده `List<T>` یا `IList<T>` خام برنگردان که لیست داخلی قابل دستکاری شود؛",
        "CSJ16.S1.IListVsIReadOnlyListHierarchy",
    )

    # FIX P0 FACTUAL BUG in AdditionalInterviews[0] (`using var db` inside yield does NOT throw ObjectDisposedException at foreach start!)
    add0 = csj16["JobReady"]["AdditionalInterviews"][0]
    add0["MainQuestion"] = (
        "در کدام یک از دو الگوی زیر به محض شروع `foreach` خطای `ObjectDisposedException` رخ می‌دهد و در دومی مشکل واقعی چیست؟ "
        "و چه تفاوتی میان برگرداندن `IReadOnlyCollection<T>`، `IReadOnlyList<T>` و `ICollection<T>` هست؟"
    )
    add0["Code"] = (
        "// حالت الف (wrapper عادی + using بیرون از yield):\n"
        "public IEnumerable<string> GetTitlesBroken()\n"
        "{\n"
        "    using var db = _factory.CreateDbContext();\n"
        "    return StreamFrom(db); // خروج از GetTitlesBroken => db فوراً Dispose می‌شود!\n"
        "}\n\n"
        "// حالت ب (using درون خود متد yield return):\n"
        "public IEnumerable<string> GetTitlesPinned()\n"
        "{\n"
        "    using var db = _factory.CreateDbContext();\n"
        "    foreach (var t in db.Tickets) yield return t.Title;\n"
        "}"
    )
    add0["ModelAnswer"] = (
        "در حالت الف چون `GetTitlesBroken` خودش `yield` ندارد، بلاک `using var db` بلافاصله با `return` تمام شده و پیش از آنکه `foreach` فراخواننده نخستین `MoveNext()` را بزند، `db` بسته شده است (`ObjectDisposedException`). "
        "در حالت ب (`using` درون `yield`)، شیء `db` درون ماشین وضعیت Iterator زنده می‌ماند و خطای شروع نمی‌دهد، اما تا پایان کامل پیمایش یا `break` اتصال DB باز می‌ماند و می‌تواند کانکشن‌پول را قفل یا در صورت نبود `Dispose()` روی `IEnumerator` دستی نشت کند؛ برای نمایش وب، داده‌ها را داخل متد مادی و به شکل `IReadOnlyList<TicketDto>` (بدون `Add`/`Remove` برخلاف `ICollection<T>`, با دسترسی اندیس بیشتر از `IReadOnlyCollection<T>`) برگردان."
    )
    add0["Rubric"][0] = {
        "Criterion": "تفکیک دقیق حالت الف (`using` در Wrapper بیرون -> `ObjectDisposedException` فوری) از حالت ب (`using` درون Iterator -> باز ماندن طولانی اتصال تا اتمام پیمایش یا Dispose شمارشگر).",
        "Weight": add0["Rubric"][0]["Weight"],
        "RedFlagHint": "ادعای اینکه `using` درون متد `yield` همان لحظهٔ `return` پیش از شروع `foreach` Dispose می‌شود!",
    }


def _patch_csj17(csj17: dict) -> None:
    s0 = csj17["Sessions"][0]
    s0["Text"] = must_replace(
        s0["Text"],
        "اگر وسط یک `IQueryable` متد سفارشی خودت مثل `NormalizeCode(t.Code)` را صدا بزنی، EF Core نمی‌تواند آن را به SQL ترجمه کند و خطای ترجمه می‌دهد! راه‌حل صحیح این است:",
        "**قانون Client Evaluation و پارامتری‌سازی SQL در EF Core:** اگر متد محلی خودت یا `.Compile()` را وسط `Where`/`OrderBy` بگذاری، EF Core قادر به ترجمه نیست و خطا می‌گیرد.\n\n"
        "فقط در آخرین `.Select(...)` سطح بالا، اجرای سمت کلاینت روی ستون‌های خوانده‌شده مجاز است. متغیرهای محلی در درخت `Expression` به پارامتر امن SQL (`@__p_0`) تبدیل می‌شوند تا کش کوئری دیتابیس کار کند.\n\n"
        "برای فیلترهای قابل‌استفادهٔ مجدد هم به‌جای `Func<Ticket, bool>` متد کمکی از نوع `Expression<Func<Ticket, bool>>` بنویس تا داخل SQL برود و یادت باشد `Skip(500_000)` هنوز ۵۰۰ هزار ردیف را می‌شمارد (در `RAJ09` جایگزین Keyset را می‌بینی). راه‌حل صحیح روی `IQueryable` این است:",
        "CSJ17.S0.ClientEvalAndParam",
    )


def _patch_csj18(csj18: dict) -> None:
    s1 = csj18["Sessions"][1]
    s1["Text"] = must_replace(
        s1["Text"],
        "- **`Projection` (`Select`) + حذف `Change Tracking`:** وقتی فقط ۲ فیلد برای لیست می‌خواهی، کل ستون‌های سنگین (`BodyText`) را نخوان تا دادهٔ کمتری منتقل شود! با `.AsNoTracking().Select(t => new TicketDto(...))` هم **`Materialization`** سبک می‌شود و هم کش سنگین `ChangeTracker` خاموش می‌ماند.\n"
        "- **مکان `GroupBy` و `SelectMany`:** متد `GroupBy(...).Select(...)` را حتماً *پیش از* `ToListAsync()` روی `IQueryable` بگذار تا گروه‌بندی همراه با تجمع‌های قابل ترجمه در SQL اجرا شود؛ برای صاف‌کردن لیست‌های تو در تو (مثل `Tags` در تیکت‌ها) از `SelectMany` کمک بگیر.",
        "- **`Projection` (`Select`), `FindAsync` و `AsNoTracking`:** اگر Entity کامل را برای خواندن برمی‌گردانی حتماً `.AsNoTracking()` بگذار؛ اما در **`Select(t => new TicketDto(...))`** خودِ EF Core خروجیِ غیر-Entity را ردیابی نمی‌کند و فقط کل ستون‌های سنگین مثل `BodyText` را نمی‌خواند تا **Key Lookup** و سربار شبکه کم شود (و Covering Index فعال بماند؛ برعکس `Full Table Scan` که ناشی از نبود یا غیر-SARGable بودن Index روی `WHERE` است). ضمن آنکه `db.Tickets.FindAsync(id)` اول کش محلی `ChangeTracker` را چک می‌کند.\n"
        "- **تلهٔ `N+1 Query` و `AsSplitQuery()`:** لودکردن فرزندها داخل حلقه N+1 کوئری می‌سازد؛ اما گرفتن چند `.Include()` هم‌زمان روی جدول یک-به-چند نیز ضرب دکارتی (**Cartesian Explosion**) می‌دهد که با `.AsSplitQuery()` حل می‌شود.\n"
        "- **Streaming vs Buffering و نوآوری .NET 9/10:** عملگرهای `Where`/`Select`/`Take` جریان‌پذیرند اما `OrderBy`/`GroupBy`/`Distinct` باید کل ورودی را اول بافر کنند. در EF Core `GroupBy(...).Select(...)` را پیش از `ToListAsync()` بنویس؛ و در حافظه از `.NET 9` **`CountBy`/`AggregateBy`** (بدون تخصیص گروه میانی!) و `.NET 10` **`LeftJoin`** بهره ببر.",
        "CSJ18.S1.NPlus1SplitCountByLeftJoin",
    )


def _patch_csj19(csj19: dict, csj19_assess: list) -> None:
    s0 = csj19["Sessions"][0]
    s0["Text"] = must_replace(
        s0["Text"],
        "### هنگام `await httpClient.GetAsync(...)` دقیقاً چه بر سر Thread می‌آید؟",
        "### مدل ذهنی ساده پیش از کالبدشکافی: `Thread`، `ThreadPool` و `IOCP`\n\n"
        "یک **`Thread`** کارگر سیستم‌عامل برای اجرای کد است (حدود ۱ مگابایت حافظهٔ Stack و هزینهٔ Context Switch دارد). **.NET `ThreadPool`** استخری اشتراکی از این کارگرهاست. در کارهای **I/O-bound** (دیتابیس/شبکه، برخلاف **CPU-bound** مثل رمزنگاری سنگین)، **`await`** مثل یک رسید تحویل است: کارگر فعلی را آزاد می‌کند تا به استخر برگردد و وقتی کارت شبکه/سیستم‌عامل با **`IOCP`** (ویندوز) یا **`epoll`** (لینوکس) خبر پایان داد، کارگری ادامهٔ متد را برمی‌دارد!\n\n"
        "### هنگام `await httpClient.GetAsync(...)` دقیقاً چه بر سر Thread می‌آید؟",
        "CSJ19.S0.ThreadAndIocpIntro",
    )
    s0["Text"] = must_replace(
        s0["Text"],
        "کامپایلر متد `async` را به یک Struct ماشین وضعیت (`MoveNext()`) می‌شکند:",
        "کامپایلر متد `async` را در **Release** به یک `struct` ماشین وضعیت و در **Debug** به یک `class` می‌شکند (`MoveNext()`). هر فراخوانی `await` تنها چیزی را که قرارداد **`GetAwaiter()` / `INotifyCompletion`** داشته باشد می‌پذیرد و **`.ExecutionContext` / `AsyncLocal<T>`** (مثل TraceId و Culture) را هنگام تعلیق هم‌راستا به ادامهٔ اجرا منتقل می‌کند:",
        "CSJ19.S0.DebugReleaseAndExecutionContext",
    )

    s1 = csj19["Sessions"][1]
    s1["Text"] = must_replace(
        s1["Text"],
        "**هرگز `async/await` را حذف نکن** اگر:\n- متد دارای",
        "**هرگز `async/await` را حذف نکن** اگر:\n\n- متد دارای",
        "CSJ19.S1.SplitListHeading",
    )
    s1["Text"] = must_replace(
        s1["Text"],
        "- بخواهی این متد در **`Stack Trace`** خطاها واضح بماند و به هم نریزد (در کتابخانه‌ها هم حواست به `ConfigureAwait(false)` یعنی آزادسازی بازگشت به Context قبلی در ادامهٔ کار باشد — فصل ۲۰).",
        "- بخواهی این متد در **`Stack Trace`** خطاها واضح بماند و به هم نریزد (در تک‌خطی‌های پاس‌دهنده مثل `LoadTicketAsync` زیر که `using`/`try` ندارند می‌توانی به شرط پذیرش حذف آن فریم از Stack Trace از Elision استفاده کنی؛ در کتابخانه‌ها هم `ConfigureAwait(false)` را فراموش نکن — فصل ۲۰).",
        "CSJ19.S1.ConsistentElisionNote",
    )

    # Fix v1 q0 Option 1 leftover Hint mismatch!
    csj19_assess[1][0]["OptionHints"][1] = (
        "`Task.Run` روی I/O کار همگام را تندتر نمی‌کند؛ برعکس، همان کار مسدودکننده را روی تردی دیگر از همان استخر می‌اندازد و یک Context Switch اضافه تحمیل می‌کند."
    )


def _patch_csj20(csj20: dict) -> None:
    s0 = csj20["Sessions"][0]
    s0["Text"] = must_replace(
        s0["Text"],
        "3. استخر با سازوکارهایی مانند **Hill Climbing** تعداد تردها را تنظیم می‌کند. نسخه‌های جدید در بعضی انتظارهای مسدودکننده سریع‌تر واکنش نشان می‌دهند، با این حال زیر بار ممکن است صف و تأخیر رشد کنند و Timeout رخ دهد.",
        "3. استخر با الگوریتم **Hill Climbing** تعداد تردها را با سرعت کندی اضافه می‌کند؛ بنابراین سرجمع درخواست‌ها در صف می‌ماند و زیر بار کمِ CPU ناگهان سرور Timeout می‌دهد.\n\n"
        "تشخیص با `dotnet-counters`: هم‌زمان با CPU زیر ۱۰٪، مقدار `ThreadPool Queue Length` جهش می‌کند و `ThreadPool Thread Count` پله‌ای بالا می‌رود (یا در `dotnet-dump` با `parallelstacks`/`clrthreads` تردهای قفل روی `.Result` دیده می‌شوند).\n\n"
        "- **جایگزین `.Result` در سازنده‌ها:** هیچ سازنده‌ای نمی‌تواند `async` باشد؛ جای استفاده از `.Result` یا `.GetAwaiter().GetResult()` (که هرچند `AggregateException` را باز می‌کند اما باز هم **ترد را مسدود و Starvation می‌سازد!**)، از الگوی **`CreateAsync(...)` / `Lazy<Task<T>>` / `IHostedService.StartAsync`** کمک بگیر. و در .NET 8+ با `ConfigureAwait(ConfigureAwaitOptions.SuppressThrowing)` می‌توان برای ابطال ایمن بدون استثنا برنامه‌ریزی کرد.",
        "CSJ20.S0.CountersAndGetAwaiter",
    )

    s1 = csj20["Sessions"][1]
    s1["Text"] = must_replace(
        s1["Text"],
        "- **خطای کنترل‌نشده (`Unhandled`) و خروج ناگهانی فرآیند (`Terminate`):** استثنای پس از `await` را نمی‌شود با `try/catch` بیرون گرفت؛ مستقیم به Thread Pool می‌افتد و کل پروسهٔ وب‌سرور را پایین می‌کشد!",
        "- **خطای کنترل‌نشده (`Unhandled`) و خروج ناگهانی فرآیند (`Terminate`):** هیچ استثنایی درون `async void` (**حتی خطای پیش از اولین `await`!**) با `try/catch` بیرونی گرفته نمی‌شود؛ مستقیم به Thread Pool یا Context می‌افتد و کل پروسهٔ وب‌سرور را پایین می‌کشد!",
        "CSJ20.S1.AsyncVoidBeforeAwaitFix",
    )
    s1["Text"] = must_replace(
        s1["Text"],
        "3. **پردازش به محض آماده‌شدن (.NET 9+):**",
        "3. **دام `Task.WhenAny` و پردازش با `Task.WhenEach` (.NET 9+):** اگر `await Task.WhenAny(tasks)` می‌زنی، یادت باشد تسک‌های بازنده هنوز در حال اجرایند و باید لغو یا خطایشان بررسی شود تا **Unobserved** نمانند! و اگر می‌خواهی به ترتیب آماده‌شدن پردازش کنی:",
        "CSJ20.S1.WhenAnyPitfall",
    )

    for act in csj20["Activities"]:
        if act["Id"] == "whenall-exc-fillblank":
            act["Code"] = must_replace(
                act["Code"],
                "allTask.Exception!.____)",
                "allTask.Exception!.___)",
                "CSJ20.whenall-exc-fillblank",
            )


def _patch_csj21(csj21: dict, csj21_assess: list) -> None:
    s0 = csj21["Sessions"][0]
    s0["Text"] = must_replace(
        s0["Text"],
        "وقتی عملیات با لغو متوقف می‌شود، دات‌نت `OperationCanceledException` (یا زیرکلاس آن یعنی `TaskCanceledException` در `HttpClient`) می‌دهد. به‌جای ثبت خطای بحرانی `500` در Sentry/لاگ، لغو را با `requestCt.IsCancellationRequested` تشخیص بده و برای کنار گذاشتن درخواست سطحی مانند `Information` در نظر بگیر.",
        "وقتی عملیات با لغو متوقف می‌شود، دات‌نت `OperationCanceledException` (یا زیرکلاسش `TaskCanceledException` در `HttpClient`) می‌دهد.\n\n"
        "**تلهٔ مشهور `HttpClient`:** در .NET هم قطع‌شدن توسط کاربر و هم سررسیدن `HttpClient.Timeout` هر دو `TaskCanceledException` پرتاب می‌کنند! برای تفکیک دقیق بررسی کن آیا `!requestCt.IsCancellationRequested` (یا از .NET 5+: `ex.InnerException is TimeoutException`) است.\n\n"
        "لغوِ واقعی کاربر را به‌جای `500` با سطح `Information` و کد `499` لاگ کن؛ و برای لغو غیرمسدودکنندهٔ Callbackها در .NET 8+ از `await cts.CancelAsync()` و برای کنارگذاشتن صبر بدون لغو منبع زیرین از `Task.WaitAsync(timeout, ct)` بهره ببر.",
        "CSJ21.S0.HttpClientTimeoutTrap",
    )

    s2 = csj21["Sessions"][2]
    s2["Text"] = must_replace(
        s2["Text"],
        "بستن `StreamWriter` یا `Utf8JsonWriter` ممکن است نیاز داشته باشد بایت‌های مانده در بافر به خروجی نوشته شوند. هنگام پاک‌سازی اتصال یا تراکنش هم ممکن است I/O لازم باشد. اگر نوع پاک‌سازی واقعاً ناهمگام ارائه کند، `await using` می‌تواند از مسدود شدن ترد در این مرحله جلوگیری کند.",
        "بستن `StreamWriter` یا `Utf8JsonWriter` نیاز دارد بایت‌های ماندهٔ بافر ناهمگام روی خروجی **Flush** شوند. همچنین اگر کلاسی **هم `IDisposable` و هم `IAsyncDisposable`** دارد، الگوی دوگانهٔ رسمی این است: `DisposeAsync()` متد `await DisposeAsyncCore()` را می‌زند، سپس `Dispose(false)` و `GC.SuppressFinalize(this)` تا کار دو بار انجام نشود.",
        "CSJ21.S2.DualDisposeAsyncCore",
    )
    # Fix [EnumeratorCancellation] double-passing example so .WithCancellation(cts.Token) is actually demonstrated cleanly!
    s2["Text"] = must_replace(
        s2["Text"],
        "- روی پارامتر توکن لغو حتماً صفت **`[EnumeratorCancellation]`** بگذار تا حلقهٔ مصرف‌کننده هنگام زدن `.WithCancellation(ct)` بتواند درخواست لغو را به بدنهٔ Iterator منتقل کند!\n"
        "- برای اینکه یک `DataReader` و اتصال دیتابیس چندین دقیقه روی یک کاربر کند باز نماند، داده‌ها را به صورت تکه‌های ۵۰۰تایی با **Keyset Pagination (`WHERE Id > lastId`)** بخوان و بین هر صفحه اتصال را آزاد کن.\n\n"
        "```csharp\n"
        "using System.Runtime.CompilerServices;\n\n"
        "int total = 0;\n"
        "await using (var writer = new AsyncReceiptWriter())\n"
        "{\n"
        "    await foreach (var id in StreamPagedIdsAsync(default))\n"
        "        total += id;\n"
        "}\n"
        "Console.WriteLine($\"DisposedAsync={AsyncReceiptWriter.WasDisposed}, Total={total}\");\n\n"
        "static async IAsyncEnumerable<int> StreamPagedIdsAsync([EnumeratorCancellation] CancellationToken ct)",
        "- روی پارامتر توکن لغو حتماً صفت **`[EnumeratorCancellation]`** همراه با مقدار پیش‌فرض `= default` بگذار تا مصرف‌کننده بتواند در زمان حلقه با `.WithCancellation(cts.Token)` توکن را به بدنهٔ Iterator تزریق کند!\n"
        "- برای اینکه یک `DataReader` و اتصال دیتابیس چندین دقیقه باز نماند، داده‌ها را با **Keyset Pagination (`WHERE Id > lastId`)** تکه‌تکه بخوان و دقت کن در استریم JSON HTTP اگر بعد از ارسال ردیف اول خطا بیفتد دیگر نمی‌شود Header 200 را به 500 تغییر داد و خروجی نصفه قطع می‌شود!\n\n"
        "```csharp\n"
        "using System.Runtime.CompilerServices;\n\n"
        "int total = 0;\n"
        "using var cts = new CancellationTokenSource();\n"
        "await using (var writer = new AsyncReceiptWriter())\n"
        "{\n"
        "    await foreach (var id in StreamPagedIdsAsync().WithCancellation(cts.Token))\n"
        "        total += id;\n"
        "}\n"
        "Console.WriteLine($\"DisposedAsync={AsyncReceiptWriter.WasDisposed}, Total={total}\");\n\n"
        "static async IAsyncEnumerable<int> StreamPagedIdsAsync([EnumeratorCancellation] CancellationToken ct = default)",
        "CSJ21.S2.CleanEnumeratorCancellation",
    )

    # Fix BROKEN Assessment CSJ21 v4 q0 (Option 0 was factually TRUE!)
    csj21_assess[4][0]["Options"][0] = (
        "`Task<List<T>>` بدون پرکردن RAM داده‌ها را خودکار به‌صورت دانه‌دانه روی شبکه استریم می‌کند"
    )
    csj21_assess[4][0]["OptionHints"][0] = (
        "برعکس؛ `Task<List<T>>` کل ۵۰ هزار شیء را پیش از شروع پاسخ‌گویی یک‌جا در RAM می‌سازد و فشار زیادی به Gen2 وارد می‌کند."
    )


def _patch_csj22(csj22: dict, csj22_assess: list) -> None:
    s0 = csj22["Sessions"][0]
    s0["Text"] = must_replace(
        s0["Text"],
        "1. **`IHttpClientFactory`:** با عمر پیش‌فرض دو دقیقه، Handler منقضی‌شده را برای ساخت کلاینت‌های بعدی جایگزین می‌کند (در Singleton به جای Typed Client، خود `IHttpClientFactory` را تزریق و `.CreateClient(...)` بگیر).",
        "1. **`IHttpClientFactory`:** با عمر پیش‌فرض دو دقیقه، Handler منقضی‌شده را برای ساخت کلاینت‌های بعدی جایگزین می‌کند (در Singleton به‌جای Typed Client، خود `IHttpClientFactory` را تزریق و `.CreateClient(...)` بگیر). همچنین برای دانلود پاسخ‌های بزرگ از `HttpCompletionOption.ResponseHeadersRead` به همراه `using var resp` استفاده کن تا کل پاسخ در رم بافر نشود و **هرگز هدر کاربری (`DefaultRequestHeaders.Authorization`) را روی کلاینت مشترک عوض نکن** تا بین کاربران Race Condition و نشت توکن ندهد (از `HttpRequestMessage` یا `DelegatingHandler` استفاده کن).",
        "CSJ22.S0.HeadersLeakAndHeadersRead",
    )

    s2 = csj22["Sessions"][2]
    s2["Text"] = must_replace(
        s2["Text"],
        "برای کاری که باید از توقف فرایند جان سالم ببرد، صف پایدار لازم است.",
        "حواست باشد `Channel<T>` در حافظهٔ RAM است و با ری‌استارت پاد پاک می‌شود؛ پس برای پرداخت یا پیام‌های حیاتی حتماً از صف پایدار بیرونی (مثل الگوی **Transactional Outbox** در دیتابیس کنار RabbitMQ/Kafka) استفاده کن.",
        "CSJ22.S2.OutboxVsVolatileChannel",
    )

    # Fix CS4014 factual nuance in CSJ22 v2 q0 Hint 1 (`_ =` SUPPRESSES CS4014!)
    csj22_assess[2][0]["OptionHints"][1] = (
        "متأسفانه در C# خطای کامپایل نمی‌دهد؛ برعکس، `_ =` حتی اخطار `CS4014` کامپایلر را عمداً خاموش می‌کند و باگ به تولید می‌رسد!"
    )


def _patch_csj23(csj23: dict, csj23_assess: list) -> None:
    s0 = csj23["Sessions"][0]
    s0["Text"] = must_replace(
        s0["Text"],
        "متد `await _gate.WaitAsync(ct)` را پیش از بلوک `try` بگذار و حتماً **`_gate.Release()` را درون `finally`** قرار بده!",
        "متد `await _gate.WaitAsync(ct)` را **حتماً پیش از بلوک `try`** بگذار و `_gate.Release()` را درون `finally` بنویس! علت فنی این است که اگر `WaitAsync(ct)` داخل `try` باشد و همان لحظهٔ انتظار با `ct` لغو شود، تو هرگز مجوز نگرفته‌ای اما `finally` اجرا شده و `Release()` خطای `SemaphoreFullException` می‌دهد یا ظرفیت سمافور را فاسد می‌کند!\n\n"
        "- **چه چیزهایی را نباید `lock` کنی؟** هرگز روی `this`، `typeof(MyType)`، متغیرهای `string` (Intern مشترک دارند!) یا Value Type باکس‌شده قفل نگذار؛ همیشه یک فیلد `private readonly object _sync = new();` (یا در .NET 9+ کلاس اختصاصی **`private readonly System.Threading.Lock _sync = new();`**) بساز و برای الگوی خوانندهٔ زیاد / نویسندهٔ کم از **`ReaderWriterLockSlim`** و به‌جای حلقهٔ `while`+`Task.Delay` در BackgroundService از **`PeriodicTimer`** استفاده کن.",
        "CSJ23.S0.WaitAsyncOutsideTryAndLock9",
    )

    s1 = csj23["Sessions"][1]
    s1["Text"] = must_replace(
        s1["Text"],
        "`Lazy<T>` محاسبه را تا اولین دسترسی به `Value` عقب می‌اندازد. در `ExecutionAndPublication` تولید مقدار برای همان نمونهٔ Lazy یک بار اجرا می‌شود. در کش، نمونهٔ برندهٔ `GetOrAdd` را بگیر و بعد `.Value` بخوان. اگر این مقدار Task باشد، شکست یا لغو همان Task هم در کش می‌ماند. سیاست حذف یا تازه‌سازی را صریح تعیین کن.",
        "وقتی هم‌زمان ۱۰۰ درخواست کلید خالی کش را بخواهند و به دیتابیس حمله کنند (**Cache Stampede**)، در الگوی **`Double-Check Locking`** یک‌بار پیش از قفل چک می‌کنیم و بعد از ورود به `SemaphoreSlim` دوباره چک می‌کنیم.\n\n"
        "در روش دوم (`ConcurrentDictionary<string, Lazy<Task<string>>>` با `ExecutionAndPublication`) دقت کن **اگر `Task<T>` داخل `Lazy` استثنا بخورد یا لغو شود، آن `Task` خطادار برای همیشه در کش مسموم می‌ماند!** حتماً در `catch` آن نمونهٔ خراب را دقیق با `cache.TryRemove(KeyValuePair.Create(key, lazyVal));` پاک کن!",
        "CSJ23.S1.StampedeDoubleCheckAndPoison",
    )
    s1["Text"] = must_replace(
        s1["Text"],
        "Console.WriteLine(lazyVal.Value);",
        "Console.WriteLine(lazyVal.Value);\n\n"
        "// حذف تخصیص بستار با TArg (صفر Allocation هنگام ساخت نماینده):\n"
        "var byArg = singleRunCache.GetOrAdd(\"cfg2\", static (k, tag) => new Lazy<string>(() => $\"{tag}:{k}\", LazyThreadSafetyMode.ExecutionAndPublication), \"EU\");\n"
        "Console.WriteLine(byArg.Value);",
        "CSJ23.S1.TArgOverloadCode",
    )
    s1["Text"] = must_replace(
        s1["Text"],
        "```output\nLoadedOnce:cfg\n```",
        "```output\nLoadedOnce:cfg\nEU:cfg2\n```",
        "CSJ23.S1.TArgOverloadOutput",
    )

    # Fix ALL mismatched hints in CSJ23 v0 q0!
    csj23_assess[0][0]["OptionHints"] = [
        "`lock` هیچ ربطی به نوع خروجی `void` یا نیاز به `Task.Run` ندارد؛ محدودیت به‌خاطر تردمحور بودن قفل روی بازگشت `await` است.",
        "",
        "دیکشنری هم‌زمان جایگزین `lock` برای حفاظت از بخش‌های دلخواه کد نشده؛ و در .NET 9+ نوع بهینه‌تر `System.Threading.Lock` هم برای قفل همگام معرفی شده است.",
        "دلیل خطای کامپایل پشتیبانی‌نکردن از رشته نیست؛ `lock` به یک بلاک کد مربوط می‌شود و ادامهٔ بعد از `await` ممکن است روی ترد دیگری بیفتد.",
    ]


def _patch_csj24(csj24: dict) -> None:
    s0 = csj24["Sessions"][0]
    s0["Text"] = must_replace(
        s0["Text"],
        "به‌خاطر پشتیبانی از **`Pooled` `IValueTaskSource<T>`** (که شیء پس‌زمینه پس از اولین انتظار به استخر برمی‌گردد و برای کاربر بعدی استفاده می‌شود):\n1.",
        "به‌خاطر پشتیبانی از **`Pooled` `IValueTaskSource<T>`** (مثل لیوان قابل بازیافتی که پس از اولین انتظار فوری شسته و به استخر برمی‌گردد):\n\n1.",
        "CSJ24.S0.SplitListPara",
    )
    s0["Text"] = must_replace(
        s0["Text"],
        "2. روی آن به‌طور مستقیم `.Result` یا انتظار هم‌زمان نگذار.",
        "2. روی آن به‌طور مستقیم `.Result` یا انتظار هم‌زمان نگذار (بعضی `IValueTaskSource`ها اصلاً بلاک‌کردن را پیاده نمی‌کنند و قبل از اتمام با `InvalidOperationException` یا رفتار نامعین می‌ترکند!). دقت کن بیرون متد `ResolveCodeAsync` زیر هم خودش `async` نیست تا در ۹۵٪ Cache Hit هزینهٔ ماشین وضعیت صفر بماند.",
        "CSJ24.S0.BlockingAndNonAsyncOuter",
    )

    # Split CSJ24 cleanly into 3 focused sessions: S0 ValueTask, S1 Span/SearchValues/BenchmarkDotNet, S2 Modern C# 12-14 with real runnable code!
    s1_text = """### قانون صفرم بهینه‌سازی و پارس بدون تخصیص با `ReadOnlySpan<char>`

قبل از بازنویسی کد با `Span<T>`، حتماً با **`BenchmarkDotNet`** (همراه صفت `[MemoryDiagnoser]`) در مد **Release** اندازه بگیر تا جای واقعی تخصیص حافظه را ببینی؛ حدس زدن بدون بنچمارک وقت تیم را هدر می‌دهد!

در مسیرهای پرترافیک (`Hot Path`: بخشی از کد که در هر ثانیه هزاران بار اجرا می‌شود)، نوشتن `.Split(':')` یا `.Substring(4, 4)` کلی آرایه و رشتهٔ موقت روی Heap می‌سازد. اما با `code.AsSpan()`، **`.IndexOf()`**، **`.Slice()`**، **`MemoryExtensions.Split`** و برای جست‌وجوی پرسرعت سیمد/برداری از .NET 8+ با **`SearchValues<char>`**، کل عملیات با **صفر بایت Heap Allocation** انجام می‌شود!

### چرا `Span<T>` یک **`ref struct`** است و ترکیب `stackalloc` + `ArrayPool<T>`

| نوع | جایگاه مجاز | دلیل فنی و زمان انتخاب |
| --- | --- | --- |
| **`Span<T>`** / `ReadOnlySpan<T>` | فقط **Stack** (نمی‌تواند فیلد `class` باشد یا از مرز `await` عبور کند) | جلوگیری از اشاره‌گر سوخته (**Dangling Pointer** وقتی اشاره‌ای به حافظهٔ آزادشدهٔ Stack باقی بماند) |
| **`Memory<T>`** / `ReadOnlyMemory<T>` | مجاز در **فیلد کلاس** و **عبور از `await`** | در متد `async` نگه داشته می‌شود و بعد از `await` موقت با `.Span` تبدیل می‌شود |

برای بافرهای کوچک موقت تا ~۲۵۶ بایت می‌توانی ترکیب حرفه‌ای `stackalloc` و `ArrayPool<byte>.Shared` را بزنی تا اگر بافر بزرگ شد روی پشته سرریز **`StackOverflowException`** ندهی!

```csharp
using System.Buffers;

var sep = SearchValues.Create(['-', ':']);
ReadOnlySpan<char> raw = "TKT-2026:042".AsSpan();
int firstSep = raw.IndexOfAny(sep);
var year = raw.Slice(firstSep + 1, 4);
Console.WriteLine($"Year={year.ToString()}");

int len = 128;
byte[]? rented = len <= 256 ? null : ArrayPool<byte>.Shared.Rent(len);
Span<byte> buf = rented is null ? stackalloc byte[len] : rented.AsSpan(0, len);
buf[0] = 42;
Console.WriteLine($"HybridFirst={buf[0]}");
if (rented is not null) ArrayPool<byte>.Shared.Return(rented);
```

```output
Year=2026
HybridFirst=42
```"""

    s2_text = """### ویژگی‌های کلیدی C# 12 تا 14 با کد واقعی و قابل‌اجرا

- **C# 12 — Primary Constructors و دام قابل‌تغییر بودن پارامتر:** روی `record` پارامترها `init` می‌شوند، اما روی `class` و `struct` پارامتر قابل‌دستکاری و کپی پنهان است مگر آن را در `private readonly` ذخیره کنی!
- **C# 12 — Collection Expressions (`[1, 2, ..rest]`):** سینتکس یکدست و کوتاه برای آرایه، لیست و `Span` با پیش‌بینی طول دقیق در کامپایل.
- **C# 13 — `params ReadOnlySpan<T>` و `allows ref struct`:** متدهای `params` دیگر نیازی به ساخت آرایهٔ Heap در هر فراخوانی ندارند و قید `where T : allows ref struct` بالاخره اجازهٔ ارسال `Span<T>` به متدهای ژنریک را می‌دهد!
- **C# 14 — کلیدواژهٔ `field` و `extension` Blocks:** در Setter ویژگی بدون نوشتن فیلد پشتیبان صریح، به مقدار ذخیره‌شده با `field` دست می‌یابی؛ و با بلوک `extension(...)` می‌توانی حتی Extension Property روی نوع‌ها بنویسی (نکته: `Span<T>` را تا پیش از اولین `await` در متد ناهمزمان می‌شود استفاده کرد، اما حق عبور از مرز `await` را ندارد).

### مثال عملی و یکپارچهٔ C# 12 تا 14

```csharp
var ticket = new TicketBox("  vip  ");
ticket.Tags = [.. new[] { "Auth" }, "Urgent"];
Console.WriteLine($"{ticket.Code} | Tags={SumLens(["a", "bc"])} | {ticket.Code.TicketSlug}");

static int SumLens(params ReadOnlySpan<string> items) => items.Length;

public sealed class TicketBox(string initialCode)
{
    public string Code { get; set => field = value.Trim().ToUpperInvariant(); } = initialCode.Trim().ToUpperInvariant();
    public string[] Tags { get; set; } = [];
}

public static class CodeExtensions
{
    extension(string value)
    {
        public string TicketSlug => $"TKT:{value}";
    }
}
```

```output
VIP | Tags=2 | TKT:VIP
```"""

    # Add a focused S1 practice + activity (move span-slice-fillblank to S1, keep workshop in S2!)
    old_s1_practice = csj24["Sessions"][1]["Practice"]
    csj24["Sessions"] = [
        csj24["Sessions"][0],
        {
            "ResumeIndex": 1,
            "Title": "پارس صفر-تخصیص با `Span<T>`، `SearchValues` و `BenchmarkDotNet`",
            "Goal": "تسلط بر بنچمارک پیش از بهینه‌سازی، ReadOnlySpan<char>، SearchValues و ترکیب ایمن stackalloc + ArrayPool",
            "Text": s1_text,
            "CommonMistake": "بهینه‌سازی کورکورانه بدون `BenchmarkDotNet`، برش رشته‌ها با `Substring`/`Split` در Hot Path، یا زدن `stackalloc` با اندازهٔ بزرگ و نامطمئن بدون گارد و `ArrayPool`.",
            "Practice": {
                "Prompt": "توضیح بده چرا `Span<T>` نمی‌تواند فیلد `class` باشد یا از مرز `await` عبور کند، `SearchValues<T>` چه برتری دارد و بافر ترکیبی `stackalloc`/`ArrayPool` چگونه از `StackOverflowException` جلوگیری می‌کند.",
                "Criteria": "اشاره به ماهیت `ref struct` و ایمنی Stack (جلوگیری از Dangling Pointer)، تسریع برداری در `SearchValues` و شرط طول ثابت پیش از `stackalloc` در کنار `ArrayPool`.",
                "ShowWithActivity": True,
            },
            "ActivityIds": ["span-slice-fillblank"],
        },
        {
            "ResumeIndex": 2,
            "Title": "تکامل مدرن C# 12–14 (`Primary Constructors`، `allows ref struct`، `field` و `extension`)",
            "Goal": "کاربرد صحیح Collection Expressions، params ReadOnlySpan، قید allows ref struct، field و بلوک extension در C# 14",
            "Text": s2_text,
            "CommonMistake": "فرض `readonly` بودن پارامتر Primary Constructor در `class`/`struct`، یا تلاش برای عبور دادن `Span<T>` از مرز `await` به‌جای نگهداری `Memory<T>`.",
            "Practice": old_s1_practice,
            "ActivityIds": ["workshop"],
        },
    ]

    # Fix wording in CSJ24 AdditionalInterviews[0] (crossing await boundary, not defining before await)
    add0 = csj24["JobReady"]["AdditionalInterviews"][0]
    add0["MainQuestion"] = (
        "توسعه‌دهنده‌ای کل امضاهای `Task<T>` پروژه را برای سرعت بیشتر به **`ValueTask<T>`** عوض کرده و نتیجه را ابتدا در `var vt = GetValueAsync();` گرفته و دو بار `await vt;` زده! چه باگ خطرناکی رخ می‌دهد و چرا کامپایلر اجازه نمی‌دهد همان `Span<byte>` را **از مرز `await` عبور دهیم**؟"
    )

    for act in csj24["Activities"]:
        if act["Id"] == "span-slice-fillblank":
            act["Code"] = must_replace(
                act["Code"],
                "raw.____(4, 4);",
                "raw.___(4, 4);",
                "CSJ24.span-slice-fillblank",
            )
