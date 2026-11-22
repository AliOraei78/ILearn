## R008/2 replace

`continue` باقی بدنهٔ همین دور را رد می‌کند. در `for` مرحلهٔ تغییر شمارنده بعد از آن اجرا می‌شود. `break` نزدیک‌ترین حلقه را تمام می‌کند. در حلقه‌های تو‌در‌تو، بعد از `break` در حلقهٔ داخلی، بدنهٔ حلقهٔ بیرونی ادامه دارد.

در دستگاه چاپ، هر نوبت از خانهٔ ۱ تا ۴ بررسی می‌شود. خانهٔ ۲ موقتاً غیرفعال است و رسیدن به شمارهٔ ۴ پایان نوبت را اعلام می‌کند. پیام پایان هر نوبت بیرون حلقهٔ داخلی است.

```csharp
for (int batch = 1; batch <= 2; batch++)
{
    for (int slot = 1; slot <= 4; slot++)
    {
        if (slot == 2) continue;
        if (slot == 4) break;
        Console.WriteLine($"Print {batch}.{slot}");
    }
    Console.WriteLine($"End {batch}");
}
```

```output
Print 1.1
Print 1.3
End 1
Print 2.1
Print 2.3
End 2
```

برای نوبت ۱، خانهٔ ۲ چاپ نمی‌شود و مرحلهٔ تغییر `slot++` آن را به ۳ می‌رساند. در خانهٔ ۴، `break` اجرا را به `End 1` می‌برد. حلقهٔ بیرونی سپس نوبت ۲ را آغاز می‌کند.

در `while` گام تغییر ممکن است داخل بدنه باشد. اگر `continue` را قبل از گامی بگذاری که شرط حلقه را به سمت پایان می‌برد، همان ورودی ممکن است بارها بررسی شود. مسیر شاخه‌ای را که ادامه می‌دهد جدا ردگیری کن.

## R030/1 replace

`using var` بلوک جدیدی باز نمی‌کند. منبع تا پایان بلوک فعلی در اختیار کد است. در مثال خواندن برچسب، بستن منبع باید حتی وقتی متد با `return` زود خارج می‌شود انجام شود.

```csharp
Console.WriteLine(ReadLabel(""));

static string ReadLabel(string label)
{
    using var scan = new Scan();
    if (label.Length == 0)
        return "No label";
    return label;
}

sealed class Scan : IDisposable
{
    public void Dispose() => Console.WriteLine("Scanner released");
}
```

```output
Scanner released
No label
```

وقتی return به «No label» می‌رسد، ابتدا منبع آزاد می‌شود. بعد کنترل و مقدار به فراخواننده می‌رسند. اگر دو منبع در همان محدوده ساخته شوند، ترتیب آزادسازی معکوس ترتیب ساخت است. این ترتیب کمک می‌کند منبع دوم بتواند هنگام آزادشدن هنوز از منبع اول استفاده کند. اگر عمر منبع باید وسط متد تمام شود، برای آن یک بلوک کوچک‌تر یا دستور `using (...)` بگذار.

## R041/3 replace

در C# 13 یا جدیدتر، در مقداردهی اولیه می‌توانی با `^1` خانهٔ آخر را عوض کنی. برای آرایه، زبان از طول و اندیس معمولی استفاده می‌کند. نوع سفارشی هم با `Length` و اندیس‌گذار مناسب همین قرارداد را ارائه می‌کند.

انبار یک قفسهٔ سه‌خانه دارد. خانهٔ آخر برای کالای رسیده و اولین خانه برای کالای قابل تحویل تغییر می‌کنند.

```csharp
var shelf = new Shelf { [^1] = "Arrived", [0] = "Pickup" };
Console.WriteLine($"{shelf[0]} | {shelf[1]} | {shelf[2]}");

sealed class Shelf
{
    private readonly string[] slots = ["Empty", "Empty", "Empty"];
    public int Length => slots.Length;

    public string this[int position]
    {
        get => slots[position];
        set => slots[position] = value;
    }
}
```

```output
Pickup | Empty | Arrived
```

در این ظرف، خانهٔ آخر `Length - 1` و برابر ۲ است. setter همان اندیس‌گذار عددی را برای آن خانه اجرا می‌کند. `^0` موقعیت بعد از آخرین خانه را نشان می‌دهد و در این قفسه برای خواندن یا نوشتن معتبر نیست.

## R060/3 replace

در `PriorityQueue<TElement, TPriority>` عضو و کلید اولویت را جدا می‌دهی. با مقایسه‌گر عددی پیش‌فرض، کوچک‌ترین کلید اول خارج می‌شود. در صف رسیدگی به هشدارها، دو هشدار با اولویت‌های متفاوت وارد شده‌اند. اولین بار فقط هشدار بعدی را نگاه می‌کنیم و سپس دو مورد را از صف درمی‌آوریم.

```csharp
var alerts = new PriorityQueue<string, int>();
alerts.Enqueue("Battery", 4);
alerts.Enqueue("Smoke", 1);

Console.WriteLine($"Next: {alerts.Peek()} ({alerts.Count})");
if (alerts.TryDequeue(out var first, out int priority))
    Console.WriteLine($"{first}: {priority} ({alerts.Count})");
Console.WriteLine(alerts.Dequeue());
```

```output
Next: Smoke (2)
Smoke: 1 (1)
Battery
```

`Peek` تعداد اعضا را عوض نکرد. `TryDequeue` هم خود عضو و هم اولویت را داد و تعداد را کم کرد. وقتی صف ممکن است خالی باشد، نتیجهٔ `TryDequeue` را پیش از استفاده از دو خروجی بررسی کن.

برای اولویت برابر، خود PriorityQueue ترتیب FIFO را تضمین نمی‌کند. اگر ترتیب ورود جزو قرارداد است، می‌توانی کلید `(Urgency, Arrival)` بدهی. مقایسهٔ tuple اول مؤلفهٔ اول و هنگام تساوی مؤلفهٔ دوم را بررسی می‌کند. شمارهٔ ورود کوچک‌تر زودتر از صف خارج می‌شود.

## R061/2 replace

`FrozenSet` و `FrozenDictionary` برای داده‌ای مناسب‌اند که یک‌بار ساخته و بارها خوانده می‌شود. اولی جواب عضویت می‌دهد و دومی مقدار یک کلید را می‌خواند. هزینهٔ ساخت را کنار تعداد خواندن‌های بعدی بسنج. برای قواعد مجموعه، مقایسه‌گر را هنگام ساخت بده.

در سامانهٔ اعزام، دو کد به یک مقصد اشاره می‌کنند اگر فرقشان فقط بزرگی حروف باشد. تابع زیر فرق عضویت در فهرست مقصدهای مجاز و خواندن مقصد از جدول کدها را نشان می‌دهد.

```csharp
using System.Collections.Frozen;

var stops = new[] { "S2", "s2", "W1" }.ToFrozenSet(StringComparer.OrdinalIgnoreCase);
var names = new Dictionary<string, string> { ["S2"] = "School" }
    .ToFrozenDictionary(StringComparer.OrdinalIgnoreCase);

Console.WriteLine(stops.Count);
if (names.TryGetValue("s2", out string? name))
    Console.WriteLine(name);
Console.WriteLine(stops.Contains("W1") && !names.ContainsKey("W1"));
```

```output
2
School
True
```

در مجموعه، `S2` و `s2` یک عضو حساب می‌شوند. جدول نام‌ها فقط S2 را نگه داشته است. W1 عضو مجموعه است و هنوز نام نگاشت‌شده‌ای ندارد. اگر قواعد یا داده عوض شد، نسخهٔ frozen تازه بساز. اگر مقادیر به شیءهای تغییرپذیر اشاره کنند، ثابت‌بودن ظرف به معنای ثابت‌بودن وضعیت آن شیءها نیست.

## R086/2 append

فرض کن گزارش زیر از یک سرویس صادرکننده گرفته شده است. اندازه‌ها فقط برای توضیح رابطه‌اند. منظور از کار آماده، کاری است که می‌تواند اجرا شود و منتظر پاسخ شبکه نیست.

| مشاهده | شروع فشار | چند ثانیه بعد |
| --- | --- | --- |
| CPU | ۱۸٪ | ۲۰٪ |
| تعداد workerهای pool | ۸ | ۲۲ |
| کارهای آماده در صف | ۲ | ۳۰ |

با وجود پایین‌بودن CPU، صف بزرگ‌تر شده و runtime worker بیشتری وارد کرده است. این الگو می‌تواند نشانهٔ starvation باشد. برای تأیید، stack چند worker را ببین و دنبال انتظار همگام روی Task بگرد. اگر CPU نزدیک اشباع و workerها مشغول محاسبه باشند، شواهد برای تشخیص دیگری است. اضافه‌کردن ریسه به‌تنهایی دلیل انتظار را برطرف نمی‌کند.

## R094/0 replace

در یک خط پردازش، تولیدکننده فقط ورودی‌های معتبر را به صف می‌فرستد و مصرف‌کننده نتیجهٔ آن‌ها را یکی‌یکی می‌خواند. ظرفیت صف تعداد کارهای منتظر را محدود می‌کند. با یک جای صف و دو مصرف‌کننده، ممکن است دو کار در حال انجام و یک کار در صف باشند. تولیدکننده وقتی جای صف پر است، برای جا باز شدن منتظر می‌ماند.

در مثال اسکن بسته، مقدار صفر از ورودی خراب آمده و قبل از صف کنار می‌رود. عملیات تولید و خواندن هم‌پوشان‌اند تا تولیدکننده در صف محدود بتواند منتظر خواننده بماند.

```csharp
using System.Threading.Channels;

var queue = Channel.CreateBounded<int>(1);
Task production = SendValid(queue.Writer);
await foreach (int package in queue.Reader.ReadAllAsync())
    Console.WriteLine($"Checked {package}");
await production;

static async Task SendValid(ChannelWriter<int> output)
{
    foreach (int package in new[] { 14, 0, 28 })
    {
        if (package > 0)
            await output.WriteAsync(package);
    }
    output.Complete();
}
```

```output
Checked 14
Checked 28
```

خواننده پس از اعلام پایان و خواندن عضوهای باقی‌مانده از حلقه خارج می‌شود. این نمونه ورودی ثابت دارد و فقط مسیر موفق را نشان می‌دهد. برای منبع واقعی، توکن لغو را به ورودی و نوشتن بده و شکست تولید را به مصرف‌کننده گزارش کن تا منتظر ورودیِ بیشتری نماند. اگر چند تولیدکننده داری، پایان کل صف تصمیم مشترک آن‌هاست.

وقتی دو مصرف‌کننده جدا کار می‌کنند، بسته‌ای که زودتر وارد شده ممکن است دیرتر تمام شود. اگر گزارش به ترتیب ورود وابسته است، زمان پایان کار مبنای ترتیب گزارش نیست.

## R100/0 append

گاهی بافر پس از خواندن یک پیام برای پیام بعدی دوباره استفاده می‌شود. برای گزارش بلندمدت فقط دو بایت برچسب را نگه دار. لازم نیست کل بافر را کپی کنی.

```csharp
byte[] payload = [10, 20, 30, 40];
byte[] archivedLabel = payload.AsSpan(1, 2).ToArray();
payload.AsSpan().Clear();
Console.WriteLine($"{archivedLabel[0]},{archivedLabel[1]}");
```

```output
20,30
```

`ToArray` روی تکهٔ انتخاب‌شده آرایهٔ مستقلی می‌سازد. پاک‌کردن بافر لازم برای پیام بعدی، دو بایت ذخیره‌شده را عوض نمی‌کند. برای استفادهٔ کوتاه در خود متد، ساختن نمای Span معمولاً همین کپی را لازم ندارد.

## API004/2 replace

یک روش idempotent است اگر اثر مورد درخواست از اجرای چند بار همان درخواست، همان اثر یک‌بار اجرا باشد. `GET`، `PUT` و `DELETE` این معنا را در HTTP دارند. اجرای دوباره ممکن است کد پاسخ دیگری بدهد. برای نمونه، چیزی که یک بار حذف شده در تلاش بعدی می‌تواند غایب باشد. `POST` به‌خودی‌خود این تضمین را ندارد. معنای `PATCH` هم به تغییر تعریف‌شده در قرارداد وابسته است.

در API دستگاه تهویه، نشانی تنظیمات کامل از قبل معلوم است. دمای آغازین ۲۰ است و بدنهٔ PUT همهٔ تنظیمات قابل‌ویرایش را می‌فرستد. پاسخ نخست در راه گم می‌شود و کلاینت همان درخواست را دوباره می‌فرستد.

```http
PUT /thermostats/9/settings HTTP/1.1
Host: building.example
Content-Type: application/json
Content-Length: 27

{"target":22,"mode":"heat"}
```

```output
After first execution: target=22, mode=heat
After repeated execution: target=22, mode=heat
```

عدد ۲۲ مقدار مقصد است. وقتی دوباره اعمال شود، تنظیمات همان مقدار را نگه می‌دارند. در قراردادی که عملیاتش «دو درجه اضافه کن» باشد، دو اجرا از ۲۰ به ۲۴ می‌رسند. این تفاوت را از معنی بدنه و عملیات تشخیص بده.

### تمرین

داشبورد دو بار با GET خوانده می‌شود. درخواست‌ها مقدار داشبورد را ثابت نگه می‌دارند و سرور هر بار یک ردیف گزارش داخلی می‌نویسد. آیا این گزارش‌گیری، روش خواندن را از idempotent بودن خارج می‌کند؟ اثر خواسته‌شده و اثر داخلی را جدا توضیح بده.

### معیار بررسی

درخواست، خواندن داده را می‌خواهد و تکرار آن اثر قراردادی تازه‌ای روی داشبورد ایجاد نمی‌کند. ثبت یک ردیف لاگ برای هر بار پردازش، اثر داخلی سرور برای عیب‌یابی است.

## API005/1 append

فرض کن گزارش وضعیت ایستگاه دو نمایش JSON و متن ساده دارد. این کلاینت هر دو را می‌خواند و متن ساده را ترجیح می‌دهد.

```http
GET /stations/12/status HTTP/1.1
Host: transit.example
Accept: text/plain, application/json;q=0.4
```

وزن نگفتهٔ `text/plain` برابر ۱ است. اگر این endpoint بر اساس همین ترجیح متن ساده را انتخاب کند، در پاسخ `Content-Type: text/plain` می‌فرستد. اگر فقط نمایش JSON موجود باشد، JSON با وزن ۰٫۴ هنوز قابل قبول است. `Accept` دربارهٔ پاسخ درخواستی است و این GET بدنه‌ای ارسال نکرده است.

## API019/1 replace

ظرف DI به‌ازای هر بار دریافت Transient نمونهٔ تازه می‌سازد. برای Scoped، دریافت‌های داخل یک scope یک نمونه می‌گیرند. در ASP.NET Core معمولاً هر درخواست scope خودش را دارد. Singleton در طول عمر همان ظرف مشترک است.

در این مثال کنسولی، دو scope نقش دو درخواست را دارند. برای اجرا در پروژهٔ کنسولی، `FrameworkReference` به `Microsoft.AspNetCore.App` را به فایل پروژه اضافه کن. در اولین محدوده شمارهٔ مرحله عوض می‌شود تا بتوانی تشخیص بدهی سرویس کدام درخواست را دوباره دریافت کرده‌ای.

```csharp
using Microsoft.Extensions.DependencyInjection;

var services = new ServiceCollection();
services.AddScoped<WorkState>();
using var host = services.BuildServiceProvider(validateScopes: true);

using (var first = host.CreateScope())
{
    first.ServiceProvider.GetRequiredService<WorkState>().Step = 3;
    Console.WriteLine(first.ServiceProvider.GetRequiredService<WorkState>().Step);
}
using var second = host.CreateScope();
Console.WriteLine(second.ServiceProvider.GetRequiredService<WorkState>().Step);

sealed class WorkState
{
    public int Step { get; set; }
}
```

```output
3
0
```

دریافت دوم در scope اول همان تغییر مرحله را می‌بیند. scope دوم WorkState جدا دارد و از صفر شروع می‌کند. اگر این نوع Transient بود، دریافت دوم در scope اول هم صفر می‌داد. اگر Singleton بود، درخواست بعدی هم مرحلهٔ ۳ را می‌دید. برای دادهٔ مربوط به یک درخواست، همین تفاوت دلیل انتخاب Scoped است.

اگر Singleton وضعیت قابل‌تغییر مشترک دارد، درخواست‌های هم‌زمان باید بتوانند ایمن به آن دسترسی داشته باشند.

## API031/2 replace

پیش از تکرار، سه چیز را بررسی کن. عملیات باید طبق قرارداد قابل تکرار باشد، شکست باید گذرا باشد و برای انتظار و یک تلاش دیگر زمان کافی بماند. برای ۴۰۴ عادی، تکرار در نمونهٔ کارگاه انجام نمی‌شود. در پاسخ ۵۰۳، `Retry-After` می‌تواند مدت انتظار را تعیین کند.

در مثال زیر، کلاینت گزارش نشست را با GET خوانده است. سقف کل عملیات ۵ ثانیه بود و تا دریافت اولین پاسخ ۴ ثانیه گذشته است.

```http
HTTP/1.1 503 Service Unavailable
Retry-After: 2
Content-Length: 0
```

فقط ۱ ثانیه از بودجه مانده است. ۲ ثانیه انتظار به‌تنهایی از بودجه بیرون می‌رود، پس درخواست دوم ارسال نمی‌شود. در نمونهٔ کارگاه، پایان بودجه ۵۰۴ و پاسخ بالادستِ غیرقابل استفاده ۵۰۲ گزارش می‌شود. این دو کد بخشی از قرارداد همان واسط‌اند.

### تمرین

کلاینت بعد از فرستادن POST ایجاد فاکتور پاسخ نگرفته است. سرور برای هر ارسال موفق فاکتور تازه می‌سازد. بودجهٔ زمانی هنوز کافی است، ولی شناسهٔ تلاش یا رسیدی برای تشخیص ثبت درخواست نداری. آیا ارسال خودکار دوباره درست است؟ دلیل را بگو.

### معیار بررسی

فاکتور ممکن است پیش از گم‌شدن پاسخ ثبت شده باشد. بدون تضمین جلوگیری از ثبت دوباره یا شاهدی که نشان دهد ارسال نخست اعمال نشده، POST خودکار تکرار نمی‌شود. کافی بودن زمان فقط یکی از شرط‌های تصمیم است.

## API038/1 replace

در NDJSON هر خط یک مقدار JSON مستقل است. پردازش‌کننده می‌تواند خط کامل را بدون انتظار برای بسته‌شدن یک آرایه بخواند. مرز بسته‌های شبکه لزوماً مرز خطوط نیست. تا کامل‌شدن یک خط داده را جمع کن و بعد همان خط را parse کن.

```http
HTTP/1.1 200 OK
Content-Type: application/x-ndjson
Content-Length: 58

{"sensor":"A","reading":18}
{"sensor":"B","reading":null}
```

در این نمایش دو رکورد داری. نخست می‌توانی حسگر A و عدد ۱۸ را پردازش کنی. خط B مقدار JSON معتبر `null` دارد و خواندن آن شکست نحوی نیست. در سرویس واقعی، نوشتن و flush هر خط می‌تواند داده را زودتر برای کلاینت آماده کند. پراکسی یا میان‌افزار ممکن است همچنان بافر داشته باشد. برای اعلان رویداد در مرورگر، SSE قالب دیگری دارد.

## SQL004/0 append

در مثال زیر برای سه فرم دو مقایسه را کنار هم اجرا کن. سطر WITH سه ردیف نمونه را برای همین دستور می‌سازد. به تفاوت صفر و خانهٔ بدون مقدار در خروجی توجه کن. SQLite در این پرس‌وجو شرط درست را با ۱، نادرست را با ۰ و نامعلوم را با خانهٔ خالی نشان می‌دهد.

```sql
WITH forms(id, note) AS (VALUES (31, 'open'), (32, ''), (33, NULL))
SELECT id, note IS NULL AS missing, note = '' AS empty
FROM forms ORDER BY id;
```

```output
31|0|0
32|0|1
33|1|
```

برای ۳۳ شرط اول درست است و شرط دوم مقدار نامعلوم می‌دهد. این تفاوت را در WHERE هم می‌بینی. WHERE فقط شرط‌های درست را نگه می‌دارد، پس `WHERE note = ''` فرم ۳۲ را نگه می‌دارد.

## SQL005/1 append

اگر دو کارگاه عنوان یکسانی در دو نوبت داشته باشند، برای «عنوان‌های یکتا» یک ستون کافی است. برای «جفت عنوان و نوبت» هر دو ستون معیارند.

```sql
WITH workshops(title, shift) AS (VALUES ('Art', 'AM'), ('Art', 'PM'), ('Music', 'PM'))
SELECT DISTINCT title, shift FROM workshops ORDER BY title, shift;
```

```output
Art|AM
Art|PM
Music|PM
```

با حذف `shift` از SELECT و ORDER BY، عنوان Art فقط یک‌بار می‌آید. DISTINCT ردیف خروجی را بعد از انتخاب ستون‌ها می‌سنجد.

## SQL015/1 append

هر ایستگاه باید در گزارش بماند و فقط اندازه‌گیری‌های تأییدشده‌اش شمرده شوند. ایستگاه ۲۰ یک خواندن تأییدنشده دارد. ایستگاه ۳۰ هنوز هیچ خواندنی ندارد.

```sql
WITH stations(id) AS (VALUES (10), (20), (30)),
     readings(id, station_id, approved) AS (VALUES (101, 10, 1), (102, 20, 0))
SELECT s.id, COUNT(r.id) AS approved_count
FROM stations AS s LEFT JOIN readings AS r
  ON r.station_id = s.id AND r.approved = 1
GROUP BY s.id ORDER BY s.id;
```

```output
10|1
20|0
30|0
```

شرط تأیید در `ON` فقط ردیف‌هایی را محدود می‌کند که اجازه دارند از سمت راست جفت شوند. اگر آن را به `WHERE r.approved = 1` منتقل کنی، ردیف‌های جایگزین با مقدار NULL هم حذف می‌شوند و دو ایستگاه از گزارش می‌افتند.

### تمرین

با دادهٔ تمرینی کتابخانه، برای عضو Sam دو شمارش `COUNT(*)` و `COUNT(l.id)` را از `members LEFT JOIN loans AS l` مقایسه کن. شرط اتصال، یکی بودن شناسهٔ عضو است.

### معیار بررسی

در دادهٔ تمرین، Sam یک امانت واقعی دارد و هر دو شمارش ۱ می‌شوند. این برابری فقط برای عضوی است که یک تطابق واقعی دارد. برای عضو بدون امانت، COUNT(*) ردیف جایگزین را هم می‌شمارد.

## SQL018/0 append

برای دیدن سرگذشت یک ردیف، از گزارش شیفت استفاده کن. تنها شیفت‌های حضوری ۸ یا بیشتر می‌خواهیم و جمع را برای هر تیم می‌گیریم.

```sql
WITH shifts(team, hours, onsite) AS
  (VALUES ('A', 8, 1), ('A', 9, 0), ('A', 4, 1), ('B', 10, 1))
SELECT team, SUM(hours) FROM shifts
WHERE onsite = 1 AND hours >= 8
GROUP BY team ORDER BY team;
```

```output
A|8
B|10
```

ردیف ۹ساعته به علت غیرحضوری‌بودن و ردیف ۴ساعته به علت حد ساعت حذف شد. هیچ‌کدام وارد جمع تیم A نشد. شرطی روی خود مجموع، مثل `SUM(hours) >= 10`، پس از تشکیل گروه معنا دارد و جای آن HAVING است.

## SQL026/0 replace

`NOT NULL` مقدار تهی را رد می‌کند. `DEFAULT` برای ستونی به کار می‌رود که هنگام INSERT نامش را نداده‌ای.

در مثال زیر، اول نام ستون دوم را از INSERT حذف می‌کنی و موتور مقدار پیش‌فرض را می‌گذارد. برای درج دوم، مقدار تعریف‌شده از سمت برنامه می‌آید.

```sql
CREATE TEMP TABLE lockers (id INTEGER PRIMARY KEY, floor INTEGER NOT NULL DEFAULT 1);
INSERT INTO lockers (id) VALUES (7);
INSERT INTO lockers (id, floor) VALUES (8, 0);
SELECT id, floor FROM lockers ORDER BY id;
```

```output
7|1
8|0
```

۰ مقدار معتبر و صریح است. اگر `floor` را با NULL بفرستی، قید NOT NULL آن درج را رد می‌کند. وجود DEFAULT، مقدار NULL ارسالی را بازنویسی نمی‌کند.

### تمرین

در رابط ثبت کمد، گزینهٔ «طبقهٔ پیش‌فرض» را اضافه کرده‌ای. همکار پیشنهاد کرده وقتی کاربر این گزینه را انتخاب می‌کند، مقدار NULL را برای floor بفرستی. دستور درج برای کمد ۹ را به شکلی بنویس که از مقدار پیش‌فرض استفاده کند.

### معیار بررسی

`INSERT INTO lockers (id) VALUES (9);` فیلد floor را حذف می‌کند. پایگاه داده طبقهٔ ۱ را ثبت می‌کند. درج NULL صریح با قید NOT NULL رد می‌شود.

## PG07/0 replace

`LIMIT` حداکثر اندازهٔ صفحه و `OFFSET` تعداد ردیف‌های ردشده از ابتدای ترتیب است. برای صفحه‌بندی، ترتیب همهٔ ردیف‌هایی که در صفحه‌ها پخش می‌شوند باید معین باشد. در میز پشتیبانی، دو درخواست فوریت برابر دارند. درخواست‌ها ابتدا با فوریت نزولی و در صورت تساوی با شمارهٔ یکتا به ترتیب صعودی خوانده می‌شوند.

```sql
WITH tickets(id, urgency) AS (VALUES (19, 4), (11, 4), (23, 2), (5, 1))
SELECT id, urgency FROM tickets
ORDER BY urgency DESC, id LIMIT 3;
```

```output
11|4
19|4
23|2
```

در این ترتیب، `id` تساوی فوریت را می‌شکند و ۱۱ قبل از ۱۹ می‌آید، هرچند دیرتر در VALUES نوشته شده است. اگر اندازهٔ صفحه یک ردیف باشد، با `LIMIT 1 OFFSET 1` یک ردیف رد می‌شود و ۱۹ صفحهٔ دوم است. حذف `id` این ترتیب بین دو ردیف هم‌فوریت را از قرارداد می‌گیرد.

ترتیب قطعی روی دادهٔ ثابت کافی است. اگر بین دو درخواست ردیفی درج یا حذف شود، جایگاه‌هایی که OFFSET رد می‌کند ممکن است تغییر کنند.

### تمرین

در گزارش سالن، داده‌ها به صورت (id, ظرفیت) برابر (۵، ۳۰)، (۲، ۴۰)، (۶، ۴۰) و (۹، ۱۰) هستند. ترتیب موردنیاز ظرفیت نزولی و در تساوی شناسهٔ نزولی است. برای صفحهٔ دوم با اندازهٔ ۲، جهت‌های ORDER BY و دو شناسهٔ خروجی را بنویس.

### معیار بررسی

با `ORDER BY capacity DESC, id DESC LIMIT 2 OFFSET 2` ترتیب چهار شناسه ۶، ۲، ۵، ۹ است. صفحهٔ دوم به‌ترتیب ۵ و ۹ را دارد.

## PG12/1 replace

`to_tsvector` متن را به واژه‌های قابل جست‌وجو تبدیل می‌کند. `plainto_tsquery` از کلمات درخواست کاربر شرط می‌سازد و `@@` تطابق را می‌سنجد. برای متن و شرط از پیکربندی یکسان استفاده کن. دو پرس‌وجوی زیر تنها در پیکربندی فرق دارند.

```sql
SELECT to_tsvector('english', 'Cats rested') @@ plainto_tsquery('english', 'cat'),
       to_tsvector('simple',  'Cats rested') @@ plainto_tsquery('simple',  'cat');
```

```output
t|f
```

`english`، `cats` را به ریشهٔ `cat` می‌رساند. در `simple` این دو شکل واژه یکسان نمی‌شوند. برای متن فارسی، پیکربندی و نمونه‌های واقعی مانند نیم‌فاصله و شکل‌های مختلف حروف را با دادهٔ خودت امتحان کن.

### تمرین

در پیکربندی english، متن `Layers of cold air` را ابتدا برای `cold air` و بعد برای `cold water` با `plainto_tsquery` بررسی کن. دلیل تفاوت را بنویس.

### معیار بررسی

بررسی اول true و بررسی دوم false است. عبارت ساده به هر دو واژهٔ معنادار نیاز دارد و متن فاقد water است.

## PG19/0 replace

در B-tree، انتخاب ستون اول را از روی الگوی خواندن شروع کن. در گزارش نمونه، دستگاه ثابت است و مشاهده‌ها به ترتیب زمان نزولی می‌آیند. ایندکس `(device_id, measured_on DESC)` ردیف‌های آن دستگاه را پشت‌سرهم قرار می‌دهد. پرس‌وجویی با شرط روی تاریخ و بدون شناسه ممکن است برنامهٔ دیگری بگیرد.

```sql
CREATE TEMP TABLE readings (device_id integer, measured_on date, value integer);
INSERT INTO readings VALUES (8, DATE '2025-06-01', 16),
                            (4, DATE '2025-06-02', 25),
                            (8, DATE '2025-06-03', 21);
CREATE INDEX readings_device_date ON readings (device_id, measured_on DESC);
SELECT value FROM readings WHERE device_id = 8 ORDER BY measured_on DESC;
```

```output
21
16
```

برای دستگاه ۸، تاریخ جدیدتر اول می‌آید. روی این جدول کوچک ممکن است planner خواندن کامل را ارزان‌تر بداند. با داده‌ای نزدیک به اندازه و توزیع واقعی از `EXPLAIN` برای سنجش انتخاب موتور استفاده کن.

### تمرین

گزارش دوم مشاهده‌های همهٔ دستگاه‌ها را به ترتیب `measured_on DESC` می‌خواهد. آیا ایندکس `(device_id, measured_on DESC)` همین ترتیب سراسری را فراهم می‌کند؟ در پلن چه چیزی را نگاه می‌کنی؟

### معیار بررسی

ایندکس در درجهٔ اول با device_id مرتب است. زمان فقط داخل هر گروه دستگاه مرتب است. در EXPLAIN، گره مرتب‌سازی یا مسیر دیگری که خروجی را به ترتیب لازم تأمین کرده بررسی کن.

## PG19/1 replace

ایندکس جزئی فقط ردیف‌هایی را نگه می‌دارد که شرط تعریفش را دارند. در صف تعمیر، سرپرست معمولاً تیکت باز هر تیم را می‌خواند. گزارش تاریخچه هم تیکت بسته و هم باز را لازم دارد.

```sql
CREATE TEMP TABLE repairs (id integer PRIMARY KEY, team integer, state text);
INSERT INTO repairs VALUES (41, 3, 'open'), (42, 3, 'closed'), (43, 2, 'open');
CREATE INDEX repairs_open_team ON repairs (team) WHERE state = 'open';
SELECT id FROM repairs WHERE team = 3 AND state = 'open';
SELECT id FROM repairs WHERE team = 3 ORDER BY id;
```

```output
41
41
42
```

شرط پرس‌وجوی اول تضمین می‌کند ردیف در زیرمجموعهٔ باز است. شرط گزارش تاریخچه چنین تضمینی نمی‌دهد و ۴۲ را هم لازم دارد. داشتن این شرط، ایندکس را برای بررسی planner واجد شرایط می‌کند. استفادهٔ واقعی به هزینه و اندازهٔ جدول بستگی دارد.

در کارگاه، جدول بزرگ‌تر plan_loans از قبل در کد تمرین آماده می‌شود. گزارش باید id و borrowed_on را برای عضو ۷۷۷ به ترتیب borrowed_on نزولی بدهد. پلن همان گزارش را قبل و بعد از ساخت ایندکس مقایسه می‌کنی.

### تمرین

تیکت‌های در انتظار را به داشبورد اضافه کرده‌ای. شرط تازه `team = 3 AND state IN ('open', 'waiting')` است. آیا ایندکس جزئی `WHERE state = 'open'` برای خواندن تمام ردیف‌های این شرط کافی است؟ یک ورودی نقض‌کننده بنویس.

### معیار بررسی

تیکت تیم ۳ با وضعیت waiting از شرط داشبورد می‌گذرد ولی عضو زیرمجموعهٔ ایندکس نیست. ایندکس به‌تنهایی همهٔ ردیف‌های لازم را پوشش نمی‌دهد.

## PG20/0 replace

GIN کلیدهای درون یک مقدار مرکب را ایندکس می‌کند. کلاس پیش‌فرض `jsonb_ops` هم وجود کلید و هم containment را پشتیبانی می‌کند. `jsonb_path_ops` برای عملگرهای محدودتری از جمله `@>` استفاده می‌شود. انتخاب کلاس را از روی عملگرهای پرس‌وجو شروع کن.

```sql
CREATE TEMP TABLE readings_meta (id integer PRIMARY KEY, details jsonb);
INSERT INTO readings_meta VALUES (7, '{"sensor":{"unit":"C","kind":"air"}}'),
                                 (8, '{"sensor":{"unit":"F"},"alert":false}'),
                                 (9, '{"unit":"C"}');
CREATE INDEX readings_meta_path ON readings_meta USING gin (details jsonb_path_ops);
SELECT id FROM readings_meta WHERE details @> '{"sensor":{"unit":"C"}}'::jsonb;
SELECT id FROM readings_meta WHERE details ? 'alert';
```

```output
7
8
```

در درخواست اول `unit` باید داخل `sensor` باشد و ردیف ۹ به همین خاطر حذف می‌شود. درخواست دوم فقط وجود کلید سطح اول `alert` را می‌سنجد و مقدار false هم کافی است. این ایندکس از عملگر `?` پشتیبانی نمی‌کند. اگر این الگو رایج است، پیش‌فرض GIN را آزمایش کن.

### تمرین

می‌خواهی سندهای دارای هر دو کلید سطح بالای `alert` و `sensor` را با `?&` پیدا کنی. در کنار آن، پرس‌وجوهای `@>` فعال‌اند. برای آزمایش یک ایندکس GIN مشترک روی details از کدام کلاس عملگر شروع می‌کنی؟ چرا؟

### معیار بررسی

`jsonb_ops` برای هر دو عملگر گزینهٔ قابل آزمایش است. `jsonb_path_ops`، `@>` را پشتیبانی می‌کند و عملگر وجود هم‌زمان کلیدها را پوشش نمی‌دهد. انتخاب نهایی را با EXPLAIN روی بار تمرین بسنج.

## PG20/1 replace

ایندکس عبارت GIN می‌تواند بردار متن حاصل از تبدیل مشخصی را نگه دارد. اگر با پیکربندی دیگری بردار بسازی، عبارت پرس‌وجو دیگر با عبارت ایندکس یکی نیست و معنی نتیجه هم می‌تواند عوض شود.

```sql
CREATE TEMP TABLE bulletins (id integer PRIMARY KEY, body text);
INSERT INTO bulletins VALUES (2, 'Bridges reopen'), (4, 'One bridge closed'), (6, 'Road closed');
CREATE INDEX bulletins_words ON bulletins USING gin (to_tsvector('english', body));
SELECT id FROM bulletins
WHERE to_tsvector('english', body) @@ plainto_tsquery('english', 'bridge') ORDER BY id;
SELECT id FROM bulletins
WHERE to_tsvector('simple', body) @@ plainto_tsquery('simple', 'bridge') ORDER BY id;
```

```output
2
4
4
```

دو خط اول از پرس‌وجوی `english` می‌آیند. در پرس‌وجوی دوم، فقط ۴ شامل واژهٔ کامل `bridge` است. ایندکس برای عبارت تنظیم‌شده با `english` ساخته شده و برای شرط `simple` جایگزین نمی‌شود. انتخاب یا رد ایندکس برای پرس‌وجوی سازگار را روی دادهٔ نماینده با EXPLAIN بسنج.

### تمرین

در پرس‌وجوی تازه کسی `to_tsvector(body)` نوشته و در محیط خودش تنظیم پیش‌فرض متن english است. برای هماهنگی پایدار با ایندکس بولتن‌ها در محیط دیگر چه چیزی را در شرط تغییر می‌دهی؟

### معیار بررسی

همان عبارت `to_tsvector('english', body)` را در شرط بنویس و سازندهٔ `tsquery` را هم با english فراخوانی کن. عبارت وابسته به تنظیم پیش‌فرض نشست یا دیتابیس، قرارداد یکسانی در محیط دیگر ایجاد نمی‌کند.

## PG21/1 replace

`UPDATE` و `DELETE` نسخه‌های پیشین ردیف‌ها را جا می‌گذارند. وقتی snapshot دیگری به آن‌ها نیاز نداشته باشد، `VACUUM` عادی فضا را برای استفادهٔ دوباره آماده می‌کند. یک تغییر وضعیت می‌تواند نسخهٔ قدیمی ایجاد کند، حتی وقتی تعداد ردیف‌ها ثابت می‌ماند.

```sql
CREATE TEMP TABLE print_jobs (id integer PRIMARY KEY, state text);
INSERT INTO print_jobs VALUES (1, 'queued'), (2, 'queued'), (3, 'queued');
UPDATE print_jobs SET state = 'printed' WHERE id IN (1, 2);
VACUUM (ANALYZE) print_jobs;
SELECT state, count(*) FROM print_jobs GROUP BY state ORDER BY state;
```

```output
printed|2
queued|1
```

هر سه کار باقی هستند و توزیع state تغییر کرده است. VACUUM می‌تواند نسخه‌های قدیمی قابل پاک‌سازی را جمع کند و ANALYZE آمار تازه برای planner می‌سازد. این شمارش وضعیت کسب‌وکار را نشان می‌دهد. برای اندازهٔ فایل یا مقدار فضای بازیافتی، شاهد جداگانه لازم است. جدول موقت را در همان نشست و VACUUM را خارج از بلوک تراکنش اجرا کن.

برای جدول‌های معمولی، autovacuum بخش زیادی از نگهداری را زمان‌بندی می‌کند. نشست دیگر به جدول موقت این مثال دسترسی ندارد. برای آزمایش آن، VACUUM را در همان نشست دستی بزن.

## PG25/1 replace

وقتی داخل یک بلوک PL/pgSQL خطایی به EXCEPTION برسد، تغییرهای همان بلوک برمی‌گردند. برای جداکردن خطاها می‌توانی هم نوع استثنا و هم نام قید را بررسی کنی. در مثال زیر، مدرسه نام کاربری و شمارهٔ کارت را جدا یکتا کرده است. تکرار نام به پیام کاربردی تبدیل می‌شود و تکرار کارت خطا می‌ماند.

```sql
CREATE TEMP TABLE badges (
    username text CONSTRAINT badge_user_unique UNIQUE,
    card integer CONSTRAINT badge_card_unique UNIQUE CONSTRAINT badge_positive_card CHECK (card > 0)
);
INSERT INTO badges VALUES ('nilo', 8);

CREATE FUNCTION pg_temp.register_badge(p_name text, p_card integer) RETURNS text
LANGUAGE plpgsql AS $$
DECLARE
    failed_constraint text;
BEGIN
    INSERT INTO badges VALUES (p_name, p_card);
    RETURN 'created';
EXCEPTION WHEN unique_violation THEN
    GET STACKED DIAGNOSTICS failed_constraint = CONSTRAINT_NAME;
    IF failed_constraint = 'badge_user_unique' THEN
        RETURN 'name_taken';
    END IF;
    RAISE;
END;
$$;

SELECT pg_temp.register_badge('nilo', 9);
SELECT pg_temp.register_badge('saba', 9);
```

```output
name_taken
created
```

در تلاش نخست کارت ۹ ثبت نمی‌شود، پس تلاش دوم می‌تواند با همان کارت موفق شود. در فراخوانی فرضی `register_badge('dara', 8)` مسیر `RAISE` اجرا می‌شود، چون قید خطادار مربوط به کارت است. برای یک درج ساده، `ON CONFLICT` با مقصد مشخص هم گزینهٔ قابل بررسی است.

### تمرین

بعد از اجرای مثال، تابع `pg_temp.register_badge('dara', -1)` را صدا بزن. آیا پیام name_taken می‌دهد یا خطا؟ نام قید و نوع خطا را از پاسخ پیدا کن.

### معیار بررسی

کد `23514` برای نقض CHECK روی badge_positive_card به فراخواننده می‌رسد. handler تابع فقط unique_violation را می‌گیرد، پس این خطا به name_taken تبدیل نمی‌شود.

## PG26/0 replace

تریگر در واکنش به رخداد جدول اجرا می‌شود. `BEFORE` می‌تواند دادهٔ ردیف را پیش از ثبت آماده کند. `AFTER` به نتیجهٔ همان دستور واکنش نشان می‌دهد. برای INSERT دادهٔ ردیف تازه در `NEW` و برای DELETE دادهٔ ردیف حذف‌شده در `OLD` است. در UPDATE هر دو در دسترس‌اند.

انبار می‌خواهد شناسه و محل آخرین مشاهدهٔ هر قطعهٔ حذف‌شده را برای گزارش نگه دارد. تریگر پس از اجرا شدن حذف از دادهٔ ردیف قبلی می‌خواند.

```sql
CREATE TEMP TABLE parts (id integer PRIMARY KEY, aisle text);
CREATE TEMP TABLE removed_parts (id integer, previous_aisle text);
INSERT INTO parts VALUES (15, 'K2'), (22, 'A1');

CREATE FUNCTION pg_temp.capture_removal() RETURNS trigger
LANGUAGE plpgsql AS $$
BEGIN
    INSERT INTO removed_parts VALUES (OLD.id, OLD.aisle);
    RETURN NULL;
END;
$$;

CREATE TRIGGER parts_capture_removal
AFTER DELETE ON parts FOR EACH ROW EXECUTE FUNCTION pg_temp.capture_removal();
DELETE FROM parts WHERE id = 15;
SELECT id, previous_aisle FROM removed_parts ORDER BY id;
```

```output
15|K2
```

تریگر برای قطعهٔ ۱۵ یک‌بار اجرا شد. جدول گزارش به ردیف اصلی وابسته نیست و اطلاعات حذف‌شده را حفظ می‌کند. مقدار برگشتی تریگر AFTER روی ردیف اثری ندارد.

### تمرین

بعد از اجرای مثال، قطعهٔ ۳۱ را در راهروی B3 درج و در یک DELETE دو قطعهٔ باقی‌مانده را حذف کن. گزارش removed_parts را به ترتیب شناسه بخوان. دستور حذف دوم چند رخداد اضافه می‌کند؟

### معیار بررسی

حذف دوم دو ردیف را پیدا می‌کند و FOR EACH ROW برای هر کدام جدا اجرا می‌شود. گزارش نهایی ۱۵ با K2، ۲۲ با A1 و ۳۱ با B3 را دارد.

## PG26/1 replace

نوشتن تریگر همراه دستور اصلی در همان تراکنش انجام می‌شود. تراکنش نمونه تنظیم دمای هدف را به‌روز می‌کند و تریگر تغییر مقدار را در گزارش ثبت می‌کند. قبل و بعد از برگشت تراکنش، هر دو جدول را مشاهده کن.

```sql
CREATE TEMP TABLE settings (id integer PRIMARY KEY, temperature integer);
CREATE TEMP TABLE setting_history (before_value integer, after_value integer);
INSERT INTO settings VALUES (1, 17);
CREATE FUNCTION pg_temp.capture_adjustment() RETURNS trigger
LANGUAGE plpgsql AS $$
BEGIN
    INSERT INTO setting_history VALUES (OLD.temperature, NEW.temperature);
    RETURN NULL;
END;
$$;
CREATE TRIGGER settings_capture_adjustment
AFTER UPDATE OF temperature ON settings
FOR EACH ROW WHEN (OLD.temperature IS DISTINCT FROM NEW.temperature)
EXECUTE FUNCTION pg_temp.capture_adjustment();

BEGIN;
UPDATE settings SET temperature = 19 WHERE id = 1;
SELECT before_value, after_value FROM setting_history;
ROLLBACK;
SELECT temperature, (SELECT count(*) FROM setting_history) FROM settings;
```

```output
17|19
17|0
```

خط اول درون تراکنش دیده می‌شود. پس از ROLLBACK هم دما ۱۷ است و هم تاریخچه خالی است. برای اعلان شبکه‌ای همین تضمین وجود ندارد. می‌توانی رویداد را در جدول داخلی به‌صورت تراکنشی ثبت کنی تا فرستندهٔ جدا بعد از ثبت نهایی آن را بخواند.

### تمرین

بعد از نمونه و در همان نشست، یک تراکنش تازه باز کن و دما را به ۱۸ برسان. این بار COMMIT بزن و نتیجهٔ دما و آخرین ردیف گزارش را بخوان. برای دیدن نتیجه از یک نشست دیگر، چه چیزی در ساخت جدول‌ها باید عوض شود؟

### معیار بررسی

دما ۱۸ ثبت می‌شود و ردیف تاریخچهٔ `17|18` باقی می‌ماند. این نمونه از جدول‌های موقت استفاده می‌کند. برای دیدن نتیجه از نشست دیگر، در پایگاه تمرین جدول‌های معمولیِ قابل دسترس برای هر دو نشست بساز.
