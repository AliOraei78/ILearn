from core_builder import (
    bug_line_act,
    choice_act,
    explain_act,
    fill_blank_act,
    interview_challenge,
    job_ready_meta,
    match_act,
    order_act,
    ra_unit,
    repair_act,
    rubric_item,
    session,
    workshop_act,
)


RAJ00 = ra_unit(
    0,
    0,
    "تصویر بزرگ HTTP، اولین Minimal API در .NET 10 و تقلب‌نامهٔ C#",
    "کالبد پاکت خام HTTP (متد، URL/پورت، Kestrel، Accept، Content-Type، Body JSON)؛ اولین Minimal API با Results در برابر TypedResults، OpenAPI، JsonSerializerDefaults.Web و تست با curl و .http؛ تقلب‌نامهٔ نحو C# درون APIها (record، =>، Results<A,B>، {id:int}، async/await، DI)",
    "ساخت تصویر ذهنی روشن از نحوهٔ گفت‌وگوی کلاینت و سرور روی HTTP، اجرای اولین REST API در .NET 10 و تسلط سریع بر نشانه‌های C# به‌کاررفته در دوره",
    "اگر تا به حال سرویس وب ننوشته‌ای یا با نحوهٔ کارکرد REST API در .NET 10 آشنا نیستی، این فصل در سه بخش پایه‌های HTTP، اولین Endpoint دات‌نت ۱۰ و تقلب‌نامهٔ نحو C# درون APIها را صفر تا صد روشن می‌کند.",
    prerequisites=[],
    example="""
using System.Text.Encodings.Web;
using Microsoft.AspNetCore.Builder;
using Microsoft.AspNetCore.Http;
using Microsoft.Extensions.DependencyInjection;

// شبیه‌سازی درون‌حافظهٔ چرخهٔ درخواست HTTP و خروجی TypedResults (نیازمند سرور زنده نیست؛
// ServiceCollection برای ثبت ابزارهای JSON و MemoryStream + StreamReader برای خواندن پاسخ در حافظه به جای شبکه است؛
// UnsafeRelaxedJsonEscaping فقط برای خوانایی فارسی در کنسول است و هرگز برای درون‌نشاندن مستقیم JSON درون تگ HTML امن نیست):
var services = new ServiceCollection()
    .AddLogging()
    .ConfigureHttpJsonOptions(o => o.SerializerOptions.Encoder = JavaScriptEncoder.UnsafeRelaxedJsonEscaping)
    .BuildServiceProvider();
var ctx = new DefaultHttpContext { RequestServices = services };
ctx.Request.Method = HttpMethods.Post;
ctx.Request.Path = "/api/tickets";
ctx.Response.Body = new MemoryStream();

var created = TypedResults.Created("/api/tickets/101", new TicketResponse(101, "قطعی درگاه پرداخت", "Open"));
await created.ExecuteAsync(ctx);

ctx.Response.Body.Position = 0;
var json = await new StreamReader(ctx.Response.Body).ReadToEndAsync();
Console.WriteLine($"Status: {ctx.Response.StatusCode} | Location: {ctx.Response.Headers.Location}");
Console.WriteLine(json);

public sealed record TicketResponse(int Id, string Title, string Status);
""",
    example_output="""
Status: 201 | Location: /api/tickets/101
{"id":101,"title":"قطعی درگاه پرداخت","status":"Open"}
""",
    sessions=[
        session(
            "کالبد یک درخواست و پاسخ HTTP: پاکت خام شبکه، URL، پورت و JSON",
            "شناخت شفاف اجزای پیام خام HTTP، نقش Kestrel و پورت شبکه، و فرق کلاینت با سرور در تبادل داده",
            """### تصویر ذهنی: پاکت نامهٔ متنی میان کلاینت و سرور

وقتی مرورگر، اپلیکیشن موبایل یا یک سرویس دیگر از بک‌اند داده می‌خواهد، دو برنامهٔ جدا از هم از طریق شبکه به زبان قراردادی **HTTP (پروتکل انتقال فرامتن)** صحبت می‌کنند. فرستنده را **کلاینت (Client)** و پاسخ‌دهنده را **سرور (Server)** می‌نامیم؛ در دات‌نت، وب‌سرور بومیِ گوش‌دهنده روی پورت شبکه (مثلاً پورت `5050` در نشانی `http://localhost:5050/api/tickets?status=Open`) همان **Kestrel** است.

نکتهٔ مهم وب واقعی: **`localhost`** آدرس محلی همین سیستم خودت (`127.0.0.1`) است. در محیط واقعی همیشه از **`HTTPS` (پروتکل HTTP روی تونل رمزنگاری‌شدهٔ `TLS`)** استفاده می‌کنیم تا رمزها و توکن‌ها در مسیر شبکه شنود نشوند! همچنین در اصطلاحات، **`URI`** شناسهٔ منبع (مثل `/api/tickets/42`) و **`URL`** نشانی کامل شبکه (همراه `https://...` و میزبان) است.

یک درخواست واقعی HTTP که از روی سیم شبکه عبور می‌کند دقیقاً مثل این متن خام چهار بخش دارد:

```http
POST /api/tickets HTTP/1.1
Host: localhost:5050
Accept: application/json
Content-Type: application/json

{"title": "خطای درگاه پرداخت"}
```

- **خط شروع (Start Line):** نوع کار یا **متد HTTP** (مثل `GET` برای خواندن یا `POST` برای ساختن) + مسیر منبع (**URI**) + نسخهٔ پروتکل. بخش انتهایی بعد از علامت `?` در نشانی (مثل `?status=Open` یا `?includeNotes=true`) را **Query String** می‌نامند که پارامترهای فیلتر یا تنظیم جست‌وجو را منتقل می‌کند.
- **سربرگ‌ها (Headers):** برچسب‌های کنترلی روی پاکت؛ مثل `Content-Type: application/json` (فرمت بدنهٔ ارسالی)، `Accept: application/json` (فرمتی که کلاینت مایل است پاسخ را بگیرد) و `Authorization` (توکن هویت).
- **خط خالی جداکننده:** مرز پایان سربرگ‌ها و شروع بدنه.
- **بدنه (Body):** محمولهٔ اصلی به فرمت **JSON (متن ساختاریافتهٔ کلید-مقدار)**؛ معمولاً در `POST` (ساخت منبع) یا `PUT` (جایگزینی کامل منبع) پر و در `GET` خالی است.

### پاسخ سرور دقیقاً چه بخش‌هایی دارد؟

سرور درخواست را پردازش می‌کند و پاسخ متنی برمی‌گرداند که خط اول آن یک **کد وضعیت (Status Code)** دارد: `2xx` موفق (`200 OK` یا `201 Created`)، `4xx` خطای کلاینت و `5xx` خطای داخلی سرور:

```http
HTTP/1.1 201 Created
Content-Type: application/json; charset=utf-8
Location: /api/tickets/101

{"id":101,"title":"خطای درگاه پرداخت"}
```

| بخش HTTP | در درخواست (Request) | در پاسخ (Response) | مثال ملموس در پروژهٔ تیکتینگ |
| --- | --- | --- | --- |
| خط اول | متد + مسیر + نسخه | نسخه + کد وضعیت سه‌رقمی | `POST /api/tickets` -> `201 Created` |
| سربرگ (Header) | `Accept`، `Content-Type`، توکن | `Content-Type`، `Location` | `Content-Type: application/json` -> `Location: /api/tickets/101` |
| بدنه (Body) | دادهٔ ورودی کاربر | دادهٔ خروجی یا خطای ساختاریافته | JSON تیکت ثبت‌شده با `id` جدید |

### شبیه‌سازی پاکت Request و Response در کد C#

در ASP.NET Core، هر درخواست به‌شکل یک شیء **`HttpContext` (ظرف اطلاعات درخواست و پاسخ جاری)** وارد کد تو می‌شود. کد زیر یک **تمرین کنسولی با `DefaultHttpContext`** است تا بدون نیاز به بالا آوردن وب‌سرور، پر کردن درخواست و خواندن وضعیت پاسخ را ببینی.""",
            """
using Microsoft.AspNetCore.Http;

// شبیه‌سازی کنسولی پاکت Request و Response با DefaultHttpContext:
var ctx = new DefaultHttpContext();
ctx.Request.Method = "GET";
ctx.Request.Path = "/api/tickets/42";
ctx.Request.QueryString = new QueryString("?includeNotes=true");
ctx.Request.Headers.Accept = "application/json";

ctx.Response.StatusCode = StatusCodes.Status200OK;
ctx.Response.ContentType = "application/json; charset=utf-8";

Console.WriteLine($"{ctx.Request.Method} {ctx.Request.Path}{ctx.Request.QueryString}");
Console.WriteLine($"Accept={ctx.Request.Headers.Accept} -> Status={ctx.Response.StatusCode}");
""",
            """
GET /api/tickets/42?includeNotes=true
Accept=application/json -> Status=200
""",
            "فراموش کردن تفاوت `Headers` (`Accept`/`Content-Type`) و `Body` (دادهٔ اصلی) یا فرستادن بدنهٔ JSON بدون تنظیم `Content-Type: application/json`.",
            "با زبان ساده توضیح بده چهار بخش اصلی یک درخواست HTTP چیست و هر یک در پروژهٔ تیکتینگ چه اطلاعاتی را حمل می‌کنند.",
            "ذکر دقیق متد و URI در Start Line، متادیتا در Headers (مانند `Accept` و `Content-Type`)، خط خالی جداکننده، و دادهٔ JSON در Body.",
            ["primer-http-anatomy"],
            resume_index=0,
            after_text="""وقتی شکل خام درخواست و پاسخ HTTP برایت جا افتاد، نوبت ساخت اولین Minimal API در دات‌نت ۱۰ و تست آن با `curl` و فایل `.http` است.""",
        ),
        session(
            "اولین Minimal API در .NET 10، `TypedResults`، OpenAPI و تست واقعی",
            "شناخت ساختار اجرای Endpoint در .NET 10 با MapGet و TypedResults، تفاوت با Results، پیش‌فرض وب JSON و تست با curl و فایل .http",
            """### Endpoint و Minimal API به زبان ساده

**Endpoint (نقطهٔ پایانی)** یعنی یک نشانی مشخص به همراه متد HTTP که به یک متد C# وصل شده است؛ مثلاً وقتی کسی `GET /api/tickets/1` می‌فرستد، تابع خواندن تیکت اجرا می‌شود.

در ASP.NET Core مدرن دو سبک نوشتن Endpoint داریم: کلاس‌های کنترلر (`ControllerBase`) و **Minimal API** که مستقیماً روی شیء `app` مسیر را به یک تابع متصل می‌کند و سربار کمتری دارد.

### سه قطعهٔ اصلی `Program.cs` و فرق `Results` با `TypedResults`

1. **`WebApplication.CreateBuilder(args)`:** خواندن تنظیمات (`appsettings.json`)، پیکربندی لاگ و آماده‌سازی ظرف **DI (تزریق وابستگی)** که سرویس‌های مورد نیاز را خودکار می‌سازد و به متدها می‌دهد.
2. **`app.MapGet` / `app.MapPost`:** اتصال مسیر (مثل `/api/tickets/{id:int}`) به تابع پاسخ‌دهنده.
3. **`TypedResults` در برابر `Results` و آشنایی با `OpenAPI`:** هر دو کلاس خروجی‌های HTTP را می‌سازند، اما برگرداندن خام یک شیء یا `Results.Ok(...)` (نوع کلی `IResult`) وضعیت‌های مختلف خروجی را در امضای تابع پنهان کرده و بررسی نوع دقیق در تست واحد را سخت می‌کند؛ در حالی که **`TypedResults.Ok(item)`** خروجی کامپایل‌تایم دقیق (`Ok<TicketItem>`) برمی‌گرداند تا هم در **تست‌پذیری مستقیم (Unit Test)** نوع خروجی دقیقاً سنجیده شود و هم **OpenAPI** (استاندارد رسمی و خودکار مستندسازی و تولید قرارداد ماشین‌خوان برای Endpointهای HTTP) دقیقاً بفهمد خروجی چیست!

در ادامه و کد کنسولی پایین عبارت **DTO (Data Transfer Object)** را زیاد می‌بینی؛ منظور مدل داده‌ایِ اختصاصی برای انتقال تمیز داده میان کلاینت و سرور است (برخلاف مدل‌های داخلی جدول دیتابیس).

```csharp
using Microsoft.AspNetCore.Builder;
using Microsoft.AspNetCore.Http;
using Microsoft.AspNetCore.Http.HttpResults;

var builder = WebApplication.CreateBuilder(args);
var app = builder.Build();

var store = new List<TicketItem> { new(1, "کندی گزارش مالی", "Open") };

app.MapGet("/api/tickets/{id:int}", Results<Ok<TicketItem>, NotFound> (int id) =>
{
    var item = store.FirstOrDefault(t => t.Id == id);
    return item is not null ? TypedResults.Ok(item) : TypedResults.NotFound();
});

app.MapPost("/api/tickets", (CreateTicketInput input) =>
{
    var next = new TicketItem(store.Count + 1, input.Title, "Open");
    store.Add(next);
    return TypedResults.Created($"/api/tickets/{next.Id}", next);
});

app.Run();

public sealed record TicketItem(int Id, string Title, string Status);
public sealed record CreateTicketInput(string Title);
```

```output
// خروجی ساختار: پس از اجرای سرویس با dotnet run، Kestrel روی پورت محلی گوش می‌دهد
```

### تست سریع API با `curl` و فایل `.http` + تلهٔ خطای `415`

برای تست واقعی `POST` نمی‌توانی آدرس را در نوار مرورگر تایپ کنی (مرورگر فقط `GET` می‌فرستد!). در محیط توسعه از دستور خط فرمان `curl` (در **PowerShell ویندوز** به‌جای `curl` بنویس `curl.exe` یا از فایل `.http` داخلی VS Code / Visual Studio / Rider استفاده کن تا دردسر کوتیشن نداشته باشی):

```text
# راه‌اندازی اولین پروژهٔ وب واقعی روی .NET 10 و پورت ۵۰۵۰ در ترمینال (یا PowerShell):
dotnet new web -n TicketingApi
cd TicketingApi
dotnet run --urls http://localhost:5050
```

فرمان `dotnet new web` اسکلت کمینهٔ Minimal API و فایل `Properties/launchSettings.json` را می‌سازد (در حالت عادی پورت تصادفی می‌گیرد؛ کلید `--urls http://localhost:5050` آن را دقیقاً روی پورت ۵۰۵۰ می‌آورد).

```http
POST http://localhost:5050/api/tickets
Content-Type: application/json

{"title": "قطعی چاپگر"}
```

```bash
# معادل در ترمینال لینوکس/مک:
curl -X POST http://localhost:5050/api/tickets -H "Content-Type: application/json" -d '{"title":"قطعی چاپگر"}'

# معادل دقیق در PowerShell ویندوز (با --% پاورشل گیومه‌ها را پاک نمی‌کند؛ یا از Invoke-RestMethod کمک بگیر):
curl.exe --% -X POST http://localhost:5050/api/tickets -H "Content-Type: application/json" -d "{\\"title\\":\\"قطعی چاپگر\\"}"
# یا به شکل بومی در PowerShell:
Invoke-RestMethod -Method Post -Uri http://localhost:5050/api/tickets -ContentType "application/json; charset=utf-8" -Body '{"title":"قطعی چاپگر"}'
```

- **چرا هدر `Content-Type: application/json` اجباری است؟** اگر این هدر را فراموش کنی، سرور Minimal API نمی‌فهمد بدنهٔ خام متن چیست و درخواست را با خطای **`415 Unsupported Media Type`** رد می‌کند!
- **نکتهٔ `JsonSerializerDefaults.Web` و `Encoder`:** تنظیم آمادهٔ وب در **`System.Text.Json`** نام ویژگی‌های C# مثل `TicketId` را خودکار به **`camelCase`** (`"ticketId"`) تبدیل می‌کند؛ `Encoder` نیز رمزگذار کاراکترها در خروجی JSON است (در مثال کنسولی پایین برای خوانایی حروف فارسی از `UnsafeRelaxedJsonEscaping` کمک گرفته‌ایم؛ هرگز آن را در متن مستقیم HTML نزن!).""",
            """
using System.Text.Encodings.Web;
using System.Text.Json;

// دموی کنسولیِ تبدیل مدل C# به JSON با پیش‌فرض وب (camelCase):
var dto = new TicketSummary(105, "خطای Timeout در گزارش‌گیر", true);
var opts = new JsonSerializerOptions(JsonSerializerDefaults.Web) { Encoder = JavaScriptEncoder.UnsafeRelaxedJsonEscaping };
var json = JsonSerializer.Serialize(dto, opts);

Console.WriteLine(json);

public sealed record TicketSummary(int TicketId, string Title, bool IsUrgent);
""",
            """
{"ticketId":105,"title":"خطای Timeout در گزارش‌گیر","isUrgent":true}
""",
            "تست کردن Endpointهایی مثل `POST` در نوار آدرس مرورگر (که فقط `GET` می‌فرستد) یا جا انداختن هدر `Content-Type: application/json` و دریافت خطای `415 Unsupported Media Type`.",
            "بنویس چرا در Minimal API استفاده از `TypedResults.Ok(...)` نسبت به برگرداندن خام شیء یا `Results.Ok(...)` برتری دارد و نبود `Content-Type: application/json` چه کد خطایی می‌دهد.",
            "مشخص بودن نوع خروجی در زمان کامپایل، تست‌پذیری مستقیم و تولید خودکار متادیتای دقیق برای OpenAPI؛ و بازگشت کد `415 Unsupported Media Type` در نبود `Content-Type`.",
            ["primer-minimal-post-blank"],
            resume_index=1,
            after_text="""اگر کدهای Minimal API بالایی (مثل `record`، عملگر `=>`، `Results<A,B>` یا `async/await`) برایت ناآشنا بودند، بخش سوم دقیقاً یک تقلب‌نامهٔ سریع برای خواندن روانِ تمام کدهای این دوره است!""",
        ),
        session(
            "تقلب‌نامهٔ نحو C# درون Minimal API (برای شروعِ بی‌مکث)",
            "رمزگشایی سریع نشانه‌های record، عملگر =>، Results<A,B>، قید {id:int}، async/await و تزریق خودکار پارامترها پیش از ورود به فاز ۱",
            """### راهنمای صادقانهٔ پیش‌نیاز برای شروع از صفر

اگر تا امروز هیچ تجربهٔ کدنویسی به زبان C# نداری، **بهترین و اصولی‌ترین مسیر این است که ابتدا دورهٔ پایهٔ C# (`csharp-core`) را بگذرانی** و سپس به این دوره برگردی!

اما اگر پایهٔ کدنویسی داری یا می‌خواهی همین الان بدون توقف ساختار کدهای **Minimal API** و کنترلرها را بخوانی، این **۱۲ نشانهٔ پرتکرار C#** کل کدهای دوره را برایت رمزگشایی می‌کنند.

### ۱۲ نشانهٔ پرتکرار C# در کدهای REST API دات‌نت ۱۰

| نشانه در کد API | معنای واقعی و کاربرد سریع | مثال یک‌خطی |
| --- | --- | --- |
| **`record` و سازندهٔ اصلی کلاس (`class Foo(Dep d) : Base`)** | `record` بستهٔ دادهٔ فشردهٔ فقط-خواندنی (`{ get; init; }`) و امضای `class Foo(Dep d) : Base` در C# 12+ تزریق مستقیم وابستگی درون کلاس + ارث‌بری از کلاس پایه یا رابط است | `sealed class Controller(AppDb db) : ControllerBase` |
| **`=>` (Lambda) و شرط کوتاه `شرط ? الف : ب`** | عملگر `=>` متد بی‌نام یا تک‌خطی می‌سازد؛ `cond ? a : b` شکل کوتاه `if/else` در یک عبارت است | `return item is null ? NotFound() : Ok(item);` |
| **`Results<A, B>`، ژنریک `<T>` و `new { Id = 1 }`** | `Results<...>` خروجی چندحالتهٔ تایپ‌ایستاست؛ `<T>` یعنی نوع قابل‌تعویض (`default` یعنی مقدار صفر/`null`) و `new { ... }` شیء ناشناس سریع بدون تعریف نوع جداگانه می‌سازد | `return TypedResults.Created("/t/1", new { Id = id });` |
| **`{id:int}`، تاپل `(A, B)` و آرایهٔ `[...]`** | `{id:int}` قید عدد صحیح روی URL است؛ `(A, B)` چند مقدار موقت را بدون ساخت کلاس جفت می‌کند (**ValueTuple**) و `["a", "b"]` یا `^1` (اولین خانه از آخر) برای لیست/آرایه است | `var pair = (Id: 1, Tag: "Open");` |
| **`async`/`await` + `CancellationToken` + `using var`** | با `await` ترد هنگام I/O آزاد می‌ماند؛ **`using var`** / **`await using var`** پایان بلوک خودکار منبع/دیتابیس را می‌بندد و `ct` با قطع کاربر کار را لغو می‌کند | `await using var scope = factory.CreateAsyncScope();` |
| **Parameter Injection (تزریق DI در پارامتر)** | سرویس‌های ثبت‌شده در `builder.Services` را مستقیم در پرانتز تابع می‌نویسی و ASP.NET Core خودش تحویلت می‌دهد (`new` نمی‌زنی!)؛ `_ = ...` یعنی خروجی را عمداً نادیده بگیر | `app.MapPost("/t", (CreateDto req, AppDb db) => ...)` |
| **`[HttpGet]` / `enum` / خروجی `out var`** | `[...]` برچسب متادیتای مسیر یا اعتبارسنجی است؛ `enum` فهرست حالت‌های ثابت نام‌دار و `out var x` برگرداندن مقدار دوم از متد است | `if (int.TryParse(raw, out var id)) ...` |
| **`string?` / `is not` / `!` / الگوی `{ Prop: ... }`** | `?` مجوز تهی (`null`) می‌دهد؛ `is not` نفی مطمئن‌تر از `!=` است، `!` قول به کامپایلر برای `null` نبودن و `x is { Length: < 3 }` بررسی مستقیم ویژگی است | `if (dto is { Title.Length: < 3 }) return BadRequest();` |
| **`switch` expression، حلقهٔ `foreach` و رشتهٔ خام `\"\"\"...\"\"\"`** | `x switch { "a" => 1, _ => 0 }` تطبیق حالت‌ها (`_` یعنی حالت پیش‌فرض بقیه)، `foreach` پیمایش مجموعه و `@""` یا `\"\"\"...\"\"\"` متن چندخطی بدون Escape است | `var order = sort switch { "id" => ..., _ => ... };` |
| **`try / catch (...) when (...)` + `interface`** | `try/catch` خطای اجرا را می‌گیرد (`when` شرط اضافی فیلتر خطاست)؛ `interface` قرارداد بدون بدنه برای تعویض پیاده‌سازی با DI/تست است | `catch (DbUpdateException ex) when (IsUnique(ex))` |
| **مقداردهی تودرتو و Index Initializer** | در `{ Response = { Body = ... } }` یا `dict["201"] = ...` می‌توانی ویژگی‌های شیء داخلی یا کلید دیکشنری را در همان لحظه تنظیم کنی | `new HttpContext { Response = { Body = ms } }` |
| **`JsonSerializer` و LINQ (`.Where`/`.Select`/`.Any`)** | تبدیل آبجکت به JSON و برعکس با `Serialize`/`Deserialize` و فیلتر یا بررسی وجود شرط روی مجموعه با `.Where(...)`، `.Select(...)` و `.Any(...)` | `tickets.Where(t => t.Id > 0).Select(t => t.Title)` |

### نکتهٔ `top-level statements` در `Program.cs`

در فایل‌های مدرن `.NET` از نسخهٔ ۶ تا ۱۰، دیگر نیازی به نوشتن دستی `class Program` و `static void Main(string[] args)` نیست؛ دستورات مستقیم از خط اول فایل اجرا می‌شوند و تعریف نوع‌ها (`record` / `class`) در پایین همان فایل می‌آید!""",
            """
using Microsoft.AspNetCore.Http;
using Microsoft.AspNetCore.Http.HttpResults;

// ترکیب الگوهای کلیدی C# (record + => + Results<Ok, NotFound> + async/await):
var r1 = await GetTicketAsync(42, CancellationToken.None);
var r2 = await GetTicketAsync(99, CancellationToken.None);

Console.WriteLine($"id=42 -> {(r1.Result is Ok<TicketMini> ok ? $"200 ({ok.Value!.Title})" : "404")}");
Console.WriteLine($"id=99 -> {(r2.Result is NotFound ? "404 NotFound" : "200")}");

static async Task<Results<Ok<TicketMini>, NotFound>> GetTicketAsync(int id, CancellationToken ct)
{
    await Task.Delay(1, ct); // شبیه‌سازی کوئری ناهمزمان بدون مسدود کردن Thread
    return id == 42
        ? TypedResults.Ok(new TicketMini(42, "خطای لاگین کاربر"))
        : TypedResults.NotFound();
}

public sealed record TicketMini(int Id, string Title);
""",
            """
id=42 -> 200 (خطای لاگین کاربر)
id=99 -> 404 NotFound
""",
            "تلاش برای ساخت دستی `new AppDbContext()` (`DbContext` یعنی کلاس ارتباط با دیتابیس در EF Core) داخل Endpoint به جای گرفتن آن به‌عنوان پارامتر تابع (DI)، یا گذاشتن `await` بدون علامت `async` پشت تابع Lambda.",
            "تفاوت کاربرد `public sealed record TicketDto(...)` و عملگر `=>` را در یک خطِ `app.MapGet` توضیح بده.",
            "`record` قالب فشردهٔ مدل داده برای ورودی/خروجی JSON است و `=>` تابع پاسخ‌دهنده‌ای است که به مسیر Endpoint متصل می‌شود.",
            ["primer-csharp-syntax-choice"],
            resume_index=2,
            after_text="""اکنون که چرخهٔ پاکت HTTP، اولین Minimal API و کلیدهای خواندن کدهای C# را شناختی، در فاز ۱ وارد قراردادهای اصولی REST، متدهای هم‌توان و کدهای وضعیت HTTP می‌شویم.""",
        ),
    ],
    activities=[
        choice_act(
            "primer-http-anatomy",
            "تشخیص بخش درست در درخواست HTTP",
            "کلاینت می‌خواهد هنگام فرستادن یک تیکت تازه با `POST /api/tickets` به سرور بفهماند محتوای داخل بدنه از نوع JSON است. این اطلاعات کجا باید قرار بگیرد؟",
            [
                "در پارامتر Query String انتهای نشانی وب برای دسته‌بندی درخواست‌ها",
                "در کد وضعیت HTTP که درون خط اول پاکت پیام کلاینت ارسال می‌شود",
                "داخل یکی از فیلدهای مخفی و اضافی درون بدنهٔ JSON ارسالی کاربر",
                "در سربرگ `Content-Type: application/json` درخواست",
            ],
            [3],
            [
                "Query String برای فیلتر یا جست‌وجو در آدرس است، نه اعلام فرمت فنی بدنه.",
                "Status Code را فقط سرور در پاسخ می‌فرستد، نه کلاینت در درخواست.",
                "سرور پیش از باز کردن و خواندن بدنه باید با خواندن Header بداند فرمت بدنه چیست.",
                "",
            ],
            "اطلاعات توصیفی دربارهٔ فرمت یا احراز هویت پیام روی پاکتِ درخواست یعنی در Header قرار می‌گیرد.",
            "سربرگ `Content-Type` فرمت بدنهٔ پیام فرستاده‌شده را مشخص می‌کند تا ASP.NET Core پیش از Deserialize بداند با JSON روبه‌روست (در نبودش خطای `415` می‌دهد).",
        ),
        fill_blank_act(
            "primer-minimal-post-blank",
            "تکمیل نتیجه تایپ‌ایستا برای ساخت تیکت",
            "در کد زیر هنگام ثبت موفق منبع جدید تیکت، جای خالی را با متد استاندارد `TypedResults` پر کن تا هم کد وضعیت `201` و هم هدر `Location` تنظیم شود (`new { ... }` شیء ناشناس بدون تعریف نوع جداگانه است).",
            """
app.MapPost("/api/tickets", (CreateTicketDto dto) =>
{
    var id = 12;
    return TypedResults.___($"/api/tickets/{id}", new { Id = id, dto.Title });
});
""",
            "Created",
            ["Created"],
            "نام متد پاسخ 201 در TypedResults را بنویس",
            "در استاندارد HTTP و ASP.NET Core، ساخت موفق منبع جدید معادل وضعیت 201 Created است.",
            "`TypedResults.Created(uri, value)` کد وضعیت `201 Created` و سربرگ `Location` را هم‌زمان در پاسخ تنظیم می‌کند.",
        ),
        choice_act(
            "primer-csharp-syntax-choice",
            "رمزگشایی امضای یک Endpoint در Minimal API دات‌نت",
            "در خط `app.MapGet(\"/api/tickets/{id:int}\", async (int id, AppDb db, CancellationToken ct) => ...)` نحوهٔ تامین شدن مقدار `db` و کاربرد `ct` چیست؟",
            [
                "کلاینت مرورگر باید خودش نام کلاس `AppDb` و یک کد `ct` را درون بدنهٔ JSON بفرستد",
                "`db` از تزریق وابستگی (DI) می‌آید و `ct` هنگام قطع ارتباط کلاینت کوئری را لغو می‌کند",
                "این خط فقط یک متغیر ثابت `db` از کلاس پایه‌ای `Console` می‌سازد و `ct` همیشه null است",
                "ساختار `record` باعث می‌شود هر دو متغیر به‌شکل متن خام در هدر `Accept` پاسخ برگردند",
            ],
            [1],
            [
                "سرویس دیتابیس (`AppDb`) هرگز از طرف کلاینت فرستاده نمی‌شود؛ کانتینر DI سرور آن را تزریق می‌کند.",
                "",
                "دات‌نت هنگام ورود درخواست به‌طور خودکار `AppDb` را از DI و `CancellationToken` را از `RequestAborted` پر می‌کند.",
                "حالت `record` برای تعریف مدل داده‌هاست نه هدر HTTP!",
            ],
            "ASP.NET Core در امضای Minimal API سرویس‌های ثبت‌شده را از کانتینر DI می‌گیرد و `CancellationToken` را به اتصال کلاینت وصل می‌کند.",
            "پارامتر `AppDb db` با تزریق وابستگی (DI) در هر درخواست ساخته می‌شود و `CancellationToken ct` هنگام قطع شدن اتصال کاربر، پردازش دیتابیس را متوقف می‌کند.",
        ),
    ],
    job_ready=job_ready_meta(
        is_primer=True,
        problem_solved="درک روشن ساختار پاکت خام HTTP، نقش Kestrel و URL/پورت، نحوهٔ مسیریابی در Minimal API دات‌نت ۱۰، تبدیل مدل با `JsonSerializerDefaults.Web` و خوانش روان نحو C# به‌کاررفته در APIها.",
        when_not_to_use="وقتی برنامه صرفاً محاسبهٔ آفلاین داخلی یا صفحهٔ HTML تمام‌رندر سرور بدون مصرف API توسط کلاینت بیرونی است، نیازی به طراحی REST Endpoint نداری.",
        prerequisites_note="اگر هیچ پیش‌زمینه‌ای در برنامه‌نویسی و C# نداری، توصیه می‌شود ابتدا دورهٔ پایهٔ `csharp-core` (دست‌کم بخش‌های مبانی، رکورد و `async/await`) را بگذرانی؛ اما برای ورود سریع، بخش سوم این فصل تمام اصطلاحات ضروری C# در Minimal API را یک‌جا معرفی می‌کند.",
        review_deep_summary="یک درخواست HTTP متد، URI، Header (`Accept`/`Content-Type`) و Body JSON دارد (و در محیط واقعی روی `HTTPS/TLS` رمز می‌شود). سرور Kestrel با Minimal API و `TypedResults` پاسخ تایپ‌ایستا + متادیتای OpenAPI و خروجی `camelCase` (`JsonSerializerDefaults.Web`) برمی‌گرداند. اگر مبتدیِ مطلق C# هستی پیشنهاد می‌شود ابتدا `csharp-core` را بگذرانی؛ اما اینجا نیز ۱۲ نماد حیاتی از `record` و `=>` تا `[Attributes]`، `interface`، `switch` و LINQ پایه معرفی شدند.",
        red_flags=[
            "اشتباه گرفتن متد `GET` و `POST` هنگام ارسال بدنه و تلاش برای تست همه چیز در نوار آدرس مرورگر",
            "ندانستن تفاوت بین کد وضعیت پاسخ سرور (مثل `201`) و متد درخواست کلاینت (مثل `POST`)",
            "ارسال درخواست JSON بدون سربرگ `Content-Type: application/json` و تعجب از خطای `415 Unsupported Media Type`",
        ],
        project_checklist=[
            "پروژهٔ پایهٔ **ASP.NET Core Ticketing System API** را روی `.NET 10` با یک Endpoint سلامت (`GET /health`) و ثبت نمونهٔ تیکت (`POST /api/tickets`) بالا بیاور و با `curl` یا فایل `.http` تست کن.",
            "خروجی JSON پاسخ را بررسی کن و مطمئن شو کلیدهای C# به‌شکل خودکار در قالب `camelCase` سریالایز می‌شوند و با حذف هدر `Content-Type` کد `415` را مشاهده می‌کنی.",
        ],
        interview=interview_challenge(
            "تشریح مسیر یک درخواست POST از پاکت شبکه تا پاسخ JSON",
            "تازه وارد تیم بک‌اند شده‌ای و قرار است برای هم‌تیمی فرانت‌اند توضیح دهی وقتی دکمهٔ «ثبت تیکت» زده می‌شود، یک درخواست `POST /api/tickets` دقیقاً چه اجزایی دارد و سرور با `TypedResults.Created` چه چیزی برمی‌گرداند؟",
            """
// Endpoint در Ticketing API:
app.MapPost("/api/tickets", (CreateTicketRequest req) =>
    TypedResults.Created("/api/tickets/77", new TicketSummary(77, req.Title)));
""",
            [
                "اگر کلاینت یادش برود سربرگ `Content-Type: application/json` را بفرستد، سرور ASP.NET Core چه واکنشی نشان می‌دهد و چه فرقی بین `TypedResults.Created` و `Results.Created` هست؟",
            ],
            "درخواست کلاینت در خط اول متد `POST` و مسیر `/api/tickets` را دارد، در سربرگ‌ها `Content-Type: application/json` (و معمولاً `Accept: application/json`) را اعلام می‌کند و بعد از یک خط خالی در Body متن JSON تیکت را می‌فرستد. ASP.NET Core بدنه را با پیش‌فرض وب `System.Text.Json` (`JsonSerializerDefaults.Web`، با تطبیق case-insensitive) به `CreateTicketRequest` تبدیل می‌کند و `TypedResults.Created` پاسخی با کد وضعیت `201 Created`، سربرگ `Location: /api/tickets/77` و بدنهٔ JSON آبجکت `TicketSummary` در قالب `camelCase` برمی‌گرداند. اگر سربرگ `Content-Type: application/json` ارسال نشود، سرور چون فرمت بدنه را نمی‌فهمد پاسخ `415 Unsupported Media Type` برمی‌گرداند؛ و برتری `TypedResults` بر `Results` برگرداندن نوع دقیق کامپایل‌تایم برای Unit Test و استخراج خودکار مستندات OpenAPI است.",
            [
                rubric_item("تشریح دقیق اجزای پاکت درخواست (Start-line با POST/URI، Header شامل Content-Type/Accept، خط خالی، Body JSON)", 35, "ترکیب کردن فیلدهای Body با Header یا ذکر نکردن Content-Type"),
                rubric_item("توضیح رفتار TypedResults.Created (کد 201، هدر Location، camelCase و برتری بر Results در OpenAPI/Test)", 35, "ادعای اینکه Created فقط کد 200 یا بدون هدر Location برمی‌گرداند"),
                rubric_item("تشخیص پاسخ 415 Unsupported Media Type هنگام نبود Content-Type معتبر", 30, "گفتن اینکه سرور خودکار حدس می‌زند یا خطای 500 می‌دهد"),
            ],
        ),
        additional_interviews=None,
    ),
)


RAJ01 = ra_unit(
    1,
    1,
    "معماری REST، قیدهای شش‌گانه، مدل بلوغ Richardson و طراحی URI",
    "۶ قید معماری REST؛ معنای واقعی Stateless در برابر وضعیت دیتابیس؛ مدل بلوغ Richardson (سطوح ۰ تا ۳) و چرایی کمیاب بودن HATEOAS؛ نام‌گذاری منبع‌محور در برابر RPC",
    "تمایز گذاشتن دقیق میان REST واقعی و RPC روی HTTP و طراحی نشانی‌های استاندارد منبع‌محور برای Ticketing API",
    "در مصاحبه‌های بک‌اند تقریباً همیشه از تو می‌پرسند: «REST یعنی چه و اگر دیتابیس داریم چرا می‌گوییم Stateless است؟» اینجا هم قیدهای REST و مدل Richardson را شفاف یاد می‌گیری و هم نام‌گذاری حرفه‌ای URIها را می‌بینی.",
    prerequisites=["RAJ00"],
    example="""
using System.Text.Encodings.Web;
using System.Text.Json;

var ticketResource = new
{
    id = 42,
    title = "خطا در محاسبهٔ مالیات",
    status = "Open",
    links = new object[]
    {
        new { rel = "self", method = "GET", href = "/api/tickets/42" },
        new { rel = "comments", method = "GET", href = "/api/tickets/42/comments" },
        new { rel = "close", method = "POST", href = "/api/tickets/42/close" },
    }
};

Console.WriteLine(JsonSerializer.Serialize(ticketResource, new JsonSerializerOptions { WriteIndented = true, Encoder = JavaScriptEncoder.UnsafeRelaxedJsonEscaping }));
""",
    example_output="""
{
  "id": 42,
  "title": "خطا در محاسبهٔ مالیات",
  "status": "Open",
  "links": [
    {
      "rel": "self",
      "method": "GET",
      "href": "/api/tickets/42"
    },
    {
      "rel": "comments",
      "method": "GET",
      "href": "/api/tickets/42/comments"
    },
    {
      "rel": "close",
      "method": "POST",
      "href": "/api/tickets/42/close"
    }
  ]
}
""",
    sessions=[
        session(
            "۶ قید معماری REST و بزرگ‌ترین سوءتفاهم دربارهٔ Stateless",
            "شناخت ۶ قید Roy Fielding، تفکیک Session State در رم سرور از Resource State در دیتابیس، و سطوح ۰ تا ۳ مدل Richardson",
            """### منظور دقیق از REST چیست؟

**REST (انتقال وضعیت بازنمایی‌محور)** یک پروتکل یا کتابخانه نیست؛ مجموعه‌ای از **۶ قید معماری** است که Roy Fielding برای مقیاس‌پذیری وب تعریف کرد:

1. **جدایی کلاینت و سرور (Client-Server):** رابط کاربری جدا از ذخیره‌سازی داده تکامل می‌یابد.
2. **بی‌حالتی (Stateless):** هیچ درخواست بعدی نباید به حافظهٔ موقت (Session State)ِ مانده از درخواست قبلی روی یک سرور خاص تکیه کند.
3. **قابلیت کش (Cacheable):** هر پاسخ باید صراحتاً بگوید قابل کش شدن هست یا نه تا بار سرور کم شود.
4. **واسط یکسان (Uniform Interface):** شامل ۴ ستون استاندارد: الف) شناسایی هر منبع با URI یکتا، ب) دستکاری منبع از طریق بازنمایی (JSON/XML)، پ) پیام‌های خودتوصیف‌گر (`Content-Type` و Status Code) و ت) **HATEOAS** (قرار دادن لینک عملیات بعدی داخل پاسخ).
5. **سیستم لایه‌ای (Layered System):** کلاینت نباید بداند مستقیماً با سرور اصلی حرف می‌زند یا با Proxy و **Load Balancer (توزیع‌کنندهٔ ترافیک بین چند نمونهٔ سرور)** بین راه.
6. **کد در صورت نیاز (Code on Demand — اختیاری):** سرور می‌تواند در صورت نیاز اسکریپت قابل اجرا بفرستد که در APIهای JSON تقریباً کاربردی ندارد.

### سوءتفاهم کلاسیک مصاحبه: «Stateless یعنی دیتابیس نداریم؟»

این یکی از دام‌های رایج مصاحبه است! **Resource State (وضعیت دائمی منبع)** مثل رکوردهای تیکت حتماً در PostgreSQL یا **Redis (حافظهٔ کش مشترک بر پایهٔ RAM)** ذخیره می‌شود.

منظور از **Stateless** این است که سرور وضعیت گفت‌وگوی فعلی (Application / Session State مثل کاربر لاگین‌شده یا صفحهٔ فعلی) را در حافظهٔ رم آن سرور نگه نمی‌دارد؛ یعنی **هر درخواست HTTP به تنهایی حاوی تمام اطلاعات لازم** (از جمله توکن امضاشدهٔ احراز هویت موسوم به **Bearer JWT** در سربرگ `Authorization`) است تا هر سروری پشت Load Balancer بدون **«Sticky Session» (چسباندن اجباری کاربر به همان سرور اول)** آن را پردازش کند.

### مدل بلوغ Richardson (سطوح ۰ تا ۳) و اصطلاحات POX / SPA / HATEOAS

- **POX (Plain Old XML / RPC تک‌آدرسه):** فرستادن دستور و نام متد داخل بدنه به یک نشانی ثابت بدون بهره‌گیری از ساختار REST.
- **SPA (اپلیکیشن تک‌صفحه‌ای وب مثل React/Angular/Vue):** فرانت‌اند در مرورگر اجرا می‌شود و معمولاً قراردادهای JSON از پیش مشخص‌شده مصرف می‌کند.
- **HATEOAS:** برگرداندن لینک‌های عملیات مجاز بعدی (مثل `links: [{rel:"close", href:"..."}]`) درون پاسخ تا کلاینت مسیر بعدی را از پاسخ کشف کند.

| سطح | ویژگی اصلی | مثال ملموس روی Ticketing API |
| --- | --- | --- |
| سطح ۰ (The Swamp of POX) | یک آدرس واحد + معمولاً همیشه `POST` | `POST /api/rpc` با `{ "action": "getTicket", "id": 1 }` |
| سطح ۱ (Resources) | تفکیک منابع در URI، ولی هنوز متدهای HTTP درست استفاده نمی‌شوند | `POST /api/tickets/1` برای خواندن یا حذف! |
| سطح ۲ (HTTP Verbs) | آدرس منبع‌محور + استفادهٔ دقیق از `GET`/`POST`/`PUT`/`DELETE` و کدهای وضعیت | `GET /api/tickets/1` با `200 OK`، `DELETE /api/tickets/1` با `204` |
| سطح ۳ (HATEOAS) | پاسخ علاوه بر داده، لینک‌های عملیات مجاز بعدی (`links`) را هم می‌فرستد | `{ "id": 1, "links": [{ "rel": "close", "href": "/api/tickets/1/close" }] }` |

در دنیای واقعی اغلب APIهای حرفه‌ای روی **سطح ۲** مستقر می‌شوند؛ چون در HATEOAS (سطح ۳) کلاینت‌های تایپ‌ایستا مثل موبایل و SPA معمولاً لینک‌ها را به شکل داینامیک دنبال نمی‌کنند و قرارداد صریح **OpenAPI** همراه هزینهٔ کمتر **Payload (محمولهٔ دادهٔ بدنه)** و کش‌پذیری بهتر ترجیح داده می‌شود.

تنها استثنا دامین‌های **State-Machine (ماشین وضعیت: مدلی با گذارهای مجاز مشخص مانند باز به بسته)** مثل پرداخت یا **Workflow (گردش کار چندمرحله‌ای)** هستند. (واژهٔ **CRUD** هم یعنی چهار عمل پایهٔ ساخت، خواندن، ویرایش و حذف).""",
            """
using Microsoft.AspNetCore.Http;

var ctx = new DefaultHttpContext();
ctx.Request.Method = "GET";
ctx.Request.Path = "/api/tickets/10";
ctx.Request.Headers.Authorization = "Bearer jwt-token-contains-user-42";

string userId = ExtractUserFromRequestOnly(ctx.Request);
Console.WriteLine($"Stateless handling for user={userId} on {ctx.Request.Path}");

static string ExtractUserFromRequestOnly(HttpRequest req) =>
    req.Headers.Authorization.ToString().EndsWith("42", StringComparison.Ordinal) ? "42" : "unknown";
""",
            """
Stateless handling for user=42 on /api/tickets/10
""",
            "تصور اینکه «Stateless یعنی سرور هیچ دیتابیسی ندارد»، یا اجبار بی‌مورد پیاده‌سازی HATEOAS در همهٔ لیست‌های ساده بدون توجه به سربار کلاینت.",
            "فرق Resource State (در دیتابیس) را با Session State (بی‌حالتی ارتباطی REST) توضیح بده و بگو چرا اگر سروری به حافظهٔ رم خودش وابسته شود، Load Balancer به دردسر می‌افتد.",
            "تمایز ذخیرهٔ دائمی منابع در DB از نبود حافظهٔ نشست روی سرور، خودبسندگی هر درخواست همراه با توکن، و شکستن مقیاس‌پذیری افقی با Sticky Session.",
            ["raj01-stateless-choice"],
            resume_index=0,
            after_text="""حالا که فلسفهٔ REST و سطوح بلوغ آن روشن شد، در بخش دوم به قواعد طراحی عملی URIهای منبع‌محور و خط قرمزهای آن می‌رسیم.""",
        ),
        session(
            "طراحی URI منبع‌محور، سلسله‌مراتب و پایان دادن به اسم‌گذاری RPC",
            "انتخاب نام منبع (Noun) به‌جای فعل (Verb)، مدیریت زیرمنابع، و استفادهٔ درست از Action Sub-resource برای انتقال وضعیت پیچیده",
            """### قانون اول URI: اسم جمع منبع، نه فعل RPC

در **RPC (فراخوانی متد از راه دور)** عادت داریم آدرس را با فعل بنویسیم؛ مثلاً `/api/getAllTickets` یا `/api/deleteTicketById`. اما در **REST سطح ۲** فعلِ عملیات را خود متد HTTP مشخص می‌کند (`GET`، `POST`، `DELETE`) و نشانی فقط «نامِ جمعِ منبع (Resource)» را با حروف کوچک و خط تیره (**`kebab-case`**، مثل `/api/support-tickets`) می‌آورد:

- مجموعهٔ تیکت‌ها: `GET /api/tickets` و ساخت تیکت: `POST /api/tickets`
- تیکت مشخص: `GET /api/tickets/42` و حذف آن: `DELETE /api/tickets/42`
- زیرمنبع وابسته (کامنت‌های همان تیکت): `POST /api/tickets/42/comments`

### چه زمانی مسیر تودرتو (Nested) زیادی عمیق و اشتباه است؟

اگر بخواهی یادداشتِ یک تیکت را ببینی `/api/tickets/42/comments` عالی است چون رابطهٔ مالکیت روشن است. اما نوشتن زنجیره‌ای مثل `/api/orgs/5/projects/9/tickets/42/comments/18/attachments/3` کد، تست و مجوزدهی را پیچیده می‌کند.

قانون عملی در سیستم‌های واقعی: **حداکثر یک یا دو سطح تودرتو کافی است**؛ وقتی کامنت یا فایل خودش شناسهٔ یکتا دارد، مسیر مستقیم `/api/comments/18` بسیار تمیزتر است.

### با عملیات‌هایی مثل «بستن تیکت» یا «تایید فاکتور» چه کنیم؟

گاهی تغییر وضعیت یک عملیات تجاری دقیق دارد که با تغییر جزئی سادهٔ یک فیلد (`status` با متد `PATCH` که در فصل ۲ دقیق بررسی می‌کنیم) یکی نیست (مثلاً بستن تیکت باید لاگ ممیزی ثبت کند و اعلان بفرستد). اینجا به‌جای ساخت مسیر زشت `/api/closeTicket` دو راه تمیز داری:

1. **زیرمنبع انتقال وضعیت (Controller Action Sub-resource):** `POST /api/tickets/42/close` یا `POST /api/tickets/42/reopen`
2. **یا ساخت منبع رویداد (Event/Transition Resource):** `POST /api/tickets/42/resolutions` با جزئیات بستن تیکت در Body.

### فیلتر و مرتب‌سازی همیشه در Query String، نه داخل Path!

مسیر (Path) فقط برای **شناسایی منبع** است (`tickets/42`)؛ اما فیلترها، جست‌وجو و صفحه‌بندی همیشه در **Query String** می‌آیند: `GET /api/tickets?status=Open&priority=High&pageSize=20`. اگر فیلتر را داخل Path بگذاری کش HTTP و مسیریابی به‌هم می‌ریزند.""",
            """
// تطبیق الگوی URI استاندارد REST سطح 2 در Ticketing API:
var endpoints = new (string Method, string Uri, string Role)[]
{
    ("GET", "/api/tickets?status=Open&pageSize=20", "لیست تیکت‌های باز با فیلتر در Query"),
    ("POST", "/api/tickets", "ساخت منبع جدید تیکت"),
    ("GET", "/api/tickets/42/comments", "زیرمنبع کامنت‌های یک تیکت"),
    ("POST", "/api/tickets/42/close", "فرمان تغییر وضعیت کسب‌وکار با عوارض جانبی")
};

foreach (var e in endpoints)
    Console.WriteLine($"{e.Method,-6} {e.Uri,-42} => {e.Role}");
""",
            """
GET    /api/tickets?status=Open&pageSize=20       => لیست تیکت‌های باز با فیلتر در Query
POST   /api/tickets                               => ساخت منبع جدید تیکت
GET    /api/tickets/42/comments                   => زیرمنبع کامنت‌های یک تیکت
POST   /api/tickets/42/close                      => فرمان تغییر وضعیت کسب‌وکار با عوارض جانبی
""",
            "ساخت آدرس‌هایی مثل `GET /api/deleteTicket?id=5` (استفاده از فعل و `GET` برای عملیات مخرب) یا قرار دادن شناسهٔ کاربری درون URL مثل `/api/users/10/my-tickets` وقتی سرور خودش می‌تواند کاربر را از توکن `Authorization` بخواند — و اگر ادمین می‌خواهد تیکت‌های کارشناس دیگری را ببیند فیلتر باید به شکل `GET /api/tickets?assigneeId=10` در Query بیاید تا کنترل مجوز سمت سرور اجرا شود.",
            "مسیر `POST /api/CreateNewTicketAndNotify` را برای سیستم تیکتینگ بازطراحی کن و علت اصلاح را بنویس.",
            "تبدیل به `POST /api/tickets` (اسم جمع، حروف کوچک، نبود فعل تکراری وقتی متد `POST` خودش عمل ساختن را بیان می‌کند).",
            ["raj01-uri-match", "raj01-rpc-fix"],
            resume_index=1,
            after_text="""حالا که نشانی منابع استاندارد شد، در فصل بعد به‌طور دقیق سراغ متدهای HTTP، مفهوم طلایی Idempotency و نبرد `PUT` با `PATCH` می‌رویم.""",
        ),
    ],
    activities=[
        choice_act(
            "raj01-stateless-choice",
            "معنای درست Stateless در معماری REST",
            "در مصاحبه گفته می‌شود: «سرویس REST این شرکت جدول تیکت‌ها را در PostgreSQL ذخیره می‌کند، پس دیگر Stateless نیست!» دقیق‌ترین پاسخ فنی کدام است؟",
            [
                "بی‌حالتی مربوط به Session است نه دیتابیس؛ هر درخواست مستقل می‌آید",
                "اگر سرور به جای دیتابیس فقط فایل متنی کش کند دوباره تمام ویژگی‌های معماری Stateless بازمی‌گردد",
                "حق با مصاحبه‌گر است؛ سیستم دارای دیتابیس همیشه سطح صفر RPC طبقه‌بندی می‌شود",
                "Stateless یعنی سرور بعد از هر پاسخ همهٔ داده‌های دیتابیس را پاک یا بازنشانی کند",
            ],
            [0],
            [
                "",
                "محل ذخیرهٔ Resource State (فایل یا دیتابیس) تعریفی از Stateless بودن ارتباط کلاینت-سرور نیست.",
                "تمام سرویس‌های REST واقعی داده را در دیتابیس ذخیره می‌کنند؛ Stateless بودن قیدِ نگهداری نکردن Session کلاینت در حافظهٔ سرور است.",
                "دادهٔ کسب‌وکار (Resource State) دائمی می‌ماند و فقط وضعیت گفت‌وگو روی سرور نگه داشته نمی‌شود.",
            ],
            "بین Resource State (دادهٔ منبع در دیتابیس) و Application/Session State (حافظهٔ موقت درخواست قبلی روی سرور) تفکیک قائل شو.",
            "در REST وضعیت منبع در دیتابیس نگه داشته می‌شود؛ Stateless یعنی سرور هیچ وضعیت نشست کاربر را بین درخواست‌ها در حافظه نگه نمی‌دارد و هر درخواست مستقل است.",
        ),
        match_act(
            "raj01-uri-match",
            "تطبیق سناریوهای تیکت با سطوح بلوغ ریچاردسون و الگوی نشانی",
            "هر نمونهٔ درخواست را به سطح یا الگوی درست آن در معماری REST وصل کن.",
            [
                "POST /api/rpc با بدنه {action:'closeTicket'}",
                "GET /api/tickets/14 و POST /api/tickets با کد ۲۰۰/۲۰۱",
                "پاسخ JSON دارای آرایه links برای عملیات مجاز بعدی",
                "POST /api/tickets/14/comments",
            ],
            [
                "سطح ۲ ریچاردسون (منبع و متد استاندارد HTTP)",
                "سطح ۳ ریچاردسون (HATEOAS و هدایت لینک‌ها)",
                "زیرمنبع وابسته (فهرست یا ساخت زیرمجموعه یک منبع)",
                "سطح ۰ ریچاردسون (سبک RPC تک‌آدرسه)",
            ],
            [3, 0, 1, 2],
            "سطح ۰ همیشه یک آدرس و متد واحد دارد؛ سطح ۲ از متدهای HTTP روی نام منبع استفاده می‌کند و سطح ۳ لینک عملیات بعدی را برمی‌گرداند.",
            "تشخیص سریع سطح بلوغ یک API از روی ساختار URI و بدنه، در مصاحبه برای تحلیل سرویس‌های قدیمی یا طراحی نسخهٔ تازه بسیار پرکاربرد است.",
        ),
        repair_act(
            "raj01-rpc-fix",
            "اصلاح نشانی سبک فراخوانی متد به استاندارد منبع‌محور",
            "مسیر نادرست و RPC-محورِ `GET /api/getOpenTicketsByUser?userId=9` و `POST /api/deleteTicketById?id=12` را به دو Endpoint تمیز REST سطح ۲ تبدیل کن.",
            "// Bad:\nGET /api/getOpenTicketsByUser?userId=9\nPOST /api/deleteTicketById?id=12",
            "GET /api/tickets?status=Open&userId=9\nDELETE /api/tickets/12",
            [
                "حذف افعال get و delete و استفاده از نام جمع `tickets`",
                "بردن فیلترهای جست‌وجو (`status`, `userId`) درون Query String و شناسهٔ حذف درون Path",
                "استفاده از متد دقیق `DELETE` به‌جای `POST` برای حذف منبع",
            ],
            "دو خط درخواست اصلاح‌شده REST را زیر هم بنویس",
            "در REST نام منبع جای فعل می‌نشیند، متد HTTP نوع عملیات را می‌گوید و فیلترها در Query String قرار می‌گیرند.",
            "ترکیب اسم جمع منبع (`tickets`) با متدهای `GET` و `DELETE` نشانی‌ها را پیش‌بینی‌پذیر و مطابق قرارداد استاندارد HTTP می‌کند.",
            "GET /api/tickets?status=Open&userId=9\nDELETE /api/tickets/12",
            accepted=[
                "GET /api/tickets?status=Open&userId=9\nDELETE /api/tickets/12",
                "GET /api/tickets?userId=9&status=Open\nDELETE /api/tickets/12",
                "GET /api/tickets?status=open&userId=9\nDELETE /api/tickets/12",
                "GET /api/tickets?userId=9&status=open\nDELETE /api/tickets/12",
            ],
            answer_format="http",
        ),
    ],
    job_ready=job_ready_meta(
        problem_solved="پاکسازی APIهای پراکنده و فعل‌محور (RPC-over-HTTP) به قرارداد یکپارچهٔ منبع‌محور، مقیاس‌پذیر و بی‌حالت (Stateless) با URIهای پیش‌بینی‌پذیر.",
        when_not_to_use="وقتی ارتباط داخلی بین دو میکروسرویس با نرخ ترافیک بسیار بالا نیازمند فراخوانی متد دودویی باینری و قراردادی دقیق است (مثل **gRPC**: پروتکل پرسرعتِ ارتباط بین‌سرویسی روی HTTP/2 و باینری)، اجبار REST/HATEOAS منطقی نیست.",
        prerequisites_note="بر پایهٔ مفاهیم HTTP Request/Response و URI در `RAJ00` بنا شده است.",
        review_deep_summary="REST دارای ۶ قید معماری است. Stateless یعنی سرور بین درخواست‌ها Session در رم نگه نمی‌دارد (منابع همچنان در DB ذخیره می‌شوند). URIها از اسم جمع و حروف کوچک استفاده می‌کنند، فیلترها به Query String می‌روند و بیشتر APIهای تجاری با OpenAPI روی سطح ۲ ریچاردسون می‌مانند.",
        red_flags=[
            "ادعای اینکه چون API از دیتابیس استفاده می‌کند پس Stateless نیست",
            "به‌کار بردن متد `GET` برای حذف یا تغییر داده (خطر خزنده‌ها، **Prefetch / پیش‌بارگذاری خودکار مرورگر** و نقض **Idempotency / هم‌توانی**)",
            "اصرار تئوریک به پیاده‌سازی HATEOAS در همهٔ سرویس‌ها بدون تحلیل هزینهٔ کلاینت و کش",
        ],
        project_checklist=[
            "تمامی مسیرهای فعلی **Ticketing API** را بازبینی کن تا هیچ فعلِ RPC (مثل `CreateTicket` یا `GetTicketList`) در URI نماند و فیلترها همه به Query String منتقل شوند.",
            "برای انتقال وضعیت تجاریِ پیچیده‌تر (مثل بستن تیکت با ثبت ممیزی)، الگوی تمیز `POST /api/tickets/{id:int}/close` را طراحی و مستند کن.",
        ],
        interview=interview_challenge(
            "تشخیص تفاوت Stateless با نداشتن دیتابیس و دفاع از سطح ۲ در برابر HATEOAS",
            "توسعه‌دهنده‌ای در بازبینی معماری می‌گوید: «اولاً API این پروژه چون به PostgreSQL وصل است Stateless نیست؛ دوماً چون در JSON آرایهٔ `links` (HATEOAS) نگذاشته‌ای، اصلاً RESTful محسوب نمی‌شود و باید کل DTOها را تغییر دهی.» چگونه فنی و مستدل پاسخ می‌دهی؟",
            """
// پیشنهاد مهاجرت به HATEOAS روی تمام لیست‌های صفحه‌بندی‌شدهٔ تیکت:
public sealed record TicketItemDto(int Id, string Title, string Status); // بدون links vs با آرایه links
""",
            [
                "اگر یک API سطح ۱ بخواهد به سطح ۲ برسد، دقیقاً چه دو تغییری لازم دارد؟",
            ],
            "اولاً Stateless بودن در REST یعنی نبود **Application / Session State روی سرور** میان درخواست‌ها؛ یعنی سرور چیزی دربارهٔ کاربر در حافظهٔ محلی خودش نگه نمی‌دارد و هر درخواست با توکن و پارامترهایش کامل است. **Resource State** همچنان در PostgreSQL ذخیره می‌شود. دوماً طبق مدل بلوغ Richardson، اکثریت APIهای صنعتی روی **سطح ۲** (منابع + متدهای HTTP + Status Codes دقیق + OpenAPI) قرار می‌گیرند؛ پیاده‌سازی کامل HATEOAS (سطح ۳) برای لیست‌های ساده، حجم Payload را زیاد و مصرف کلاینت‌های تایپ‌ایستا را پیچیده می‌کند و معمولاً فقط در جریان‌های حالت‌محور (Workflow/پرداخت) ارزشمند است. برای مهاجرت از سطح ۱ به ۲ باید ۱) از متدهای مناسب HTTP (`GET/POST/PUT/DELETE`) استفاده کرد و ۲) کد وضعیت دقیق HTTP (`201/204/404/409`) را جایگزین همیشه `200 OK` کرد.",
            [
                rubric_item("تفکیک روشن Session State از Resource State (دیتابیس ناقض Stateless بودن نیست)", 40, "پذیرفتن اینکه وجود دیتابیس باعث Stateful شدن معماری REST می‌شود"),
                rubric_item("تحلیل فنی سطح ۲ در برابر سطح ۳ (HATEOAS) و ذکر دلایل عملی (OpenAPI، Payload، کلاینت تایپ‌ایستا)", 35, "اجباری دانستن HATEOAS برای همهٔ APIهای CRUD یا اشتباه گرفتن سطح ۲ با سطح ۳"),
                rubric_item("بیان دقیق دو گام گذار از سطح ۱ به ۲ (متدهای HTTP و کدهای وضعیت دقیق)", 25, ""),
            ],
        ),
    ),
)


RAJ02 = ra_unit(
    2,
    1,
    "متدهای HTTP، مفهوم Safe و Idempotent، نبرد PUT/PATCH و Idempotency-Key",
    "Safe vs Idempotent در GET/HEAD/OPTIONS/PUT/DELETE/POST/PATCH؛ چرایی Idempotent بودن DELETE با وجود تغییر کد پاسخ به 404؛ PUT vs PATCH (RFC 6902 vs 7396)؛ الگوی Idempotency-Key برای Retry ایمن POST",
    "تضمین امنیت درخواست‌ها در شبکه‌های ناپایدار هنگام Retry خودکار و انتخاب دقیق بین PUT، PATCH و POST + Idempotency-Key",
    "سؤال «فرق Idempotent و Safe چیست، آیا DELETE هم‌توان است، فرق PUT و PATCH چیست و چطور جلوی ثبت تکراری پرداخت با Retry شبکه را می‌گیری؟» پایهٔ ثابت مصاحبه‌های بک‌اند است که اینجا در سه بخش گام‌به‌گام حل می‌شود.",
    prerequisites=["RAJ01"],
    example="""
using System.Collections.Concurrent;

// ConcurrentDictionary دیکشنری ایمن برای دسترسی هم‌زمان چندین درخواست است:
var store = new ConcurrentDictionary<string, (string RequestHash, int StatusCode, string Body)>();

var r1 = ProcessPayment("idem-pay-901", "hash-100usd");
var r2 = ProcessPayment("idem-pay-901", "hash-100usd"); // Retry شبکه
var r3 = ProcessPayment("idem-pay-901", "hash-999usd"); // سوءاستفاده با کلید تکراری و مبلغ متفاوت

Console.WriteLine($"Call 1: {r1.StatusCode} -> {r1.Body}");
Console.WriteLine($"Call 2: {r2.StatusCode} -> {r2.Body}");
Console.WriteLine($"Call 3: {r3.StatusCode} -> {r3.Body}");

(int StatusCode, string Body) ProcessPayment(string key, string hash)
{
    var created = (RequestHash: hash, StatusCode: 201, Body: @"{""paymentId"":""PAY-77"",""amount"":100}");
    if (store.TryAdd(key, created))
        return (created.StatusCode, created.Body);

    var existing = store[key];
    return existing.RequestHash == hash
        ? (existing.StatusCode, existing.Body)
        : (422, "Idempotency-Key reused with different payload");
}
""",
    example_output="""
Call 1: 201 -> {"paymentId":"PAY-77","amount":100}
Call 2: 201 -> {"paymentId":"PAY-77","amount":100}
Call 3: 422 -> Idempotency-Key reused with different payload
""",
    sessions=[
        session(
            "Safe در برابر Idempotent: جدول کامل متدهای HTTP و راز DELETE",
            "تشخیص تفاوت امن بودن (Safe) با هم‌توانی (Idempotent) روی تمام متدهای اصلی HTTP و درک عمیق هم‌توانی DELETE",
            """### Safe بودن یعنی چه؟ (فقط خواندن بدون عوارض بیرونی)

**Safe (ایمن)** یعنی فراخوانی متد هیچ عارضهٔ جانبی روی وضعیت کسب‌وکار یا منابع سرور ایجاد نکند (ثبت لاگ داخلی سرور مجاز است، ولی تغییر دادهٔ کاربر یا ارسال ایمیل و تغییر شمارندهٔ قابل‌مشاهده ممنوع!). کلاینت، Proxy یا مرورگر می‌تواند یک متد Safe را آزادانه کش یا پیش‌بارگذاری کند:

- `GET`، `HEAD` (دقیقاً مثل `GET` اما بدون Body برای چک کردن هدرها/حجم) و `OPTIONS` (بررسی متدهای مجاز و Preflight در مرورگر) **هم Safe هستند و هم Idempotent**.
- از نظر امنیتی، یک `GET` هرگز نباید باعث شارژ حساب، ارسال ایمیل یا حذف تیکت شود.

### Idempotent بودن یعنی چه؟ (اثر نهایی یکسان پس از N بار اجرا)

**Idempotent (هم‌توان)** یعنی اجرای یک درخواست **۱ بار یا ۱۰ بار پیاپی**، وضعیت نهایی منبع در سرور را به یک نتیجهٔ یکسان برساند. تفاوت کلیدی را ببین: هر متد Safe هم‌توان است، اما هر متد هم‌توانی لزوماً Safe نیست!

| متد | Safe؟ | Idempotent؟ | توضیح دقیق و نکتهٔ مصاحبه |
| --- | --- | --- | --- |
| `GET` / `HEAD` / `OPTIONS` | بله | بله | فقط وضعیت را می‌خواند؛ تغییری در منبع نمی‌دهد |
| `PUT` | خیر | بله | جایگزینی کامل منبع است؛ ۱۰ بار جایگزین کردن با یک مقدار همان نتیجه را می‌دهد |
| `DELETE` | خیر | بله | حذف یک منبع؛ پس از حذف، تکرار دوباره همچنان همان منبع را حذف‌شده نگه می‌دارد |
| `POST` | خیر | **خیر** | تکرار آن معمولاً منبع جدید یا تراکنش تکراری می‌سازد (مگر با `Idempotency-Key`) |
| `PATCH` | خیر | **به‌طور ذاتی خیر** | اگر مقدار نسبی بدهد مثل `+1` هم‌توان نیست؛ فقط اگر جایگزینی فیلد صریح باشد می‌تواند هم‌توان طراحی شود |

### دام طلایی مصاحبه دربارهٔ `DELETE`

مصاحبه‌گر می‌پرسد: «بار اول `DELETE /api/tickets/5` کد `204` می‌دهد ولی بار دوم `404` می‌گیریم! پس چطور ادعا می‌کنی `DELETE` همیشه Idempotent است؟»

پاسخ دقیق: **تعریف هم‌توانی در HTTP مربوط به وضعیت نهایی منبع در سرور است، نه یکسان بودن کد وضعیت برگشتی!** چه درخواست یک بار اجرا شود و چه ده بار، نتیجهٔ نهایی در دیتابیس این است که تیکت شماره ۵ دیگر وجود ندارد.""",
            """
var ticketDb = new Dictionary<int, string> { [5] = "خطای چاپگر" };

int DeleteTicket(int id) => ticketDb.Remove(id) ? 204 : 404;

Console.WriteLine($"First DELETE  -> Status {DeleteTicket(5)}, Exists={ticketDb.ContainsKey(5)}");
Console.WriteLine($"Second DELETE -> Status {DeleteTicket(5)}, Exists={ticketDb.ContainsKey(5)}");
""",
            """
First DELETE  -> Status 204, Exists=False
Second DELETE -> Status 404, Exists=False
""",
            "اشتباه گرفتن Idempotent با یکسان بودن پاسخ HTTP (رد کردن هم‌توانی DELETE به بهانهٔ 404 در بار دوم) یا فرض اینکه PATCH همیشه مثل PUT هم‌توان است.",
            "بنویس چرا یک عملیات `PATCH` با دستور `{ \"op\": \"addToBalance\", \"value\": 50 }` هم‌توان نیست، ولی `PUT` هم‌توان است.",
            "توضیح اثر تجمعی تغییر نسبی در تکرار درخواست (افزایش چندباره) در برابر بازنویسی کامل یا تعیین مقدار مطلق در `PUT`.",
            ["raj02-idempotent-choice"],
            resume_index=0,
            after_text="""بعد از تسلط بر مفهوم Idempotency، در بخش دوم به نبرد عملی `PUT` در برابر `PATCH` و دامِ فیلدهای تهی (`null`) می‌پردازیم.""",
        ),
        session(
            "PUT در برابر PATCH: جایگزینی کامل، JSON Patch (RFC 6902) و Merge Patch (RFC 7396)",
            "تفکیک کاربرد PUT و PATCH، خطر پاک شدن فیلدها با PUT، و پیاده‌سازی دقیق فیلد فرستاده‌نشده در برابر null در PATCH",
            """### قانون صریح: `PUT` یعنی جایگزینی کامل، نه ویرایش دو فیلد!

در استاندارد HTTP، متد **`PUT /api/tickets/42`** یعنی «کل بازنمایی فعلی این تیکت را با این بستهٔ کامل جایگزین کن». اگر مدلی ۵ فیلد دارد و کلاینت در `PUT` فقط فیلد `title` را بفرستد، فیلدهای دیگر باید به مقدار پیش‌فرض برگردند یا اگر قرار بوده فیلدهای دیگر دست نخورند، **اصلاً نباید از `PUT` استفاده می‌کردی؛ بلکه باید `PATCH` می‌نوشتی!**

نکتهٔ تکمیلی **Upsert (ساخت در نبود رکورد، جایگزینی در وجود آن)** در REST: اگر کلاینت با شناسهٔ دلخواه خودش `PUT /api/tickets/{id}` بزند و منبع هنوز نباشد، در صورت پشتیبانی از ساخت با کلید کلاینت کد **`201 Created`** و هنگام جایگزینی منبعِ موجود کد `200 OK` یا `204 No Content` برمی‌گردد.

- **دام تک‌فیلدی با `PUT`:** اگر با `PUT` بخشی از مدل را تغییر دهی و فیلدهای نیامده را در سرور دست‌نخورده نگه داری، دو خطر پیش می‌آید: نقض انتظار HTTP و ناتوانی در پاک کردن یک فیلد دلخواه (چون معلوم نیست مقدارِ نیامده را نگه دارد یا `null` کند).

### دو استاندارد رسمی برای `PATCH` در .NET 10

برای تغییر جزئی (Partial Update) با `PATCH` دو استاندارد بین‌المللی داریم:

1. **JSON Patch (RFC 6902 — `application/json-patch+json`):** به‌جای کل آبجکت، فهرستی از عملیات مثل `replace`، `add` و `remove` می‌فرستد: `[ { "op": "replace", "path": "/priority", "value": "High" } ]`. در `.NET 10` نسخهٔ بومی **`Microsoft.AspNetCore.JsonPatch.SystemTextJson`** بدون نیاز به Newtonsoft قدیمی در دسترس است!
2. **JSON Merge Patch (RFC 7396 — `application/merge-patch+json`):** فقط همان چند فیلدی را که می‌خواهی تغییر دهی می‌فرستی: `{ "title": "عنوان تازه" }`. خیلی محبوب است، ولی یک تلهٔ بزرگ در C# دارد!

### تلهٔ C# در Merge Patch: فرق «فیلد نفرستاده» با «فرستاده اما `null`»

اگر در DTO معمولی بنویسی `string? Description`, وقتی کاربر `{"title": "جدید"}` می‌فرستد با وقتی `{"title": "جدید", "description": null}` می‌فرستد، در هر دو حالت مقدار `dto.Description` در C# برابر `null` می‌شود! یعنی سرور نمی‌فهمد کاربر خواست توضیحات را دست نزند یا پاکش کند!

راه‌حل تمیز در `.NET`: استفاده از خواندن دقیق با **`JsonDocument`/`JsonNode` (`TryGetProperty`)** یا نوشتن یک نوع پوششی مثل **`Optional<T>(bool IsSpecified, T? Value)`** با `JsonConverter` اختصاصی تا `IsSpecified == false` (ارسال‌نشده) از `IsSpecified == true, Value == null` (پاک‌کردن عمدی) تفکیک شود.""",
            '''
using System.Text.Json;

ApplyMergePatch("""{"title":"عنوان فوری","assignee":null}""");
ApplyMergePatch("""{"title":"فقط تغییر عنوان"}""");

static void ApplyMergePatch(string jsonBody)
{
    using var doc = JsonDocument.Parse(jsonBody);
    var root = doc.RootElement;
    string currentAssignee = "Ali";

    if (root.TryGetProperty("assignee", out var assigneeProp))
        currentAssignee = assigneeProp.ValueKind == JsonValueKind.Null ? "<Cleared>" : assigneeProp.GetString()!;

    Console.WriteLine($"Body={jsonBody} => Assignee={currentAssignee}");
}
''',
            """
Body={"title":"عنوان فوری","assignee":null} => Assignee=<Cleared>
Body={"title":"فقط تغییر عنوان"} => Assignee=Ali
""",
            "استفاده از `PUT` برای آپدیت جزیی دو فیلد یا استفاده از کلاس DTO ساده در `PATCH` به‌شکلی که نتواند فرق بین فیلد ارسال‌نشده و مقدار `null` را تشخیص دهد.",
            "بنویس چه زمانی در Ticketing API از `PUT /api/tickets/5` و چه زمانی از `PATCH /api/tickets/5` استفاده می‌کنی و چطور مشکل `null` در Merge Patch را حل می‌کنی.",
            "ذکر جایگزینی کامل در PUT، ویرایش جزئی در PATCH و تفکیک `Undefined` (نفرستاده‌شده) از `Null` با `JsonDocument`/`Optional<T>`.",
            ["raj02-put-patch-blank"],
            resume_index=1,
            after_text="""حالا اگر کاربر وسط پرداخت یا ساخت تیکت اینترنتش قطع شود و اپلیکیشن دوباره `POST` بفرستد چه می‌شود؟ در بخش سوم الگوی حیاتی `Idempotency-Key` را یاد می‌گیری.""",
        ),
        session(
            "الگوی Idempotency-Key: جلوگیری از ثبت تکراری هنگام Retry متد POST",
            "پیاده‌سازی ایمن Retry برای پرداخت و ثبت سفارش با هدر Idempotency-Key، هش بدنه، قفل هم‌زمان و تاریخ انقضا",
            """### چرا شبکه ما را به دردسر می‌اندازد؟

در شبکهٔ واقعی ممکن است سرور پرداخت یا ثبت تیکت کار را **کامل انجام داده و در دیتابیس ذخیره کرده باشد**، اما درست هنگام برگرداندن پاسخ `201 Created` ارتباط موبایل قطع شود. کلاینت یا کلاینتِ Proxy نمی‌داند سرور موفق شد یا نه و خودکار دوباره همان `POST /api/payments` را می‌فرستد! چون `POST` هم‌توان نیست، کاربر دو بار شارژ می‌شود!

### معماری استاندارد `Idempotency-Key` (الهام‌گرفته از Stripe)

کلاینت پیش از اولین تلاش یک شناسهٔ یکتای جهانی ۱۲۸ بیتی (**`Guid` / UUID**) می‌سازد و در سربرگ درخواست می‌گذارد: `Idempotency-Key: 9b1deb4d-...` و در تمام Retryهای همان عمل **دقیقاً همان کلید** را می‌فرستد. در سمت سرور این مراحل اجرا می‌شود:

1. **ثبت اتمیک کلید (`Unique Index` / `SET NX`):** اگر کلید نو است، با قید یکتا در دیتابیس یا دستور اتمیک **`SET NX`** در Redis (فقط اگر وجود نداشت بنویس) رکورد `InProgress` ثبت کن تا دو Retry هم‌زمان با **Race Condition (مسابقهٔ هم‌زمانی دو ترد برای تغییر یک منبع)** وارد متد نشوند!
2. **مقایسهٔ هش بدنه (Request Payload Fingerprint):** اگر کلید وجود داشت و تمام شده بود، چک کن هش بدنهٔ فعلی با بار اول یکسان باشد. اگر یک کلید قدیمی با مبلغ یا دادهٔ متفاوت فرستاده شد، کد **`422 Unprocessable Content`** (`StatusCodes.Status422UnprocessableContent`) برگردان.
3. **بازگردانی پاسخ ذخیره‌شده (Replay):** اگر کلید و هش بدنه هر دو یکسان بودند، بدون اجرای دوبارهٔ منطق پرداخت، همان **کد وضعیت و بدنهٔ JSON ذخیره‌شده** از بار اول را برگردان.
4. **مدیریت حالت `InProgress` و انقضا (`TTL`):** اگر درخواست اول هنوز تمام نشده و Retry دوم رسیده، پاسخ **`409 Conflict`** بده و کلیدها را پس از ۲۴ تا ۴۸ ساعت (به‌کمک **`TTL` — عمر انقضای رکورد**) پاک کن. جدول کلیدها باید **کلید مرکب `(UserId, IdempotencyKey)`** داشته باشد تا هیچ کاربری با کلید کاربر دیگر تداخل یا بازپخش نداشته باشد!

### چه خطایی در پیاده‌سازی ساده همه را می‌اندازد؟

خیلی‌ها فقط چک می‌کنند `if (cache.Exists(key))` بدون قفل اتمیک! در دو کلیک یا دو Retry هم‌زمان با فاصلهٔ یک میلی‌ثانیه، هر دو ترد `false` می‌بینند و هر دو عملیات را اجرا می‌کنند! همیشه باید **قید یکتا (`UNIQUE`) در دیتابیس یا عملیات اتمیک `SET NX` در Redis** اولین خط دفاع باشد.""",
            """
using System.Collections.Concurrent;

// جریان اتمیک پردازش با Idempotency-Key + بررسی وضعیت (InProgress vs Completed) و RequestHash:
Console.WriteLine($"First attempt     => Status {ProcessIdempotent("idem-ticket-88", "hash-abc")}");
FakeStore.Store["idem-ticket-88"] = ("hash-abc", "Completed", 201); // پایان موفق تراکنش اول
Console.WriteLine($"Same hash retry   => Status {ProcessIdempotent("idem-ticket-88", "hash-abc")}");
FakeStore.Store["idem-live-99"] = ("hash-xyz", "InProgress", 0);    // درخواست اول هنوز تمام نشده
Console.WriteLine($"In-flight retry   => Status {ProcessIdempotent("idem-live-99", "hash-xyz")}");
Console.WriteLine($"Different payload => Status {ProcessIdempotent("idem-ticket-88", "hash-tampered")}");

static int ProcessIdempotent(string key, string hash)
{
    if (FakeStore.Store.TryAdd(key, (hash, "InProgress", 0)))
        return 201; // اولین درخواست قفل را گرفت و پردازش شد (201 Created)

    var saved = FakeStore.Store[key];
    if (saved.Hash != hash) return 422;                  // استفادهٔ مجدد از کلید با Payload متفاوت!
    return saved.State == "Completed" ? saved.Code : 409; // Replay همان 201 یا 409 در حالت InProgress
}

static class FakeStore { public static readonly ConcurrentDictionary<string, (string Hash, string State, int Code)> Store = new(); }
""",
            """
First attempt     => Status 201
Same hash retry   => Status 201
In-flight retry   => Status 409
Different payload => Status 422
""",
            "چک کردن کلید `Idempotency-Key` درون کد C# با `AnyAsync` بدون قفل یا ایندکس `UNIQUE`، یا نادیده گرفتن بررسی تغییر بدنه (هش درخواست) با همان کلید قبلی.",
            "بگو چرا جدول `idempotency_records` باید کلید مرکب `(UserId, IdempotencyKey)` داشته باشد و اگر کاربر دیگری تصادفاً یا عمداً کلید کاربر اول را بفرستد چه خطری دارد.",
            "جلوگیری از خواندن پاسخ یا تداخل بین دو کاربر/Tenant متفاوت با ترکیب کلید با هویت درخواست‌کننده، و ذخیرهٔ هش بدنه برای تشخیص سوءاستفاده.",
            ["raj02-idempotency-order", "raj02-explain"],
            resume_index=2,
            after_text="""حالا که متدها و هم‌توانی را کاملاً شناختی، در فصل ۳ تمام کدهای وضعیت HTTP و Content Negotiation را به‌شکل قطعی جمع می‌کنیم.""",
        ),
    ],
    activities=[
        choice_act(
            "raj02-idempotent-choice",
            "تشخیص رفتار هم‌توان و امن متدها",
            "کدام جفت متد و رفتار در طراحی RESTful دقیقاً درست بیان شده است؟",
            [
                "`DELETE` چون در تکرار دوم کد `404` می‌دهد پس در استاندارد HTTP هم‌توان محسوب نمی‌شود",
                "`GET` اگر فقط یک ایمیل تایید به کاربر بفرستد و ستون‌های دیتابیس را عوض نکند، همچنان Safe است",
                "`POST` هم‌توان نیست و برای Retry ایمن به `Idempotency-Key` نیاز دارد",
                "`PUT` و `PATCH` هر دو به‌طور ذاتی برای به‌روزرسانی دو فیلد کوچکِ یک مدل طراحی شده‌اند",
            ],
            [2],
            [
                "هم‌توانی به معنای یکسانی وضعیت نهایی منبع در سرور است، نه یکسانی کد وضعیت پاسخ.",
                "ارسال ایمیل یا ایجاد هر عارضهٔ جانبیِ تجاری قابل‌مشاهده درون `GET`، اصل Safe بودن را نقض می‌کند.",
                "",
                "`PUT` برای جایگزینی کامل منبع است؛ فقط `PATCH` برای تغییر جزئی طراحی شده است.",
            ],
            "بین جایگزینی کامل، تغییر وضعیت سرور (Safe) و اثر نهایی تکراری (Idempotent) تفاوت قائل شو.",
            "متد `POST` هم‌توان نیست و تکرار آن خطر ثبت چندباره دارد؛ راه استاندارد امن‌سازی Retry آن استفاده از `Idempotency-Key` اتمیک است.",
        ),
        fill_blank_act(
            "raj02-put-patch-blank",
            "بررسی وجود صریح کلید در ویرایش جزیی",
            "در پردازش `PATCH` برای تمایز بین «نفرستادن فیلد `description`» و «فرستادن مقدار `null` برای پاک کردن آن»، جای خالی را با متد استاندارد `JsonElement` پر کن.",
            """
using var doc = JsonDocument.Parse(body);
if (doc.RootElement.___("description", out var val))
{
    ticket.Description = val.ValueKind == JsonValueKind.Null ? null : val.GetString();
}
""",
            "TryGetProperty",
            ["TryGetProperty"],
            "متد بررسی وجود ویژگی در JsonElement را بنویس",
            "این متد در `System.Text.Json` وجود یک فیلد درون شیء JSON را بررسی و مقدار `JsonElement` آن را بیرون می‌دهد.",
            "`TryGetProperty` دقیقاً به ما می‌گوید آیا کلید در JSON فرستاده شده است یا نه تا بین «تغییر ندادن» و «پاک کردن با `null`» اشتباه نکنیم.",
        ),
        order_act(
            "raj02-idempotency-order",
            "ترتیب صحیح گام‌های سرور در برخورد با هدر هم‌توانی",
            "سیر زمانی برخورد سرور با یک درخواست `POST /api/payments` دارای `Idempotency-Key` را از لحظهٔ ورود اولین درخواست تا بازپخش Retry بعدی به ترتیب بچین.",
            [
                "در برخورد با تکرار بعدی همان کلید (Retry): تایید یکسانی `RequestHash` (یا رد `422`) و بازپخش پاسخ ذخیره‌شده",
                "محاسبهٔ هش بدنه (`RequestHash`) و درج اتمیک کلید در جدول یکتا با وضعیت `InProgress`",
                "تکمیل پردازش درخواست تازه: اجرای تراکنش پرداخت، ذخیرهٔ کد وضعیت + بدنه و تبدیل وضعیت به `Completed`",
                "بررسی وجود سربرگ معتبر `Idempotency-Key` پیش از ورود به منطق پرداخت",
            ],
            [3, 1, 2, 0],
            "اول حضور هدر را چک کن -> بعد هش بساز و کلید را اتمیک درج کن (`InProgress`) -> تراکنش تازه را اجرا و کامل کن (`Completed`) -> و در تکرار بعدی پاسخ را با چک هش بازپخش کن.",
            "چیدمان زمانی گام‌ها هم جلوی Race Condition هم‌زمان را می‌گیرد و هم Retryهای بعدی با بدنهٔ یکسان یا متقلبانه (`422`) را بی‌خطا هدایت می‌کند.",
        ),
        explain_act(
            "raj02-explain",
            "تحلیل معماری یکپارچه‌سازی Retry پرداخت در تیکتینگ",
            "در سرویس پرداختِ متصل به تیکت‌ها، موبایلِ کاربر وسط ارسال `POST /api/payments` دچار Timeout می‌شود و ۱۰ میلی‌ثانیه بعد دوباره درخواست را با همان `Idempotency-Key` می‌فرستد در حالی که درخواست اول هنوز در دیتابیس تمام نشده است. سرور چگونه باید با این حالت کنار بیاید و اگر بدنه عوض شده بود چه کند؟",
            [
                "استفاده از قید یکتای دیتابیس یا قفل اتمیک Redis هنگام شروع و پاسخ `409 Conflict` هنگام در حال اجرا بودن درخواست اول",
                "تایید تطابق هش بدنه (`RequestHash`) و بازگردانی خطای `422 Unprocessable Entity` در صورت تغییر Payload",
                "ذخیره و بازپخش (`Replay`) کد وضعیت و بدنهٔ نهاییِ پاسخ پس از پایان کار درخواست اول",
            ],
            "گام‌های واکنش سرور در برابر تداخل و تغییر بدنه را توضیح بده",
            "سه وضعیت رکورد کلید یعنی `InProgress`، `Completed` و عدم تطابق هش را در نظر بگیر.",
            "ترکیب قفل اتمیک، `409` برای تداخل موقت، `422` برای تغییر Payload و Replay پاسخ موفق، پایداری مالی را بدون تراکنش تکراری تضمین می‌کند.",
            "وقتی درخواست اول ثبت اتمیک شده و هنوز در وضعیت `InProgress` است، سرور به Retry فوری `409 Conflict` می‌دهد. اگر درخواست اول تمام شد، در تکرار بعدی هش بدنه مقایسه می‌شود؛ در صورت تغییر بدنه `422` برمی‌گردد و در صورت یکسانی، همان پاسخ ذخیره‌شده بدون اجرای دوباره بازگردانده می‌شود.",
        ),
    ],
    job_ready=job_ready_meta(
        problem_solved="انتخاب دقیق متدهای HTTP متناسب با رفتار منبع، ایمن‌سازی `GET`ها و جلوگیری از ایجاد سفارش/تیکت/پرداخت تکراری بر اثر Retry در شبکه‌های ناپایدار.",
        when_not_to_use="برای عملیات کاملاً خواندنی (`GET`) اضافه کردن هدر `Idempotency-Key` و ذخیرهٔ پاسخ در دیتابیس سربار بی‌دلیل ایجاد می‌کند.",
        prerequisites_note="مبتنی بر شناخت متدها و بدنهٔ JSON از `RAJ00` و طراحی منابع در `RAJ01` است.",
        review_deep_summary="Safe یعنی بدون تغییر سرور؛ Idempotent یعنی اثر نهایی تکرارِ یک یا N بار یکسان است. `DELETE` حتی با `404` در بار دوم هم‌توان است. `PUT` جایگزین کامل و `PATCH` تغییر جزئی است (نیازمند تفکیک کلیدِ نفرستاده از `null`). برای هم‌توانی `POST` از `Idempotency-Key` با ثبت اتمیک، بررسی هش بدنه (`422`) و بازپخش پاسخ (`Replay`) استفاده می‌کنیم.",
        red_flags=[
            "ادعای غیرایدمپوتنت بودن `DELETE` صرفاً به‌دلیل تفاوت کد `204` و `404` در اجرای دوم",
            "استفاده از `PUT` برای ویرایش یک فیلد بدون بازنویسی کل آبجکت (یا رها کردن `null` در DTO ساده هنگام `PATCH`)",
            "پیاده‌سازی `Idempotency-Key` بدون قید یکتای دیتابیس یا قفل اتمیک (آسیب‌پذیر در Race Condition)",
        ],
        project_checklist=[
            "در پروژهٔ **Ticketing API** یک Endpoint ساخت تیکت بحرانی (`POST /api/tickets/escalations`) را طوری طراحی کن که سربرگ `Idempotency-Key` را بپذیرد و کلید تکراری را با Replay پاسخ دهد.",
            "یک `PATCH /api/tickets/{id:int}` بساز که فرق نبود فیلد در JSON و فرستادن مقدار صریح `null` (برای پاک کردن مسئول تیکت) را درست اعمال کند.",
        ],
        interview=interview_challenge(
            "چالش چندلایه: PUT vs PATCH و قفل هم‌زمان Idempotency-Key",
            "یک کلاینت گزارش می‌دهد هنگام ویرایش عنوان یک تیکت با `PUT` کل توضیحات تیکت پاک شده است! علاوه بر این، وقتی شبکه کند می‌شود، با هر بار زدن دکمهٔ «ثبت تیکت» دو تیکت یکسان در دیتابیس ساخته می‌شود. علت هر دو مشکل و راه‌حل استاندارد چیست؟",
            """
[HttpPut("tickets/{id}")]
public IActionResult Update(int id, UpdateTicketPutDto dto) { /* Title set, Description became null */ return Ok(); }
""",
            [
                "اگر دو درخواست `POST` با یک `Idempotency-Key` در یک میلی‌ثانیه به دو کانتینر مختلف سرور برسند، چگونه جلوی پردازش هم‌زمان هر دو را می‌گیری؟",
            ],
            "مشکل اول استفادهٔ اشتباه از `PUT` برای ویرایش جزئی است: طبق قرارداد REST، `PUT` منبع را **به‌طور کامل جایگزین** می‌کند و فیلدهای فرستاده‌نشده مقدار پیش‌فرض (`null`) می‌گیرند. برای ویرایش بخشی از فیلدها باید از `PATCH` (با تفکیک کلیدِ نیامده از `null` به‌کمک `JsonDocument`/`Optional<T>` یا JSON Patch) استفاده کرد یا کل منبع را در `PUT` گرفت. مشکل دوم از غیرایدمپوتنت بودن `POST` می‌آید؛ راه حل، پشتیبانی از هدر `Idempotency-Key` است. برای جلوگیری از Race Condition بین دو کانتینر، به `MemoryCache` یا `if (!Exists)` تکیه نمی‌کنیم؛ بلکه از **قید یکتا (`UNIQUE (UserId, Key)`) در دیتابیس یا دستور اتمیک Redis (`SET NX`)** استفاده می‌کنیم تا فقط یکی وارد اجرا شود و درخواست هم‌زمان `409 Conflict` یا پس از اتمام، پاسخ اول (با بررسی تطابق هش بدنه و برگشت `422` در صورت تفاوت) را دریافت کند.",
            [
                rubric_item("تشخیص چرایی پاک شدن فیلدها با PUT (جایگزینی کامل) و انتخاب PATCH با تفکیک undefined/null", 35, "توجیه اینکه PUT هم خودش Partial Update است و سرور باید همیشه null را نادیده بگیرد"),
                rubric_item("ارائهٔ الگوی Idempotency-Key برای POST همراه با Replay پاسخ و کنترل تغییر Payload (422)", 35, "پیشنهاد تغییر ساخت منبع جدید از POST به PUT بدون شناسه کلاینت یا نادیده گرفتن کلید"),
                rubric_item("رفع Race Condition بین دو سرور با Unique Index دیتابیس یا قفل اتمیک Redis (نه چک ساده MemoryCache)", 30, "پیشنهاد بررسی ساده `if (!await _db.Keys.AnyAsync(...))` بدون قفل یا قید یکتا"),
            ],
        ),
    ),
)


RAJ03 = ra_unit(
    3,
    1,
    "کدهای وضعیت HTTP و مذاکرهٔ محتوا (Content Negotiation)",
    "خانواده‌های 2xx، 3xx، 4xx، 5xx؛ ضدالگوی 200 OK با {success:false}؛ تمایز 400 با 422 و 401 با 403 و 404 با 410؛ 201+Location و 202؛ Accept vs Content-Type (406 vs 415)",
    "انتخاب کد وضعیت دقیق در هر سناریوی API بدون ابهام و پیاده‌سازی درست Content Negotiation در ASP.NET Core",
    "هیچ چیزی مثل برگرداندن `200 OK` هنگام رخ دادن خطای اعتبارسنجی یا قاطی کردن `401` و `403`، ارزیابی مصاحبه را خراب نمی‌کند. اینجا نقشهٔ دقیق همهٔ کدهای کلیدی و مذاکرهٔ فرمت (`406`/`415`) را می‌آموزی.",
    prerequisites=["RAJ02"],
    example="""
using Microsoft.AspNetCore.Http;

var responses = new (string Case, int Code, string Semantics)[]
{
    ("تیکت ساخته شد", StatusCodes.Status201Created, "همراه با هدر Location به منبع تازه"),
    ("کار ناهمزمان در صف افتاد", StatusCodes.Status202Accepted, "همراه با آدرس پیگیری وضعیت Job"),
    ("حذف موفق بدون بدنه", StatusCodes.Status204NoContent, "بدنه کاملاً خالی"),
    ("نوع داده درست ولی قاعدهٔ تجاری نقض شد", StatusCodes.Status422UnprocessableEntity, "Validation/Domain rule error"),
    ("تضاد وضعیت یا کلید تکراری", StatusCodes.Status409Conflict, "تیکت قبلاً بسته شده یا ایمیل تکراری"),
    ("سرویس پشت‌سری (درگاه) خطای نامعتبر داد", StatusCodes.Status502BadGateway, "Upstream failure")
};

foreach (var item in responses)
    Console.WriteLine($"{item.Code} | {item.Case} => {item.Semantics}");
""",
    example_output="""
201 | تیکت ساخته شد => همراه با هدر Location به منبع تازه
202 | کار ناهمزمان در صف افتاد => همراه با آدرس پیگیری وضعیت Job
204 | حذف موفق بدون بدنه => بدنه کاملاً خالی
422 | نوع داده درست ولی قاعدهٔ تجاری نقض شد => Validation/Domain rule error
409 | تضاد وضعیت یا کلید تکراری => تیکت قبلاً بسته شده یا ایمیل تکراری
502 | سرویس پشت‌سری (درگاه) خطای نامعتبر داد => Upstream failure
""",
    sessions=[
        session(
            "چرا `200 OK` برای خطا ممنوع است؟ نقشهٔ دقیق `2xx` تا `5xx`",
            "انتخاب دقیق بین 200/201/202/204، ریدایرکت‌های 301/307/308، خطاهای 400/401/403/404/409/410/412/422/429 و 500/502/503/504",
            """### ضدالگوی مرگبار: `200 OK` با بدنهٔ `{ "success": false }`

بعضی APIها همیشه کد `200 OK` می‌فرستند و درون JSON می‌نویسند `success: false`! این کار تمام مزایای HTTP را نابود می‌کند: Gatewayها، Monitoring، Polly Retry (کتابخانهٔ Retry خودکار روی فراخوانی‌های شبکه) و Cache همه فرض می‌کنند پاسخ موفق بوده و حتی ممکن است خطا را کش کنند!

### نقشهٔ کدهای پرتکرار و مقایسه‌های دقیق مصاحبه

| کد | معنی دقیق و جای استفاده | مقایسهٔ مهم در مصاحبه |
| --- | --- | --- |
| `200 OK` / `201 Created` / `202 Accepted` / `204 No Content` | خواندن موفق / ساخته شدن + هدر `Location` / پذیرش کار پس‌زمینه / موفق بدون بدنه (مثل `DELETE`) | تفاوت `201` (تمام شد و منبع آماده است) با `202` (در صف است و بعداً آماده می‌شود) |
| `400 Bad Request` در برابر `422` | `400` برای ساختار غلط JSON/تایپ نامعتبر؛ `422 Unprocessable Content` وقتی JSON از نظر نحوی سالم است اما قاعدهٔ تجاری را نقض می‌کند | در پروژه‌های مدرن بسیاری برای هر دو اعتبارسنجی مدل از استاندارد **ProblemDetails** (قالب استاندارد JSON برای گزارش خطا؛ تفصیل در فصل ۵) در `400` یا `422` استفاده می‌کنند اما مهم داشتن قرارداد یکپارچه است |
| `401 Unauthorized` در برابر `403 Forbidden` | `401` یعنی هویت تو هنوز احراز نشده (توکن نیست یا منقضی شده)؛ `403` یعنی تو را می‌شناسم ولی اجازهٔ دسترسی نداری | نام `401` در استاندارد قدیمی `Unauthorized` است ولی معنایش دقیقاً **Unauthenticated** است |
| `404 Not Found` در برابر `410 Gone` و `405` | `404` یعنی اکنون پیدا نشد (شاید مخفی شده)؛ `410` یعنی برای همیشه حذف شده؛ **`405 Method Not Allowed`** یعنی مسیر هست ولی این متد HTTP مجاز نیست (باید هدر **`Allow: GET, DELETE`** را همراه بفرستی) | `404` همچنین برای پنهان کردن نبودِ مالکیت در BOLA/IDOR (دسترسی غیرمجاز کاربر به دادهٔ کاربر دیگر) هم کاربرد امنیتی دارد |
| `409 Conflict` / `412` / `413` / `429` | `409` تضاد وضعیت (تیکت بسته یا کلید تکراری)؛ `412` شرط برچسب نسخه (`ETag`/`If-Match` که در فصل ۱۰ می‌بینیم) برقرار نیست؛ `413` فایل زیادی بزرگ است؛ `429` سقف نرخ رد شد | این کدها را هیچ‌وقت زیر یک `400` عمومی مخفی نکن چون رفتار Retry کلاینت فرق دارد |
| `500` / `502 Bad Gateway` / `503` / `504 Gateway Timeout` | `500` باگ کد ما؛ `502` پاسخ خراب سرویس بالادست؛ `503` سرویس موقتاً خارج از دسترس (با `Retry-After`)؛ `504` منتظر سرویس پشت‌سری (یا وب‌سرور/Reverse Proxy مانند **Nginx**) ماندیم و Timeout شد | در Reverse Proxy و میکروسرویس شناخت فرق `502`، `503` و `504` هنگام دیباگ Production حیاتی است |

### نکتهٔ سریع دربارهٔ ریدایرکت‌های `301` و `302` در برابر `307` و `308`

در ریدایرکت‌های قدیمی `301/302` بعضی کلاینت‌ها متد `POST` را خودسرانه به `GET` تبدیل می‌کردند! اگر به ریدایرکت نیاز داری و متد و بدنه نباید تغییر کند، حتماً از **`307 Temporary Redirect`** و **`308 Permanent Redirect`** استفاده کن.""",
            """
// تطبیق سناریوی تجاری با کد وضعیت دقیق:
using Microsoft.AspNetCore.Http;

Console.WriteLine($"Bad JSON syntax       => {StatusCodes.Status400BadRequest}");
Console.WriteLine($"Missing/expired JWT   => {StatusCodes.Status401Unauthorized}");
Console.WriteLine($"Valid JWT, wrong role => {StatusCodes.Status403Forbidden}");
Console.WriteLine($"Closed ticket edit    => {StatusCodes.Status409Conflict}");
Console.WriteLine($"Too many calls/min    => {StatusCodes.Status429TooManyRequests}");
Console.WriteLine($"Upstream API timeout  => {StatusCodes.Status504GatewayTimeout}");
""",
            """
Bad JSON syntax       => 400
Missing/expired JWT   => 401
Valid JWT, wrong role => 403
Closed ticket edit    => 409
Too many calls/min    => 429
Upstream API timeout  => 504
""",
            "برگرداندن `200 OK` برای خطاهای اعتبارسنجی یا کاربری، یا برگرداندن `401` زمانی که کاربر لاگین است ولی فقط نقش ادمین را ندارد (باید `403` باشد).",
            "بگو فرق `502 Bad Gateway`، `503 Service Unavailable` و `504 Gateway Timeout` هنگام کار با یک API گیت‌وی پرداخت چیست.",
            "تشخیص پاسخ نامعتبر سرویس بالادست (`502`)، موقتاً ناتوان بودن/تعمیرات سرویس (`503`) و به‌پایان رسیدن مهلت انتظار (`504`).",
            ["raj03-status-match"],
            resume_index=0,
            after_text="""وقتی انتخاب کد وضعیت را بلد شدی، باید ببینی کلاینت و سرور چطور سرِ فرمتِ پیام با هم به توافق می‌رسند (`406` در برابر `415`).""",
        ),
        session(
            "مذاکرهٔ محتوا (Content Negotiation): تفاوت `Accept` و `Content-Type` و کدهای `406` و `415`",
            "شناخت نحوهٔ انتخاب فرمت پاسخ با هدر Accept، فرمت بدنهٔ ورودی با Content-Type و تنظیم Strict در ASP.NET Core",
            """### مذاکرهٔ دوطرفه بر سر فرمت داده (Content Negotiation)

یک API می‌تواند برای یک منبع مشخص (مثلاً `/api/tickets/42`) گزارش را به شکل JSON، CSV یا XML تحویل دهد. **Content Negotiation** یعنی کلاینت و سرور بر اساس سربرگ‌ها سر بهترین فرمت به توافق برسند:

- **سربرگ `Content-Type` (فرمت چیزی که دارد می‌آید):** در درخواست `POST/PUT` می‌گوید بدنهٔ ارسالی کلاینت چیست (مثلاً `application/json`) و در پاسخ می‌گوید سرور چه فرمتی برگردانده است. اگر کلاینت فرمتی بفرستد که سرور پشتیبانی نکند (مثلاً XML به‌جای JSON)، کد **`415 Unsupported Media Type`** برمی‌گردد.
- **سربرگ `Accept` (فرمت چیزی که کلاینت دوست دارد دریافت کند):** کلاینت می‌گوید `Accept: text/csv, application/json;q=0.9` یعنی اول CSV می‌خواهم و با کیفیت/اولویت کمتر JSON. اگر سرور فرمت‌های درخواستی `Accept` را نسازد و سخت‌گیر تنظیم شده باشد، کد **`406 Not Acceptable`** برمی‌گردد!

### پیش‌فرض ASP.NET Core (کنترلرها vs Minimal API) و حالت سخت‌گیرانه (`ReturnHttpNotAcceptable`)

به صورت پیش‌فرض، **کنترلرهای MVC** (سبک کلاسیک کنترلرها در ASP.NET Core) اگر فرمت درخواستی `Accept` را نشناسند (مثلاً `Accept: application/xml` بدون اضافه کردن تبدیل‌کنندهٔ XML یا **Formatter**)، برای راحتی به‌جای `406` همان JSON را برمی‌گردانند! همچنین مرورگرها در `Accept` خودکار `text/html, */*` می‌فرستند و گزینهٔ `RespectBrowserAcceptHeader = true` کمک می‌کند این هدر مرورگر نیز در کنترلرها جدی گرفته شود.

```csharp
builder.Services.AddControllers(options =>
{
    options.RespectBrowserAcceptHeader = true;
    options.ReturnHttpNotAcceptable = true; // برگشت 406 به جای JSON اجباری
});
```

### نکتهٔ کلیدی دربارهٔ **Minimal API** و `204`

- **تفاوت مهم با کنترلرها:** Minimal API به‌صورت خودکار **Content Negotiation و پاسخ `406`** با Formatterها انجام نمی‌دهد (پیش‌فرض با `TypedResults.Ok` همیشه JSON برمی‌گرداند مگر خودت نوع دیگری مثل `Results.Text` یا خروجی سفارشی `IResult` بسازی!).
- **قانون پاسخ `204 No Content`:** در پاسخ `204` هیچ بدنه‌ای نباید بنویسی و نیازی به فرمت `Content-Type` بدنه نیست؛ نوشتن بدنه در `204` در کلاینت‌های سخت‌گیر و Proxyها خطای پروتکل می‌سازد.""",
            """
using Microsoft.AspNetCore.Http;

Console.WriteLine(SimulateNegotiation(contentType: "application/xml", accept: "application/json"));
Console.WriteLine(SimulateNegotiation(contentType: "application/json", accept: "application/yaml"));
Console.WriteLine(SimulateNegotiation(contentType: "application/json", accept: "application/json"));

static string SimulateNegotiation(string contentType, string accept)
{
    if (contentType != "application/json")
        return $"HTTP {StatusCodes.Status415UnsupportedMediaType}: بدنهٔ ورودی با فرمت {contentType} پشتیبانی نمی‌شود";
    if (accept != "application/json" && accept != "*/*")
        return $"HTTP {StatusCodes.Status406NotAcceptable}: سرور خروجی {accept} تولید نمی‌کند";
    return $"HTTP {StatusCodes.Status200OK}: پاسخ با فرمت {accept}";
}
""",
            """
HTTP 415: بدنهٔ ورودی با فرمت application/xml پشتیبانی نمی‌شود
HTTP 406: سرور خروجی application/yaml تولید نمی‌کند
HTTP 200: پاسخ با فرمت application/json
""",
            "قاطی کردن `415` (فرمت بدنهٔ ورودی کلاینت پشتیبانی نمی‌شود) با `406` (فرمت خروجیِ مورد تقاضای کلاینت در `Accept` قابل تولید نیست) یا گذاشتن JSON داخل پاسخ `204`.",
            "اگر کلاینتی `POST /api/tickets` را با `Content-Type: text/plain` و `Accept: application/xml` بفرستد، کدام کد وضعیت زودتر برمی‌گردد و چرا؟",
            "تشخیص بررسی ورودی (`415` برای `Content-Type` پشتیبانی‌نشده) پیش از اجرا و تفاوت آن با `406` برای `Accept`.",
            ["raj03-conneg-choice", "raj03-204-bug"],
            resume_index=1,
            after_text="""در فصل ۴ سراغ قرارداد DTOها، جلوگیری از نفوذ فیلدهای غیرمجاز (Over-Posting) و اعتبارسنجی می‌رویم.""",
        ),
    ],
    activities=[
        match_act(
            "raj03-status-match",
            "تطبیق موقعیت واقعی سرویس تیکتینگ با کد وضعیت مناسب",
            "هر رویداد بک‌اند را به کد وضعیت HTTP دقیق آن وصل کن.",
            [
                "کاربر احراز هویت شده ولی نقش مدیر سیستم برای حذف ندارد",
                "گزارش بزرگ اکسل در صف پس‌زمینه قرار گرفت تا بعداً آماده شود",
                "شرط نسخهٔ ETag در سربرگ If-Match با نسخهٔ دیتابیس نخواند",
                "موضوع یا کد پستی از نظر JSON سالم است ولی قاعدهٔ تجاری را نقض می‌کند",
            ],
            [
                "422 Unprocessable Content",
                "412 Precondition Failed",
                "403 Forbidden",
                "202 Accepted",
            ],
            [2, 3, 1, 0],
            "یادت باشد ۴۰۳ برای عدم مجوز بعد از شناخت هویت، ۲۰۲ برای عملیات آسنکرون صف و ۴۱۲ برای شرط هم‌زمانی خوش‌بینانه است.",
            "استفادهٔ درست از کدهای اختصاصی باعث می‌شود کلاینت‌ها، مانیتورینگ و ریتری خودکار رفتار درستی نشان دهند.",
        ),
        choice_act(
            "raj03-conneg-choice",
            "انتخاب دقیق بین 406 و 415 در مذاکره محتوا",
            "موبایل اپ به جای ارسال JSON بدنهٔ درخواست را به شکل YAML فرستاده و در `Content-Type` هم `application/yaml` گذاشته است؛ پاسخ استاندارد چیست؟",
            [
                "`406 Not Acceptable` چون کلاینت خروجیِ مورد انتظار خودش را اشتباه تعریف کرده است",
                "`400 Bad Request` چون همیشه تمام خطاهای فرمت متن با کد ۴۰۰ برگردانده می‌شوند",
                "`204 No Content` چون سرور نمی‌تواند داده را بخواند پس خروجی خالی برمی‌گرداند",
                "`415 Unsupported Media Type` چون فرمت بدنهٔ ورودی پشتیبانی نمی‌شود",
            ],
            [3],
            [
                "`406` مربوط به سربرگ `Accept` (فرمت پاسخ خواسته شده) است، نه `Content-Type` ورودی.",
                "`415` دقیقاً برای عدم پشتیبانی از فرمت رسانه در بدنهٔ ورودی طراحی شده است.",
                "`204` یک کد موفقیت (`2xx`) است، نه کد خطا!",
                "",
            ],
            "وقتی ایراد از `Content-Type` ورودی است یعنی سرور این Media Type را نمی‌فهمد.",
            "`Content-Type` نامعتبر در بدنهٔ درخواست کد `415 Unsupported Media Type` می‌دهد؛ در مقابل `Accept` نامعتبر در حالت `ReturnHttpNotAcceptable = true` کد `406` می‌سازد.",
        ),
        bug_line_act(
            "raj03-204-bug",
            "خطای پروتکلی در پاسخ حذف منبع",
            "در کنترلر حذف تیکت زیر کدام خط یک نقض استاندارد HTTP (تایید حذف همراه با فرستادن بدنه یا کد نادرست) می‌سازد؟",
            """
[HttpDelete("{id:int}")]
public IActionResult Delete(int id)
{
    return StatusCode(204, new { deleted = true });
}
""",
            4,
            "کد وضعیت 204 از نظر تعریف پروتکل HTTP هرگز اجازهٔ داشتن بدنه را ندارد.",
            "برگرداندن شیء JSON همراه `204 No Content` باعث خطای پروتکل و خطاهای عجیب در کلاینت‌ها و Proxyها می‌شود؛ باید فقط `NoContent()` (یا `200 OK` اگر می‌خواهی بدنه بدهی) برگردانی.",
            "return NoContent();",
        ),
    ],
    job_ready=job_ready_meta(
        problem_solved="پاکسازی ضدالگوی `200 OK` برای خطاها و ایجاد زبان مشترک استاندارد میان سرور، کلاینت‌ها، Proxyها و ابزارهای مانیتورینگ از طریق کدهای وضعیت دقیق و Content Negotiation.",
        when_not_to_use="زمانی که از پروتکل‌هایی مثل GraphQL (زبان کوئری تک‌نقطه‌ای جایگزین REST) یا gRPC استفاده می‌کنی، لایهٔ انتقال HTTP معمولاً کد وضعیت خاص خود (مثل `200` یا کدهای gRPC) دارد و قرارداد کدهای REST صادق نیست.",
        prerequisites_note="مکمل `RAJ02` برای تکمیل مدل ارتباطی متد + کد وضعیت.",
        review_deep_summary="هرگز `200 OK` با `{success:false}` نفرست. `201` منبع ساخته (`Location`), `202` کار آسنکرون پذیرفت, `204` بدنه ندارد. `401` ناشناس است و `403` بی‌مجوز؛ `409` تعارض و `412` پیش‌شرط ناهمسان است. `Content-Type` پشتیبانی‌نشده `415` و `Accept` ناهماهنگ `406` می‌دهد.",
        red_flags=[
            "ارسال `200 OK` برای خطاهای منطقی یا Validation با فیلد `isSuccess: false`",
            "اشتباه گرفتن `401 Unauthorized` (ناشناس/احراز هویت نشده) با `403 Forbidden` (فاقد مجوز)",
            "نداشتن درک از تفاوت `415` (بدنهٔ ورودی) و `406` (خواستهٔ خروجی در `Accept`) یا `502` با `504`",
        ],
        project_checklist=[
            "تمامی Endpointهای **Ticketing API** را چک کن تا هیچ کجا کد `200` برای خطا ندهد، `POST` موفق کد `201 Created` با `Location` برگرداند و `DELETE` صرفاً `204 NoContent()` بدون بدنه باشد.",
            "در تنظیمات کنترلرها `ReturnHttpNotAcceptable = true` را بررسی و تست کن که با هدر `Accept: application/xml` کد `406` بگیری.",
        ],
        interview=interview_challenge(
            "چالش عیب‌یابی کدهای `401/403`، ضدالگوی `200 OK` و خطاهای Gateway (`502/503/504`)",
            "در ممیزی سیستم می‌بینی هم خطاهای اعتبارسنجی با `200 OK` و `{ \"ok\": false }` برمی‌گردند، هم وقتی کاربر عادی می‌خواهد تیکت فرد دیگری را حذف کند، سرور کد `401` می‌دهد! ایرادات فنی این دو رفتار و معنای کدهای `502` و `504` پشت Nginx چیست؟",
            """
// Anti-pattern:
return Ok(new { ok = false, message = "Forbidden or invalid input" });
// And returning Unauthorized() when user is authenticated as normal Customer
""",
            [
                "چه تفاوتی بین `201 Created` و `202 Accepted` وجود دارد و در دومی هدر `Location` باید به کجا اشاره کند؟",
            ],
            "برگرداندن `200 OK` برای خطا باعث می‌شود کلاینت‌ها، Gateway، کش HTTP و لاگ خطایابی شکست را موفقیت ببیند و حتی پاسخ خطا را کش کنند. برگشت `401` به کاربر لاگین‌شده ولی بی‌مجوز هم باعث می‌شود فرانت‌اند به اشتباه توکن معتبر را پاک کرده و کاربر را به صفحهٔ Login بفرستد، در حالی که جای درست **`403 Forbidden`** است (یا در BOLA/IDOR — دسترسی غیرمجاز به دادهٔ کاربر دیگر — گاهی `404` برای مخفی‌سازی وجود منبع). در پاسخ به Nginx: **`502 Bad Gateway`** یعنی Nginx به بک‌اند وصل شده اما بک‌اند پاسخ خراب یا نامعتبر برگردانده؛ اما **`504 Gateway Timeout`** یعنی بک‌اند در مهلت مشخص هیچ پاسخی نداده است. دربارهٔ `201` و `202`: در `201` منبع همین لحظه ساخته شده و `Location` نشانی خود منبع است؛ در `202 Accepted` کار در پس‌زمینه (صف) در جریان است و `Location` به آدرس پیگیری وضعیت Job اشاره می‌کند.",
            [
                rubric_item("نقد فنی ضدالگوی 200 با ok:false (اثر روی کش، Retry، مانیتورینگ و قرارداد کلاینت)", 35, "تایید برگرداندن 200 برای همه چیز به بهانهٔ راحتی فرانت‌اند"),
                rubric_item("تفکیک دقیق 401 (نبود هویت) از 403 (نبود دسترسی) و پیامد رفرش/لاگ‌اوت الکی", 35, "توجیه اینکه 401 و 403 در REST یکی هستند"),
                rubric_item("تمایز صحیح 502 از 504 و مقایسهٔ دقیق 201 + Location با 202 + Status Location", 30, ""),
            ],
        ),
    ),
)


RAJ04 = ra_unit(
    4,
    1,
    "قرارداد DTO، جلوگیری از Over-Posting (BOPLA)، JSON و اعتبارسنجی",
    "چرا Entity دیتابیس نباید مستقیم به API برود (OWASP API3 BOPLA / Mass Assignment)؛ System.Text.Json (camelCase، JsonStringEnumConverter، چرخه ارجاع، DateTimeOffset UTC)؛ [ApiController] در برابر Minimal API؛ DataAnnotations vs FluentValidation",
    "بستن روزنهٔ امنیتی Mass Assignment و نشت فیلدهای داخلی، و طراحی لایهٔ قرارداد و Validation استاندارد در .NET 10",
    "فرستادن کلاسِ جدول دیتابیس (Entity) به عنوان ورودی یا خروجی API هم حفرهٔ امنیتی سنگین می‌سازد و هم چرخهٔ ارجاع JSON و شکستن کلاینت‌ها را رقم می‌زند. اینجا قرارداد DTO و اعتبارسنجی عمیق را می‌بینی.",
    prerequisites=["RAJ03"],
    example="""
using System.ComponentModel.DataAnnotations;
using System.Text.Encodings.Web;
using System.Text.Json;
using System.Text.Json.Serialization;

var jsonOpts = new JsonSerializerOptions(JsonSerializerDefaults.Web) { Encoder = JavaScriptEncoder.UnsafeRelaxedJsonEscaping };
jsonOpts.Converters.Add(new JsonStringEnumConverter());

var input = new CreateTicketRequest("خطای درگاه بانکی", TicketPriority.High);
var errors = new List<ValidationResult>();
bool valid = Validator.TryValidateObject(input, new ValidationContext(input), errors, validateAllProperties: true);

var safeOutput = new TicketDetailsDto(88, input.Title, input.Priority, new DateTimeOffset(2026, 6, 1, 12, 0, 0, TimeSpan.Zero));
Console.WriteLine($"Valid={valid}");
Console.WriteLine(JsonSerializer.Serialize(safeOutput, jsonOpts));

// enum فهرستی از حالت‌های ثابت و نام‌دار است تا به جای اعداد مبهم نام خوانا بنویسی:
public enum TicketPriority { Low, Normal, High }

public sealed record CreateTicketRequest(
    [property: Required, StringLength(120, MinimumLength = 3)] string Title,
    TicketPriority Priority);

public sealed record TicketDetailsDto(int Id, string Title, TicketPriority Priority, DateTimeOffset CreatedUtc);
""",
    example_output="""
Valid=True
{"id":88,"title":"خطای درگاه بانکی","priority":"High","createdUtc":"2026-06-01T12:00:00+00:00"}
""",
    sessions=[
        session(
            "چرا Entity هرگز نباید DTO باشد؟ حملهٔ Over-Posting (OWASP BOPLA) و تله‌های JSON",
            "درک خطر امنیتی تغییر فیلدهای داخلی مانند IsAdmin یا Price از طریق Mass Assignment و مهار رفتار System.Text.Json",
            """### مفهوم DTO و Entity به زبان ساده

**Entity (موجودیت دیتابیس در ابزار ORM دات‌نت یعنی EF Core که کلاس‌های C# را به جدول‌های دیتابیس نگاشت می‌کند)** کلاسی است که دقیقاً نقشهٔ یک جدول دیتابیس (شامل ستون‌های داخلی مثل `PasswordHash`، `IsDeleted` یا `TenantId`) را دارد. اما **DTO (آبجکت انتقال داده)** یک مدل ساده و ایزوله است که فقط همان فیلدهایی را می‌گیرد یا برمی‌گرداند که کلاینت باید ببیند.

### دو فاجعهٔ استفاده از Entity مستقیم در کنترلر API

1. **خطر امنیتی Over-Posting / Mass Assignment (OWASP API3: BOPLA):** بنیاد **OWASP** (مرجع جهانی رده‌بندی ریسک امنیت وب و API) این رخنه را **BOPLA (Broken Object Property Level Authorization / دستکاری غیرمجاز ویژگی‌های شیء)** می‌نامد! اگر متد ثبت‌نام مستقیم `UserEntity` بگیرد، مهاجم با فرستادن `"isAdmin": true` درون JSON ویژگی حساس را دستکاری می‌کند!
2. **شکنندگی قرارداد و لو رفتن ستون‌های داخلی:** هر تغییر نام ستون در دیتابیس کلاینت‌های موبایل را خراب می‌کند و از سمت خروجی ممکن است `PasswordHash` یا `InternalNotes` لو برود (برای سخت‌گیری بیشتر روی JSON ورودی در `.NET 8+` می‌توانی `JsonUnmappedMemberHandling.Disallow` هم ست کنی تا ارسال فیلدهای ناشناخته فوری خطا بدهد).

### چهار تلهٔ پرتکرار `System.Text.Json` در مصاحبه

- **چرخهٔ بی‌نهایت (Circular Reference):** وقتی `Ticket` به `Comments` و هر `Comment` دوباره به `Ticket` اشاره کند، سریالایزر با خطای `JsonException: A possible object cycle was detected` متوقف می‌شود. به‌جای سرهم‌بندی با `ReferenceHandler.IgnoreCycles` یا `ReferenceHandler.Preserve` (که کلیدهای `$id` و `$ref` می‌سازد و کلاینت‌های موبایل/وب را گیج می‌کند) روی Entity، همیشه با **DTO تخت و بدون چرخه** برگردان.
- **حساسیت به حروف و `camelCase`:** تنظیم پیش‌فرض وب (`JsonSerializerDefaults.Web`) خروجی را `camelCase` و خواندن ورودی را `Case-Insensitive` می‌کند. نکتهٔ مهم تنظیم سراسری: در Minimal API از **`ConfigureHttpJsonOptions`** و در کنترلرها از **`AddControllers().AddJsonOptions(...)`** استفاده می‌شود!
- **نوع `enum` به‌جای عدد:** بدون `JsonStringEnumConverter` عدد `0, 1, 2` فرستاده می‌شود که اگر عضو جدیدی وسط Enum بگذاری، تمام کلاینت‌های قدیمی معنای اشتباهی می‌خوانند!
- **منطقهٔ زمانی در JSON:** همیشه زمان را به شکل **`DateTimeOffset` در UTC** بفرست تا فرمت ISO-8601 با `Z` یا آفست صریح باشد.""",
            '''
using System.Text.Json;
using System.Text.Json.Serialization;

var opts = new JsonSerializerOptions(JsonSerializerDefaults.Web);
opts.Converters.Add(new JsonStringEnumConverter());

var incoming = """{"title":"قطعی شبکه","priority":"High","isInternalReviewed":true}""";
var req = JsonSerializer.Deserialize<CreateTicketDto>(incoming, opts)!;

Console.WriteLine($"Bound Title={req.Title}, Priority={req.Priority}");

public enum Priority { Low, High }
public sealed record CreateTicketDto(string Title, Priority Priority);
''',
            """
Bound Title=قطعی شبکه, Priority=High
""",
            "پذیرفتن `Ticket` یا `ApplicationUser` (Entity دیتابیس) به‌عنوان پارامتر `[FromBody]` در Endpoint و یا ارسال عددِ خامِ `enum` در خروجی JSON.",
            "با یک مثال از پروژهٔ تیکتینگ توضیح بده چطور `Over-Posting` رخ می‌دهد و چطور استفاده از `CreateTicketDto` راه را می‌بندد.",
            "ارسال فیلد اضافی مثل `status: Closed` یا `assigneeId` توسط مهاجم در JSON و بسته شدن راه با تعریف فقط فیلدهای مجاز در DTO ورودی.",
            ["raj04-bopla-choice", "raj04-workshop"],
            resume_index=0,
            after_text="""وقتی لایهٔ قرارداد DTO و تنظیمات JSON دقیق و امن شد، در بخش دوم تفاوت کنترلر و Minimal API در اعتبارسنجی ورودی را بررسی می‌کنیم.""",
        ),
        session(
            "`[ApiController]` در برابر Minimal API و نبرد DataAnnotations در برابر FluentValidation",
            "تفاوت رفتار خودکار کنترلر با Minimal API در خطاهای ورودی، کاربرد [property: ...] روی record و AddValidation() در .NET 10",
            """### فرق پنهان `[ApiController]` با Minimal API در اعتبارسنجی!

یک سؤال فوق‌العاده رایج مصاحبه: «صفت `[DataAnnotations]` (مثل `[Required]` و `[StringLength]`) را روی DTO نوشته‌ایم؛ چرا در کنترلر خودش خطای `400` داد ولی در Minimal API اصلاً اجرا نشد؟!»

- در کنترلرهای دارای صفت **`[ApiController]`**، فیلتر داخلی به شکل خودکار پیش از ورود به متد، `ModelState.IsValid` را بررسی می‌کند و با خطا به‌طور خودکار `400 ValidationProblemDetails` (قالب استاندارد JSON برای خطاهای اعتبارسنجی فیلدها؛ تفصیل در فصل ۵) برمی‌گرداند.
- اما **Minimal API به‌صورت پیش‌فرض `DataAnnotations` را چک نمی‌کند!** در **`.NET 10`** باید قابلیت بومی و Source-Generated جدید **`builder.Services.AddValidation()`** را ثبت کنی یا یک `IEndpointFilter` (یا FluentValidation) بنویسی؛ وگرنه دادهٔ خراب مستقیم وارد تابع تو می‌شود!
- **تلهٔ مهم C# روی `record` و `required`:** وقتی ویژگی‌ها را داخل پرانتز رکورد (`Positional Record`) می‌نویسی، حتماً بنویس **`[property: Required]`** (نه `[Required]`) تا صفت روی Property بنشیند؛ و اگر در کلاس/رکورد معمولی بخواهی فیلدی هنگام `Deserialize` هرگز جا نیفتد، از کلیدواژهٔ **`required`** در C# 11+ (`public required string Title { get; init; }`) استفاده کن تا بدون آن حتی `System.Text.Json` خطای `400` بدهد!

### نبرد کلاسیک: `DataAnnotations` در برابر `FluentValidation` vs Domain Validation

| معیار | `DataAnnotations` | `FluentValidation` | اعتبارسنجی Domain (درون Entity/Service) |
| --- | --- | --- | --- |
| سادگی و Zero-Dependency | عالی برای چک‌های ساده (`Required`, `Range`) | نیازمند نصب پکیج و تعریف کلاس `AbstractValidator<T>` | بدون وابستگی به لایهٔ وب |
| قواعد شرطی و ترکیبی | بسیار دست‌وپاگیر (`IValidatableObject`) | فوق‌العاده تمیز (`RuleFor(x => x.End).GreaterThan(x => x.Start).When(...)`) | بهترین جا برای قواعد وضعیت فعلی |
| نیاز به دیتابیس (تکراری بودن ایمیل) | هرگز I/O سنگین یا DbContext نگذار! | ترجیحاً ساده نگه دار؛ I/O در Domain/Handler تمیزتر است | محل استاندارد چک قواعد تجاری |

### هشدار مهم: DTO Validation جای Domain Invariant را نمی‌گیرد!

قانون طلایی: اعتبارسنجی در لایهٔ API فقط بررسی می‌کند آیا «شکل ورودی» معتبر است (عنوان خالی نباشد، عدد منفی نباشد). اما بررسی اینکه «آیا تیکت قبلاً بسته شده یا بودجهٔ مشتری کافی است» بخشی از قوانین کسب‌وکار (**Domain Invariants**) است و حتی اگر فردا همان متد از یک پیام‌رسان RabbitMQ یا پس‌زمینه صدا زده شود باید اجرا گردد.""",
            """
using System.ComponentModel.DataAnnotations;

var badInput = new CreateOrderInput("A", -5);
var ctx = new ValidationContext(badInput);
var results = new List<ValidationResult>();
bool ok = Validator.TryValidateObject(badInput, ctx, results, validateAllProperties: true);

Console.WriteLine($"IsValid={ok}, ErrorCount={results.Count}");
foreach (var r in results)
    Console.WriteLine($"- {r.ErrorMessage}");

public sealed record CreateOrderInput(
    [property: Required, MinLength(3, ErrorMessage = "عنوان کوتاه است")] string Title,
    [property: Range(1, 1000, ErrorMessage = "تعداد باید مثبت باشد")] int Count);
""",
            """
IsValid=False, ErrorCount=2
- عنوان کوتاه است
- تعداد باید مثبت باشد
""",
            "قرار دادن کوئری‌های سنگین دیتابیس داخل Validation Attributeها، یا تصور اینکه Minimal API بدون تنظیم یا فیلتر، صفت‌های `[Required]` را خودکار چک می‌کند.",
            "یک سناریو بنویس که `DataAnnotations` برایش کافی نیست و `FluentValidation` یا بررسی Domain برنده است.",
            "شرط وابسته به دو فیلد (مثلاً اجباری شدن دلیل رد تیکت فقط وقتی وضعیت `Rejected` انتخاب شده) یا قانون وابسته به وضعیت قبلی دیتابیس.",
            ["raj04-validation-blank"],
            resume_index=1,
            after_text="""حالا که ورودی‌ها و قرارداد JSON با DTO ایمن شدند، وقت ساخت مکانیزم یکپارچهٔ گزارش خطاهای داخلی با استاندارد ProblemDetails در فصل ۵ است.""",
        ),
    ],
    activities=[
        choice_act(
            "raj04-bopla-choice",
            "مهار Over-Posting و نمایش خوانای Enum",
            "وقتی در Endpoint ساخت کاربر، مدل جدول `UserEntity` (شامل ویژگی `bool IsAdmin`) مستقیماً با `[FromBody]` دریافت شود، چه آسیب‌پذیری‌ای شکل می‌گیرد و کدام ابزار `System.Text.Json` برای تغییر عدد `enum` به نام خوانا استفاده می‌شود؟",
            [
                "حملهٔ BOPLA رخ می‌دهد؛ با `JsonStringEnumConverter` نمایش نام ممکن است",
                "حملهٔ CSRF رخ می‌دهد و با صفت `[JsonIgnore]` به‌شکل خودکار نام تمام Enumها متن می‌شوند",
                "سرور دچار StackOverflow شده و فقط تنظیم `ReferenceHandler.Preserve` حمله را متوقف می‌کند",
                "به خاطر `DateTimeOffset` درخواست ۴۱۵ می‌دهد و با `camelCase` تمام ویژگی‌های ادمین مخفی می‌شوند",
            ],
            [0],
            [
                "",
                "`[JsonIgnore]` فیلد را در سریالایز حذف می‌کند و ربطی به تبدیل کل Enumهای برنامه به رشته ندارد.",
                "`ReferenceHandler` مربوط به چرخهٔ ارجاع اشیاست نه امن‌سازی فیلدهای حساس ورودی.",
                "`camelCase` فقط شکل حروف نام کلید JSON را عوض می‌کند و جلو بایند شدن `isAdmin: true` را نمی‌گیرد.",
            ],
            "OWASP API3 دقیقاً همین بایند شدن غیرمجاز ویژگی‌های داخلی شیء است.",
            "استفاده از DTO اختصاصیِ فاقد فیلدهای حساس مثل `IsAdmin` راه Mass Assignment را می‌بندد و `JsonStringEnumConverter` قرارداد متنِ ایمن برای Enumها می‌سازد.",
        ),
        fill_blank_act(
            "raj04-validation-blank",
            "تبدیل مقادیر شمارشی به رشته در تنظیمات قرارداد",
            "در تنظیمات جهانی JSON مربوط به Minimal API (`ConfigureHttpJsonOptions` — دقت کن برای کنترلرها `.AddJsonOptions(...)` می‌زنیم) جای خالی را با کلاس مبدل `System.Text.Json` پر کن تا مقادیر Enum به‌صورت متنی ارسال و دریافت شوند.",
            """
builder.Services.ConfigureHttpJsonOptions(options =>
{
    options.SerializerOptions.Converters.Add(new ___());
});
""",
            "JsonStringEnumConverter",
            ["JsonStringEnumConverter"],
            "نام مبدل Enum به رشته را در جای خالی بنویس",
            "این کلاس در فضای نام `System.Text.Json.Serialization` قرار دارد.",
            "افزودن `JsonStringEnumConverter` در `ConfigureHttpJsonOptions` برای Minimal API (و متناظرش با `AddControllers().AddJsonOptions(...)` در کنترلرها) خوانایی JSON را بالا برده و وابستگی به ترتیب عددی اعضای Enum را قطع می‌کند.",
        ),
        workshop_act(
            "کارگاه چندفایلی: حذف Mass Assignment در Ticketing API و تعریف DTO + Validator",
            "در پروژهٔ تیکتینگ فعلی (`TicketEntity` دارای ستون‌های `Id`, `Title`, `Description`, `Status`, `AssignedAgentId`, `IsInternalPriority`, `CreatedUtc` و مخزن `AppDb`)، کنترلر از `TicketEntity` مستقیماً برای ساخت تیکت استفاده می‌کند و آسیب‌پذیر به Over-Posting (ارسال `AssignedAgentId` یا `IsInternalPriority`) است. دو کلاس `CreateTicketDto` (با `Title` اجباری و `Description` اختیاری `string?`) و `TicketDetailsDto` به‌همراه متد اصلاح‌شدهٔ کنترلر بنویس.",
            """
public sealed record CreateTicketDto(
    [property: System.ComponentModel.DataAnnotations.Required, System.ComponentModel.DataAnnotations.StringLength(120, MinimumLength = 3)]
    string Title,
    [property: System.ComponentModel.DataAnnotations.StringLength(2000)]
    string? Description);

public sealed record TicketDetailsDto(int Id, string Title, string Status, DateTimeOffset CreatedUtc);

[ApiController]
[Route("api/tickets")]
public sealed class TicketsController(AppDb db) : ControllerBase
{
    [HttpPost]
    public async Task<IActionResult> Create([FromBody] CreateTicketDto incoming, CancellationToken ct)
    {
        var entity = new TicketEntity
        {
            Title = incoming.Title,
            Description = incoming.Description,
            Status = "Open",
            CreatedUtc = DateTimeOffset.UtcNow
        };
        db.Tickets.Add(entity);
        await db.SaveChangesAsync(ct);
        var dto = new TicketDetailsDto(entity.Id, entity.Title, entity.Status, entity.CreatedUtc);
        return Created($"/api/tickets/{entity.Id}", dto);
    }
}
""",
            "با جدا کردن قراردادهای ورودی/خروجی از کلاس جدول دیتابیس، حتی اگر مهاجم فیلد `IsInternalPriority` را به بدنهٔ JSON اضافه کند، مدل‌بایندر اصلاً آن فیلد را در DTO نمی‌شناسد و روی Entity اثر نمی‌گذارد.",
            "فیلدهای حساس مدیریت داخلی (`Id`, `Status`, `AssignedAgentId`, `IsInternalPriority`) را هرگز در DTO ورودی ساخت تیکت قرار نده.",
            "ایجاد DTO ورودی محدود به `Title` و `Description`، DTO خروجی کنترل‌شده، و مقداردهی اولیهٔ `Status = Open` و `CreatedUtc = DateTimeOffset.UtcNow` در سرور.",
            [
                "حذف وابستگی پارامتر ورودی متد Endpoint به کلاس جدول دیتابیس (`TicketEntity`)",
                "قرار ندادن فیلدهای داخلی مانند `Status`، `Id` یا `IsInternalPriority` در DTO ساخت تیکت",
                "اعمال قوانین طول و اجباری بودن فیلدهای ورودی روی DTO",
            ],
            placeholder="کد DTOهای اصلاح‌شده و اکشن کنترلر را اینجا بنویس",
            code="// Target: Replace TicketEntity binding with safe CreateTicketDto -> TicketDetailsDto",
            files={
                "Entities/TicketEntity.cs": """
public sealed class TicketEntity
{
    public int Id { get; set; }
    public string Title { get; set; } = "";
    public string Description { get; set; } = "";
    public string Status { get; set; } = "Open";
    public int? AssignedAgentId { get; set; }
    public bool IsInternalPriority { get; set; }
    public DateTimeOffset CreatedUtc { get; set; }
}
""",
                "Controllers/UnsafeTicketsController.cs": """
[ApiController]
[Route("api/tickets")]
public sealed class UnsafeTicketsController(AppDb db) : ControllerBase
{
    [HttpPost]
    public async Task<IActionResult> Create(TicketEntity incoming, CancellationToken ct)
    {
        // VULNERABLE: Attacker sends {"title":"x","isInternalPriority":true,"assignedAgentId":1}
        db.Tickets.Add(incoming);
        await db.SaveChangesAsync(ct);
        return Created($"/api/tickets/{incoming.Id}", incoming);
    }
}
""",
            },
            act_id="raj04-workshop",
        ),
    ],
    job_ready=job_ready_meta(
        problem_solved="جداسازی کامل لایهٔ قرارداد بیرونی API از جدول‌های داخلی دیتابیس و مهار آسیب‌پذیری‌های Mass Assignment، چرخهٔ ارجاع و اعتبارسنجی ورودی.",
        when_not_to_use="برای یک اسکریپت یا ابزار خیلی کوچک یک‌فایلی داخلی که فیلد حساسی ندارد، شاید تعریف سه لایه مبدل افراط باشد؛ اما به محض ورود دیتابیس، DTO ضروری است.",
        prerequisites_note="مبنای قرارداد کد وضعیت ۴۰۰/۴۲۲ از `RAJ03` را به مدل C# منتقل می‌کند.",
        review_deep_summary="Entity متعلق به دیتابیس است و DTO متعلق به قرارداد HTTP؛ با جدا کردن آن‌ها حملهٔ OWASP API3 (BOPLA / Over-Posting) و نشت فیلدهای حساس متوقف می‌شود. Minimal API تا پیش از `AddValidation()` یا `IEndpointFilter` خودکار `DataAnnotations` را اجرا نمی‌کند، و قوانین تجاری همیشه باید درون Domain هم حفظ شوند.",
        red_flags=[
            "ارسال مستقیم Entityهای EF Core در پاسخ یا گرفتن آن‌ها در `[FromBody]` به بهانهٔ کم شدن کد",
            "نشناختن رفتار `camelCase` و ارسال عدد به جای نام خوانای `enum` در JSON",
            "فرض کردن اینکه Minimal API خودکار صفت `[Required]` را بدون فیلتر یا سرویس چک می‌کند",
        ],
        project_checklist=[
            "تمام کنترلرها یا Endpointهای **Ticketing API** را بازبینی کن تا هیچ `TicketEntity` مستقیم وارد `[FromBody]` یا خروجی `Ok(...)` نشود و `JsonStringEnumConverter` ثبت گردد.",
            "مکانیزم اعتبارسنجی را (با `[ApiController]` یا `IEndpointFilter` / `AddValidation()` در Minimal API) متصل و خطای `400` روی ورودی نامعتبر را تست کن.",
        ],
        interview=interview_challenge(
            "ممیزی امنیتی Mass Assignment و خطای چرخه ارجاع Entity در خروجی",
            "در کد تازه مرج‌شده می‌بینی با وجود ارسال `TicketEntity` به کلاینت هم خطای `JsonException: possible object cycle` رخ می‌دهد و هم کاربر عادی توانسته فیلد `IsVipEscalated = true` را حین ثبت تیکت تنظیم کند! چرا فقط اضافه کردن `ReferenceHandler.IgnoreCycles` راه‌حل اشتباهی است؟",
            """
// Current vulnerable handler:
app.MapPost("/api/tickets", async (TicketEntity entity, AppDb db) => {
    db.Tickets.Add(entity);
    await db.SaveChangesAsync();
    return TypedResults.Created($"/api/tickets/{entity.Id}", entity);
});
""",
            [
                "اگر از `Minimal API` استفاده کنیم و روی یک `record` صفت `[Required]` بگذاریم، آیا به‌صورت پیش‌فرض بدون هیچ تنظیم اضافه‌ای جلوی ارسال متن خالی را می‌گیرد؟",
            ],
            "`ReferenceHandler.IgnoreCycles` تنها علامت خطای سریالایزر را برای چرخهٔ بین `Ticket` و `Comments` مخفی می‌کند اما دو مشکل اصلی را حل نمی‌کند: ۱) همچنان فیلدهای حساس داخلی Entity (مانند یادداشت‌های داخلی کارشناسان) به بیرون نشت می‌کند و ساختار جدول به کلاینت قفل می‌شود؛ ۲) جلوی آسیب‌پذیری **Over-Posting (OWASP API3 BOPLA)** را نمی‌گیرد که کاربر خودش `IsVipEscalated = true` بفرستد. راه‌حل استاندارد تعریف `CreateTicketRequest` محدود به فیلدهای مجاز کاربر و `TicketDetailsResponse` تخت برای خروجی است. همچنین در Minimal API بر خلاف `[ApiController]`, صفت‌های `DataAnnotations` به‌طور خودکار در نسخهٔ استاندارد اجرا نمی‌شوند مگر با اضافه کردن `AddValidation()` (دات‌نت ۱۰+) یا یک `IEndpointFilter` / `FluentValidation` صریح.",
            [
                rubric_item("تشخیص آسیب‌پذیری Over-Posting / BOPLA در گرفتن Entity روی `[FromBody]`", 35, "توجیه اینکه با تنظیم کلاینت یا Ignore در فرم فرانت‌اند مشکل امنیتی حل می‌شود"),
                rubric_item("نقد استفاده از IgnoreCycles به‌جای طراحی DTO تخت و ایزوله برای خروجی", 35, "پیشنهاد IgnoreCycles یا Preserve به‌عنوان راه‌حل قطعی به‌جای DTO"),
                rubric_item("دانستن تفاوت Minimal API و `[ApiController]` در اجرای خودکار `DataAnnotations`", 30, "ادعای اینکه `[Required]` در Minimal API هم مثل کنترلر خودکار ۴۰۰ می‌دهد"),
            ],
        ),
    ),
)
RAJ04_FIX_NOTE = None  # clean placeholder free

RAJ05 = ra_unit(
    5,
    1,
    "مدیریت خطای سراسری (IExceptionHandler) و استاندارد ProblemDetails (RFC 9457)",
    "الگوی IExceptionHandler در .NET 8/9/10 و زنجیرهٔ چندین Handler؛ استاندارد RFC 9457 application/problem+json؛ افزودن traceId و پنهان کردن Stack Trace (فهرست خط و ترتیب فراخوانی متدهای خطا) در Production؛ Exception در برابر الگوی Result",
    "تبدیل تمام پاسخ‌های خطا و استثناهای غیرمنتظره در کل API به یک قرارداد واحد، ایمن و قابل‌ردیابی (RFC 9457)",
    "در APIهای غیرحرفه‌ای، هر Endpoint یک فرمت JSON متفاوت برای خطا برمی‌گرداند یا در سرور واقعی Stack Trace (ردپای دقیق خط و متدها) و نام کلاس‌های داخلی را لو می‌دهد. در این فصل معماری استاندارد خطای .NET 10 را یاد می‌گیری.",
    prerequisites=["RAJ04"],
    example="""
using System.Text.Encodings.Web;
using System.Text.Json;
using Microsoft.AspNetCore.Mvc;

var problem = new ProblemDetails
{
    Type = "https://api.ticketing.local/errors/ticket-closed",
    Title = "امکان افزودن کامنت روی تیکت بسته‌شده وجود ندارد",
    Status = 409,
    Detail = "تیکت شماره ۴۲ پیش‌تر در تاریخ ۱۴۰۵/۰۹/۰۱ بسته شده است.",
    Instance = "/api/tickets/42/comments"
};
problem.Extensions["traceId"] = "00-4bf92f3577b34da6a3ce929d0e0e4736-00f067aa0ba902b7-01";
problem.Extensions["errorCode"] = "TICKET_ALREADY_CLOSED";

Console.WriteLine(JsonSerializer.Serialize(problem, new JsonSerializerOptions(JsonSerializerDefaults.Web) { WriteIndented = true, Encoder = JavaScriptEncoder.UnsafeRelaxedJsonEscaping }));
""",
    example_output="""
{
  "type": "https://api.ticketing.local/errors/ticket-closed",
  "title": "امکان افزودن کامنت روی تیکت بسته‌شده وجود ندارد",
  "status": 409,
  "detail": "تیکت شماره ۴۲ پیش‌تر در تاریخ ۱۴۰۵/۰۹/۰۱ بسته شده است.",
  "instance": "/api/tickets/42/comments",
  "traceId": "00-4bf92f3577b34da6a3ce929d0e0e4736-00f067aa0ba902b7-01",
  "errorCode": "TICKET_ALREADY_CLOSED"
}
""",
    sessions=[
        session(
            "زنجیرهٔ `IExceptionHandler` و قرارداد واحد `ProblemDetails` (RFC 9457)",
            "حذف try/catchهای تکراری در اکشن‌ها و تولید یکنواخت application/problem+json با AddProblemDetails و IExceptionHandler",
            """### ProblemDetails چیست؟ (شناسنامهٔ استاندارد خطای HTTP)

**RFC 9457** (نسخهٔ جدیدتر RFC 7807) یک فرمت JSON استاندارد با نوع رسانهٔ **`application/problem+json`** برای گزارش همهٔ خطاهای API تعریف می‌کند تا کلاینت موبایل یا وب یک مفسر واحد داشته باشد:

- **`type`:** آدرس یکتای مستندسازی یا شناسهٔ نوع خطا
- **`title`:** خلاصهٔ کوتاه و قابل‌فهم از دستهٔ خطا (تغییرناپذیر بین نمونه‌ها)
- **`status`:** کد وضعیت HTTP متناظر (مثل `404` یا `409`)
- **`detail`:** توضیح مشخصِ همین اتفاق فعلی
- **`traceId` (افزودنی مهم):** کد ردیابی درخواست (`Activity.Current?.Id` — شناسهٔ استاندارد ردیابی توزیع‌شده W3C در دات‌نت — یا `HttpContext.TraceIdentifier`) تا کاربر کد پیگیری را گزارش دهد و مهندس سریع لاگ دقیق را در سرور پیدا کند.

### معماری `IExceptionHandler` در .NET 8/9/10

به‌جای نوشتن Middleware دستی پیچیده برای گرفتن استثناها یا پر کردن اکشن‌ها از بلوک `try/catch`، در `.NET` مدرن رابط **`IExceptionHandler`** معرفی شده است:

```csharp
builder.Services.AddProblemDetails(options =>
{
    options.CustomizeProblemDetails = ctx =>
    {
        ctx.ProblemDetails.Extensions["traceId"] = ctx.HttpContext.TraceIdentifier;
    };
});
builder.Services.AddExceptionHandler<DomainExceptionHandler>();   // ۱: بررسی اول (تضاد، موجود نبودن...)
builder.Services.AddExceptionHandler<FallbackExceptionHandler>(); // ۲: خطای ۵۰۰ عمومی برای هر مورد دیگر
```

```output
// خروجی ساختار: چیدمان به ترتیب ثبت در DI است؛ اولین Handler که true برگرداند زنجیره را متوقف می‌کند
```

اگر **`app.UseExceptionHandler()`** را بدون پارامتر صدا بزنی، خودکار این زنجیره را اجرا و پاسخ را به‌شکل `ProblemDetails` تولید می‌کند! علاوه بر این، فراخوانی `app.UseStatusCodePages()` باعث می‌شود حتی پاسخ‌های خالی `404` و `405` (که استثنا پرتاب نکرده‌اند) نیز به فرمت واحد `ProblemDetails` دربیایند.

- **سه نکتهٔ حرفه‌ای در نوشتن `IExceptionHandler`:** ۱) امضای متد یک **`ValueTask<bool>`** (ساختار سبک شبیه `Task<bool>` که در اجرای هم‌زمان بدون `await` هیچ حافظهٔ Heap (مخزن اصلی اشیای برنامه) نمی‌سازد) است. ۲) کلاس‌های `IExceptionHandler` به‌صورت **`Singleton`** در DI ثبت می‌شوند؛ پس هرگز `AppDbContext` (`Scoped` — فصل ۶ و ۸) را مستقیم در سازنده نگیر و برای اعمال `CustomizeProblemDetails` از **`IProblemDetailsService.TryWriteAsync`** بهره ببر. ۳) اگر **`httpContext.Response.HasStarted`** درست بود، دیگر نمی‌توان وضعیت را عوض کرد.""",
            """
using Microsoft.AspNetCore.Diagnostics;
using Microsoft.AspNetCore.Http;

IExceptionHandler handler = new SimpleNotFoundHandler();
var ctx = new DefaultHttpContext { Response = { Body = new MemoryStream() } };
bool handledDomain = await handler.TryHandleAsync(ctx, new KeyNotFoundException("تیکت پیدا نشد"), CancellationToken.None);
bool handledUnknown = await handler.TryHandleAsync(new DefaultHttpContext(), new NullReferenceException(), CancellationToken.None);

Console.WriteLine($"KeyNotFound handled={handledDomain} (Status={ctx.Response.StatusCode})");
Console.WriteLine($"NullRef handled={handledUnknown} (Pass to next handler)");

sealed class SimpleNotFoundHandler : IExceptionHandler
{
    public ValueTask<bool> TryHandleAsync(HttpContext httpContext, Exception ex, CancellationToken ct)
    {
        if (ex is not KeyNotFoundException) return ValueTask.FromResult(false);
        httpContext.Response.StatusCode = StatusCodes.Status404NotFound;
        return ValueTask.FromResult(true);
    }
}
""",
            """
KeyNotFound handled=True (Status=404)
NullRef handled=False (Pass to next handler)
""",
            "فراموش کردن ثبت `builder.Services.AddProblemDetails()` هنگام فراخوانی `app.UseExceptionHandler()`، یا افشای `ex.Message` و `ex.StackTrace` واقعی دیتابیس در محیط Production.",
            "بگو اگر دوتا `IExceptionHandler` ثبت کرده باشیم، چه زمانی دومی اجرا می‌شود و کاربردش چیست.",
            "اجرای دومین Handler فقط وقتی اولی مقدار `false` برگرداند (مثلاً اولی خطاهای Domain و دومی fallback عمومی ۵۰۰ را می‌گیرد).",
            ["raj05-problem-choice"],
            resume_index=0,
            after_text="""حالا یک سؤال عمیق‌تر در مصاحبه‌های سطح بالا مطرح می‌شود: اصلاً خطاهای عادی کسب‌وکار باید Exception پرتاب کنند یا الگوی Result برگردانند؟""",
        ),
        session(
            "امنیت اطلاعات خطا در Production و مقایسهٔ Exception در برابر الگوی Result",
            "بستن مسیر نشت اطلاعات فنی (Exception Message / StackTrace)، و معیارهای انتخاب Result<T> در برابر پرتاب استثنا برای خطاهای تجاری",
            """### قاعدهٔ آهنین امنیت: در Production جزئیات داخلی را پنهان کن!

در محیط توسعه (`IsDevelopment()`) داشتن `DeveloperExceptionPage` با **Stack Trace (فهرست خط و نام متدهای فراخوانی‌شده تا لحظهٔ خطا)** عالی است؛ اما در **Production** نمایش `ex.Message` خطای SQL یا نام جداول به مهاجم کمک می‌کند ساختار دیتابیس تو را شناسایی کند.

برای استثنای کنترل‌نشدهٔ `500` در سرور، همیشه یک پیام کلیِ امن (`یک خطای داخلی رخ داد`) همراه **`traceId`** به کلاینت بده و متن واقعی کامل استثنا (`ex`) را فقط در سامانهٔ لاگ سرور بنویس.

### دو راه مدیریت خطاهای مورد انتظار کسب‌وکار: `Exception` vs الگوی `Result<T>`

وقتی کاربری می‌خواهد روی تیکت بسته‌شده کامنت بگذارد، این یک «باگ برنامه‌نویسی یا خرابی دیتابیس» نیست؛ یک نتیجهٔ مورد انتظار منطق تجاری است. این دو رویکرد را بشناس:

1. **استثنای اختصاصی + `IExceptionHandler`:** مثلاً `throw new DomainConflictException(...)` که کد متد را سرراست می‌گذارد اما ساخت Exception هزینهٔ گردآوری Stack Trace دارد و امضای متد از احتمال وقوع خطا خبر نمی‌دهد.
2. **الگوی `Result<T>`:** متد سرویس به جای پرتاب استثنا، یک شیء نتیجه برمی‌گرداند که یا موفق (`Value`) است و یا خطای تایپ‌شده (`Error` شامل کد مثل `NotFound` / `Conflict`) دارد، و در لایهٔ Endpoint با متدی ساده به `TypedResults` یا `ProblemDetails` نگاشت می‌شود.

- **توصیهٔ حرفه‌ای در .NET:** از Exception برای **خرابی‌های غیرمنتظره و نقض قرارداد (مثل قطعی شبکه/DB)** استفاده کن و برای خطاهای رایجِ جریان کنترل (مثل تیکت بسته یا کمبود موجودی) تا جای ممکن الگوی سبک و صریح `Result` را به کار ببر.""",
            """
var okRes = ApiResult<int>.Success(42);
var failRes = ApiResult<int>.Failure(409, "CONFLICT", "تیکت قبلاً بسته شده است.");

Console.WriteLine(ToHttpCode(okRes));
Console.WriteLine(ToHttpCode(failRes));

static string ToHttpCode<T>(ApiResult<T> r) =>
    r.IsSuccess ? $"HTTP 200 Data={r.Value}" : $"HTTP {r.Status} Problem({r.Code}): {r.Detail}";

public sealed record ApiResult<T>(bool IsSuccess, T? Value, int Status, string? Code, string? Detail)
{
    public static ApiResult<T> Success(T v) => new(true, v, 200, null, null);
    public static ApiResult<T> Failure(int s, string c, string d) => new(false, default, s, c, d);
}
""",
            """
HTTP 200 Data=42
HTTP 409 Problem(CONFLICT): تیکت قبلاً بسته شده است.
""",
            "برگرداندن مستقیم `ex.ToString()` در خروجی خطای API واقعی، یا پرتاب و گرفتن `Exception` درون یک حلقه یا برای خطای عادی مثل «پیدا نشدن رکورد در جست‌وجو».",
            "اگر شخصی کد `problem.Detail = ex.Message;` را درون `GlobalExceptionHandler` بنویسد، چرا در محیط Production برای خطاهای غیرمنتظرهٔ `500` یک حفرهٔ امنیتی جدی محسوب می‌شود؟",
            "احتمال لو رفتن نام ستون‌های دیتابیس، رشتهٔ اتصال، نام کتابخانه‌ها یا مسیر فایل‌های سرور در پیام خطای SQL/Runtime.",
            ["raj05-handler-bug", "raj05-rfc-blank"],
            resume_index=1,
            after_text="""تبریک! فاز ۱ (مبانی REST، متدها، وضعیت‌ها، DTO و مدیریت خطا) کامل شد. در فاز ۲ وارد قلب اجرایی ASP.NET Core یعنی پایپ‌لاین Middlewareها، Routing و لایهٔ داده می‌شویم.""",
        ),
    ],
    activities=[
        choice_act(
            "raj05-problem-choice",
            "آشنایی با ردیابی و استاندارد پاسخ خطا",
            "کاربری گزارش می‌دهد ساعت ۵ عصر هنگام ثبت تیکت خطا گرفته و فقط متن `خطای داخلی رخ داد` را دیده است. بدون لو دادن Stack Trace، کدام ویژگی در `ProblemDetails` به تیم پشتیبانی کمک می‌کند دقیقاً همان لاگ را از سرور بیابد؟",
            [
                "ارسال کد هش رمزنگاری‌شدهٔ دیتابیس داخل فیلد `type`",
                "برگرداندن عنوان کلاس داخلی استثنا مثل `SqlException` درون فیلد `title`",
                "تغییر کد وضعیت خروجی از `500` به `200 OK` با پیغام راهنما",
                "افزودن `traceId` یکتای درخواست داخل `Extensions` و ثبت آن در لاگ سرور",
            ],
            [3],
            [
                "فیلد `type` نشانی یا شناسهٔ نوع خطاست نه شناسهٔ هر رخداد فردی.",
                "نام کلاس استثنای سرور (`SqlException`) اطلاعات ساختار داخلی سیستم را به مهاجم می‌دهد.",
                "`200 OK` با پیام خطا یک ضدالگوی جدی در طراحی REST است.",
                "",
            ],
            "هر درخواست وب یک شناسهٔ ردیابی واحد دارد که باید هم به کلاینت (بدون پیام حساس) و هم در لاگ ثبت شود.",
            "ارسال `traceId` (تولیدشده از `Activity.Current?.Id ?? HttpContext.TraceIdentifier`) هم امنیت را حفظ می‌کند و هم جست‌وجوی لاگ متناظر را آنی می‌سازد.",
        ),
        bug_line_act(
            "raj05-handler-bug",
            "پیدا کردن نشت اطلاعات داخلی یا مسدودسازی زنجیره خطا",
            "کدام خط باعث می‌شود در استثناهای نامرتبط، این Handler زنجیره را متوقف کند و Handler بعدی اجرا نشود؟",
            """
public ValueTask<bool> TryHandleAsync(HttpContext ctx, Exception ex, CancellationToken ct)
{
    if (ex is not DomainConflictException)
        return ValueTask.FromResult(true);
    ctx.Response.StatusCode = 409;
    return ValueTask.FromResult(true);
}
""",
            4,
            "مقدار برگشتیِ true به پایپ‌لاین می‌گوید این خطا را «من مدیریت کردم و کار را متوقف کن»، حتی وقتی کد وضعیتی تنظیم نکرده‌ای!",
            "وقتی استثنا به این Handler ربطی ندارد باید `ValueTask.FromResult(false)` برگردانی تا به Handler بعدی (`FallbackExceptionHandler`) سپرده شود؛ برگرداندن `true` بدون نوشتن پاسخ باعث سکوتِ پاسخ `200` یا خالی می‌شود!",
            "return ValueTask.FromResult(false);",
        ),
        fill_blank_act(
            "raj05-rfc-blank",
            "ثبت سرویس استاندارد پرابلم‌دیتیلز و تبدیل صفحات کد وضعیت",
            "جای خالی را با متد ثبت‌کنندهٔ سرویس `ProblemDetails` در برنامه پر کن تا میان‌افزار خطا و صفحات کد وضعیت خودکار فرمت RFC 9457 تولید کنند.",
            """
var builder = WebApplication.CreateBuilder(args);
builder.Services.___();
builder.Services.AddExceptionHandler<GlobalExceptionHandler>();
""",
            "AddProblemDetails",
            ["AddProblemDetails"],
            "نام متد ثبت سرویس استاندارد ProblemDetails را بنویس",
            "همنام با استاندارد ساختار پاسخ خطای ASP.NET Core روی `IServiceCollection` است.",
            "`builder.Services.AddProblemDetails()` سرویس `IProblemDetailsService` را رجیستر می‌کند تا `UseExceptionHandler()` و `UseStatusCodePages()` خودکار فرمت RFC 9457 برگردانند.",
        ),
    ],
    job_ready=job_ready_meta(
        problem_solved="پاسخ‌دهی یکنواخت، ایمن، استاندارد (RFC 9457) و قابل پیگیری برای تمامی خطاها و استثناها بدون نیاز به نوشتن `try/catch` در ده‌ها کنترلر.",
        when_not_to_use="برای یک اسکریپت کنسولی داخلی که مخاطب HTTP ندارد نیازی به `ProblemDetails` نیست.",
        prerequisites_note="بر پایهٔ کدهای وضعیت HTTP (`RAJ03`) و قوانین اعتبارسنجی (`RAJ04`) طراحی شده است.",
        review_deep_summary="از `AddProblemDetails()` همراه `IExceptionHandler` در .NET 8/9/10 برای زنجیرهٔ گرفتن استثناها استفاده کن (`false` یعنی بسپار به بعدی). فرمت `application/problem+json` شامل `type`، `title`، `status`، `detail` و `traceId` است. هرگز در Production `StackTrace` یا جزئیات داخلی SQL را برنگردان و خطاهای قابل‌پیش‌بینی دامنه را ترجیحاً با الگوی `Result` مدل کن.",
        red_flags=[
            "پراکندن `try/catch` درون تک‌تک اکشن‌ها و داشتن ۵ شکل JSON خطای متفاوت",
            "نمایش `ex.Message` یا `ex.StackTrace` به کلاینت بیرونی در محیط Production",
            "اشتباه برگرداندن `true` در `IExceptionHandler` برای استثنایی که این Handler قرار نبوده مدیریت کند",
        ],
        project_checklist=[
            "در **Ticketing API** سرویس `AddProblemDetails()` را با افزودن `traceId` پیکربندی کن و یک `DomainExceptionHandler` به‌علاوهٔ `GlobalExceptionHandler` ثبت کن.",
            "مطمئن شو در محیط غیرتوسعه (`!app.Environment.IsDevelopment()`) پاسخ خطای ۵۰۰ هیچ پیغام داخلی استثنا یا Stack Trace را لو نمی‌دهد.",
        ],
        interview=interview_challenge(
            "معماری زنجیرهٔ `IExceptionHandler`، `traceId` و تفاوت `Result<T>` با پرتاب استثنا",
            "در کد فعلی شرکت، هر کنترلر خودش با `try/catch` خطا را می‌گیرد و اگر دیتابیس قطع شود متن `ex.ToString()` مستقیم به کاربر می‌رود! می‌خواهی این وضعیت را در `.NET 10` مدرن‌سازی کنی. چرا `IExceptionHandler` را به نوشتن مستقیم `app.Use(async (ctx, next) => try ... catch)` ترجیح می‌دهی و تکلیف خطاهای عادی کسب‌وکار مثل «تیکت بسته است» چیست؟",
            """
// هدف جایگزینی try/catch پراکنده و جلوگیری از نشت StackTrace:
app.UseExceptionHandler();
app.UseStatusCodePages();
""",
            [
                "اگر یک استثنا بعد از شروع شدن ارسال بدنهٔ پاسخ (`ctx.Response.HasStarted == true`) رخ بدهد، `IExceptionHandler` چه محدودیتی دارد؟",
            ],
            "`IExceptionHandler` از `.NET 8` به شکل استاندارد با `AddProblemDetails()` یکپارچه است؛ دست‌اندرکاران می‌توانند چند Handler تخصصی به ترتیب ثبت کنند (مثلاً Handler دامنه اول `true` برمی‌گرداند و Handler عمومی ۵۰۰ آخر زنجیره خطای ایمن می‌دهد)، بدون اینکه مجبور باشی در هر اکشن `try/catch` بنویسی. در همهٔ خروجی‌های `application/problem+json` باید `traceId` قرار گیرد و در Production جزئیات `ex.Message` و `StackTrace` فقط لاگ شوند. برای خطاهای قابل‌پیش‌بینی مثل بسته بودن تیکت، بهتر است به‌جای پرتاب Exception (هزینهٔ Stack Unwinding یعنی برگشتن مرحله‌به‌مرحله از متدها روی پشته و نامرئی بودن در امضای متد)، الگوی `Result<T>` برگردانیم و استثنا را برای خرابی‌های غیرمنتظره بگذاریم. اگر `ctx.Response.HasStarted` برابر `true` باشد دیگر هدرها و کد وضعیت `500` نمی‌توانند به کلاینت فرستاده شوند و تنها لاگ و قطع تمیز یا تکمیل استریم ممکن است.",
            [
                rubric_item("طراحی زنجیره IExceptionHandler + AddProblemDetails (RFC 9457) + traceId و بستن نشت StackTrace", 40, "برگرداندن کامل ex.Message یا StackTrace در حالت Production"),
                rubric_item("تحلیل فنی انتخاب Result<T> برای خطاهای تجاری در برابر Exception برای خطای غیرمنتظره", 30, "توصیه به throw کردن Exception برای تمام وضعیت‌های عادی اعتبارسنجی"),
                rubric_item("تشخیص محدودیت `Response.HasStarted == true` هنگام تلاش برای تغییر Status Code یا ProblemDetails", 30, "بی‌توجهی به ارسال هدرهای قبلی در پاسخ‌های استریم/شروع‌شده"),
            ],
        ),
    ),
)

MODULES_P0_P1 = [RAJ00, RAJ01, RAJ02, RAJ03, RAJ04, RAJ05]
