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


RAJ06 = ra_unit(
    6,
    2,
    "پایپ‌لاین درخواست (Request Pipeline)، Middleware و ترتیب طلایی اجرا",
    "ساختار تودرتوی RequestDelegate؛ Use در برابر Run و Map؛ Short-Circuiting و خطای Response.HasStarted؛ ترتیب استاندارد Middlewareها (ExceptionHandler تا Authorization)؛ IMiddleware در برابر Middleware قراردادی (Singleton)",
    "طراحی پایپ‌لاین بی‌نقص بدون باگ‌های پنهان احراز هویت و CORS، و انتخاب درست میان IMiddleware و Middleware قراردادی",
    "جابه جا کردن فقط دو خط `UseAuthorization` و `UseAuthentication` یا گذاشتن `UseCors` بعد از احراز هویت باعث خطاهای مرگبار در Production می‌شود. این فصل پایپ‌لاین ASP.NET Core را در سه بخش شفاف می‌کند.",
    prerequisites=["RAJ05"],
    example="""
using Microsoft.AspNetCore.Http;

var log = new List<string>();
RequestDelegate pipeline = BuildPipeline(log);

await pipeline(CreateCtx("/api/tickets"));
Console.WriteLine("--- Short-circuit request ---");
log.Clear();
await pipeline(CreateCtx("/health"));

static DefaultHttpContext CreateCtx(string path)
{
    var c = new DefaultHttpContext();
    c.Request.Path = path;
    return c;
}

static RequestDelegate BuildPipeline(List<string> log)
{
    RequestDelegate endpoint = ctx => { log.Add("3.Endpoint"); return Task.CompletedTask; };
    RequestDelegate shortCircuit = async ctx =>
    {
        if (ctx.Request.Path == "/health") { ctx.Response.StatusCode = 200; Console.WriteLine("Short-circuit /health -> 200"); return; }
        log.Add("2.Auth-Check");
        await endpoint(ctx);
    };
    return async ctx =>
    {
        log.Add("1.Timing-In");
        await shortCircuit(ctx);
        log.Add("4.Timing-Out");
        Console.WriteLine(string.Join(" -> ", log));
    };
}
""",
    example_output="""
1.Timing-In -> 2.Auth-Check -> 3.Endpoint -> 4.Timing-Out
--- Short-circuit request ---
Short-circuit /health -> 200
1.Timing-In -> 4.Timing-Out
""",
    sessions=[
        session(
            "معماری تودرتوی Middleware: `Use`، `Run`، `Map` و Short-Circuiting",
            "درک مسیر رفت و برگشت هر Middleware روی RequestDelegate و جلوگیری از خطای Response.HasStarted",
            """### Middleware چیست؟ (فیلترهای هم‌مرکزِ مسیر درخواست)

**Middleware (میان‌افزار)** قطعه کدی است که مثل یک گیت یا پوستهٔ پیاز دورِ Endpoint تو می‌نشیند. هر Middleware در واقع یک تابع (`RequestDelegate`) است که `HttpContext` را می‌گیرد، می‌تواند قبل از فرستادن به لایهٔ بعدی کاری انجام دهد، **`await next(context)`** را صدا بزند و بعد از برگشتِ پاسخ هم در مسیر برگشت اجرا شود!

### چهار روش ساخت و انشعاب Middleware در `Program.cs`

- **`app.Use(...)`:** کارش را انجام می‌دهد و **`await next()`** را صدا می‌زند تا زنجیره ادامه یابد.
- **`app.Run(...)`:** پایانی (Terminal) است؛ `next` ندارد و همیشه زنجیره را تمام می‌کند. هر چیزی بعد از `app.Run` بنویسی اصلاً اجرا نمی‌شود!
- **`app.Map("/admin", ...)`:** پایپ‌لاین را بر اساس پیشوند مسیر جدا می‌کند و به شاخهٔ اصلی برنمی‌گردد؛ اگر فقط می‌خواهی برای مسیر خاصی یک Middleware اجرا شود و بعد به بقیهٔ پایپ‌لاین برگردد، از **`app.UseWhen(ctx => ctx.Request.Path.StartsWithSegments("/api"), branch => ...)`** استفاده کن.

### Short-Circuiting، قانون `Response.HasStarted` و `Response.OnStarting`

وقتی یک Middleware تشخیص داد درخواست نباید به کنترلر برسد (مثلاً Rate Limit رد شد یا کش پاسخ آماده داشت)، بدون صدا زدن `next()` کد وضعیت و بدنه را می‌نویسد و برمی‌گردد؛ به این کار **Short-Circuiting (اتصال کوتاه)** می‌گوییم.

**دام بسیار مهم مصاحبه:** اگر Middleware بعدی شروع به نوشتن بدنهٔ پاسخ کرده باشد (`context.Response.HasStarted == true`) و بعد برگردی بخواهی سربرگی اضافه کنی، با خطای `InvalidOperationException` روبه‌رو می‌شوی! برای ثبت سربرگ بر پایهٔ نتیجه (مثلاً زمان پردازش) پیش از ارسال اولین بایت، پیش از `await next()` از `Response.OnStarting` استفاده کن:

```csharp
app.Use(async (ctx, next) =>
{
    var sw = System.Diagnostics.Stopwatch.StartNew();
    ctx.Response.OnStarting(() =>
    {
        ctx.Response.Headers["X-Elapsed-Ms"] = sw.ElapsedMilliseconds.ToString();
        return Task.CompletedTask;
    });
    await next(ctx);
});
```

```output
// خروجی ساختار: callback مربوط به OnStarting درست پیش از نوشتن اولین بایت هدر روی سوکت اجرا می‌شود
```""",
            """
using Microsoft.AspNetCore.Http;

var trace = new List<string>();
RequestDelegate leaf = ctx => { trace.Add("Endpoint"); ctx.Response.StatusCode = 200; return Task.CompletedTask; };
RequestDelegate guard = async ctx =>
{
    if (!ctx.Request.Headers.ContainsKey("X-Api-Key"))
    {
        trace.Add("Guard-ShortCircuit-401");
        ctx.Response.StatusCode = 401;
        return; // بدون فراخوانی leaf
    }
    await leaf(ctx);
};

var unauthorized = new DefaultHttpContext();
await guard(unauthorized);
Console.WriteLine($"No key: Status={unauthorized.Response.StatusCode}, Trace=[{string.Join(", ", trace)}]");
""",
            """
No key: Status=401, Trace=[Guard-ShortCircuit-401]
""",
            "فراخوانی `await next(ctx)` بعد از نوشتنِ پاسخ در بدنه، یا تلاش برای افزودن سربرگ پس از شروع استریم پاسخ (`Response.HasStarted == true`).",
            "توضیح بده چرا اگر Middleware لاگ‌گیریِ پاسخ بخواهد بعد از `await next()` سربرگ `X-Elapsed-Ms` را به `Response.Headers` اضافه کند، گاهی خطا می‌دهد و راه‌حل چیست.",
            "ارسال هدرها در زمان نوشتن بدنه توسط Endpoint و نیاز به استفاده از `ctx.Response.OnStarting(...)` پیش از شروع پاسخ.",
            ["raj06-hasstarted-choice"],
            resume_index=0,
            after_text="""حالا که ریشهٔ تودرتو بودن Middlewareها روشن شد، وقت آن است ترتیب استاندارد و بدون خطای آن‌ها را در `Program.cs` حفظ کنی.""",
        ),
        session(
            "ترتیب طلایی Middlewareها در ASP.NET Core و باگ‌های واقعی جابه‌جایی",
            "تسلط کامل بر جایگاه دقیق ExceptionHandler، ForwardedHeaders، Routing، CORS، RateLimiter، Authentication و Authorization",
            """### راهنمای سریع ۳ اصطلاح قبل از چیدمان

- **CORS:** اجازهٔ امنیتیِ سرور به مرورگر برای ارسال درخواست از یک دامنهٔ وب متفاوت (مثل فرانت‌اند React).
- **Preflight `OPTIONS`:** پیش از درخواست‌های غیرساده، مرورگر اول یک پیام آزمایشی `OPTIONS` **بدون هیچ توکن و کوکی** می‌فرستد تا اجازه بگیرد.
- **DI Container:** ظرف تزریق وابستگی در ASP.NET Core که طول عمر سرویس‌ها را مدیریت می‌کند (فصل ۸ مفصل می‌خوانیم).

### چرا ترتیب خط‌به‌خطِ `Program.cs` مرگ و زندگی امنیت است؟

درخواست از بالا به پایین از Middlewareها عبور می‌کند و پاسخ از پایین به بالا برمی‌گردد؛ بنابراین هر جابه‌جایی اشتباه یک باگ خاموش می‌سازد.

### ترتیب مرجع برای پروژه‌های Production (.NET 8/9/10)

```text
1. UseExceptionHandler()      <-- بالاترین لایه تا خطاهای تمام لایه‌های بعدی را بگیرد
2. UseForwardedHeaders()      <-- پیش از HTTPS/RateLimit تا IP و پروتکل واقعی کلاینت خوانده شود
3. UseHttpsRedirection()
4. UseRouting()               <-- پیدا کردن Endpoint مقصد (در Minimal API اگر پیش از Auth/CORS فیلتر می‌خواهی صریح بگذار)
5. UseCors()                  <-- باید بعد از UseRouting و پیش از RateLimiter/Auth باشد!
6. UseRateLimiter()           <-- رد ترافیک اضافی پیش از ورود سنگین به کنترلر (بعد از Auth اگر بر اساس UserId محدود شود)
7. UseAuthentication()        <-- خواندن توکن و ساخت HttpContext.User (هویت کاربر)
8. UseAuthorization()         <-- بررسی دسترسی کاربر احراز هویت شده
9. UseOutputCache()           <-- بعد از CORS و Auth تا پاسخ خصوصی اشتباهاً کش نشود
10. MapControllers / MapGet
```

### سه باگ مشهور که در مصاحبه از تو می‌پرسند

- **گذاشتن `UseAuthorization` قبل از `UseAuthentication`:** `HttpContext.User` هنوز ناشناس است؛ حتی با توکن سالم کاربر همیشه `401` می‌گیرد!
- **گذاشتن `UseCors` بعد از `UseAuthentication` یا `UseAuthorization`:** درخواست مرورگر (`OPTIONS Preflight`) هیچ توکنی ندارد؛ `UseAuthentication` کاربر را ناشناس می‌گذارد و سپس **`UseAuthorization` آن را با `401` رد می‌کند** و اصلاً به `UseCors` نمی‌رسد تا هدرهای مجاز را برگرداند!
- **گذاشتن `UseExceptionHandler` بعد از `UseRouting` یا اکشن‌ها:** استثناهای روی‌داده در Middlewareهای قبلی از دست می‌روند.""",
            """
// بررسی ترتیب بحرانی پایپ‌لاین با یک شبیه‌ساز سادهٔ اولویت:
string[] pipeline = [
    "UseExceptionHandler",
    "UseForwardedHeaders",
    "UseRouting",
    "UseCors",
    "UseAuthentication",
    "UseAuthorization",
    "MapEndpoints"
];

bool authValid = Array.IndexOf(pipeline, "UseAuthentication") < Array.IndexOf(pipeline, "UseAuthorization");
bool corsBeforeAuth = Array.IndexOf(pipeline, "UseCors") < Array.IndexOf(pipeline, "UseAuthentication");
Console.WriteLine($"AuthOrderOK={authValid}, CorsBeforeAuthOK={corsBeforeAuth}");
""",
            """
AuthOrderOK=True, CorsBeforeAuthOK=True
""",
            "قرار دادن `UseAuthorization()` پیش از `UseAuthentication()` یا قرار دادن `UseCors()` پس از `UseAuthorization()` که درخواست‌های `OPTIONS` مرورگر را می‌شکند.",
            "بگو چرا `UseCors()` حتماً باید بین `UseRouting()` و `UseAuthentication()` باشد و اگر برعکس شود مرورگر چه خطایی می‌گیرد.",
            "نیاز `Cors` به اطلاعات Endpoint پس از `UseRouting` و بدون توکن بودن درخواست‌های `OPTIONS Preflight` که در صورت قرارگیری بعد از Auth با 401/403 مسدود می‌شوند.",
            ["raj06-order", "raj06-workshop"],
            resume_index=1,
            after_text="""اما یک دام پنهان‌تر در نوشتن Middlewareهای اختصاصی باقی مانده است: چه زمانی نوشتن Middleware قراردادی برنامه را در زمان اجرا منفجر می‌کند؟""",
        ),
        session(
            "Middleware قراردادی (Singleton پنهان!) در برابر `IMiddleware` (Scoped)",
            "رفع خطای مرگبار Captive Dependency در سازندهٔ Middleware و مقایسهٔ IMiddleware با روش قراردادی InvokeAsync",
            """### راز پنهان ASP.NET Core: Middleware قراردادی یک **Singleton** است!

در روش معمول (Convention-Based)، کلاسی می‌سازی با سازنده‌ای که `(RequestDelegate next)` می‌گیرد و متدی به نام `InvokeAsync(HttpContext ctx)`. نکتهٔ کلیدی که خیلی‌ها در مصاحبه می‌بازند این است: **سازندهٔ این Middleware فقط یک بار هنگام استارت برنامه صدا زده می‌شود!** یعنی خود این کلاس عملاً **Singleton** است!

حالا اگر کسی `AppDbContext` (که **Scoped** است و مخصوص هر درخواست ساخته می‌شود) را درون **سازندهٔ** Middleware قراردادی تزریق کند چه می‌شود؟ یا برنامه با خطای Captive Dependency همان اول کرش می‌کند یا یک `DbContext` بین همهٔ کاربران مشترک و فاسد می‌شود!

### دو راه‌حل استاندارد برای تزریق سرویس `Scoped` در Middleware

1. **در روش قراردادی:** سرویس Singleton را در سازنده بگیر، اما سرویس‌های `Scoped` (مثل `AppDbContext` یا `ITenantProvider`) را به‌عنوان **پارامتر متد `InvokeAsync`** تعریف کن تا با هر درخواست HTTP نمونهٔ تازه بسازد:
   `public async Task InvokeAsync(HttpContext ctx, AppDbContext db)`
2. **پیاده‌سازی رابط `IMiddleware`:** این رابط یک قرارداد صریح (`Task InvokeAsync(HttpContext context, RequestDelegate next)`) دارد و هر بار که در `builder.Services.AddScoped<AuditMiddleware>()` ثبت شود (یا **`Transient`**: ساخت یک نمونهٔ تازه در هر بار تزریق)، با هر درخواست یک نمونهٔ Scoped تازه ساخته می‌شود و تزریق در سازنده‌اش کاملاً ایمن است.

**تفاوت نحوهٔ ساخت توسط ASP.NET Core:** یک Middleware قراردادی هنگام استارت برنامه با **`ActivatorUtilities`** مستقیماً ساخته می‌شود (پس به ثبت در DI نیاز ندارد)، اما برای `IMiddleware` فریم‌ورک از سرویس **`IMiddlewareFactory`** استفاده می‌کند تا نمونه را در هر درخواست از DI Container واکشی کند — به همین دلیل اگر `IMiddleware` را در `builder.Services` ثبت نکنی، در درخواست اول خطای runtime می‌گیری!

| ویژگی | Middleware قراردادی (Convention) | رابط `IMiddleware` |
| --- | --- | --- |
| طول عمر کلاس | همیشه **Singleton** (یکبار ساخت) | مطابق ثبت در DI (معمولاً **Scoped/Transient**) |
| تزریق سرویس `Scoped` در سازنده | **ممنوع / خطا!** (فقط در پارامتر `InvokeAsync`) | **کاملاً مجاز** در سازنده |
| نیاز به ثبت در DI | خیر (`app.UseMiddleware<T>()` کافی است) | بله (`builder.Services.AddScoped<T>()`) |
| امنیت قرارداد نام متد | قراردادی (بدون بررسی کامپایلر روی نام متد) | تایپ‌ایستا با قرارداد رابط |""",
            """
using Microsoft.AspNetCore.Http;
using Microsoft.Extensions.DependencyInjection;

var services = new ServiceCollection();
services.AddScoped<RequestScopedTracker>();
services.AddScoped<AuditMiddleware>();

using var provider = services.BuildServiceProvider(validateScopes: true);
using (var scope = provider.CreateScope())
{
    var mw = scope.ServiceProvider.GetRequiredService<AuditMiddleware>();
    await mw.InvokeAsync(new DefaultHttpContext(), _ => Task.CompletedTask);
}

sealed class RequestScopedTracker { public Guid TraceId { get; } = Guid.NewGuid(); }
sealed class AuditMiddleware(RequestScopedTracker tracker) : IMiddleware
{
    public Task InvokeAsync(HttpContext context, RequestDelegate next)
    {
        Console.WriteLine($"Audit IMiddleware alive with Scoped tracker={tracker.TraceId != Guid.Empty}");
        return next(context);
    }
}
""",
            """
Audit IMiddleware alive with Scoped tracker=True
""",
            "تزریق مستقیم `AppDbContext` یا هر سرویس `Scoped` داخل سازندهٔ یک Middleware قراردادی و یا استفاده از `IMiddleware` بدون ثبت آن در `builder.Services`.",
            "چرا اگر `IMiddleware` بسازیم و فقط بنویسیم `app.UseMiddleware<MyMiddleware>()` ولی در `Program.cs` آن را به `Services` اضافه نکنیم، درخواست اول خطا می‌دهد؟",
            "نیاز `IMiddlewareFactory` به واکشی نمونه از DI Container در برابر ساخته شدن مستقیم Convention Middleware با `ActivatorUtilities`.",
            ["raj06-imiddleware-blank"],
            resume_index=2,
            after_text="""در فصل ۷، بعد از پایپ‌لاین وارد **Routing، تفاوت Minimal API با کنترلر، TypedResults و Filters** می‌شویم.""",
        ),
    ],
    activities=[
        choice_act(
            "raj06-hasstarted-choice",
            "محدودیت تغییر پاسخ پس از شروع استریم",
            "کلاینت حین دانلود گزارش JSON از Endpoint می‌بیند وسط استریم خطایی رخ داده و Exception Handler می‌خواهد Status Code را از ۲۰۰ به ۵۰۰ تغییر دهد، ولی ASP.NET Core خودش استثنا پرتاب می‌کند. علت چیست؟",
            [
                "`IExceptionHandler` فقط قادر به تغییر کد وضعیت روی درخواست‌های `POST` است و نه `GET`",
                "سرور Kestrel همیشه هدرهای خطای ۵۰۰ را در مرورگر مسدود و بدون متن JSON جایگزین می‌کند",
                "تغییر Status Code در متد برگشتی نیازمند فعال‌سازی مجدد `UseRouting` بعد از خطاست",
                "پس از شروع نوشتن بدنه (`HasStarted == true`) کد و هدر عوض نمی‌شود",
            ],
            [3],
            [
                "`IExceptionHandler` روی تمام متدهای HTTP کار می‌کند مشروط به اینکه ارسال پاسخ آغاز نشده باشد.",
                "علت پروتکل HTTP است: خط اول پاسخ و هدرها پیش از بدنه به سوکت ارسال شده‌اند و قابل پس‌گرفتن نیستند.",
                "`UseRouting` ربطی به بازنویسی پاسخ‌های ارسال‌شده ندارد.",
                "",
            ],
            "وقتی اولین بایت بدنه نوشته شد، Status Line و Headerها از قبل روی شبکه ارسال شده‌اند!",
            "اگر `Response.HasStarted` برابر `true` باشد، خط اول پاسخ و سربرگ‌ها قبلاً فرستاده شده‌اند و دیگر نمی‌توان کد وضعیت را عوض کرد یا سربرگ تازه‌ای افزود.",
        ),
        order_act(
            "raj06-order",
            "چینش ترتیب صحیح میان‌افزارها در پایپ‌لاین برنامه",
            "شاخه‌های اصلی پایپ‌لاین زیر را به ترتیب استاندارد و بدون باگ در `Program.cs` از اولین (بالا) به آخرین (پایین) مرتب کن.",
            [
                "app.UseAuthorization()",
                "app.UseCors()",
                "app.UseExceptionHandler()",
                "app.UseRouting()",
                "app.UseAuthentication()",
            ],
            [2, 3, 1, 4, 0],
            "اول باید خطاگیر سراسری باشد تا کل پایپ‌لاین را بپوشاند؛ بعد Routing و Cors؛ سپس احراز هویت و بعد بررسی دسترسی.",
            "این ترتیب دقیق تضمین می‌کند استثناها مدیریت شوند، Preflightهای `OPTIONS` در `UseCors` پیش از نیاز به توکن تایید شوند و `HttpContext.User` پیش از Authorization ساخته شود.",
        ),
        fill_blank_act(
            "raj06-imiddleware-blank",
            "نوشتن میان‌افزار دارای وابستگی محدود به درخواست",
            "برای ساخت Middleware ای که بتواند `AppDbContext` (از نوع Scoped) را امن و تایپ‌ایستا در سازنده‌اش بگیرد و با هر درخواست ساخته شود، کلاس را از چه اینترفیسی ارث‌بری می‌کنیم؟",
            """
public sealed class TenantCheckMiddleware(AppDbContext db) : ___
{
    public async Task InvokeAsync(HttpContext context, RequestDelegate next)
    {
        await next(context);
    }
}
""",
            "IMiddleware",
            ["IMiddleware"],
            "نام اینترفیس میان‌افزار اسکوپ‌شده در ASP.NET Core را بنویس",
            "این رابط از فضای نام `Microsoft.AspNetCore.Http` متد `InvokeAsync(HttpContext, RequestDelegate)` را اجباری می‌کند و در DI ثبت می‌شود.",
            "`IMiddleware` با ثبت شدن به شکل `AddScoped<T>()` در DI، با هر درخواست HTTP دوباره ساخته می‌شود و تزریق سرویس‌های Scoped در سازنده‌اش کاملاً ایمن است.",
        ),
        workshop_act(
            "کارگاه چندفایلی: رفع باگ‌های پایپ‌لاین و تزریق DbContext در Ticketing API",
            "در کدهای مرجع دو ایراد Production هست: ۱) در `Program.cs` ترتیب Middlewareها باعث می‌شود `OPTIONS` CORS خطای ۴۰۱ بدهد و `UseExceptionHandler` خطای احراز هویت را نگیرد؛ ۲) `AuditMiddleware` قراردادی `AppDbContext` را در سازنده تزریق کرده است. نسخهٔ اصلاح‌شده را بنویس.",
            """
// 1. Fixed Program.cs order:
app.UseExceptionHandler();
app.UseForwardedHeaders();
app.UseRouting();
app.UseCors("TicketingWeb");
app.UseAuthentication();
app.UseAuthorization();

// 2. Fixed Middleware (Inject AppDbContext in InvokeAsync, NOT constructor):
public sealed class AuditMiddleware(RequestDelegate next)
{
    public async Task InvokeAsync(HttpContext ctx, AppDbContext db)
    {
        await next(ctx);
    }
}
""",
            "قرار دادن `UseExceptionHandler` در راس، `UseCors` بین `UseRouting` و `UseAuthentication`، و انتقال `AppDbContext` از سازنده به پارامتر `InvokeAsync` (یا استفاده از `IMiddleware`) هر دو باگ بحرانی را از ریشه رفع می‌کند.",
            "به ترتیب ورود درخواست (بالا به پایین) و طول عمر Singleton سازندهٔ Middleware قراردادی دقت کن.",
            "جای‌گذاری درست میان‌افزارها در `Program.cs` و رفع Captive Dependency میان `AuditMiddleware` و `AppDbContext`.",
            [
                "قرارگیری `UseExceptionHandler` در بالای پایپ‌لاین و قرارگیری `UseCors` قبل از `UseAuthentication` و `UseAuthorization`",
                "قرارگیری `UseAuthentication` قبل از `UseAuthorization`",
                "حذف `AppDbContext` از سازندهٔ Singleton و انتقال به متد `InvokeAsync` (یا تبدیل به `IMiddleware` + `AddScoped`)",
            ],
            placeholder="کد اصلاح‌شده Program.cs و AuditMiddleware را بنویس",
            code="// Fix both pipeline order and scoped dependency capture",
            files={
                "Program.Broken.cs": """
var app = builder.Build();
app.UseAuthorization();
app.UseAuthentication();
app.UseCors("TicketingWeb");
app.UseExceptionHandler();
app.MapControllers();
""",
                "Middleware/AuditMiddleware.Broken.cs": """
public sealed class AuditMiddleware(RequestDelegate next, AppDbContext db)
{
    public Task InvokeAsync(HttpContext ctx) => next(ctx);
}
""",
            },
            act_id="raj06-workshop",
        ),
    ],
    job_ready=job_ready_meta(
        problem_solved="حذف خطاهای گیج‌کنندهٔ `401` روی Preflight CORS، ناپدید شدن خطاهای استثنا، و فاسد شدن یا کرش `DbContext` درون Middlewareها در محیط چندکاربره.",
        when_not_to_use="منطق‌های وابسته به پارامترهای پارس‌شدهٔ یک اکشن خاص (مثل بررسی اعتبار DTO تیکت پس از Model Binding) بهتر است در Endpoint Filter یا Action Filter بنشیند نه Middleware عمومی.",
        prerequisites_note="بخش تکمیل‌کنندهٔ `IExceptionHandler` از `RAJ05` با نمای کل پایپ‌لاین درخواست.",
        review_deep_summary="Middleware قراردادی در سازنده‌اش Singleton است پس سرویس Scoped (`DbContext`) باید در پارامتر `InvokeAsync` بیاید یا از `IMiddleware` با `AddScoped` استفاده شود. ترتیب صحیح پایپ‌لاین: `ExceptionHandler` -> `ForwardedHeaders` -> `Routing` -> `Cors` -> `Authentication` -> `Authorization` -> `OutputCache`.",
        red_flags=[
            "گذاشتن `UseAuthorization` پیش از `UseAuthentication`",
            "گذاشتن `UseCors` بعد از احراز هویت (باعث شکست Preflight `OPTIONS` می‌شود)",
            "تزریق مستقیم `DbContext` (Scoped) در سازندهٔ یک Convention Middleware",
        ],
        project_checklist=[
            "فایل `Program.cs` در **Ticketing API** را با ترتیب مرجع بررسی و در صورت لزوم اصلاح کن تا `UseExceptionHandler` اول و `UseCors` پیش از Auth باشند.",
            "یک `RequestCorrelationMiddleware` (یا با `IMiddleware`) اضافه کن که شناسهٔ درخواست را در `HttpContext` و هدر پاسخ (بدون مشکل `HasStarted`) ست کند.",
        ],
        interview=interview_challenge(
            "باگ ترکیبی پایپ‌لاین: شکست Preflight CORS و خطای Captive Dependency در Middleware",
            "پس از اضافه کردن یک Middleware ممیزی و فعال‌سازی CORS در `Program.cs`، فرانت‌اند برای همهٔ درخواست‌های `POST` خطای CORS بدون هدر `Access-Control-Allow-Origin` می‌گیرد و سرویس هم هنگام ثبت در دیتابیس خطای تداخل `DbContext` می‌دهد! کد را ببین و هر دو باگ را ریشه‌یابی کن.",
            """
app.UseAuthentication();
app.UseAuthorization();
app.UseCors("AllowSpa");
app.UseExceptionHandler();
app.UseMiddleware<TenantAuditMiddleware>();

public sealed class TenantAuditMiddleware(RequestDelegate next, AppDbContext db) { ... }
""",
            [
                "اگر یک Middleware بعد از `await next(ctx)` بخواهد سربرگی را به `ctx.Response.Headers` اضافه کند و با خطای `Headers are read-only, response has already started` روبه‌رو شود، چطور آن را ایمن می‌کنی؟",
            ],
            "این قطعه کد سه خطای جدی پایپ‌لاین دارد: ۱) `UseCors` بعد از `UseAuthentication/UseAuthorization` آمده؛ مرورگر هنگام ارسال Preflight `OPTIONS` هیچ توکن JWT نمی‌فرستد، پس Auth درخواست را همان ابتدا با `401` Short-Circuit می‌کند و اصلاً به `UseCors` نمی‌رسد! باید `UseRouting` -> `UseCors` -> `UseAuthentication` -> `UseAuthorization` باشد. ۲) `UseExceptionHandler` باید بالاترین Middleware باشد تا استثناهای Middlewareهای بعدی را بگیرد. ۳) `TenantAuditMiddleware` به شکل قراردادی نوشته شده که **Singleton** است؛ تزریق `AppDbContext` (Scoped) در سازنده‌اش Captive Dependency و کرش هم‌زمانی می‌سازد و باید به پارامتر `InvokeAsync` برود یا از `IMiddleware` با `AddScoped` استفاده کند. دربارهٔ افزودن هدر در پاسخ، باید پیش از `await next(ctx)` از callbackِ `ctx.Response.OnStarting(() => ...)` استفاده کرد تا پیش از ارسال اولین بایت بدنه روی سوکت، هدر تنظیم شود.",
            [
                rubric_item("تشخیص باگ قرارگیری UseCors بعد از Authentication و شکست Preflight OPTIONS", 35, "توجیه اینکه مرورگر باید همراه درخواست OPTIONS هم توکن بفرستد"),
                rubric_item("تشخیص Singleton بودن سازندهٔ Middleware قراردادی و ارائهٔ InvokeAsync parameter یا IMiddleware", 35, "پیشنهاد تبدیل AppDbContext به Singleton در DI!"),
                rubric_item("آگاهی از جایگاه UseExceptionHandler در ابتدای پایپ‌لاین و استفاده از `Response.OnStarting`", 30, ""),
            ],
        ),
    ),
)


RAJ07 = ra_unit(
    7,
    2,
    "Endpoint Routing، Minimal APIs در برابر Controllers، TypedResults و Filters",
    "تفاوت Route Constraints با Validation (بازگشت 404 به‌جای 400!)؛ Minimal APIs vs ControllerBase vs Controller؛ TypedResults vs Results؛ Middleware vs MVC Filters (Authorization/Resource/Action/Exception/Result) vs IEndpointFilter؛ دام ترتیب پارامترهای Filter",
    "انتخاب هوشمند بین Minimal API و کنترلرها و دانستن دقیق مرز کاربرد Middleware در برابر Endpoint Filter و MVC Filters",
    "مصاحبه‌گرها عاشق پرسیدن فرق فیلترها با Middleware و تفاوت Minimal API با `ControllerBase` هستند. همچنین یک دام معروف وجود دارد که گذاشتن `:int` در مسیر به‌جای ۴۰۰ خطای ۴۰۴ می‌دهد! این فصل در سه بخش همه را پوشش می‌دهد.",
    prerequisites=["RAJ06"],
    example="""
using Microsoft.AspNetCore.Http;
using Microsoft.AspNetCore.Http.HttpResults;
using Microsoft.Extensions.DependencyInjection;

var sp = new ServiceCollection().AddLogging().BuildServiceProvider();

Console.WriteLine("Found -> status: " + (await Execute(GetTicket(1), sp)));
Console.WriteLine("Missing -> status: " + (await Execute(GetTicket(999), sp)));

static Results<Ok<string>, NotFound> GetTicket(int id) =>
    id == 1 ? TypedResults.Ok("تیکت ۱: خطای اتصال") : TypedResults.NotFound();

static async Task<int> Execute(IResult res, IServiceProvider sp)
{
    var ctx = new DefaultHttpContext { RequestServices = sp, Response = { Body = new MemoryStream() } };
    await res.ExecuteAsync(ctx);
    return ctx.Response.StatusCode;
}
""",
    example_output="""
Found -> status: 200
Missing -> status: 404
""",
    sessions=[
        session(
            "Endpoint Routing و دام Route Constraints (`404` در برابر `400`)",
            "چگونگی تطبیق مسیر و تلهٔ محدودیت‌های نوع داخل URL مانند :int و :guid",
            """### Endpoint Routing در دو مرحله کار می‌کند

موتور مسیریابی مدرن ASP.NET Core از دو مرحله تشکیل شده است:
1. **`UseRouting()`** بر اساس URL و متد HTTP، بهترین Endpoint کاندید را پیدا می‌کند و درون `HttpContext.GetEndpoint()` می‌گذارد (تا Middlewareهایی مثل Auth و Cors قبل از اجرا متادیتای آن مثل `[Authorize]` را بخوانند!).
2. **`MapControllers()` / `MapGet()`** در انتهای پایپ‌لاین، متد همان Endpoint انتخاب‌شده را واقعاً اجرا می‌کند.

### دام بزرگ Route Constraints: `GET /api/tickets/{id:int}`

فرض کن روی مسیر بنویسی `/api/tickets/{id:int}` یا `{id:guid}`. اگر کلاینت `GET /api/tickets/abc` بفرستد چه اتفاقی می‌افتد؟

برخلاف انتظار بسیاری که فکر می‌کنند خطای اعتبارسنجی `400 Bad Request` می‌گیرند، **Route Constraint در مرحلهٔ مسیریابی مسیر را رد می‌کند**؛ یعنی اصلاً به متد تو نمی‌رسد و کلاینت یک پاسخ گمراه‌کنندهٔ **`404 Not Found`** دریافت می‌کند (چون مسیرِ تطبیق‌خورده پیدا نشد!).

### چه زمانی Route Constraint بگذاریم و چه زمانی نگذاریم؟

- **بگذار:** وقتی دو مسیر مشابه داری و می‌خواهی بینشان تفکیک کنی (مثلاً `{id:int}` برای آیدی عددی و `{slug}` برای نام متنی).
- **نگذار (برای اعتبارسنجی):** اگر فقط می‌خواهی ورودی نامعتبر را با `400 Bad Request` رد کنی، پارامتر را در مسیر بدون قیدِ سفت (یا به صورت صریح در متد/Model Binding) بگیر تا کاربر خطای دقیق اعتبارسنجی ببیند نه ۴۰۴!""",
            """
// تفاوت Route Matching بر اساس وجود یا نبود Constraint:
Console.WriteLine(MatchRoute("/api/tickets/{id:int}", "abc"));
Console.WriteLine(MatchRoute("/api/tickets/{id}", "abc"));

static string MatchRoute(string template, string segment)
{
    bool isInt = int.TryParse(segment, out _);
    if (template.Contains(":int") && !isInt)
        return $"Template '{template}' + '{segment}' => 404 Not Found (Route rejected before validation!)";
    return $"Template '{template}' + '{segment}' => Bound to handler -> validate -> 400 Bad Request";
}
""",
            """
Template '/api/tickets/{id:int}' + 'abc' => 404 Not Found (Route rejected before validation!)
Template '/api/tickets/{id}' + 'abc' => Bound to handler -> validate -> 400 Bad Request
""",
            "استفاده از `{id:int:min(1)}` درون URL برای اعتبارسنجی ورودی، که در نتیجه درخواست `0` یا `-5` به جای پیام `400 Bad Request` خطای `404 Not Found` می‌گیرد.",
            "چرا نوشتن `/api/tickets/{id:guid:required}` روی تک‌اکشن‌های API گاهی برای دیباگ‌کنندهٔ فرانت‌اند آزاردهنده می‌شود؟",
            "ایجاد `404` گمراه‌کننده هنگام اشتباه تایپی در GUID به جای دریافت خطای واضح `400` یا `ProblemDetails` با نام فیلد.",
            ["raj07-constraint-choice"],
            resume_index=0,
            after_text="""حالا که Routing روشن شد، در بخش دوم معماری Minimal API در برابر ControllerBase و برتری TypedResults را بررسی می‌کنیم.""",
        ),
        session(
            "Minimal APIs در برابر `ControllerBase` vs `Controller` و قدرت `TypedResults`",
            "مقایسهٔ سه سبک نوشتن Endpoint و چرایی جایگزینی Results با TypedResults در تست واحد و OpenAPI",
            """### نکتهٔ کلاسیک مصاحبه: چرا API باید از `ControllerBase` ارث ببرد نه `Controller`؟

کلاس **`ControllerBase`** پایه‌ای برای ساخت API است و همهٔ ابزارهای `Ok()`, `NotFound()`, `Problem()` و `ModelState` را دارد. اما کلاس **`Controller`** از `ControllerBase` ارث می‌برد و پشتیبانی از **Razor Views / HTML** (`View()`, `TempData`, `ViewBag`) را اضافه می‌کند که در یک REST API بدون صفحهٔ وب هیچ کاربردی ندارد و فقط سربار بی‌دلیل است!

### Minimal APIs vs Controllers در `.NET 10`

| معیار | `Minimal API` + `MapGroup` | `ControllerBase` (MVC) |
| --- | --- | --- |
| پرفورمنس و تخصیص حافظه | سریع‌تر با تخصیص حافظهٔ کمتر و آمادهٔ **Native AOT** (کامپایل مستقیم به کد ماشین بومی) | اندکی سربار بیشتر به علت کشف خودکار متدهای کنترلر (**Action Discovery**) و فرادادهٔ مدل (**ModelMetadata**) |
| سازمان‌دهی پروژهٔ بزرگ | با **Groupها (`app.MapGroup("/api/tickets")`)** و متدهای جدا تمیز می‌ماند | به‌صورت طبیعی هر منبع کلاس کنترلر مجزا دارد |
| تست واحد مستقیمِ متد | با **`TypedResults`** بسیار تمیز (خروجی کامپایل‌تایم دقیق دارد) | با `ActionResult<T>` یا تست کامل با `WebApplicationFactory` |

### `TypedResults` در برابر `Results`: تفاوت بسیار مهم!

متد قدیمی **`Results.Ok(ticket)`** خروجی از نوعِ کلی `IResult` برمی‌گرداند؛ یعنی نه تست واحد به‌راحتی می‌تواند بفهمد بدنهٔ پاسخ چیست و نه موتور مستندسازی OpenAPI بدون صفتِ `.Produces<T>()` می‌فهمد خروجی چیست. اما **`TypedResults.Ok(ticket)`** دقیقاً نوع مشخص **`Ok<TicketDto>`** را برمی‌گرداند که مستقیماً قابل تست با `Assert.IsType<Ok<TicketDto>>(result)` است و با `Results<Ok<TicketDto>, NotFound>` مستندات OpenAPI را هم خودکار تولید می‌کند!""",
            """
using Microsoft.AspNetCore.Http;
using Microsoft.AspNetCore.Http.HttpResults;

Results<Ok<int>, BadRequest<string>> r1 = HandleDivide(10, 2);
Results<Ok<int>, BadRequest<string>> r2 = HandleDivide(10, 0);

Console.WriteLine(r1.Result is Ok<int> ok ? $"OK={ok.Value}" : "ERR");
Console.WriteLine(r2.Result is BadRequest<string> bad ? $"BAD={bad.Value}" : "ERR");

static Results<Ok<int>, BadRequest<string>> HandleDivide(int a, int b) =>
    b == 0 ? TypedResults.BadRequest("مقسوم‌علیه صفر مجاز نیست") : TypedResults.Ok(a / b);
""",
            """
OK=5
BAD=مقسوم‌علیه صفر مجاز نیست
""",
            "ارث‌بری کنترلر REST API از `Controller` به‌جای `ControllerBase`، یا استفاده از `Results.Ok(...)` در متدهایی که با نوع صریح و OpenAPI کار می‌کنند.",
            "بنویس `Results<Ok<TicketDto>, NotFound>` چه کمکی به دو گروه ۱) نویسندهٔ Unit Test و ۲) ابزار OpenAPI در .NET 10 می‌کند.",
            "بررسی تایپ دقیق در زمان کامپایل (`Ok<TicketDto>` / `NotFound`) بدون نیاز به باز کردن بدنهٔ جریان HTTP در Unit Test و استخراج خودکار کدهای ۲۰۰ و ۴۰۴ در OpenAPI.",
            ["raj07-typedresults-blank"],
            resume_index=1,
            after_text="""وقتی تصمیم گرفتی از Minimal API یا Controller استفاده کنی، هنوز یک سؤال اساسی در مصاحبه باقی می‌ماند: منطقِ مشترک پیش و پس از اجرای متد را در Middleware بگذاریم یا Filter؟""",
        ),
        session(
            "Middleware در برابر MVC Filters و `IEndpointFilter` (و دام ترتیب آرگومان)",
            "شناخت ۵ نوع فیلتر MVC، جایگاه IEndpointFilter در Minimal API و تلهٔ خواندن آرگومان در OnExecution",
            """### Middleware vs MVC Filters vs `IEndpointFilter`: کدام و کجا؟

**Middleware** روی **سطح خام HTTP (`HttpContext`)** قبل و بعد از همهٔ Endpointها (حتی فایل‌های استاتیک و ۴۰۴) اجرا می‌شود؛ اما هنوز نمی‌داند پارامترهای C# اکشن پس از Model Binding چه مقادیری دارند!

**Filter** درست دورِ اجرای خودِ Endpoint می‌نشیند. جدول زیر جایگاه دقیق ۵ نوع فیلتر MVC و زمان **Model Binding** را نشان می‌دهد (نکتهٔ کلیدی: Model Binding دقیقاً میان `Resource` و `Action` اتفاق می‌افتد!):

| مرحله به ترتیب اجرا | نوع فیلتر در MVC | کاربرد اصلی | همتا در Minimal API |
| --- | --- | --- | --- |
| ۱ (ورود اول) | `AuthorizationFilter` | تایید سیاست دسترسی پیش از هر کار | `RequireAuthorization(...)` |
| ۲ (پیش از Model Binding) | `ResourceFilter` | کش یا رد فوری پیش از هزینهٔ خواندن JSON | `Middleware` (یا `UseWhen` / `OutputCache` پیش از Endpoint) |
| **<--- Model Binding --->** | *(تبدیل HTTP به DTO C#)* | خواندن Route / Query / Body | *(پارامترهای Endpoint)* |
| ۳ (با دسترسی به DTO) | `IActionFilter` (`ActionFilter`) | لاگ، اعتبارسنجی یا تغییر آرگومان‌های بایندشده | **`IEndpointFilter`** |
| ۴ (در صورت خطا) | `ExceptionFilter` | مدیریت خطای اکشن (`IExceptionHandler` ترجیح دارد) | `IExceptionHandler` |
| ۵ (حول پاسخ خروجی) | `ResultFilter` | تغییر شکل پاسخ پیش از ارسال نهایی | **`IEndpointFilter`** |

```csharp
// نمونهٔ پیاده‌سازی واقعی MapGroup + IEndpointFilter در Minimal API:
var ticketsGroup = app.MapGroup("/api/v1/tickets")
    .AddEndpointFilter<AuditEndpointFilter>();

public sealed class AuditEndpointFilter : IEndpointFilter
{
    public async ValueTask<object?> InvokeAsync(EndpointFilterInvocationContext ctx, EndpointFilterDelegate next)
    {
        var dto = ctx.Arguments.OfType<TicketInput>().FirstOrDefault();
        if (dto is { Title.Length: < 3 }) return TypedResults.BadRequest("عنوان کوتاه است");
        return await next(ctx);
    }
}
```

```output
// خروجی ساختار: همهٔ مسیرهای گروه /api/v1/tickets به شکل ایمن و بدون وابستگی به ایندکس آرگومان فیلتر می‌شوند
```

### دام خطرناک در `IEndpointFilter` (شمارهٔ آرگومان بر اساس ترتیب پارامتر است!)

در `IEndpointFilter` اگر به جای جست‌وجو بر اساس نوع (`ctx.Arguments.OfType<T>().FirstOrDefault()`) از ایندکس عددی `context.GetArgument<T>(0)` استفاده کنی، کافی است فردا هم‌تیمی جای دو پارامتر تابع (`(AppDb db, CreateTicketDto dto)`) را جابه‌جا کند تا در زمان اجرا **`InvalidCastException`** بگیری! راه‌حل ایمن همیشه پیدا کردن آرگومان با **`OfType<T>()`** است.

*(نکتهٔ ساختار: برای اجرای واقعی کد گروهی بالا به `Record` تعریف‌شده در بخش پایین توجه کن.)*""",
            """
using Microsoft.AspNetCore.Http;

// جست‌وجوی ایمن آرگومان بر اساس نوع به‌جای ایندکس جادویی (0/1) در IEndpointFilter:
object?[] arguments = ["some-service-stub", new TicketInput("سرور کند است")];
var input = arguments.OfType<TicketInput>().FirstOrDefault();

Console.WriteLine(input is { Title.Length: >= 3 }
    ? $"Filter validated DTO regardless of parameter index: {input.Title}"
    : "Validation failed");

public sealed record TicketInput(string Title);
""",
            """
Filter validated DTO regardless of parameter index: سرور کند است
""",
            "ساخت Middleware برای کارهایی که فقط به ۵ Endpoint مشخص یا به DTO بایندشدهٔ C# نیاز دارند، یا خواندن آرگومان فیلتر با اندیس عددی ثابت `GetArgument<T>(0)`.",
            "ترتیب اجرای پنج خانوادهٔ فیلترهای MVC را از اول (ورود) تا آخر (خروج) نام ببر و بگو `IEndpointFilter` معادل کدام است.",
            "Authorization -> Resource -> Action -> (Exception) -> Result؛ و اشاره به `IEndpointFilter` به‌عنوان همتای سبکِ Action/Result Filter در Minimal API.",
            ["raj07-filter-match", "raj07-filter-bug"],
            resume_index=2,
            after_text="""حالا که پایپ‌لاین و فیلترها را شناختی، در فصل ۸ با **Model Binding و تلهٔ خطرناک طول عمر DI (`Captive Dependency`)** در وب‌API روبه‌رو می‌شویم.""",
        ),
    ],
    activities=[
        choice_act(
            "raj07-constraint-choice",
            "رفتار قید عددی داخل الگوی مسیر وب",
            "یک Endpoint با مسیر `app.MapGet(\"/api/tickets/{id:int}\", ...)` تعریف کرده‌ایم. اگر کاربر درخواست `GET /api/tickets/hello` بفرستد چه کد وضعیتی برمی‌گردد و چرا؟",
            [
                "`400 Bad Request` چون Model Binding متوجه اشتباه تایپ عدد می‌شود",
                "`404 Not Found` چون Route Constraint هیچ انطباقی پیدا نمی‌کند",
                "`422 Unprocessable Content` چون رشتهٔ hello با ساختار عدد یکسان نیست",
                "`500 Internal Server Error` چون پارسر int استثنای کنترل‌نشدهٔ FormatException پرتاب می‌کند",
            ],
            [1],
            [
                "Model Binding اصلاً فرصتی برای اجرا پیدا نمی‌کند چون موتور مسیریابی از ابتدا مسیر را رد می‌کند.",
                "",
                "`422` فقط وقتی درون اکشن یا Validator برگردد صادر می‌شود.",
                "Route Matching بدون پرتاب استثنای کنترل‌نشده فقط کاندید را نامعتبر می‌شمارد و به `404` می‌رسد.",
            ],
            "قید `:int` متعلق به موتور Routing است نه سیستم اعتبارسنجی ورودی.",
            "وقتی Route Constraint مانند `:int` یا `:guid` پاس نشود، سیستم Routing آن مسیر را اصلاً منطبق نمی‌داند و پاسخ `404 Not Found` برمی‌گرداند، نه پیام واضح `400`!",
        ),
        fill_blank_act(
            "raj07-typedresults-blank",
            "بازگرداندن نتیجه تایپ‌ایستا در نقطهٔ پایانی",
            "در کد زیر جای خالی را طوری پر کن که هم امضای متد برای تست و OpenAPI تایپ‌ایستا باشد و هم وضعیت `200` با داده برگردد.",
            """
app.MapGet("/api/tickets/{id:int}", Results<Ok<TicketDto>, NotFound> (int id) =>
{
    var dto = FindDto(id);
    return dto is null ? TypedResults.NotFound() : ___.Ok(dto);
});
""",
            "TypedResults",
            ["TypedResults"],
            "نام کلاس ایستا تولیدکنندهٔ پاسخ تایپ‌ایستا را بنویس",
            "تفاوتش با `Results` برگرداندن نوع دقیق `Ok<TicketDto>` و `NotFound` به‌جای `IResult` عمومی است.",
            "`TypedResults.Ok(dto)` نتیجه را با نوع دقیق `Ok<TicketDto>` برمی‌گرداند و بدون نیاز به Attribute اضافی OpenAPI را مستند و Unit Test را ساده می‌کند.",
        ),
        match_act(
            "raj07-filter-match",
            "انتخاب درست میان میان‌افزار و فیلترهای اجرایی",
            "هر نیاز معماری زیر را به لایهٔ استاندارد آن در ASP.NET Core وصل کن.",
            [
                "اندازه‌گیری زمان کل پاسخ حتی برای فایل‌های استاتیک و مسیرهای ۴۰۴",
                "بررسی اعتبارسنجی FluentValidation روی پارامتر DTO در Minimal API",
                "گروه کردن ۵۰ Endpoint زیر پیشوند `/api/v1/tickets` با فیلتر مشترک",
                "ممانعت از اجرای Action و خواندن کش پیش از Model Binding در MVC",
            ],
            [
                "Resource Filter",
                "Middleware",
                "app.MapGroup(...)",
                "IEndpointFilter",
            ],
            [1, 3, 2, 0],
            "Middleware سراسری روی HttpContext است؛ EndpointFilter دور اکشن Minimal API می‌نشیند و Resource Filter در MVC درست بعد از Authorization و قبل از Model Binding اجرا می‌شود.",
            "تشخیص لایهٔ مناسب (Middleware در برابر Resource/Action/Endpoint Filter) از تکرار کد و هزینه‌های اضافی پیشگیری می‌کند.",
        ),
        bug_line_act(
            "raj07-filter-bug",
            "پیدا کردن خط شکننده در فیلتر نقطهٔ پایانی",
            "کدام خط از این `IEndpointFilter` اگر کسی امضای متد Endpoint را از `(CreateDto dto, CancellationToken ct)` به `(CancellationToken ct, CreateDto dto)` تغییر دهد، در زمان اجرا خطا یا باگ می‌سازد؟",
            """
public ValueTask<object?> InvokeAsync(EndpointFilterInvocationContext ctx, EndpointFilterDelegate next)
{
    var dto = ctx.GetArgument<CreateDto>(0);
    if (string.IsNullOrWhiteSpace(dto.Title)) return ValueTask.FromResult<object?>(Results.BadRequest());
    return next(ctx);
}
""",
            3,
            "دقت کن چگونه مقدار آرگومان از لیست ورودی‌های متد استخراج شده است!",
            "استفاده از ایندکس ثابت `GetArgument<CreateDto>(0)` به ترتیب نوشتن پارامترها در هر Endpoint وابسته است؛ جای درست همیشه `ctx.Arguments.OfType<CreateDto>().FirstOrDefault()` است.",
            "var dto = ctx.Arguments.OfType<CreateDto>().FirstOrDefault();",
        ),
    ],
    job_ready=job_ready_meta(
        problem_solved="طراحی تمیز لایهٔ Endpoint بدون پاسخ‌های گمراه‌کنندهٔ ۴۰۴ در Route Constraints، تست‌پذیری مستقیم Minimal API با `TypedResults` و جداسازی مسئولیت‌های HTTP عمومی (Middleware) از منطق پیرامون DTO (Filters).",
        when_not_to_use="وقتی پروژه‌ای کاملاً کوچک با ۳ متد ساده دارد، پیچیده‌کردن سیستم با ده‌ها `IFilterFactory` و گروه‌بندی تو در تو ارزشی ندارد.",
        prerequisites_note="به‌طور مستقیم پس از درک ترتیب پایپ‌لاین در `RAJ06` می‌آید.",
        review_deep_summary="Route Constraints (مانند `:int`) اگر پاس نشوند `404` می‌دهند نه `400`. در API کنترلر از `ControllerBase` ارث ببر نه `Controller`. در Minimal API از `TypedResults` + `Results<Ok<T>, NotFound>` استفاده کن. Middleware سطح HTTP را قبل/بعد Routing می‌بیند، در حالی که `IEndpointFilter` / MVC Filters به آرگومان‌های بایندشده دسترسی دارند (در EndpointFilter با `OfType<T>()` بخوان نه ایندکس ثابت).",
        red_flags=[
            "انتظار خطای `400 Bad Request` از `{id:guid}` یا `{id:int}` در آدرس (در واقع ۴۰۴ برمی‌گردد)",
            "ارث‌بری کنترلرهای وب‌API از `Controller` (ویژهٔ Razor View) به‌جای `ControllerBase`",
            "نوشتن Middleware برای چک کردن ویژگی‌های یک DTO، یا خواندن آرگومان `IEndpointFilter` با ایندکس ثابت",
        ],
        project_checklist=[
            "در **Ticketing API** یک گروه مسیر `app.MapGroup(\"/api/tickets\")` بساز و تمام Endpointها را با `TypedResults` بازنویسی کن تا تست واحد و OpenAPI خودکار داشته باشند.",
            "اگر از قید مسیر `:int` استفاده کرده‌ای، تصمیم آگاهانه بگیر و برای اعتبارسنجی طول/بازه از DTO و یک `IEndpointFilter`ِ ایمن (`OfType<T>()`) به‌جای Route Constraint استفاده کن.",
        ],
        interview=interview_challenge(
            "تشخیص تفاوت Middleware و Endpoint/Action Filter و تلهٔ Route Constraint",
            "تیم فرانت‌اند شاکی است که وقتی شناسهٔ اشتباهی مثل `GET /api/tickets/not-a-guid` می‌فرستد، به‌جای پیام راهنمای `400 Bad Request` با `ProblemDetails`، یک `404` خالی می‌گیرد! علاوه بر این، برنامه‌نویس جدید می‌پرسد منطق چک کردن اعتبار `CreateTicketDto` را در Middleware بنویسم یا در `IEndpointFilter` (و چه نکته‌ای را هنگام گرفتن DTO در آن فیلتر باید رعایت کنم)؟",
            """
app.MapGet("/api/tickets/{id:guid}", (Guid id) => TypedResults.Ok(id));
""",
            [
                "اگر یک سرویس هم کنترلر کلاسیک MVC داشته باشد و هم Minimal API، چه فرقی بین `ControllerBase` و `Controller` هست و چرا Minimal API `TypedResults` را جایگزین `Results` می‌کنیم؟",
            ],
            "دلیل `404` وجود قید `:guid` در Route Template است: **Route Constraint** در مرحلهٔ `UseRouting` اجرا می‌شود و اگر مقدار با الگو نخواند اصلاً این Endpoint را برای اجرا انتخاب نمی‌کند، بنابراین پیام `404` صادر می‌شود. برای دریافت `400` یا خطای استاندارد، نباید validation را در قالب Route Constraint نوشت؛ بلکه باید پارامتر را بدون قیدِ انحصاری گرفت یا در Model Binding/متد پارس کرد. برای اعتبارسنجی `CreateTicketDto` جای درست **`IEndpointFilter` (یا ActionFilter در MVC)** است نه Middleware؛ چون Middleware به مدل بایندشدهٔ C# دسترسی ندارد و ناچار می‌شود بدنهٔ Stream HTTP را دستی بخواند و Reset کند! درون `IEndpointFilter` هم باید آرگومان را با **`ctx.Arguments.OfType<CreateTicketDto>().FirstOrDefault()`** پیدا کرد نه ایندکس جادویی `GetArgument(0)` تا تغییر ترتیب پارامترها باگ نسازد. دربارهٔ بخش دوم: `Controller` پشتیبانی اضافیِ HTML Views دارد و برای API غیرضروری است؛ همیشه `ControllerBase` می‌نویسیم. همچنین `TypedResults` برخلاف `Results` خروجی تایپ‌ایستا (`Ok<T>` / `NotFound`) برمی‌گرداند که هم Unit Test را مستقیم می‌کند و هم متادیتای کامل OpenAPI می‌سازد.",
            [
                rubric_item("تشریح چرایی ۴۰۴ شدن Route Constraint (`:guid`) در مرحله Routing پیش از اعتبارسنجی", 35, "ادعای اینکه `:guid` خودش پاسخ `400 Bad Request` برمی‌گرداند"),
                rubric_item("تفکیک دقیق Middleware از Filter و اشاره به پیدا کردن آرگومان با `OfType<T>()` به‌جای ایندکس ثابت", 35, "توصیه به خواندن خام Body در Middleware برای ولیدیشن DTO"),
                rubric_item("مقایسه دقیق `ControllerBase` vs `Controller` و مزایای تایپ‌ایستا و OpenAPI در `TypedResults`", 30, ""),
            ],
        ),
    ),
)


RAJ08 = ra_unit(
    8,
    2,
    "Model Binding، چرخهٔ عمر DI در HTTP و Captive Dependency",
    "منابع Model Binding ([FromRoute]، [FromQuery]، [FromBody] تک‌جریانی، [FromHeader]، [FromServices]، [AsParameters])؛ چرخهٔ عمر Transient/Scoped/Singleton در هر درخواست؛ Captive Dependency (Scoped داخل Singleton)؛ ValidateScopes، IHttpContextAccessor و الگوهای تنظیمات تایپ‌شده (`IOptions<T>`/`IOptionsSnapshot<T>`/`IOptionsMonitor<T>`)",
    "تسلط کامل بر منبع خواندن پارامترها، تزریق امن وابستگی‌ها بدون نشت یا هم‌زمانی DbContext و حل صحیح نیاز دسترسی به HttpContext",
    "تزریق یک سرویس `Scoped` (مثل `AppDbContext`) درون یک کلاس `Singleton` (مشهور به **Captive Dependency**) یا نوشتن دو `[FromBody]` در یک متد از شناخته‌شده‌ترین پرسش‌های عملی .NET است.",
    prerequisites=["RAJ04", "RAJ07"],
    example="""
using Microsoft.Extensions.DependencyInjection;

var services = new ServiceCollection();
services.AddScoped<FakeRequestDb>();
services.AddSingleton<BadSingletonHoldingDb>();

// فعال‌سازی ValidateScopes دقیقاً مثل محیط Development در ASP.NET Core:
try
{
    using var provider = services.BuildServiceProvider(new ServiceProviderOptions { ValidateScopes = true, ValidateOnBuild = true });
    _ = provider.GetRequiredService<BadSingletonHoldingDb>();
}
catch (AggregateException ex)
{
    Console.WriteLine("Caught Captive Dependency: " + ex.InnerExceptions[0].Message.Split('.')[0]);
}

sealed class FakeRequestDb;
sealed class BadSingletonHoldingDb(FakeRequestDb db);
""",
    example_output="""
Caught Captive Dependency: Error while validating the service descriptor 'ServiceType: BadSingletonHoldingDb Lifetime: Singleton ImplementationType: BadSingletonHoldingDb': Cannot consume scoped service 'FakeRequestDb' from singleton 'BadSingletonHoldingDb'
""",
    sessions=[
        session(
            "قواعد Model Binding در `.NET` و پارامتر ترکیبی `[AsParameters]`",
            "تشخیص منبع خودکار یا صریح پارامترها و پرهیز از تلهٔ خواندن دو بار جریان Request.Body",
            """> **به زبان ساده:** تصور کن یک فرم اینترنتی ثبت سفارش را پر می‌کنی؛ بخشی از داده‌ها درون آدرس صفحه است، بخشی روی پاکت (Header) و متن اصلی داخل پاکت JSON؛ ASP.NET Core این تکه‌ها را خودکار برمی‌دارد و تحویل متد C# می‌دهد.

### ASP.NET Core چگونه پارامترهای متد Endpoint را پر می‌کند؟

وقتی درخواست به متد تو می‌رسد، فرآیند **Model Binding** بخش‌های مختلف پیام HTTP را به پارامترهای C# تبدیل می‌کند. هر کدام جای خودشان را دارند:

- **`[FromRoute]`:** از مسیر URL (مثلاً `id` در `/tickets/{id}`) می‌خواند.
- **`[FromQuery]`:** از انتهای آدرس پس از `?` (مثل `?pageSize=20&status=Open`) می‌خواند.
- **`[FromBody]`:** از بدنهٔ JSON درخواست (`Request.Body`) می‌خواند. **قانون حیاتی:** جریان `Request.Body` یک‌طرفه (`Stream`) است؛ بنابراین هر متد **حداکثر می‌تواند یک `[FromBody]` داشته باشد**! اگر دو DTO مختلف را با `[FromBody]` کنار هم بگذاری، زمان اجرا خطا می‌دهد (باید آن‌ها را در یک Wrapper DTO ترکیب کنی).
- **هشدار متد `GET` و تابع `fetch`:** متدهای `GET` هرگز نباید `[FromBody]` بپذیرند؛ چون تابع `fetch` در مرورگرها داشتن بدنه در `GET` را ممنوع می‌کند و Proxyها/CDNها آن را حذف می‌نمایند!
- **`[FromHeader]` / `[FromForm]`:** خواندن از سربرگ‌ها (مثل `Idempotency-Key`) یا فایل و فرم (`multipart/form-data`).
- **`[FromServices]` / پیش‌فرضِ Minimal API:** تزریق خودکار سرویس‌های ثبت‌شده در DI؛ و ویژگی مدرن **`[AsParameters]`** که چندین پارامتر (Route + Query + Service + Header) را درون یک رکورد یا کلاس تمیز جمع می‌کند تا امضای متد ۳۰ پارامتری نشود!

### فرق هوشمند بین Minimal API و `[ApiController]` + مثال واقعی `[AsParameters]`

در **`[ApiController]`** یک نوع پیچیده (Class/Record) به‌طور پیش‌فرض از **`Body`** خوانده می‌شود مگر `[FromQuery]` بگذاری؛ اما در **Minimal API** سرویس‌های ثبت‌شده در DI خودکار تزریق می‌شوند، انواع ساده از Route/Query و `DTO`ها از Body خوانده می‌شوند. اگر تعداد پارامترهای ترکیبی (Query + Header + Route + DI) زیاد شد، یک رکورد **`[AsParameters]`** بساز تا امضای متد تمیز بماند:

```csharp
app.MapGet("/api/tickets/search", ([AsParameters] SearchTicketsQuery q) =>
    TypedResults.Ok($"Status={q.Status}, Tenant={q.TenantId}"));

public sealed record SearchTicketsQuery(
    [property: FromQuery] string? Status,
    [property: FromHeader(Name = "X-Tenant")] string TenantId,
    ITicketReader Reader,
    [property: FromQuery] int PageSize = 20);
```

```output
// خروجی ساختار: ASP.NET Core هنگام درخواست، Query و Header و سرویس DI را یک‌جا در SearchTicketsQuery پر می‌کند
```""",
            """
// نمونه ساختار [AsParameters] برای تمیز ماندن متد جست‌وجوی تیکت:
var query = new SearchTicketsParams(Status: "Open", TenantHeader: "org-9", PageSize: 25);
Console.WriteLine($"Status={query.Status}, Tenant={query.TenantHeader}, Size={query.PageSize}");

public sealed record SearchTicketsParams(
    string? Status,
    string TenantHeader,
    int PageSize = 20);
""",
            """
Status=Open, Tenant=org-9, Size=25
""",
            "گذاشتن دو پارامتر `[FromBody]` در یک متد اکشن، یا دریافت `[FromBody]` درون درخواست `GET` (که بسیاری از Proxyها بدنهٔ `GET` را حذف یا رد می‌کنند).",
            "توسعه‌دهنده‌ای در کنترلر یک اکشن با `(FilterDto filter, CreateDto item)` بدون صفت خاص نوشته؛ توضیح بده در `[ApiController]` چه اتفاقی می‌افتد و راه‌حل چیست.",
            "قانون وجود حداکثر یک منبع `[FromBody]` در درخواست، تشخیص تلاش پیش‌فرض برای خواندن دو Body، و اصلاح با `[FromQuery]` یا ترکیب در یک DTO / `[AsParameters]`.",
            ["raj08-binding-bug"],
            resume_index=0,
            after_text="""حالا که ورودی‌های HTTP را به متدها رساندی، باید طول عمر سرویس‌هایی را بشناسی که در همان متدها تزریق می‌شوند!""",
        ),
        session(
            "طول عمر DI در HTTP (`Scoped`/`Singleton`/`Transient`)، Captive Dependency و `IHttpContextAccessor`",
            "شناخت دقیق lifetimeها، کشف و رفع Captive Dependency با IServiceScopeFactory، و خطرات پنهان IHttpContextAccessor",
            """### چرخهٔ عمر سرویس‌های DI در یک درخواست وب

در ASP.NET Core هنگام پردازش درخواست‌های HTTP سه Lifetime داریم:

- **`Transient`:** هر بار که کلاسی درخواست کند یک نمونهٔ جدید ساخته می‌شود (برای سرویس‌های سبک و Stateless). تذکر مهم: اگر یک **`Singleton`** وابستگی **`Transient`** دارای **`IDisposable`** بگیرد، DI دات‌نت آن را تا پایان عمر برنامه در ریشه نگه می‌دارد و **نشت حافظه (Memory Leak)** می‌سازد!
- **`Scoped`:** در **طول کل یک درخواست HTTP** دقیقاً یک نمونهٔ مشترک ساخته و پس از اتمام درخواست خودکار `Dispose` می‌شود؛ پس **`AppDbContext` همیشه باید `Scoped` باشد**.
- **`Singleton`:** در کل عمر اجرای سرور فقط یک نمونه ساخته می‌شود و بین تمام کاربران و تردها مشترک است؛ باید کاملاً **Thread-Safe** باشد!

### Captive Dependency چیست؟ (بزرگ‌ترین تلهٔ مصاحبهٔ DI!)

وقتی یک کلاس **`Singleton`** (مثل `BackgroundService` یا سرویس کش سراسری) یک کلاس **`Scoped`** (مثل `AppDbContext`) را در سازنده می‌گیرد، چون `Singleton` هرگز نمی‌میرد آن `DbContext` را تا پایان عمر برنامه پیش خودش **اسیر (Captive)** نگه می‌دارد!

1. یک `DbContext` بین ده‌ها درخواست هم‌زمان شریک شده و پس از بسته شدن درخواست اول، مصرف بعدی دچار استثنای **`ObjectDisposedException`** (استفاده از شیء بسته‌شده)، تداخل تردها یا نشت اطلاعات کاربر دیگر می‌شود!
2. در حالت `Development` با روشن بودن پیش‌فرض `ValidateScopes` سرور بالا نمی‌آید، اما اگر با سرویس دستی یا تنظیم غیرفعال رها شود فاجعه در Production رخ می‌دهد.

### دو راه حل استاندارد + تلهٔ `IHttpContextAccessor` + Keyed Services (.NET 8+)

- **راه‌حل Captive Dependency (`BackgroundService` و `Singleton`):** کلاس‌های پس‌زمینه مثل **`BackgroundService`** طول عمر `Singleton` دارند؛ بنابراین به‌جای تزریق مستقیم `AppDbContext`، رابط **`IServiceScopeFactory`** یا **`IDbContextFactory<AppDbContext>`** را تزریق کن و برای هر چرخه یک `await using var scope = scopeFactory.CreateAsyncScope();` بساز تا سرویس‌های دارای `IAsyncDisposable` (مانند `DbContext`) کاملاً غیرهمگام بسته شوند!
- **هشدار `ValidateScopes` و `ValidateOnBuild`:** در حالت `Development` دات‌نت `ValidateScopes = true` را خودکار فعال می‌کند، اما اضافه کردن **`ValidateOnBuild = true`** در CI/Staging کمک می‌کند خطای ثبت ناقص سرویس‌ها پیش از اولین ترافیک دیده شود.
- **هشدار `IHttpContextAccessor`:** درون `BackgroundService` یا `Task.Run` هیچ درخواست HTTP فعالی وجود ندارد پس `HttpContext` برابر **`null`** است! داده‌های لازم (مثل `UserId`) را صریح به‌عنوان پارامتر پاس بده.

### الگوهای خواندن تنظیمات تایپ‌شده: `IOptions<T>`، `IOptionsSnapshot<T>` و `IOptionsMonitor<T>`

به‌جای تزریق مستقیم `IConfiguration["Key"]` در لایه‌های سرویس، از **Options Pattern** همراه با **`.ValidateOnStart()`** استفاده کن:

| نوع تزریقی | طول عمر DI | مشاهدهٔ تغییرات زندهٔ `appsettings.json` | هشدار حیاتی |
| :--- | :--- | :--- | :--- |
| `IOptions<T>` | `Singleton` | خیر (فقط یک‌بار هنگام استارت اپ) | سریع؛ مناسب تنظیمات ثابت |
| `IOptionsSnapshot<T>` | `Scoped` | بله (به ازای هر درخواست HTTP تازه) | هرگز درون `Singleton` تزریق نکن (`Captive Dependency`!) |
| `IOptionsMonitor<T>` | `Singleton` | بله (`CurrentValue` + رویداد `OnChange`) | امن درون Background Worker / `Singleton` |
- **سرویس‌های کلیددار (.NET 8/9/10 Keyed Services):** اگر چند پیاده‌سازی برای یک رابط داری (مثلاً SMS و Email برای `INotifier`), به‌جای حل دستی با `IServiceProvider` از `AddKeyedScoped<INotifier, SmsNotifier>("sms")` و صفت `[FromKeyedServices("sms")]` درون پارامتر متد استفاده کن!""",
            """
using Microsoft.Extensions.DependencyInjection;

var services = new ServiceCollection();
services.AddScoped<PerRequestUnit>();
services.AddSingleton<BackgroundWorkerSafe>();

using var sp = services.BuildServiceProvider(new ServiceProviderOptions { ValidateScopes = true, ValidateOnBuild = true });
var worker = sp.GetRequiredService<BackgroundWorkerSafe>();

worker.RunCycle();
worker.RunCycle();

sealed class PerRequestUnit { public Guid Id { get; } = Guid.NewGuid(); }
sealed class BackgroundWorkerSafe(IServiceScopeFactory scopeFactory)
{
    int _run = 0;
    public void RunCycle()
    {
        using var scope = scopeFactory.CreateScope();
        var unit = scope.ServiceProvider.GetRequiredService<PerRequestUnit>();
        _run++;
        Console.WriteLine($"Cycle {_run}: fresh scoped unit created={unit.Id != Guid.Empty}");
    }
}
""",
            """
Cycle 1: fresh scoped unit created=True
Cycle 2: fresh scoped unit created=True
""",
            "تزریق `AppDbContext` در یک سرویس `Singleton` یا `IHostedService`، یا پاس ندادن صریح `UserId` و خواندن کورکورانهٔ `IHttpContextAccessor` درون کارهای پس‌زمینه.",
            "بگو چطور `IServiceScopeFactory` مشکل اسارت سرویس `Scoped` داخل `BackgroundService` را حل می‌کند و چرا `ValidateOnBuild = true` در Production هم مفید است.",
            "ساخت Scope تازه و Dispose به موقع `DbContext` پس از پایان هر چرخه، و کشف سریع خطای ساختار DI هنگام استارت اپ نه هنگام ورود اولین کاربر واقعی.",
            ["raj08-captive-choice", "raj08-workshop"],
            resume_index=1,
            after_text="""حالا که قرارداد ورود داده به متد و چرخهٔ حیات سرویس‌ها ایمن است، در فصل ۹ به‌سراغ **بازگرداندن فهرست‌های بزرگ با Keyset Pagination ایمن در برابر Data Drift** می‌رویم.""",
        ),
    ],
    activities=[
        bug_line_act(
            "raj08-binding-bug",
            "یافتن خطای هم‌زمانی خواندن دو بدنه در اکشن",
            "کدام خط در این کنترلر به خاطر قانون تک‌جریانی بودن بدنهٔ HTTP در زمان اجرا خطا تولید می‌کند؟",
            """
[HttpPost("tickets/{ticketId:int}/merge")]
public IActionResult Merge(
    [FromRoute] int ticketId,
    [FromBody] MergeMetaDto meta,
    [FromBody] MergeReasonDto reason) => Ok();
""",
            5,
            "بدنهٔ درخواست HTTP یک Stream رو‌به‌جلو است و هر اکشن فقط می‌تواند یک مدل `[FromBody]` داشته باشد.",
            "تعریف دو پارامتر `[FromBody]` در یک متد اکشن مجاز نیست؛ باید هر دو مدل را درون یک رکورد Wrapper ترکیب کنی (مثلاً `record MergeTicketRequest(MergeMetaDto Meta, MergeReasonDto Reason)`).",
            "public IActionResult Merge([FromRoute] int ticketId, [FromBody] MergeTicketRequest body) => Ok();",
        ),
        choice_act(
            "raj08-captive-choice",
            "تشخیص و رفع Captive Dependency",
            "یک سرویس گزارش‌گیر که در `Program.cs` با `AddSingleton<OrderMonitorService>()` ثبت شده، باید هر ۵ دقیقه وضعیت تیکت‌ها را از `AppDbContext` بخواند. بهترین راه‌حل بدون خطای DI چیست؟",
            [
                "`AppDbContext` را هم به `AddSingleton` تغییر دهیم تا طول عمرشان یکی شود",
                "`IServiceScopeFactory` یا `IDbContextFactory` تزریق و Scope بسازیم",
                "گزینهٔ بررسی `ValidateScopes` را در زمان Build روی `false` بگذاریم تا برنامه خطا ندهد",
                "`AppDbContext` را درون `IHttpContextAccessor` ذخیره کنیم تا برای همهٔ تردها در دسترس بماند",
            ],
            [1],
            [
                "`DbContext` اصلاً Thread-Safe نیست و عمر طولانی‌اش نشت داده و قفل حافظه می‌سازد.",
                "",
                "خاموش کردن هشدارِ چک DI فقط خطا را پنهان می‌کند تا در محیط واقعی تحت بار منفجر شود!",
                "در Background Timer هیچ `HttpContext` وجود ندارد که `Accessor` مقداری برگرداند.",
            ],
            "وقتی سرویسِ طولانی‌عمر به سرویس کوتاه‌عمر نیاز دارد، باید خودش در لحظهٔ نیاز یک Scope مستقل بسازد و ببندد.",
            "تزریق `IServiceScopeFactory` (یا `IDbContextFactory`) باعث می‌شود برای هر چرخه یک `AppDbContext` تازه و تمیز ساخته و بلافاصله پس از پایان کار Dispose شود.",
        ),
        workshop_act(
            "کارگاه چندفایلی: رفع Captive Dependency و پارامترهای تودرتو در Ticketing API",
            "در کد مرجع، `SlaAlertDispatcher` به‌صورت Singleton ثبت شده ولی مستقیم `AppDbContext` و `IHttpContextAccessor` را گرفته که هم Captive Dependency است و هم در پس‌زمینه `HttpContext` نال است. کد اصلاح‌شدهٔ سرویس و ثبت DI را بنویس.",
            """
// Program.cs:
builder.Services.AddSingleton<SlaAlertDispatcher>();

// Services/SlaAlertDispatcher.cs:
public sealed class SlaAlertDispatcher(IServiceScopeFactory scopeFactory)
{
    public async Task CheckOverdueAsync(CancellationToken ct)
    {
        await using var scope = scopeFactory.CreateAsyncScope();
        var db = scope.ServiceProvider.GetRequiredService<AppDbContext>();
        var overdue = await db.Tickets.CountAsync(t => t.Status == "Open", ct);
    }
}
""",
            "با حذف `IHttpContextAccessor` (کار پس‌زمینه کاربر HTTP ندارد) و جایگزینی `AppDbContext` با `IServiceScopeFactory` + `await using var scope = scopeFactory.CreateAsyncScope()`، هیچ اسارت وابستگی و استثنای هم‌زمانی یا مسدودشدن در `DisposeAsync` رخ نمی‌دهد.",
            "یک Singleton تنها مجاز به گرفتن سرویس‌های Singleton (از جمله `IServiceScopeFactory` یا `IDbContextFactory<T>`) در سازنده‌اش است.",
            "بازنویسی `SlaAlertDispatcher` با استفاده از `IServiceScopeFactory` و رفع وابستگی به `IHttpContextAccessor`.",
            [
                "حذف تزریق مستقیم `AppDbContext` از سازندهٔ کلاس Singleton",
                "استفاده از `using var scope = scopeFactory.CreateScope()` (یا `IDbContextFactory<AppDbContext>`) درون متد عملیاتی",
                "حذف وابستگی به `IHttpContextAccessor` در کار پس‌زمینه",
            ],
            placeholder="کد اصلاح‌شده SlaAlertDispatcher و رجیستر DI را بنویس",
            code="// Replace captive AppDbContext and null HttpContextAccessor in Singleton",
            files={
                "Program.DI.cs": """
builder.Services.AddScoped<AppDbContext>();
builder.Services.AddHttpContextAccessor();
builder.Services.AddSingleton<SlaAlertDispatcher>();
""",
                "Services/SlaAlertDispatcher.Broken.cs": """
public sealed class SlaAlertDispatcher(AppDbContext db, IHttpContextAccessor http)
{
    public async Task CheckOverdueAsync(CancellationToken ct)
    {
        var user = http.HttpContext!.User.Identity!.Name;
        var count = await db.Tickets.CountAsync(ct);
    }
}
""",
            },
            act_id="raj08-workshop",
        ),
    ],
    job_ready=job_ready_meta(
        problem_solved="از بین بردن خطاهای `InvalidOperationException` ناشی از چند `[FromBody]` و پاکسازی باگ‌های مرگبار تداخل `DbContext` و `HttpContext` تهی در لایهٔ سرویس‌های .NET.",
        when_not_to_use="برای پارامترهای سادهٔ تک‌مسیر (`GET /health`) ساخت مدل `[AsParameters]` اضافه‌کاری است.",
        prerequisites_note="مبتنی بر DTOها (`RAJ04`) و Endpointهای Minimal/Controller (`RAJ07`) است.",
        review_deep_summary="هر اکشن حداکثر یک `[FromBody]` می‌پذیرد (برای پارامترهای زیاد از `[AsParameters]` استفاده کن). سرویس‌های `Scoped` مانند `AppDbContext` هرگز نباید مستقیم وارد سازندهٔ `Singleton` شوند (Captive Dependency)؛ همیشه از `IServiceScopeFactory` یا `IDbContextFactory` استفاده و `ValidateScopes`/`ValidateOnBuild` را فعال کن. درون Background Worker به `IHttpContextAccessor` تکیه نکن.",
        red_flags=[
            "گذاشتن دو `[FromBody]` در یک اکشن کنترلر",
            "تزریق `Scoped` درون `Singleton` و فاسد کردن `DbContext` بین کاربران",
            "خاموش کردن `ValidateScopes` برای فرار از خطا یا اتکا به `IHttpContextAccessor` داخل Background Jobs",
        ],
        project_checklist=[
            "در `Program.cs` پروژهٔ **Ticketing API** بررسی کن که `builder.Host.UseDefaultServiceProvider(o => { o.ValidateScopes = true; o.ValidateOnBuild = true; })` خطایی ندهد.",
            "متد جست‌وجو یا ساخت در کنترلرهای تیکتینگ را از پارامترهای تودرتوی متعدد به یک `[AsParameters]` یا DTO ورودی تمیز بازآرایی کن.",
        ],
        interview=interview_challenge(
            "تشخیص Captive Dependency، ValidateScopes و تلهٔ `IHttpContextAccessor` در سرویس پس‌زمینه",
            "اپلیکیشن روی سیستم خودت با فعال بودن پیش‌فرض محیط `Development` اصلاً اجرا نمی‌شود و خطای `Cannot consume scoped service 'AppDbContext' from singleton` می‌دهد، یا اگر توی سرویس پس‌زمینه باشد بعداً خطای هم‌زمانی ترد و `NullReferenceException` روی `HttpContext` می‌دهد! چرا و چگونه باید بازطراحی شود؟",
            """
// Registered as: builder.Services.AddSingleton<AuditExporter>();
public sealed class AuditExporter(AppDbContext db, IHttpContextAccessor accessor) { ... }
""",
            [
                "اگر یک Middleware و یک Endpoint هر دو بخواهند داده‌های درخواست را بخوانند، چرا همیشه باید از داشتن دو `[FromBody]` پرهیز کرد و `[AsParameters]` چه کمکی می‌کند؟",
            ],
            "این دقیقاً **Captive Dependency** است: `AuditExporter` به صورت `Singleton` ثبت شده (یک نمونه در کل عمر اپلیکیشن) اما `AppDbContext` از نوع `Scoped` است (عمرش باید به یک درخواست محدود و Thread-Safe باشد). ASP.NET Core در محیط Development به‌طور پیش‌فرض `ValidateScopes = true` دارد و هنگام استارت جلوی این باگ را می‌گیرد، ولی برای اطمینان کامل باید `ValidateOnBuild = true` هم روشن بماند. راه‌حل درست گرفتن **`IServiceScopeFactory` (یا `IDbContextFactory<AppDbContext>`)** در سازندهٔ Singleton و باز و بسته کردن Scope (`using var scope = factory.CreateScope()`) در هر اجراست. همچنین `IHttpContextAccessor.HttpContext` در کارهای پس‌زمینه یا تردهای جداگانه برابر `null` است چون درخواست HTTP فعالی نیست؛ بنابراین اطلاعات موردنیاز مثل `TenantId` باید صریحاً به متد پاس داده شود. دربارهٔ پیگیری‌ها: بدنهٔ HTTP یک جریان یک‌بارخوان (`Stream`) است پس هر Endpoint فقط یک `[FromBody]` می‌پذیرد و با `[AsParameters]` پارامترهای Route/Query/Header تمیز جمع می‌شوند؛ اگر Middleware امنیتی (مثل بررسی HMAC) نیز لازم است بدنه را بخواند، پیش از خواندن باید `Request.EnableBuffering()` بزند و موقعیت Stream را به `0` برگرداند همراه با تعیین سقف اندازه یا `MemoryThreshold` تا از خطر `OOM` جلوگیری شود.",
            [
                rubric_item("تشریح دقیق Captive Dependency (اسارت Scoped درون Singleton) و اثر مخرب روی DbContext", 40, "پیشنهاد تغییر DbContext به Singleton یا خاموش کردن ValidateScopes در برنامه"),
                rubric_item("ارائهٔ راه‌حل استاندارد IServiceScopeFactory یا IDbContextFactory + Dispose کردن Scope", 30, "نگه داشتن Scope باز بدون `using` تا ابد"),
                rubric_item("آگاهی از تهی بودن IHttpContextAccessor خارج از جریان مستقیم HTTP و قانون تک‌جریانی [FromBody]", 30, ""),
            ],
        ),
    ),
)


RAJ09 = ra_unit(
    9,
    2,
    "فیلتر، مرتب‌سازی و صفحه‌بندی در مقیاس واقعی: Offset در برابر Cursor/Keyset",
    "خطر برگرداندن لیست بی‌سقف؛ ضعف Offset Pagination (کندی در صفحات عمیق و Data Drift)؛ پیاده‌سازی Cursor / Keyset Pagination با (CreatedUtc, Id) و ترفند limit+1 بدون COUNT(*)؛ Whitelist کردن ستون مرتب‌سازی و سقف pageSize",
    "طراحی Endpoint فهرست تیکت‌ها طوری که با میلیون‌ها رکورد هم سریع، پایدار بدون پرش آیتم، و امن در برابر SQL Injection باشد",
    "هر مصاحبهٔ API شامل سؤالی دربارهٔ لیست کردن هزاران رکورد است: «چرا `Skip/Take` در صفحهٔ ۱۰٬۰۰۰ کند می‌شود و اگر وسط ورق زدن یک تیکت جدید ثبت شود چه اتفاقی می‌افتد؟» اینجا راهکار صنعتی یعنی Cursor/Keyset را یاد می‌گیری.",
    prerequisites=["RAJ04", "RAJ08"],
    example="""
var rows = new[]
{
    new TicketRow(105, new DateTimeOffset(2026, 5, 10, 12, 0, 0, TimeSpan.Zero), "T105"),
    new TicketRow(104, new DateTimeOffset(2026, 5, 10, 12, 0, 0, TimeSpan.Zero), "T104"), // تاریخ برابر با Id کوچکتر!
    new TicketRow(103, new DateTimeOffset(2026, 5, 10, 11, 50, 0, TimeSpan.Zero), "T103"),
};

int pageSize = 2;
// خواندن limit + 1 ردیف (3 تا به جای 2 تا) برای فهمیدن وجود صفحهٔ بعد بدون COUNT(*):
var fetched = rows.Take(pageSize + 1).ToList();
bool hasMore = fetched.Count > pageSize;
var pageItems = fetched.Take(pageSize).ToList();
var last = pageItems[^1];

Console.WriteLine($"Count={pageItems.Count}, HasMore={hasMore}, NextCursor=({last.CreatedUtc:O}, Id={last.Id})");

public sealed record TicketRow(int Id, DateTimeOffset CreatedUtc, string Title);
""",
    example_output="""
Count=2, HasMore=True, NextCursor=(2026-05-10T12:00:00.0000000+00:00, Id=104)
""",
    sessions=[
        session(
            "چرا `Skip/Take` در دیتابیس بزرگ می‌شکند؟ Offset vs Keyset (Cursor)",
            "درک کندی اسکن‌های عمیق و پدیدهٔ Data Drift در صفحه‌بندی سنتی و آشنایی با Keyset Pagination",
            """### اولین قانون لیست‌گیری API: هرگز لیست بدون سقف (`SELECT *`) برنگردان!

یک `GET /api/tickets` بدون `pageSize` و بدون سقف حداکثر (مثلاً `Math.Clamp(pageSize, 1, 100)` برای محدودکردن عدد میان حداقل ۱ و حداکثر ۱۰۰) به مرور با رشد دیتابیس کل رم و شبکه را قفل می‌کند؛ کاربر یا کلاینت می‌تواند عمداً `pageSize=1000000` بفرستد و سرور را از کار بیندازد (**OWASP API4**: آسیب‌پذیری مصرف بی‌حد منابع و حافظه)!

### دو مشکل بزرگ Offset Pagination (`OFFSET 100000 FETCH 20`)

1. **افت شدید کارایی در صفحات دور (`O(N)` — هزینهٔ خطی متناسب با کل ردیف‌ها):** دیتابیس مجبور است ابتدا ۱۰۰٬۰۲۰ ردیف را بخواند و مرتب کند تا ۱۰۰٬۰۰۰ ردیف اول را دور بریزد و ۲۰ تا بدهد!
2. **انحراف داده (Data Drift / پرش و تکرار آیتم):** فرض کن صفحهٔ ۱ (تیکت‌های ۱ تا ۲۰) را می‌بینی. همان لحظه تیکت جدیدی ثبت می‌شود؛ حالا کل لیست یک ردیف به پایین هل داده می‌شود و وقتی صفحهٔ ۲ (`OFFSET 20`) را می‌خواهی، **آخرین تیکت صفحهٔ ۱ دوباره در اول صفحهٔ ۲ تکرار می‌شود** (یا با حذف یک رکورد، یک آیتم اصلاً دیده نمی‌شود)!

### راه‌حل مقیاس‌پذیر: Keyset / Cursor Pagination و ترفند ایندکس ترکیبی

به‌جای شمارهٔ صفحه، از **نشانگر آخرین آیتم دیده‌شده (Cursor)** استفاده می‌کنیم. با کمک **ایندکس ترکیبی B-Tree (درخت جست‌وجوی متوازن در دیتابیس)** روی `(CreatedUtc DESC, Id DESC)` موتور دیتابیس مستقیم روی ردیف بعدی می‌پرد (`O(log N)` یعنی جست‌وجوی سریع لگاریتمی حتی در رکورد میلیونی!) و ثبت تیکت تازه بالای لیست هم وسط ورق زدن هیچ آیتمی را تکراری نشان نمی‌دهد.

**نکتهٔ حرفه‌ای برنامهٔ اجرای SQL (`PostgreSQL Execution Plan`):** حتی با وجود ایندکس ترکیبی `(CreatedUtc DESC, Id DESC)`، عبارت شرطیِ `OR` مانند `(t.CreatedUtc < c || (t.CreatedUtc == c && t.Id < id))` نمی‌گذارد پلنر مستقیم یک **`Tuple Index Seek`** (جست‌وجوی مستقیم نقطهٔ شروع روی ایندکس دوتایی) بزند و اغلب به اسکن دوشاخه‌ای **`BitmapOr`** برمی‌گردد.

برای **Index Seek واقعی** در PostgreSQL/Npgsql از مقایسهٔ زوجی (`EF.Functions.LessThan(ValueTuple.Create(t.CreatedUtc, t.Id), ValueTuple.Create(c, id))`) یا کران بالایی `t.CreatedUtc <= c && (...)` استفاده کن!

- **نکتهٔ کلیدی Tie-Breaker:** اگر فقط روی `CreatedAt` مرتب کنی و دو تیکت در یک میلی‌ثانیه ساخته شده باشند، هنگام حرکت روی مرزِ تساوی ردیف گم می‌شود! پس مرتب‌سازی همیشه باید **قطعی (Deterministic)** با یک ستون یکتا مثل `(CreatedAtUtc DESC, Id DESC)` باشد!""",
            """
// مقایسهٔ فیلتر Keyset (مرز پایدار زمانی + Id یکتا به‌عنوان tie-breaker):
var items = new (int Id, long Tick)[] { (5, 1000), (4, 1000), (3, 990), (2, 980) };
(long cursorTick, int cursorId) = (1000, 4); // آخرین آیتمِ صفحه اول

var page2 = items
    .Where(t => t.Tick < cursorTick || (t.Tick == cursorTick && t.Id < cursorId))
    .Take(2)
    .ToArray();

Console.WriteLine("Page 2 Ids: " + string.Join(", ", page2.Select(x => x.Id)));
""",
            """
Page 2 Ids: 3, 2
""",
            "مرتب کردن Cursor فقط بر اساس تاریخ (`CreatedAt`) بدون افزودن `Id` یکتا، که باعث گم شدن رکوردهای هم‌زمان روی مرز صفحه می‌شود.",
            "با یک مثال عددی ساده توضیح بده چرا با حذف یا اضافه شدن رکورد در بالای جدول، Offset Pagination باعث تکرار یا گم شدن رکورد بین صفحه ۱ و ۲ می‌شود.",
            "جابه‌جا شدن ایندکس سطرها هنگام درج/حذف پیش از اعمال `OFFSET N` در برابر ثابت ماندن مقایسهٔ مقداری در Keyset.",
            ["raj09-pagination-choice"],
            resume_index=0,
            after_text="""در بخش دوم می‌بینی چطور با ترفند `limit + 1` از `COUNT(*)` گران‌قیمت خلاص شوی و فیلدهای مرتب‌سازی را در برابر SQL Injection امن نگه داری.""",
        ),
        session(
            "ترفند `limit + 1`، Opaque Cursor و Whitelist کردن مرتب‌سازی",
            "حذف COUNT(*) روی جداول چندمیلیونی، پوشاندن ساختار Cursor در Base64Url و پیشگیری از تزریق نام ستون در Sort",
            """### حذف `COUNT(*)` سنگین با الگوی `limit + 1`

در جداول میلیون‌ردیفی، اجرای هم‌زمان `SELECT COUNT(*)` برای نمایش «صفحه ۱ از ۵٬۰۰۰» گاهی ۱۰ برابر کندتر از گرفتن خود ۲۰ تیکت است! در فیدهای اسکرولی و بیشتر APIها اصلاً نیازی به تعداد کل نیست؛ فقط می‌خواهی بدانی **صفحهٔ بعدی هست یا نه (`hasMore`)**.

ترفند مهندسی: اگر کلاینت `limit = 20` خواست، تو از دیتابیس `Take(limit + 1)` یعنی ۲۱ ردیف می‌خواهی:
- اگر ۲۱ ردیف برگشت یعنی **`hasMore = true`**؛ ردیف ۲۱ را جدا می‌کنی، فقط ۲۰ تای اول را می‌دهی و `nextCursor` را از ردیف ۲۰ می‌سازی.
- اگر `<= 20` ردیف برگشت یعنی **`hasMore = false`**.

### Opaque Cursor (نشانگر یکپارچه و مبهم) و Whitelist ستون Sort

نشانگر صفحه را به شکل `lastCreated=2026...&lastId=42` مستقیم نده تا کلاینت به ساختار جدول وابسته شود یا دستکاریش کند؛ آن را یک رشتهٔ **یکپارچه و مبهم (Opaque)** کدشده با **Base64Url (`nextCursor`)** بده و در سرور هنگام `Decode`، ورودیِ دستکاری‌شده یا خراب را صریح با **`400 Bad Request`** رد کن.

همچنین اگر کاربر `?sortBy=title` می‌فرستد، **هرگز رشتهٔ ورودی کاربر را مستقیم وارد SQL یا Dynamic LINQ (ساخت کوئری مرتب‌سازی از روی متنِ خامِ کلاینت) نکن** (خطر **SQL Injection / SQLi**: تزریق دستور مخرب SQL)! همیشه با یک `switch` یا Dictionary **Whitelist صریح** کن تا فقط ستون‌های دارای ایندکس (مثلاً `createdAt`, `priority`) پذیرفته شوند.""",
            """
using System.Buffers.Text;
using System.Text;

// ساخت و بازگشایی Base64Url Opaque Cursor + رد ورودی خراب با 400 + Whitelist Sort:
string opaque = Base64Url.EncodeToString(Encoding.UTF8.GetBytes("2026-06-01T12:00Z|104"));
Console.WriteLine($"Cursor={opaque} | Decode tampered => {TryReadCursor("%%%bad", out _)} | Sort SQL => {ResolveSort("user_password; DROP")}");

static string TryReadCursor(string raw, out string decoded)
{
    try { decoded = Encoding.UTF8.GetString(Base64Url.DecodeFromChars(raw)); return "200 OK"; }
    catch (FormatException) { decoded = ""; return "400 Bad Request"; }
}

static string ResolveSort(string? sortBy) => sortBy?.ToLowerInvariant() switch
{
    "title" => "Title ASC, Id ASC",
    "priority" => "Priority DESC, Id DESC",
    _ => "CreatedUtc DESC, Id DESC"
};
""",
            """
Cursor=MjAyNi0wNi0wMVQxMjowMFp8MTA0 | Decode tampered => 400 Bad Request | Sort SQL => CreatedUtc DESC, Id DESC
""",
            "اجرای `COUNT(*)` روی هر ورق زدن بدون کش، پذیرفتن `pageSize=100000` بدون محدودیت، یا چسباندن مستقیم `sortBy` درون دستور SQL.",
            "بگو چرا اگر صفحه‌بندی نیاز به «پرش مستقیم به صفحهٔ ۵۸» نداشته باشد، Cursor Pagination همراه `limit + 1` برتری قاطع دارد.",
            "حذف هزینهٔ `OFFSET` خطی، حذف `COUNT(*)` سراسری و ایمن شدن در برابر تکرار یا جاافتادن ردیف در داده‌های زنده.",
            ["raj09-keyset-blank", "raj09-sort-repair"],
            resume_index=1,
            after_text="""حالا که خواندن فهرست‌های بزرگ را سریع و پایدار کردیم، در فصل ۱۰ سراغ **جلوگیری از بازنویسی هم‌زمان تغییرات دو کاربر با ETag و `If-Match`** می‌رویم.""",
        ),
    ],
    activities=[
        choice_act(
            "raj09-pagination-choice",
            "نقد صفحه‌بندی در جداول پرتغییر",
            "دو اپراتور هم‌زمان لیست تیکت‌های تازه را در اپلیکیشن ورق می‌زنند و وسط کار دائماً تیکت جدید در صدر جدول ثبت می‌شود. هنگام زدن «صفحهٔ بعد»، آخرین تیکت صفحهٔ ۱ دوباره در اول صفحهٔ ۲ ظاهر می‌شود! علت چیست و راه‌حل چیست؟",
            [
                "باگ کش مرورگر در `Status 200`؛ راه‌حل فرستادن کل رکوردهای جدول در یک لیست کامل بدون صفحه است",
                "از دست رفتن اتصال شبکه؛ راه‌حل اجبار `SELECT COUNT(*)` پیش از هر بار گرفتن صفحهٔ جدید است",
                "خطای Data Drift در `Skip/Take`؛ راه‌حل مهاجرت به Keyset است",
                "تکرار در `List<T>` سمت بک‌اند؛ راه‌حل حذف کردن `OrderBy` از کوئری EF Core برای افزایش سرعت است",
            ],
            [2],
            [
                "فرستادن کل رکوردهای یک جدول بزرگ در یک درخواست سرور و کلاینت را از کار می‌اندازد.",
                "`COUNT(*)` فقط تعداد کل را می‌شمارد و هیچ کمکی به جابه‌جایی مکان ردیف‌ها با `OFFSET` نمی‌کند.",
                "",
                "حذف `OrderBy` صفحه‌بندی را کاملاً نامطمئن و غیرقطعی (Random Order) می‌سازد.",
            ],
            "وقتی آیتمی بالای لیست اضافه شود، جایگاه عددی بقیه ردیف‌ها یک خط جابه‌جا می‌شود و `OFFSET 20` آیتمِ بیستمِ قبلی را دوباره برمی‌دارد.",
            "استفاده از Cursor / Keyset Pagination بر اساس مقدار آخرین آیتم دیده‌شده (همراه کلید یکتای `Id` به‌عنوان tie-breaker) کاملاً در برابر درج/حذف بالای لیست مصون است.",
        ),
        fill_blank_act(
            "raj09-keyset-blank",
            "پیاده‌سازی تشخیص صفحهٔ بعد بدون شمارش کل جدول",
            "جای خالی را در این متد Keyset پر کن تا بدون زدن `COUNT(*)` بتوانیم دقیق تشخیص دهیم صفحهٔ بعدی وجود دارد یا نه.",
            """
var rows = await query
    .OrderByDescending(t => t.CreatedUtc)
    .ThenByDescending(t => t.Id)
    .Take(___)
    .ToListAsync(ct);

bool hasMore = rows.Count > pageSize;
var items = rows.Take(pageSize).ToList();
""",
            "pageSize + 1",
            ["pageSize + 1", "pageSize+1"],
            "عبارت تعداد ردیف برای پرس‌وجو را بنویس",
            "کافی است فقط یک ردیف بیشتر از اندازهٔ خواستهٔ کاربر از دیتابیس بخوانی تا بفهمی آیا دنباله دارد یا تمام شده است.",
            "پرسیدن `pageSize + 1` ردیف تنها یک سطر اضافه از ایندکس می‌خواند و از اجرای کوئری پرهزینهٔ `COUNT(*)` برای میلیون‌ها رکورد بی‌نیازت می‌کند.",
        ),
        repair_act(
            "raj09-sort-repair",
            "ایمن‌سازی مرتب‌سازی و محدودیت اندازه صفحه",
            "این متد کنترلر دو ضعف امنیتی/کارایی دارد: کاربر می‌تواند `pageSize=1000000` بفرستد و رشتهٔ `sortBy` هم بدون Whitelist است. یک گارد امن با سقف حداکثر ۱۰۰ و نگاشت قطعی برای `priority` و پیش‌فرض `CreatedUtc, Id` بنویس.",
            """
// Vulnerable:
var list = db.Tickets.Take(pageSize); // + raw string sortBy
""",
            """
int safeSize = Math.Clamp(pageSize, 1, 100);
var ordered = sortBy switch
{
    "priority" => db.Tickets.OrderByDescending(t => t.Priority).ThenByDescending(t => t.Id),
    _ => db.Tickets.OrderByDescending(t => t.CreatedUtc).ThenByDescending(t => t.Id)
};
var list = ordered.Take(safeSize);
""",
            [
                "محدودسازی `pageSize` در بازهٔ معتبر مثلاً `1..100` با `Math.Clamp`",
                "Whitelist صریح ستون مرتب‌سازی از طریق `switch` به جای پذیرش نام دلخواه",
                "افزودن کلید یکتای `ThenByDescending(t => t.Id)` برای مرتب‌سازی قطعی (Deterministic)",
            ],
            "کد اصلاح‌شده محدودیت سایز و مرتب‌سازی امن را بنویس",
            "محدود کردن `pageSize` با `Math.Clamp`، استفاده از `switch` به‌جای نام خام، و افزودن `ThenByDescending(t => t.Id)`.",
            "همیشه اندازهٔ صفحه را سقف‌بندی و فیلدهای مرتب‌سازی را به ستون‌های مجاز و دارای tie-breaker محدود کن.",
            """
int safeSize = Math.Clamp(pageSize, 1, 100);
var ordered = sortBy switch
{
    "priority" => db.Tickets.OrderByDescending(t => t.Priority).ThenByDescending(t => t.Id),
    _ => db.Tickets.OrderByDescending(t => t.CreatedUtc).ThenByDescending(t => t.Id)
};
var list = ordered.Take(safeSize);
""",
        ),
    ],
    job_ready=job_ready_meta(
        problem_solved="حذف افت سرعت نمایی (`O(N)`) در صفحات عمیق، رفع مشکل تکرار یا پرش تیکت‌ها در حین مرور فهرست زنده (Data Drift) و حفاظت از سرور در برابر درخواست‌های غول‌پیکر بدون سقف.",
        when_not_to_use="در پنل ادمین کوچکی که داده‌ها کم‌تغییر و زیر چندهزار رکوردند و کاربر حتماً باید مستقیم روی «صفحهٔ ۱۷» کلیک کند، Offset Pagination با ایندکس مناسب و سقف `pageSize` ساده و قابل قبول است.",
        prerequisites_note="ادامهٔ مستقیم انتخاب نوع و Binding از `RAJ08`.",
        review_deep_summary="همیشه لیست را صفحه‌بندی و `pageSize` را سقف‌بندی کن (`Math.Clamp`). `Skip/Take` در صفحات عمیق کند است و هنگام تغییر داده Data Drift می‌سازد. Cursor/Keyset Pagination بر پایهٔ `(CreatedUtc, Id)` (حتمی با tie-breaker یکتا!)، الگوی `limit + 1` برای تشخیص `hasMore` بدون `COUNT(*)`، رمزگذاری Opaque در Base64Url و Whitelist کردن ستون‌های Sort استاندارد تولیدی APIهای بزرگ هستند.",
        red_flags=[
            "بازگرداندن آرایهٔ بدون سقف (`ToListAsync()`) در `GET /api/tickets` یا پذیرش `pageSize=1000000`",
            "مرتب‌سازی فقط روی فیلد غیریکتا مثل `CreatedAt` در Keyset Pagination که در timestampهای هم‌زمان ردیف گم می‌کند",
            "اجرای اجباری `COUNT(*)` در هر بار صفحه‌بندی روی جدول‌های میلیون‌ردیفی بدون نیاز UI",
        ],
        project_checklist=[
            "در **Ticketing API** Endpoint `GET /api/tickets` را به Cursor/Keyset Pagination با جفت قطعی `(CreatedUtc DESC, Id DESC)` و ترفند `pageSize + 1` تجهیز کن.",
            "پارامتر `pageSize` را به بازهٔ `[1..100]` محدود و `sortBy` را از طریق یک `switch` صریح به ایندکس‌های مجاز نگاشت کن.",
        ],
        interview=interview_challenge(
            "مقایسه Offset با Keyset Pagination و طراحی پیاده‌سازی بدون Data Drift و COUNT(*)",
            "توسعه‌دهنده‌ای برای صفحهٔ «لیست تیکت‌های اخیر» از `Skip((page - 1) * 20).Take(20)` به همراه `await db.Tickets.CountAsync()` استفاده کرده است. جدول اکنون ۵ میلیون تیکت دارد و دو مشکل گزارش شده: صفحات انتهایی بالای ۴ ثانیه طول می‌کشند و اپراتورها در صفحهٔ ۲ همان تیکت‌های پایین صفحهٔ ۱ را دوباره می‌بینند! هر دو ایراد را چطور تحلیل و بازطراحی می‌کنی؟",
            """
// Slow & Drifting:
var total = await db.Tickets.CountAsync(ct);
var items = await db.Tickets.OrderByDescending(t => t.CreatedUtc).Skip((page - 1) * size).Take(size).ToListAsync(ct);
""",
            [
                "اگر دو تیکت دقیقاً در یک ثانیه/میلی‌ثانیه مشابه ساخته شوند (`CreatedUtc` مساوی)، چرا Keyset Pagination ساده روی `CreatedUtc < lastCreated` یکی را از قلم می‌اندازد؟",
            ],
            "کندی صفحهٔ عمیق به‌خاطر ماهیت `OFFSET N` در SQL است: دیتابیس باید تمام `N` سطر قبلی را از ایندکس اسکن کند و دور بریزد تا به ۲۰ تای جدید برسد؛ علاوه بر این `CountAsync()` در کل ۵ میلیون رکورد قفل و اسکن اضافی می‌سازد. تکرار آیتم‌ها هم پدیدهٔ **Data Drift** است: چون میان باز شدن صفحهٔ ۱ و صفحهٔ ۲ تیکت جدیدی درج شده، ترتیب شماره‌ای سطرها به پایین سر خورده است. راه‌حل مهاجرت به **Cursor / Keyset Pagination** است با یک ایندکس ترکیبی `(CreatedUtc DESC, Id DESC)`؛ در این الگو به‌جای `Skip` از شرط `WHERE (CreatedUtc, Id) < (lastCreated, lastId)` و برای دانستن وجود صفحهٔ بعد بدون `COUNT(*)` از خواندن **`pageSize + 1`** ردیف (`hasMore`) استفاده می‌کنیم. همچنین وجود `Id` یکتا کنار `CreatedUtc` به‌عنوان **Tie-Breaker** قطعی باعث می‌شود رکوردهای دارای زمان ساخت یکسان هرگز در مرز صفحه جا نیفتند یا تکراری برنگردند و خروجی Cursor را به‌شکل رشتهٔ Opaque Base64Url برگردانیم.",
            [
                rubric_item("تحلیل فنی هزینه O(N) در OFFSET عمیق و بار اضافه COUNT(*) روی ۵ میلیون ردیف", 30, "ادعای اینکه Skip در SQL همیشه O(1) مثل کلید مستقیم است"),
                rubric_item("توضیح Data Drift و طراحی جایگزین Keyset/Cursor + ترفند `limit + 1` برای `hasMore`", 40, "فراموش کردن حذف COUNT(*) یا باقی گذاشتن Skip درون Keyset"),
                rubric_item("تشریح حیاتی بودن کلید یکتای `Id` به‌عنوان Tie-Breaker برای تساوی زمان ساخت", 30, "اکتفا به `OrderByDescending(t => t.CreatedUtc)` بدون شناسهٔ یکتا"),
            ],
        ),
    ),
)


RAJ10 = ra_unit(
    10,
    2,
    "هم‌زمانی خوش‌بینانه با ETag و If-Match در برابر Lock + Conditional GET (304)",
    "مسئلهٔ Lost Update در ویرایش هم‌زمان؛ پیاده‌سازی Optimistic Concurrency با ETag + If-Match -> 412 Precondition Failed / 428؛ اتصال به EF Core ConcurrencyToken/RowVersion؛ مقایسه با Pessimistic Lock؛ Conditional GET با If-None-Match -> 304",
    "جلوگیری از بازنویسی بی‌خبر کار یک کاربر توسط کاربر دیگر و کاهش مصرف پهنای باند با Conditional GET",
    "دو کارشناس هم‌زمان یک تیکت را باز می‌کنند؛ کارشناس اول وضعیت را عوض و ذخیره می‌کند، ولی ۵ ثانیه بعد کارشناس دوم نسخهٔ قدیمی صفحه را ذخیره کرده و زحمت اولی را پاک می‌کند (**Lost Update**)! راه‌حل استاندارد REST این فصل است.",
    prerequisites=["RAJ02", "RAJ03", "RAJ09"],
    example="""
using Microsoft.AspNetCore.Http;

const string currentEtag = "\\\"v-7\\\""; // نسخهٔ فعلی در دیتابیس
Console.WriteLine("GET If-None-Match=\\"v-7\\"  => HTTP " + HandleConditionalGet(ifNoneMatch: "\\\"v-7\\\"", currentEtag));
Console.WriteLine("PUT If-Match=\\"v-6\\"       => HTTP " + HandleOptimisticPut(ifMatch: "\\\"v-6\\\"", currentEtag));
Console.WriteLine("PUT If-Match=\\"v-7\\"       => HTTP " + HandleOptimisticPut(ifMatch: "\\\"v-7\\\"", currentEtag));

static int HandleConditionalGet(string? ifNoneMatch, string etag) =>
    string.Equals(ifNoneMatch, etag, StringComparison.Ordinal)
        ? StatusCodes.Status304NotModified
        : StatusCodes.Status200OK;

static int HandleOptimisticPut(string? ifMatch, string etag)
{
    if (string.IsNullOrWhiteSpace(ifMatch)) return StatusCodes.Status428PreconditionRequired;
    if (!string.Equals(ifMatch, etag, StringComparison.Ordinal)) return StatusCodes.Status412PreconditionFailed;
    return StatusCodes.Status200OK; // Update succeeds and ETag bumps to "v-8"
}
""",
    example_output="""
GET If-None-Match="v-7"  => HTTP 304
PUT If-Match="v-6"       => HTTP 412
PUT If-Match="v-7"       => HTTP 200
""",
    sessions=[
        session(
            "جلوگیری از Lost Update با `ETag` و `If-Match` (`412 Precondition Failed`)",
            "حل تداخل ویرایش هم‌زمان با قفل خوش‌بینانه در HTTP و اتصال آن به Concurrency Token در EF Core",
            """### مشکل کلاسیک ویرایش هم‌زمان: Lost Update

تصور کن سارا و رضا هم‌زمان تیکت شماره ۱۰ را (`RowVersion = 7`) باز می‌کنند. سارا تیکت را به «ارجاع به مالی» تغییر می‌دهد و ذخیره می‌کند (نسخه در دیتابیس می‌شود `8`). پنج دقیقه بعد، رضا که هنوز فرم قدیمی نسخه `7` رویش باز است فقط اولویت را تغییر می‌دهد و Save می‌زند؛ **کل تغییرِ سارا بدون هیچ هشداری پاک می‌شود!**

### راه‌حل استاندارد REST: Optimistic Concurrency با `ETag` + `If-Match`

1. هنگام ارسال `GET /api/tickets/10`، سرور یک برچسب نسخهٔ منبع (در **SQL Server** ستون `[Timestamp]`/`RowVersion` یا در **PostgreSQL** ستون سیستمی `xmin` با `IsRowVersion()` یا ستون عددی `Version`) درون هدر **`ETag: "8"`** برمی‌گرداند (طبق استاندارد RFC 9110 مقدار ETag در هدر HTTP همیشه میان **گیومهٔ دوتایی `"..."`** می‌آید؛ و برای ویرایش با `If-Match` حتماً **Strong ETag** استفاده کن نه `W/"..."`).
2. هنگام `PUT` یا `PATCH`، کلاینت با **`Request.GetTypedHeaders().IfMatch`** هدر **`If-Match: "7"`** را می‌فرستد.
3. سرور پیش از ذخیره نسخهٔ کلاینت را در `OriginalValue` ستون هم‌زمانی (**`IsConcurrencyToken`** با متد `.IsConcurrencyToken()` یا `[Timestamp]`) می‌نشاند؛ اگر هنگام `SaveChangesAsync()` با خطای **`DbUpdateConcurrencyException`** مواجه شد، کد **`412 Precondition Failed`** (و در نبود هدر **`428 Precondition Required`**) برمی‌گرداند:

```csharp
db.Entry(ticket).Property(t => t.Version).OriginalValue = clientEtagVersion;
ticket.Version = clientEtagVersion + 1; // در ستون دستی Version را پله می‌دهیم (در xmin / rowversion خود DB تولید می‌کند)
try
{
    await db.SaveChangesAsync(ct);
}
catch (DbUpdateConcurrencyException)
{
    return TypedResults.StatusCode(StatusCodes.Status412PreconditionFailed);
}
```

```output
// خروجی ساختار: EF Core شرط WHERE Id = @id AND Version = @clientVersion می‌زند و تعارض هم‌زمان را 412 می‌کند
```

### مقایسه با قفل بدبینانه (`Pessimistic Lock`)

| ویژگی | Optimistic (`ETag` + `If-Match`) | Pessimistic (`SELECT FOR UPDATE`) |
| --- | --- | --- |
| مناسب برای وب‌API | ایده‌آل (کاملاً Stateless و بدون نگه داشتن قفل DB در طول تایپ کاربر) | خطرناک در وب (اگر کاربر صفحه را ببندد یا نت قطع شود، قفل روی رکورد می‌ماند!) |
| رفتار هنگام تداخل | دومین کاربر خطای `412` می‌گیرد و تغییر تازه را می‌بیند | کاربر دوم از همان ابتدا معطل می‌ماند یا خطای قفل می‌گیرد |""",
            """
// اتصال کنترل هم‌زمانی خوش‌بینانه EF Core به کد HTTP 412:
Console.WriteLine(MapConcurrencyOutcome(clientVersion: 7, dbVersion: 8));
Console.WriteLine(MapConcurrencyOutcome(clientVersion: 8, dbVersion: 8));

static string MapConcurrencyOutcome(int clientVersion, int dbVersion)
{
    // معادل شرط SQL تولیدشده توسط EF Core: WHERE Id = @p0 AND Version = @clientVersion
    bool updated = clientVersion == dbVersion;
    return updated
        ? $"200 OK -> Updated cleanly, new ETag=\\"v-{dbVersion + 1}\\""
        : "412 Precondition Failed (ProblemDetails) -> Lost Update prevented!";
}
""",
            """
412 Precondition Failed (ProblemDetails) -> Lost Update prevented!
200 OK -> Updated cleanly, new ETag="v-9"
""",
            "فراموش کردن ارسال هدر `ETag` در پاسخ و چک کردن `If-Match`، یا استفاده از Weak ETag (`W/\"...\"`) برای مقایسهٔ سخت‌گیرانهٔ `If-Match` (که در استاندارد HTTP `W/` در `If-Match` رد می‌شود).",
            "اگر دو درخواست ویرایش با فاصلهٔ ۱ میلی‌ثانیه هر دو هدر `If-Match: \"7\"` را بفرستند، چرا چک کردن دستی `if (ticket.Version != 7)` در C# کافی نیست و باید در SQL هم قید شود؟",
            "وقوع Race Condition بین خواندن نسخه و آپدیت؛ در حالی که `WHERE Id=@id AND Version=@v` یا `IsConcurrencyToken()` در EF Core اتمیک در دیتابیس اجرا می‌شود.",
            ["raj10-etag-choice"],
            resume_index=0,
            after_text="""همین `ETag` یک کاربرد شگفت‌انگیز دیگر هم برای صرفه‌جویی در پهنای باند و CPU روی `GET` دارد: **`If-None-Match` و کد `304 Not Modified`**.""",
        ),
        session(
            "صرفه‌جویی در ترافیک با Conditional GET (`If-None-Match` -> `304 Not Modified`)",
            "تفاوت کاربردی If-Match (نوشتن ایمن -> 412) با If-None-Match (خواندن کم‌هزینه -> 304) و تفاوت ETag قوی با ضعیف",
            """### Conditional GET چگونه جلوی دانلود تکراری JSON بزرگ را می‌گیرد؟

تصور کن موبایل اپ کاربر لیست قوانین و دسته‌بندی‌های سنگینِ تیکتینگ (۵۰۰ کیلوبایت JSON) را یک بار گرفته است و سرور همراه آن `ETag: "cat-v12"` را فرستاده. دفعهٔ بعد موبایل با هدر **`If-None-Match: "cat-v12"`** سؤال می‌کند: «آیا از نسخهٔ ۱۲ به بعد چیزی عوض شده؟»

- اگر در سرور نسخه هنوز `cat-v12` بود، سرور **فقط کد `304 Not Modified` بدون هیچ Body** و بدون سریالایز ۵۰۰ کیلوبایت JSON می‌فرستد و کلاینت با خیال راحت از کپی محلی خودش استفاده می‌کند!
- اگر تغییر کرده و شده باشد `"cat-v13"`، سرور کد `200 OK` با دادهٔ جدید و هدر `ETag: "cat-v13"` جدید را می‌فرستد.

### مقایسهٔ ETag قوی (`Strong`) در برابر ETag ضعیف (`Weak W/"..."`)

طبق استاندارد HTTP (RFC 9110)، دو نوع برچسب نسخه داریم که رفتار متفاوتی در مقایسه دارند:

- **Strong ETag (مثل `"v7"`):** تضمین می‌کند نمایش منبع **بایت‌به‌بایت یکسان** است و برای دانلود تکه‌ای با هدر **`Range`** و همچنین کنترل هم‌زمانی ویرایش در **`If-Match` (`PUT`/`PATCH`/`DELETE`)** اجباری است!
- **Weak ETag (با پیشوند `W/` مثل `W/"v7"`):** تنها هم‌ارزی معنایی دارد (مثلاً JSON با فاصله یا فشرده‌سازی Gzip متفاوت). در `GET` همراه **`If-None-Match`** (`304`) پذیرفته می‌شود، اما در **`If-Match` همیشه رد (`412`) می‌شود!**
- در ASP.NET Core برای پارس و اعمال قاعدهٔ مقایسهٔ سخت‌گیرانه یا ضعیف، از نوع تایپ‌شدهٔ **`EntityTagHeaderValue`** (`etag.Compare(other, useStrongComparison: true)`) به‌جای مقایسهٔ رشته‌ای خام استفاده کن (`GetTypedHeaders().IfMatch`).

### جمع‌بندی مقایسه‌ای دو هدر خواهرخوانده

| سربرگ درخواست | متد معمول | شرط مقایسه | نتیجه در صورت عدم تغییر / تداخل |
| --- | --- | --- | --- |
| **`If-None-Match`** | `GET` / `HEAD` | «بفرست فقط اگر تغییر کرده باشد» | **`304 Not Modified`** (داده عوض نشده، بدنه نفرست) |
| **`If-Match`** | `PUT` / `PATCH` / `DELETE` | «آپدیت کن فقط اگر هنوز همین نسخه است» | **`412 Precondition Failed`** (نسخه در سرور عوض شده، جلو Lost Update را بگیر!) |""",
            """
// تطبیق دقیق شرط هدر Conditional GET در برابر ETag پاسخ:
string serverEtag = "\\\"ticket-10-v5\\\"";
Console.WriteLine(GetResource("client-stale", "\\\"ticket-10-v4\\\"", serverEtag));
Console.WriteLine(GetResource("client-fresh", "\\\"ticket-10-v5\\\"", serverEtag));

static string GetResource(string tag, string? ifNoneMatch, string currentEtag)
{
    if (string.Equals(ifNoneMatch, currentEtag, StringComparison.Ordinal))
        return $"{tag}: 304 Not Modified (0 bytes body saved!)";
    return $"{tag}: 200 OK ETag={currentEtag} + Full JSON";
}
""",
            """
client-stale: 200 OK ETag="ticket-10-v5" + Full JSON
client-fresh: 304 Not Modified (0 bytes body saved!)
""",
            "اشتباه گرفتن `If-Match` و `If-None-Match` با هم، یا برگرداندن کد `412` روی `GET` یا برگرداندن بدنهٔ JSON داخل `304 Not Modified`.",
            "بنویس چرا برای یک لیست پربازدید تیکت که هر ۵ دقیقه تغییر می‌کند، ترکیب `ETag` + `If-None-Match` به تنهایی چقدر پهنای باند را کاهش می‌دهد و چه فرقی با کش مطلق `Cache-Control: max-age` دارد.",
            "همیشه اعتبارسنجی سریع با سرور انجام می‌شود (دادهٔ کهنه نشان نمی‌دهد) در حالی که در صورت ثابت ماندن نسخه فقط هدر ۳۰۰ بایتی `304` می‌رود.",
            ["raj10-headers-blank", "raj10-412-explain"],
            resume_index=1,
            after_text="""در فصل ۱۱ به قلبِ لایهٔ دیتابیس پشت API می‌رویم: **مسئلهٔ `N+1`، انتخاب `AsNoTracking`، مسابقهٔ درج تکراری در DB و عبور `CancellationToken` از کنترلر تا دیتابیس!**""",
        ),
    ],
    activities=[
        choice_act(
            "raj10-etag-choice",
            "تشخیص کد وضعیت در تداخل ویرایش هم‌زمان",
            "کارشناس A تیکتی را با `ETag: \"v3\"` می‌گیرد. هم‌زمان کارشناس B آن تیکت را می‌بندد و نسخه `\"v4\"` می‌شود. حالا کارشناس A با سربرگ `If-Match: \"v3\"` درخواست `PATCH` می‌فرستد. پاسخ استاندارد HTTP چیست؟",
            [
                "`401 Unauthorized` چون نسخهٔ فعلی تیکت با نشست کاربر مطابقت ندارد",
                "`304 Not Modified` چون تیکت پیش‌تر تغییر کرده و هیچ داده‌ای برنمی‌گردد",
                "`429 Too Many Requests` چون دو کارشناس هم‌زمان روی یک رکورد قفل ساخته‌اند",
                "`412 Precondition Failed` چون شرط `If-Match` با وضعیت فعلی نمی‌خواند",
            ],
            [3],
            [
                "`401` فقط مربوط به احراز هویت است، نه تداخل نسخه.",
                "`304` برای پاسخ به `GET` دارای `If-None-Match` وقتی است که منبع تغییری نکرده باشد.",
                "`429` مربوط به محدودیت نرخ درخواست (Rate Limiting) است.",
                "",
            ],
            "کلاینت با `If-Match` یک پیش‌شرط (Precondition) برای اجرای عملیات ویرایش قرار داده است.",
            "وقتی پیش‌شرط `If-Match` برقرار نباشد، سرور باید جلوی Lost Update را گرفته و `412 Precondition Failed` برگرداند.",
        ),
        fill_blank_act(
            "raj10-headers-blank",
            "پاسخ کاندیشنال بدون ارسال بدنه تکراری",
            "جای خالی را در کنترلر یا Minimal API زیر با متد `StatusCodes` متناظر وضعیت `تغییر نیافته` پر کن تا وقتی `ETag` هنوز معتبر است پهنای باند هدر نرود (`Compare` مقایسهٔ استاندارد RFC 9110 روی `EntityTagHeaderValue` است).",
            """
if (Request.GetTypedHeaders().IfNoneMatch.Any(t => t == EntityTagHeaderValue.Any || t.Compare(serverEtag, useStrongComparison: false)))
{
    Response.Headers.ETag = serverEtag.ToString();
    return StatusCode(StatusCodes.___);
}
""",
            "Status304NotModified",
            ["Status304NotModified"],
            "ثابت کد وضعیت 304 را در StatusCodes بنویس",
            "نام ثابت عددی `304` در کلاس `StatusCodes` دات‌نت است.",
            "ارسال `304 Not Modified` به همراه همان `ETag` بدون بدنه، ترافیک را به‌شدت پایین می‌آورد و تساوی نسخه را به کلاینت تایید می‌کند.",
        ),
        explain_act(
            "raj10-412-explain",
            "طراحی امن‌سازی هم‌زمانی ویرایش از ابتدا تا انتها در Ticketing API",
            "اگر برای کنترل هم‌زمانی خوش‌بینانه درون جدول `Tickets` یک ستون `Version` (`IsConcurrencyToken()`) بگذاریم، شرح بده چرخهٔ کاملِ ۱) پاسخ `GET`، ۲) درخواست `PATCH` کلاینت، ۳) رفتار SQL تولیدشده توسط EF Core و ۴) برخورد با `DbUpdateConcurrencyException` چگونه به هم وصل می‌شوند.",
            [
                "تبدیل `RowVersion`/`Version` به `ETag` (با نقل‌قول `\"...\"`) در `GET` و فرستادن آن در هدر `If-Match` توسط کلاینت",
                "چک اول در مرز Endpoint (`412` یا `428`) به‌علاوهٔ شرط اتمیک `WHERE Id = @id AND Version = @expected` در زمان `SaveChangesAsync`",
                "گرفتن `DbUpdateConcurrencyException` بین لحظهٔ خواندن و ذخیره و تبدیل تمیز آن به `412 Precondition Failed` (ProblemDetails)",
            ],
            "گام‌های اتصال HTTP ETag به Concurrency Token دیتابیس را توضیح بده",
            "هر دو لایهٔ HTTP (`ETag`/`If-Match`) و دیتابیس (`DbUpdateConcurrencyException` هنگام مسابقه هم‌زمان) را پوشش بده.",
            "چک صوری ETag قبل از کوئری به تنهایی در Race Condition هم‌زمان کافی نیست؛ اتصال آن به `ConcurrencyToken` در EF Core اتمیک بودن را تضمین می‌کند.",
            "در `GET`، مقدار ستون `Version` به صورت `ETag: \"7\"` برگردانده می‌شود. در `PATCH` کلاینت `If-Match: \"7\"` می‌فرستد؛ اگر نبود `428` و اگر همان لحظه قدیمی بود `412` برمی‌گردد. پیش از `SaveChangesAsync`، مقدار اصلی `OriginalValues[Version]` با مقدار `If-Match` ست می‌شود تا EF Core دستور `UPDATE ... WHERE Id = @id AND Version = 7` بزند. اگر در همان لحظه درخواست هم‌زمان دیگری نسخه را `8` کرده باشد، هیچ سطری آپدیت نمی‌شود و EF Core استثنای `DbUpdateConcurrencyException` می‌دهد که آن را به `412` با `ProblemDetails` نگاشت می‌کنیم.",
        ),
    ],
    job_ready=job_ready_meta(
        problem_solved="حذف باگ خزنده و بی‌صدای Lost Update در ویرایش‌های هم‌زمانِ APIهای Stateless و کاهش شدید مصرف پهنای باند روی خواندن‌های تکراری با Conditional GET.",
        when_not_to_use="برای داده‌های Append-only (مثل ثبت رویداد جدید یا اضافه کردن پیام چت با `POST`) که هرگز رکورد موجودی بازنویسی نمی‌شود، ETag `If-Match` لازم نیست.",
        prerequisites_note="از کدهای وضعیت `RAJ03` (`304`, `412`) و هم‌توانی `RAJ02` برای تکمیل چرخهٔ CRUD بهره می‌برد.",
        review_deep_summary="برای ویرایش ایمن، `ETag` (مبتنی بر `Version`/`RowVersion`) را در `GET` بده و در `PUT/PATCH` با `If-Match` بخواه؛ عدم تطابق یعنی `412 Precondition Failed` (و نبود هدر هنگام اجبار یعنی `428`). برای ایمنی در Race Condition حتماً به `IsConcurrencyToken()` / `[Timestamp]` در EF Core (`DbUpdateConcurrencyException`) وصلش کن. در `GET` هم `If-None-Match` در صورت یکسانی نسخه پاسخ سبک `304 Not Modified` می‌فرستد.",
        red_flags=[
            "پیشنهاد نگه داشتن Lock دیتابیس (`SELECT FOR UPDATE`) در طول ویرایش فرم در رابط وب (آنتی‌پترن در وب‌API Stateless)",
            "بررسی دستی `if (entity.Version != etag)` در C# بدون `ConcurrencyToken` اتمیک در SQL",
            "ارسال `409` یا `500` به‌جای `412` وقتی پیش‌شرط صریح `If-Match` شکست خورده، یا ارسال بدنه در پاسخ `304`",
        ],
        project_checklist=[
            "به موجودیت تیکت در **Ticketing API** یک ستون `Version` (`IsConcurrencyToken`) اضافه کن و `GET /api/tickets/{id}` را با سربرگ `ETag` برگردان.",
            "اکشن `PATCH /api/tickets/{id}` را طوری ببند که هدر `If-Match` بگیرد و هم ناهمخوانی اولیه و هم `DbUpdateConcurrencyException` را به `412 Precondition Failed` تبدیل کند.",
        ],
        interview=interview_challenge(
            "مهار Lost Update با ETag، مقایسه با Pessimistic Lock و Race Condition حین ذخیره",
            "در سیستم تیکتینگ دو کارشناس هم‌زمان تیکتی را باز می‌کنند و کارشناس دوم تغییرات کارشناس اول را بی‌صدا پاک می‌کند! هم‌تیمی پیشنهاد می‌دهد هنگام باز کردن فرم صفحه، در دیتابیس رکورد را `FOR UPDATE` قفل کنیم. چرا این پیشنهاد برای REST API فاجعه است و راه استاندارد با `ETag` و EF Core چطور حتی در تداخل هم‌زمانی در ۱ میلی‌ثانیه کار می‌کند؟",
            """
// EF Core + HTTP If-Match pipeline
db.Entry(ticket).Property(t => t.Version).OriginalValue = clientEtagVersion;
ticket.Version = clientEtagVersion + 1; // در ستون دستی int مقدار جدید می‌نشیند (یا از xmin/rowversion خودکار استفاده می‌شود)
await db.SaveChangesAsync(ct);
""",
            [
                "اگر کارشناسی فقط لیست قوانین ثابت سیستم را با `GET /api/categories` می‌خواهد و نسخهٔ آن تغییری نکرده، با کدام هدر درخواست و کدام کد پاسخ جلوی ارسال مجدد JSON را می‌گیری؟",
            ],
            "قفل بدبینانه (`SELECT FOR UPDATE`) روی مرورگر فاجعه است چون HTTP بی‌حالت است: اگر کارشناس وسط کار مرورگر را ببندد یا اینترنتش برود، قفل روی رکورد دیتابیس باز می‌ماند و بقیه را مسدود می‌کند. راه‌حل استاندارد **Optimistic Concurrency** با `ETag` و `If-Match` است: در `GET` نسخهٔ رکورد به‌شکل Strong `ETag` برگردانده می‌شود و کلاینت هنگام `PUT/PATCH` آن را در `If-Match` می‌فرستد. اما فقط چک کردن `if` در C# به خاطر Race Condition کافی نیست؛ باید مقدار نسخهٔ کلاینت را در `OriginalValue` ستون `ConcurrencyToken` (`Version`/`[Timestamp]`) قرار دهیم تا EF Core دستور `UPDATE ... WHERE Id=@id AND Version=@v` اجرا کند. اگر بین خواندن و نوشتن رکورد عوض شده باشد `DbUpdateConcurrencyException` پرتاب می‌شود و آن را به **`412 Precondition Failed`** (با ProblemDetails) نگاشت می‌کنیم. برای خواندن تکراری بدون تغییر داده هم کلاینت `If-None-Match` می‌فرستد و در صورت یکسان بودن `ETag` کد **`304 Not Modified`** بدون بدنه دریافت می‌کند.",
            [
                rubric_item("رد قفل بدبینانه (`FOR UPDATE`) در وب‌API به دلیل بی‌حالتی HTTP و ریسک Lock شدن همیشگی", 30, "تایید باز نگه داشتن تراکنش و قفل ردیف در طول زمان تایپ کاربر در مرورگر"),
                rubric_item("پیاده‌سازی کامل `ETag` + `If-Match` -> `412` متصل به `IsConcurrencyToken` و مدیریت `DbUpdateConcurrencyException`", 45, "فقط چک دستی C# یا فرستادن `500` روی `DbUpdateConcurrencyException`"),
                rubric_item("تشریح صحیح Conditional GET با `If-None-Match` -> `304 Not Modified` بدون بدنه", 25, ""),
            ],
        ),
    ),
)


RAJ11 = ra_unit(
    11,
    2,
    "دام‌های لایهٔ داده، N+1، مسابقهٔ درج یکتا و عبور CancellationToken",
    "حل مشکل N+1 با DTO Projection؛ AsNoTracking برای مسیرهای خواندنی؛ IQueryable vs IEnumerable (مادی‌سازی زودهنگام)؛ ساختار SQL Clustered vs Non-Clustered Index (`Key Lookup`، `INCLUDE`، `Guid.CreateVersion7`)؛ Race Condition در Unique Constraint (چرا AnyAsync تنها کافی نیست -> 409)؛ عبور CancellationToken تا دیتابیس و 499",
    "جلوگیری از سقوط کارایی دیتابیس در API، پایان دادن به رکوردهای تکراری در لحظهٔ ترافیک هم‌زمان و آزادسازی سریع منابع با لغو درخواست",
    "این سه سؤال دائماً کنار هم در مصاحبه‌های بک‌اند می‌آیند: چرا `AnyAsync` جلوی ثبت ایمیل تکراری در دو کلیک هم‌زمان را نمی‌گیرد؟ چطور کوئری `N+1` را با یک Projection حل کنیم؟ و چرا فراموش کردن `CancellationToken` رشتهٔ دیتابیس را اشغال نگه می‌دارد؟",
    prerequisites=["RAJ08", "RAJ09", "RAJ10"],
    example="""
var tickets = new[]
{
    new TicketEntityData(1, "قطعی SSL", [new CommentData("بررسی شد"), new CommentData("تایید شد")]),
    new TicketEntityData(2, "خطای لاگین", [new CommentData("بازنشانی رمز")]),
};

// شبیه‌سازی DTO Projection (یک کوئری دقیق به‌جای SELECT کل موجودیت + N+1):
var projected = tickets
    .Select(t => new TicketOverviewDto(t.Id, t.Title, t.Comments.Count))
    .ToList();

foreach (var dto in projected)
    Console.WriteLine($"#{dto.Id} {dto.Title} (Comments={dto.CommentCount})");

public sealed record CommentData(string Text);
public sealed record TicketEntityData(int Id, string Title, List<CommentData> Comments);
public sealed record TicketOverviewDto(int Id, string Title, int CommentCount);
""",
    example_output="""
#1 قطعی SSL (Comments=2)
#2 خطای لاگین (Comments=1)
""",
    sessions=[
        session(
            "مبانی SQL (`JOIN`/`GROUP BY`/`HAVING`)، `EXPLAIN ANALYZE`، ACID و `FromSqlInterpolated`",
            "خواندن پلن کوئری دیتابیس، شناخت خطاهای هم‌زمانی تراکنش و بستن SQL Injection در کوئری خام کنار نکات EF Core",
            """### مبانی SQL کاربردی برای مهندس .NET (`JOIN`، `GROUP BY` و `HAVING`)

در کوئری‌های واقعی بک‌اند، تفکیک عملگرهای اصلی کلیدی است:

- **`INNER JOIN` vs `LEFT JOIN`:** اولی تنها ردیف‌های دارای همتا در هر دو جدول را برمی‌گرداند، اما `LEFT JOIN` همهٔ ردیف‌های جدول سمت چپ (مثل سفارش‌های بدون پرداخت) را حفظ می‌کند.
- **`WHERE` vs `HAVING`:** شرط `WHERE` ردیف‌ها را پیش از دسته‌بندی فیلتر می‌کند، اما `HAVING` شرط را پس از `GROUP BY` روی مجموعه‌ها (مثلاً `HAVING SUM("TotalAmount") > 1000`) می‌سنجد.

### خواندن `EXPLAIN ANALYZE` و ناهنجاری‌های ACID

- **`EXPLAIN ANALYZE` در PostgreSQL:** پلن واقعی (`actual time` و `rows`) را نشان می‌دهد؛ دیدن `Seq Scan` روی جدول میلیونی یعنی نبود یا استفاده‌نشدن ایندکس، در حالی که `Index Scan` و `Index Only Scan` مستقیم به کلید می‌روند.
- **ناهنجاری‌های ACID:** `Dirty Read` (خواندن تغییر نهایی‌نشده که در PostgreSQL رخ نمی‌دهد)، `Non-Repeatable Read` (تغییر یک ردیف در خواندن دوم) و `Phantom Read` (تغییر مجموعه ردیف‌های شرط) است؛ پایهٔ `Read Committed` اولی را می‌بندد و **`IsolationLevel.RepeatableRead`** ثبات کامل گزارش را حفظ می‌کند.

### کوئری خام امن (`FromSqlInterpolated` در برابر `FromSqlRaw`) و مرجع `CSJ18`

اگر در `.NET` ناچار به نوشتن SQL خام هستی، الحاق رشته درون `FromSqlRaw($"... '{status}'")` یک حفرهٔ **SQL Injection** است؛ همیشه از `FromSqlInterpolated($"SELECT ... = {status}")` استفاده کن تا مقادیر به‌صورت پارامتر (`@p0`) ارسال شوند.

برای مرور تله‌های پیشرفتهٔ `EF Core` از فصل `CSJ18` یادآوری می‌شود: به‌جای `.Include()` کامل و بروز کوئری `N+1`، از **`.Select(...)`** مستقیم به DTO استفاده کن و در مسیرهای خواندنی `IQueryable` پیش از `Where`، `Take` و `ToListAsync()` آن را نبند؛ همچنین در نیازهای بدون Tracking جدول `Users` بین `AsNoTracking` و `AsNoTrackingWithIdentityResolution()` و هنگام دو کلکسیون هم‌زمان بین `AsSplitQuery` و تراکنش امن تعادل برقرار کن.""",
            """
// مقایسهٔ ساخت SQL خام پرریسک با رشتهٔ پارامتردار و پروجکشن پیش از ToList:
string userStatusInput = "Paid' OR '1'='1";
string unsafeConcatSql = $"SELECT * FROM Orders WHERE Status = '{userStatusInput}'";
string safeParameterizedSql = "SELECT * FROM Orders WHERE Status = @p0";

var orders = new[] { (Id: 1, Status: "Open", Payload: "دادهٔ حجیم..."), (Id: 2, Status: "Closed", Payload: "آرشیو") }.AsQueryable();
var light = orders.Where(x => x.Status == "Open").Select(x => new { x.Id, x.Status }).ToList();

Console.WriteLine("UnsafeHasInjectedOr=" + unsafeConcatSql.Contains("OR '1'='1"));
Console.WriteLine("SafeUsesParameter=" + safeParameterizedSql.Contains("@p0") + $", Count={light.Count}");
""",
            """
UnsafeHasInjectedOr=True
SafeUsesParameter=True, Count=1
""",
            "الحاق مستقیم ورودی کاربر در `FromSqlRaw`، بی‌توجهی به `Seq Scan` در `EXPLAIN ANALYZE`، یا فراخوانی `.ToListAsync()` پیش از `.Where(...)` و `.Take(...)` که کل جدول را در حافظه می‌کشد.",
            "بگو فرق `FromSqlRaw($\"... '{status}'\")` با `FromSqlInterpolated($\"... {status}\")` در SQL ارسالی به PostgreSQL چیست و کدام ناهنجاری بین `Read Committed` و `Repeatable Read` حذف می‌شود.",
            "اولی متن خام تزریق‌پذیر می‌سازد ولی دومی مقدار را به پارامتر `@p0` می‌بندد؛ `Repeatable Read` هم مانع `Non-Repeatable Read` بین دو `SELECT` یک تراکنش می‌شود.",
            ["raj11-projection-choice"],
            resume_index=0,
            after_text="""اما خطر بعدی درون `POST` است: چرا تقریباً تمام تازه‌کارها در جلوگیری از ثبت رکورد تکراری با `AnyAsync` باگ هم‌زمانی می‌سازند؟""",
        ),
        session(
            "مسابقهٔ درج تکراری در `Unique Constraint` (چرا `AnyAsync` کافی نیست!) و مرز تراکنش",
            "رفع Race Condition در ثبت ایمیل/کد یکتا با Unique Index در دیتابیس + نگاشت دقیق خطا به 409 Conflict",
            """### ضدالگوی رایج مصاحبه: چک کردن تکراری بودن فقط با `AnyAsync`!

توسعه‌دهنده‌ای در `POST /api/users` می‌نویسد:
```csharp
if (await db.Users.AnyAsync(u => u.Email == req.Email, ct))
    return TypedResults.Conflict();
db.Users.Add(newUser);
await db.SaveChangesAsync(ct);
```
چه بلایی در تولید رخ می‌دهد؟ کاربر روی دکمه دو بار سریع کلیک می‌کند (یا دو درخواست هم‌زمان از کلاینت می‌رسند). هر دو درخواست **هم‌زمان** `AnyAsync` را صدا می‌زنند؛ در آن میلی‌ثانیه هنوز هیچ‌کدام ذخیره نکرده‌اند، پس **هر دو `false` می‌گیرند** و هر دو با ایمیل یکسان `Add` می‌شوند و در دیتابیس ذخیره می‌شوند (یا اگر Index یکتا باشد، دومی با استثنای `500 Internal Server Error` کرش می‌کند)!

### راه‌حل قطعی Production-Grade

1. **اولین و مهم‌ترین سنگر، دیتابیس است:** همیشه در EF Core روی فیلد یکتا **`HasIndex(u => u.Email).IsUnique()`** بگذار تا غیرممکن باشد دو سطر هم‌زمان درج شوند.

### ساختار `Clustered` vs `Non-Clustered Index`، دام `Key Lookup` و انتخاب Primary Key

- **`Clustered Index`:** ترتیب فیزیکی خودِ سطرهای جدول روی دیسک است (در SQL Server پیش‌فرض Primary Key، در PostgreSQL دستور `CLUSTER`). هر جدول حداکثر **یک** `Clustered Index` دارد؛ بنابراین اگر کلید اصلی را `Guid.NewGuid()` تصادفی بگذاری، درج‌های جدید وسط صفحات B-Tree فرو می‌روند و **Page Fragmentation** می‌سازند — همیشه برای کلید جدید از `long` ترتیبی یا **`Guid.CreateVersion7()`** (.NET 9/10) استفاده کن.
- **`Non-Clustered Index` + `INCLUDE`:** یک درخت B-Tree جداگانه است که کلید ایندکس و اشاره‌گر به سطر را نگه می‌دارد؛ اگر کوئری ستونی خارج از کلید ایندکس بخواهد (`TotalAmount` در لیست سفارش‌ها)، دیتابیس مجبور به **`Key Lookup`** اضافی روی سطر اصلی می‌شود مگر با `INCLUDE (...)` آن را به **Covering Index** تبدیل کنی.
2. **گرفتن دقیق خطای یکتایی از دیتابیس و نگاشت به `409 Conflict`:** `AnyAsync` را می‌توان به‌عنوان بررسی سریع اولیه (`Fast-fail` یعنی رد کردن زودهنگام پیش از کار اضافه) نگه داشت، اما حتماً خطای `DbUpdateException` مربوط به نقض کلید یکتا (مانند کد خطای `23505` در PostgreSQL یا `2601/2627` در SQL Server) را با فیلتر استثنا (**`catch (DbUpdateException ex) when (IsUnique(ex))`**) **بگیر و به `409 Conflict` (با ProblemDetails) تبدیل کن**, نه `500`!
3. **مرز تراکنش، سطح ایزولاسیون و Transactional Outbox:** هر اکشن نوشتنِ استاندارد، تغییر اصلی را در یک `SaveChangesAsync` اتمیک ببندد و هرگز داخل تراکنش طولانی دیتابیس فراخوانی شبکه (مثل `_httpClient.PostAsJsonAsync` به سرویس بیرونی!) انجام ندهد چون `Connection Pool` اشغال شده و **Deadlock** رخ می‌دهد. اگر خواندن چندگانه نباید وسط تراکنش عوض شود از سطح ایزولاسیون **`IsolationLevel.RepeatableRead`** کمک بگیر و پیام رویداد را درون همان تراکنش در جدول **`Outbox`** بنویس تا Worker پس‌زمینه ارسال کند.""",
            """
// شبیه‌سازی Race Condition بدون قید یکتای دیتابیس در برابر داشتن قید یکتا -> 409:
var emailIndex = new HashSet<string>(StringComparer.OrdinalIgnoreCase);

Console.WriteLine("Thread A: " + TryRegisterUser("ali@corp.io", emailIndex));
Console.WriteLine("Thread B: " + TryRegisterUser("ali@corp.io", emailIndex));

static string TryRegisterUser(string email, HashSet<string> dbUniqueIndex)
{
    // شبیه‌سازی INSERT اتمیک با Unique Index در PostgreSQL/SQL Server:
    bool inserted = dbUniqueIndex.Add(email);
    return inserted
        ? "201 Created -> User committed by DB unique constraint"
        : "409 Conflict (ProblemDetails) -> Unique index caught concurrent duplicate!";
}
""",
            """
Thread A: 201 Created -> User committed by DB unique constraint
Thread B: 409 Conflict (ProblemDetails) -> Unique index caught concurrent duplicate!
""",
            "اکتفا به `if (await db.AnyAsync(...))` بدون تعریف `UNIQUE INDEX` در دیتابیس، یا رها کردن `DbUpdateException` ناشی از ایندکس یکتا تا به عنوان خطای ۵۰۰ ثبت شود.",
            "توضیح بده چرا قرار دادن `await _emailClient.SendAsync(...)` وسط یک `BeginTransactionAsync` در دیتابیس خطرناک است.",
            "باز ماندن قفل‌های تراکنش دیتابیس در زمان انتظار شبکهٔ بیرونی و کاهش شدید توان عملیاتی یا رخ دادن Timeout / Deadlock.",
            ["raj11-unique-bug"],
            resume_index=1,
            after_text="""موضوع سوم و فوق‌العاده حیاتیِ لایهٔ داده: اگر کاربر وسط یک گزارش ۵ ثانیه‌ای تب مرورگر را ببندد یا اتصال را قطع کند، دیتابیس تو هنوز مشغول کار است مگر اینکه **`CancellationToken`** را درست وصل کنی!""",
        ),
        session(
            "عبور `CancellationToken` تا دیتابیس و مدیریت لغو بدون خطای ۵۰۰ کاذب (`499`)",
            "تزریق HttpContext.RequestAborted تا EF Core و HttpClient، تشخیص OperationCanceledException و گزارش وضعیت ۴۹۹",
            """### چرا `CancellationToken ct` باید پارامتر ثابت اکشن‌ها باشد؟

تصور کن کاربر روی دکمهٔ ساخت یک گزارش سنگین ۵ ثانیه‌ای کلیک می‌کند و ۱ ثانیه بعد صفحه را Refresh یا می‌بندد؛ حالا مرورگر درخواست را قطع کرده است. اگر اکشن تو `CancellationToken ct` نگیرد (و به `ToListAsync(ct)` و متدهای سرویس‌ها نرساند)، سرور و دیتابیس تا ۴ ثانیهٔ بعد هم بیهوده CPU و کانکشن PostgreSQL را مصرف می‌کنند!

در ASP.NET Core کافی است در امضای متد کنترلر یا Minimal API یک پارامتر `CancellationToken ct` بگذاری؛ فریم‌ورک خودکار توکن **`HttpContext.RequestAborted`** را به آن متصل می‌کند.

### دو دام خطرناک هنگام کار با `CancellationToken`

- **دام ۱ (سقوط لاگ خطای ۵۰۰ بر اثر بستن مرورگر توسط کاربر!):** وقتی درخواست لغو می‌شود، متدهایی مثل `ToListAsync(ct)` یا `SaveChangesAsync(ct)` استثنای **`OperationCanceledException` (یا `TaskCanceledException`)** پرتاب می‌کنند. اگر `IExceptionHandler` ببیند `ex is OperationCanceledException && httpContext.RequestAborted.IsCancellationRequested` است (یعنی خود کلاینت قطع کرده، نه تایم‌اوت داخلیِ `HttpClient.Timeout` که `ex.InnerException is TimeoutException` می‌سازد!)، باید لاگ سطح Information بزند و کد قراردادی معروف وب‌سرور **Nginx** یعنی **`499 Client Closed Request`** (کد مشهور لاگ وب‌سرورها برای قطع اتصال کلاینت، هرچند کد رسمی IANA نیست) را ثبت و برگرداند نه هشدار `500`!
- **دام ۲ (پاس دادن `ct` به دستوراتِ حیاتی مالی پس از کسر وجه!):** وقتی عملیات اصلی مثل پرداخت انجام شده و فقط خط بعدی ثبت رسید در دیتابیس است، دیگر `HttpContext.RequestAborted` را به ذخیرهٔ رسید پاس نده؛ وگرنه اگر کاربر دقیقاً همان نیم‌ثانیه صفحه را ببندد، پرداخت انجام شده اما رسید ذخیره نمی‌شود! برای عملیات نهایی تعهدآور از `CancellationToken.None` یا جریان Outbox استفاده کن.""",
            """
using Microsoft.AspNetCore.Http;

using var cts = new CancellationTokenSource();
cts.Cancel(); // شبیه‌سازی بسته شدن مرورگر توسط کاربر وسط کوئری

int status = await SimulateReportEndpoint(cts.Token);
Console.WriteLine($"Final HTTP outcome when client aborted: {status}");

static async Task<int> SimulateReportEndpoint(CancellationToken ct)
{
    try
    {
        await Task.Delay(5000, ct); // شبیه‌سازی کوئری سنگین دیتابیس
        return StatusCodes.Status200OK;
    }
    catch (OperationCanceledException) when (ct.IsCancellationRequested)
    {
        return 499; // Client Closed Request - بدون هشدار خطای 500
    }
}
""",
            """
Final HTTP outcome when client aborted: 499
""",
            "عبور ندادن `CancellationToken` از اکشن به لایه‌های سرویس و دیتابیس، یا برگرداندن خطای `500 Internal Server Error` وقتی خود کلاینت اتصال را قطع کرده است.",
            "موردی را مثال بزن که در آن نباید `HttpContext.RequestAborted` را به متد `SaveChangesAsync` بدهی و توضیح بده چرا.",
            "پس از موفقیت یک فراخوانی تعهدآور مثل شارژ بانکی، نباید با قطع ناگهانی تب کاربر ذخیرهٔ وضعیت موفقیت در دیتابیس لغو شود و ناهماهنگی بسازد.",
            ["raj11-cancel-blank", "raj11-explain"],
            resume_index=2,
            after_text="""فصل ۱۲ به معرفی استاندارد مدرن **API Versioning و تولید مستندات OpenAPI بومی دات‌نت ۹/۱۰ (+ Scalar)** می‌پردازد.""",
        ),
    ],
    activities=[
        choice_act(
            "raj11-projection-choice",
            "کاهش کوئری و مصرف حافظه در فهرست‌گیری",
            "برای نمایش جدولی از ۵۰ تیکت که تنها به `Id`، `Title` و «تعداد کامنت‌ها» نیاز دارد، کدام الگو در EF Core بهینه‌ترین و امن‌ترین است؟",
            [
                "`.AsNoTracking().Select(t => new TicketRowDto(t.Id, t.Title, t.Comments.Count())).ToListAsync(ct)`",
                "`.Include(t => t.Comments).ToListAsync()` و سپس ساخت DTO درون حافظه برای امنیت کامل",
                "گرفتن همهٔ تیکت‌ها با `ToListAsync()` و سپس گرفتن `.Count()` کامنت هر کدام درون حلقه `foreach`",
                "فعال کردن Lazy Loading سراسری روی جدول تیکت‌ها تا هر جا لازم شد خودکار کوئری بزند",
            ],
            [0],
            [
                "",
                "`Include` تمام متن‌ها و ستون‌های کامل هر کامنت را بیهوده از دیتابیس به رم سرور می‌آورد.",
                "فراخوانی جداگانه در حلقه `foreach` دقیقاً همان باگ سنگین `N+1` است.",
                "Lazy Loading در وب‌API معمولاً به انفجار `N+1` و چرخه‌های JSON منجر می‌شود.",
            ],
            "فقط دقیقاً همان ستون‌ها و شمارشی که نیاز داری در SQL محاسبه و به DTO نگاشت شود.",
            "استفاده از `.Select(...)` مستقیم به DTO در یک کوئری واحد فقط `Id`، `Title` و `COUNT` کامنت را برمی‌گرداند و کل `N+1` و آوردن فیلدهای حجیم را حذف می‌کند.",
        ),
        bug_line_act(
            "raj11-unique-bug",
            "پیدا کردن باگ هم‌زمانی یا خطای ۵۰۰ درج تکراری در لایهٔ داده",
            "با وجود ایندکس یکتای DB روی `Tag.Code`، کدام خط در این اکشن باعث می‌شود وقتی دو درخواست هم‌زمان کد یکسان بفرستند، بررسی اولیه را رد کنند و درخواست دوم بدون نگاشت `DbUpdateException` خطای پیش‌بینی‌نشدهٔ `500` بدهد؟",
            """
[HttpPost]
public async Task<IActionResult> CreateTag(string code, CancellationToken ct)
{
    if (await _db.Tags.AnyAsync(t => t.Code == code, ct))
        return Conflict();
    _db.Tags.Add(new Tag { Code = code });
    await _db.SaveChangesAsync(ct);
    return Created($"/tags/{code}", null);
}
""",
            7,
            "چک کردن دستی در سطر ۴ دو درخواست هم‌زمان را نمی‌گیرد؛ جایی که واقعاً برخوردِ یکتایی در دیتابیس منفجر می‌شود را پیدا کن.",
            "وقتی دو درخواست هم‌زمان از `AnyAsync` عبور کنند، `SaveChangesAsync(ct)` بدون مدیریت `DbUpdateException` مربوط به قید یکتا خطای SQL (`23505`/`2601`) را تبدیل به `500` می‌کند؛ پس باید استثنای قید یکتا را گرفت و به `409 Conflict` نگاشت.",
            "try { await _db.SaveChangesAsync(ct); } catch (DbUpdateException ex) when (IsUniqueViolation(ex)) { return Conflict(); }",
        ),
        fill_blank_act(
            "raj11-cancel-blank",
            "غیرفعال‌سازی ردیاب تغییرات برای مسیرهای خواندنی",
            "اگر در کنترلر بخش خواندنِ Entityها نیازی به `SaveChanges` نداری و می‌خواهی EF Core مصرف رم و CPU برای Snapshot گرفتن را کنار بگذارد، کدام متد را در زنجیره اضافه می‌کنی؟",
            """
var entities = await _db.Tickets
    .___()
    .Where(t => t.Status == TicketStatus.Open)
    .ToListAsync(ct);
""",
            "AsNoTracking",
            ["AsNoTracking"],
            "نام متد EF Core برای غیرفعال کردن ChangeTracker را بنویس",
            "از نامش مشخص است یعنی «بدون ردگیری».",
            "افزودن `.AsNoTracking()` (در کوئری‌هایی که خروجی مستقیماً به Entity نگاشت می‌شود) تغییرهای Change Tracker را غیرفعال کرده و سرعت و مصرف حافظه را بهبود می‌بخشد.",
        ),
        explain_act(
            "raj11-explain",
            "مدیریت متوازن CancellationToken و استثناهای لغو",
            "توسعه‌دهنده‌ای در پروژه ۱) پارامتر `CancellationToken ct` را از اکشن به `SaveChangesAsync(ct)` در مرحلهٔ نهایی پس از پرداخت بانکی داده و ۲) در لاگ Production هزاران خطای `500` با نام `TaskCanceledException` پر شده است! هر دو مشکل را چطور توضیح و اصلاح می‌کنی؟",
            [
                "جلوگیری از لغو بخشِ ذخیرهٔ تعهدآور پس از موفقیت درگاه با `CancellationToken.None` یا الگوی Outbox",
                "در نظر گرفتن این نکته که لغو درخواست توسط مرورگر کلاینت خطای ۵۰۰ سرور نیست؛ گرفتن `OperationCanceledException` در `IExceptionHandler` وقتی `ct.IsCancellationRequested` است",
                "برگرداندن کد غیر۵۰۰ (مانند `499 Client Closed Request`) بدون ثبت Alert بحرانی",
            ],
            "هر دو ایراد و راه‌حل دقیقشان را بنویس",
            "روی تفاوت عملیاتِ قابل‌لغو (خواندن گزارش) با عملیاتِ پس از تعهد بیرونی، و تفکیک قطع اتصال کلاینت از باگ سرور تمرکز کن.",
            "تشخیص زمان استفاده نکردن از RequestAborted و حذف آلارم‌های جعلی ۵۰۰ یکی از نشانه‌های تجربهٔ واقعی مهندس بک‌اند است.",
            "اولاً بعد از آنکه تراکنش بانکی موفق شده، نباید اجازه بدهیم بسته شدن مرورگر کاربر باعث لغوِ ذخیرهٔ رسید در دیتابیس و ناسازگاری مالی شود؛ پس آن `SaveChangesAsync` حیاتی را با `CancellationToken.None` (یا درون Outbox پس از ثبت اولیه) انجام می‌دهیم و `RequestAborted` را برای کوئری‌های خواندنی و مراحل پیش از تعهد نگه می‌داریم. دوماً وقتی کاربر اتصال را قطع کند `TaskCanceledException` با `ct.IsCancellationRequested == true` رخ می‌دهد؛ `IExceptionHandler` باید این حالت را به‌عنوان قطع ارتباط عادی کلاینت بشناسد، بدون هشدار خطای ۵۰۰ لاگ Info بزند و `499` برگرداند.",
        ),
    ],
    job_ready=job_ready_meta(
        problem_solved="حذف انفجار کوئری‌های `N+1`، توقف درج داده‌های تکراری در ترافیک هم‌زمان (`409 Conflict` به‌جای `500`) و آزادسازی فوری Thread و کانکشن دیتابیس هنگام قطع ارتباط کاربر.",
        when_not_to_use="برای عملیات‌هایی که بعد از تایید یک سرویس بیرونی حتماً باید در دیتابیس محلی ثبت شوند (`Commitment`), عبور دادن `HttpContext.RequestAborted` اشتباه است و باید `CancellationToken.None` استفاده شود.",
        prerequisites_note="بخش دادهٔ API با تکیه بر DI و EF Core پس از `RAJ08..RAJ10`.",
        review_deep_summary="برای لیست‌ها با `.Select(...)` مستقیم به DTO پروجکت کن تا هم `N+1` از بین برود و هم تغییرناپذیری سبک بماند (در نبود Projection حتماً `AsNoTracking()` بگذار). برای یکتایی (ایمیل/کد تکراری)، هرگز به `AnyAsync()` تنها تکیه نکن؛ همیشه Unique Index در DB بساز و نقض آن را به `409` نگاشت کن. `CancellationToken ct` را تا کوئری‌های خواندنی برسان و `OperationCanceledException` ناشی از قطع اتصال کلاینت را در `499` جمع کن نه `500`.",
        red_flags=[
            "اعتماد صرف به `if (await db.AnyAsync(...))` بدون قید یکتا در دیتابیس برای جلوگیری از تکراری‌ها",
            "گذاشتن تراکنش دیتابیس (`BeginTransaction`) دورِ یک فراخوانی HTTP به سرویس ایمیل یا درگاه پرداخت",
            "ثبت `500 Internal Server Error` در مانیتورینگ وقتی کاربر وسط لود صفحه آن را می‌بندد (`RequestAborted`)",
        ],
        project_checklist=[
            "تمامی متدهای `GET` فهرست و جزئیات در **Ticketing API** را با `.Select(...)` Projection یا `.AsNoTracking()` و پاس دادن `CancellationToken ct` بازبینی کن.",
            "در `ExceptionHandler` بررسی کن که `OperationCanceledException` زمانی که `context.RequestAborted.IsCancellationRequested` است به `499` (نه `500`) مپ شود.",
        ],
        interview=interview_challenge(
            "چالش سه‌گانه لایهٔ داده: باگ هم‌زمانِ `AnyAsync`، مشکل `N+1` و سیل خطاهای ۵۰۰ هنگام بستن مرورگر",
            "در پیک ترافیک سایت ۳ مشکل گزارش شده: ۱) برخی ایمیل‌ها با کد ۵۰۰ دیتابیس برمی‌خورند چون هم‌زمان از `AnyAsync` رد شده‌اند؛ ۲) لیست ۱۰۰ تیکت باعث ۱۰۱ کوئری SQL می‌شود؛ ۳) وقتی کاربران اینترنت بدی دارند و صفحه را می‌بندند، پنل Alert با هزاران خطای ۵۰۰ `TaskCanceledException` قرمز می‌شود! راه‌حل دقیق هر سه چیست؟",
            """
// Audit these 3 lines:
if (await _db.Users.AnyAsync(u => u.Email == email)) return Conflict();
var list = await _db.Tickets.ToListAsync(); // then accesses t.Comments.Count in mapper
""",
            [
                "اگر یک عملیات مهمِ غیرقابل‌بازگشت مانند ثبت لاگ تراکنش بانکیِ موفق پس از پاسخ درگاه اجرا شود، آیا درست است `HttpContext.RequestAborted` را به آن پاس بدهیم؟",
            ],
            "۱) برای یکتایی ایمیل/کلید، `AnyAsync` به تنهایی در ترافیک هم‌زمان دچار Race Condition است: دو ترد هم‌زمان `false` می‌گیرند. حتماً باید در دیتابیس **Unique Index** بگذاریم و هنگام `SaveChangesAsync`، `DbUpdateException` مربوط به نقض کلید یکتا (مثل کد `23505` در Postgres یا `2601/2627` در SQL Server) را به **`409 Conflict`** نگاشت کنیم. ۲) ۱۰۱ کوئری دقیقاً **`N+1` Query** است (معمولاً به‌علت Lazy Loading هنگام مپینگ یا کوئری در حلقه)؛ راه‌حل استفاده از **DTO Projection با `.Select(t => new TicketDto(t.Id, t.Comments.Count()))`** است که همه را با یک SQL سبک می‌خواند و همزمان از سربار Change Tracking هم خلاص می‌شویم (`AsNoTracking` برای موجودیت‌های فقط خواندنی). ۳) `TaskCanceledException` وقتی رخ می‌دهد که کلاینت صفحه را بسته و `HttpContext.RequestAborted` فعال شده است؛ در `IExceptionHandler` باید چک کنیم اگر `ex is OperationCanceledException && ctx.RequestAborted.IsCancellationRequested` بود، هشدار خطای ۵۰۰ نسازد و وضعیت **`499`** برگرداند. اما پس از پایان موفقِ پرداخت در درگاه بیرونی، برای ذخیرهٔ رسید در DB **نباید** `RequestAborted` پاس بدهیم (`CancellationToken.None` می‌دهیم) تا کاربر با بستن فوری تب باعث از دست رفتن رسید نشود.",
            [
                rubric_item("تشخیص Race Condition در AnyAsync و ارائهٔ Unique Index دیتابیس + نگاشت DbUpdateException به 409", 35, "توجیه اینکه چک دو خط بالاتر AnyAsync همیشه کافی است"),
                rubric_item("رفع N+1 با DTO Projection مستقیم (`.Select`) و شناخت اثر `AsNoTracking`", 35, "توصیه به فعال‌سازی Lazy Loading یا لود کردن کل جدول با `Include` بدون نیاز"),
                rubric_item("تشخیص `OperationCanceledException` روی `RequestAborted` (مپ به 499 نه 500) و ندادن آن به عملیاتِ پس از تعهد", 30, ""),
            ],
        ),
    ),
)


RAJ12 = ra_unit(
    12,
    2,
    "نسخه‌بندی API (Versioning) و مستندات OpenAPI بومی در .NET 9/10 + Scalar",
    "تغییر Breaking vs Non-Breaking؛ روش‌های Versioning (URI Path، Header، Query، Media Type و اثر روی Cache/CDN)؛ پکیج Asp.Versioning.Http و سربرگ‌های Deprecation و Sunset؛ Microsoft.AspNetCore.OpenApi + Scalar به جای Swashbuckle و امنیت docs در Production",
    "تکامل ایمن API بدون شکستن اپ‌های موبایل قدیمی و مستندسازی مدرن با ابزار رسمی Microsoft.AspNetCore.OpenApi در .NET 10",
    "در `.NET 9/10` مایکروسافت پشتیبانی خودکار از `Swashbuckle` را با پکیج بومی `Microsoft.AspNetCore.OpenApi` جایگزین کرده و **Scalar** محبوب‌ترین رابط جایگزین Swagger UI شده است! هم این تغییر مهم را می‌آموزی و هم استراتژی حرفه‌ای API Versioning را.",
    prerequisites=["RAJ04", "RAJ07"],
    example="""
using Microsoft.AspNetCore.Http;

var ctx = new DefaultHttpContext();
// شبیه‌سازی پاسخ یک Endpoint نسخه ۱ با سربرگ‌های استاندارد منسوخ‌سازی:
ctx.Response.Headers["api-supported-versions"] = "1.0, 2.0";
ctx.Response.Headers["api-deprecated-versions"] = "1.0";
ctx.Response.Headers["Deprecation"] = "@1767225600"; // RFC 9745 Unix timestamp
ctx.Response.Headers["Sunset"] = "Wed, 31 Dec 2026 23:59:59 GMT";

foreach (var h in ctx.Response.Headers)
    Console.WriteLine($"{h.Key}: {h.Value}");
""",
    example_output="""
api-supported-versions: 1.0, 2.0
api-deprecated-versions: 1.0
Deprecation: @1767225600
Sunset: Wed, 31 Dec 2026 23:59:59 GMT
""",
    sessions=[
        session(
            "تغییر Breaking در برابر Non-Breaking و چهار روش API Versioning",
            "جلوگیری از خراب شدن کلاینت‌های موبایل با افزودن ایمن فیلدها، و انتخاب بین URI Path، Header، Query و Media Type",
            """### قانون اول تکامل API: اگر نمی‌شکند، نسخهٔ جدید نساز!

اپلیکیشن موبایل کاربر ممکن است ماه‌ها آپدیت نشود! پس دانستن اینکه کدام تغییر **غیرمخرب (Non-Breaking)** و کدام **مخرب (Breaking)** است حیاتی است:

- **Non-Breaking (ایمن، بدون نیاز به `v2`):** اضافه کردن یک **فیلد اختیاری** به خروجی JSON، اضافه کردن یک Endpoint جدید، یا افزودن فیلتر اختیاری در Query String.
- **Breaking (مخرب، نیازمند نسخهٔ جدید `v2`):** حذف یا تغییر نام فیلد، تغییر تایپ فیلد (عدد به رشته)، اجباری کردن یک فیلد ورودی جدید، یا تغییر معنای کد وضعیت خروجی.

### مقایسهٔ چهار روش نسخه‌بندی با `Asp.Versioning.Http` و نکتهٔ `Vary`

| روش Versioning | مثال عینی | مزیت اصلی | ایراد / نکتهٔ مصاحبه |
| --- | --- | --- | --- |
| **URI Path (محبوب‌ترین)** | `/api/v1/tickets` و `/api/v2/tickets` | شفاف، تست راحت با لینک، کش و CDN بلافاصله جدا نگه می‌دارد | از نظر تئوری REST خالص آدرسِ یک منبع عوض شده است |
| **Header-based** | `X-Api-Version: 2.0` | URI منبع خالص می‌ماند | اگر CDN/Proxy فراموش کنند **`Vary: X-Api-Version`** را بگذارند (سربرگ **`Vary`** به کش‌های میانی می‌گوید کلید کش را بر پایهٔ این هدر تفکیک کن!)، کش نسخه‌ها قاطی می‌شود! |
| **Query String** | `/api/tickets?api-version=2.0` | قابل افزودن اختیاری به لینک | شلوغ شدن پارامترها و دشواری در بعضی Gatewayها |
| **Media Type (Content Negotiation)** | `Accept: application/vnd.ticketing.v2+json` | کاملاً وفادار به REST بدون دستکاری URI یا افزودن هدر سفارشی | تست مرورگر سخت‌تر و نیازمند **`Vary: Accept`** در کش‌هاست |

```csharp
// پیکربندی واقعی پکیج Asp.Versioning.Http برای Minimal API (خواندن نسخه از URL، و در مسیر بی‌نسخه از هدر):
builder.Services.AddApiVersioning(options =>
{
    options.DefaultApiVersion = new ApiVersion(1, 0);
    options.AssumeDefaultVersionWhenUnspecified = true;
    options.ReportApiVersions = true; // ارسال خودکار api-supported-versions و api-deprecated-versions
    options.ApiVersionReader = ApiVersionReader.Combine(
        new UrlSegmentApiVersionReader(),
        new HeaderApiVersionReader("X-Api-Version"));
});

var vSet = app.NewApiVersionSet().HasApiVersion(new ApiVersion(1, 0)).Build();
app.MapGet("/api/v{version:apiVersion}/tickets", () => TypedResults.Ok()).WithApiVersionSet(vSet).MapToApiVersion(1.0);
// برای پشتیبانی از هدر X-Api-Version می‌توانی مسیر بدون پیشوند /api/tickets را هم به همین vSet وصل کنی!
```

```output
// خروجی ساختار: تمام نسخه‌های مجاز و منسوخ به‌طور خودکار در هدرهای استاندارد پاسخ گزارش می‌شوند
```

### اطلاع‌رسانی محترمانهٔ حذف نسخهٔ قدیمی (`Deprecation` و `Sunset`)

وقتی `v2` را عرضه کردی، یک‌باره `v1` را خاموش نکن! در پاسخ‌های `v1` سربرگ‌های استاندارد `Deprecation`، `Sunset` و `ReportApiVersions = true` (`api-deprecated-versions`) بفرست و از روی لاگ، ترافیک `v1` را رصد کن.""",
            """
// ارزیابی تغییرات قرارداد DTO پیش از انتشار:
Console.WriteLine("Add optional 'tags' to response => Breaking=" + IsBreakingChange("add_optional_output"));
Console.WriteLine("Rename 'title' to 'subject'     => Breaking=" + IsBreakingChange("rename_field"));
Console.WriteLine("Require 'phone' in POST input   => Breaking=" + IsBreakingChange("add_required_input"));

static bool IsBreakingChange(string kind) => kind switch
{
    "add_optional_output" or "add_optional_query_filter" => false,
    _ => true
};
""",
            """
Add optional 'tags' to response => Breaking=False
Rename 'title' to 'subject'     => Breaking=True
Require 'phone' in POST input   => Breaking=True
""",
            "تغییر نام فیلد یا اجباری کردن فیلد جدید روی همان نسخهٔ `v1` جاری، یا استفاده از Header Versioning بدون تنظیم سربرگ `Vary` در سیستم کش.",
            "بگو اگر در تیمی تصمیم بگیرند Versioning را با هدر `X-Api-Version` انجام دهند، چه باگی ممکن است روی CDN / OutputCache رخ دهد و چطور حل می‌شود.",
            "قفل شدن یا مخلوط شدن کشِ نسخه ۱ و ۲ در Proxy/CDN و نیاز به اضافه کردن هدر `Vary: X-Api-Version` یا کش مستقل بر اساس نسخه.",
            ["raj12-breaking-choice"],
            resume_index=0,
            after_text="""حالا بریم سراغ تغییر بزرگ دات‌نت ۹ و ۱۰ در تولید قراردادها: **`Microsoft.AspNetCore.OpenApi` و Scalar به جای Swashbuckle**.""",
        ),
        session(
            "OpenAPI بومی در `.NET 9/10` (`Microsoft.AspNetCore.OpenApi`) + Scalar و امنیت Production",
            "آشنایی با جایگزینی مدرن Swashbuckle، هم‌خوانی OpenAPI با TypedResults و مسدودسازی مستندات در Production",
            """### OpenAPI چیست و چه چیزی در `.NET 9` و `.NET 10` عوض شد؟

**OpenAPI** استاندارد بین‌المللی تعریف قرارداد API به شکل فایل ماشین‌خوان JSON/YAML است (که ابزارهایی مثل کلاینت‌سازها و رابط گرافیکی مستندات از روی آن می‌خوانند). از `.NET 9` به بعد، مایکروسافت پکیج بیرونی `Swashbuckle.AspNetCore` را از قالب پیش‌فرض کنار گذاشت و تولید فایل را به بستهٔ بومی خود سپرد (از `.NET 10` با پیش‌فرض **OpenAPI 3.1**)؛ در عمل آن را کنار یک رابط سبک شخص‌ثالث می‌گذاریم:

- **`Microsoft.AspNetCore.OpenApi` (بومی مایکروسافت):** سازگار با `TypedResults`، Minimal API و **Source Generator** (تولیدکنندهٔ کد خودکار هنگام کامپایل بدون نیاز به Reflection زمان اجرا) برای تولید `openapi.json` (بدون UI داخلی). با **`options.AddDocumentTransformer(...)`** طرح **Bearer JWT** را به قرارداد می‌افزایی!
- **`Scalar.AspNetCore` (بستهٔ متن‌باز شخص‌ثالث):** رابط گرافیکی مدرن (`app.MapScalarApiReference()`) برای تست آنلاین و تولید کد کلاینت!

```csharp
using Microsoft.AspNetCore.Builder;
using Microsoft.Extensions.DependencyInjection;
using Microsoft.Extensions.Hosting;
using Scalar.AspNetCore;

var builder = WebApplication.CreateBuilder(args);
builder.Services.AddOpenApi("v1"); // تولید قرارداد v1 (دارای AddDocumentTransformer برای تنظیمات امنیت)

var app = builder.Build();
if (app.Environment.IsDevelopment())
{
    app.MapOpenApi();            // /openapi/v1.json
    app.MapScalarApiReference(); // مسیر پیش‌فرض /scalar (یا /scalar/v1 برای نسخه مشخص)
}
```

```output
// خروجی ساختار: فایل /openapi/v1.json و رابط گرافیکی Scalar فقط در محیط Development فعال می‌شوند
```

### نکتهٔ امنیتی مهم در مصاحبه

باز گذاشتنِ عمومی صفحهٔ Swagger / Scalar و حتی `/openapi/v1.json` در **Production** روی APIهای خصوصی شرکت، نقشهٔ کامل تمام Endpointهای ادمین، DTOها و فیلدهای سیستم را یک‌جا تقدیم مهاجم می‌کند (**Reconnaissance**)! همیشه یا آن را محدود به `app.Environment.IsDevelopment()` کن یا در محیط Staging پشت احراز هویت ادمین بگذار.

### تست روزمرهٔ Endpointها با فایل‌های `.http`

در کنار رابط تعاملی `Scalar`، تیم‌های بک‌اند کنار سورس یک فایل ساده با پسوند **`.http`** (قابل اجرا درون `VS Code`، `Visual Studio` و `Rider`) نگه می‌دارند تا با متغیر `@host` درخواست‌های نمونه و تست سریع رگرسیون مستقیم در گیت و ویرایشگر کنار کد بماند.""",
            """
using System.Text.Json;

// ساخت یک ساختار خلاصهٔ OpenAPI-compatible برای ثبت مستندات امن Endpoint:
var openApiEndpointMeta = new
{
    path = "/api/v1/tickets",
    method = "POST",
    responses = new Dictionary<string, string>
    {
        ["201"] = "TicketDetailsDto (Created)",
        ["400"] = "HttpValidationProblemDetails",
        ["409"] = "ProblemDetails (Duplicate)"
    }
};

Console.WriteLine(JsonSerializer.Serialize(openApiEndpointMeta, JsonSerializerOptions.Web));
""",
            """
{"path":"/api/v1/tickets","method":"POST","responses":{"201":"TicketDetailsDto (Created)","400":"HttpValidationProblemDetails","409":"ProblemDetails (Duplicate)"}}
""",
            "فعال گذاشتن `MapOpenApi()` / `UseSwaggerUI()` بدون شرط محیط یا بدون احراز هویت در سرور عمومی Production و یا مستند نکردن پاسخ‌های خطای `400/404/409` در OpenAPI.",
            "بگو دو دلیل فنی چرا در `.NET 9/10` مایکروسافت `Microsoft.AspNetCore.OpenApi` را به جای Swashbuckle پیش‌فرض کرد.",
            "کاهش وابستگی شخص ثالث (مشکلات نگهداری Swashbuckle)، سازگاری عمیق‌تر با Minimal API / TypedResults / Native AOT و پشتیبانی بومی دات‌نت.",
            ["raj12-openapi-blank"],
            resume_index=1,
            after_text="""در فصل ۱۳ از JSONهای ساده فراتر می‌رویم: **آپلود امن فایل‌های بزرگ بدون پر کردن رم، استریم SSE و پردازش کارهای طولانی با `202 Accepted` و Webhookها!**""",
        ),
    ],
    activities=[
        choice_act(
            "raj12-breaking-choice",
            "تشخیص تغییرات مخرب در قرارداد API",
            "نسخهٔ `v1` سیستم تیکتینگ روی هزاران گوشی موبایل نصب است. کدام تغییر زیر را می‌توانی ایمن روی همان `v1` منتشر کنی بدون اینکه نیازی به ساخت `v2` باشد؟",
            [
                "تغییر نام فیلد `title` در خروجی JSON به `subject` برای تمیزتر شدن کد",
                "اجباری کردن فیلد `nationalCode` در ورودی `POST /api/v1/tickets`",
                "افزودن یک فیلد اختیاری `slaUtc` به پاسخ JSON تیکت",
                "تغییر ساختار فیلد `priority` از رشته (`High`) به عدد (`2`)",
            ],
            [2],
            [
                "اپ‌های قدیمی به دنبال کلید `title` می‌گردند و با نبودنش دچار خطا می‌شوند.",
                "اپ‌های قدیمی هنگام ساخت تیکت این فیلد جدید را نمی‌فرستند و همگی خطای ۴۰۰ می‌گیرند!",
                "",
                "تغییر نوع داده (String به Int) دی‌سریالایزر کلاینت‌های تایپ‌ایستا را می‌شکند.",
            ],
            "تغییری Non-Breaking است که کلاینت‌های قدیمی همچنان بدون خطا با دادهٔ قبلی کار کنند.",
            "افزودن یک فیلد جدید به پاسخ JSON (به شرط حفظ فیلدهای قبلی) در کلاینت‌های استاندارد نادیده گرفته می‌شود و نسخه را نمی‌شکند.",
        ),
        fill_blank_act(
            "raj12-openapi-blank",
            "فعال‌سازی مستندات اوپن‌ای‌پی‌آی بومی دات‌نت مدرن",
            "در `.NET 9/10` بدون نصب Swashbuckle، برای تولید فایل رسمی `/openapi/v1.json` جای خالی را در `Program.cs` پر کن.",
            """
var builder = WebApplication.CreateBuilder(args);
builder.Services.___();

var app = builder.Build();
if (app.Environment.IsDevelopment())
    app.MapOpenApi();
""",
            "AddOpenApi",
            ["AddOpenApi"],
            "متد ثبت سرویس بومی OpenAPI را بنویس",
            "جفت مستقیمِ `app.MapOpenApi()` روی `builder.Services` است.",
            "`builder.Services.AddOpenApi()` تولید مستندات OpenAPI را بومی و مستقیم درون ASP.NET Core فعال می‌کند و همراه با `TypedResults` خروجی دقیقی می‌سازد.",
        ),
    ],
    job_ready=job_ready_meta(
        problem_solved="تکامل روان سرویس‌ها در کنار هم بدون از کار انداختن نسخه‌های قدیمی کلاینت‌های موبایل، به‌علاوهٔ تولید مستندات دقیق و امن با ابزار بومی `.NET 9/10`.",
        when_not_to_use="در یک API داخلی کاملاً بسته که خودت کنترل هم‌زمان بک‌اند و یک تک‌فرانت‌اند را (با Deploy یکپارچه) داری، اضافه کردن سربار نگهداری چند نسخهٔ هم‌زمان معمولاً غیرضروری است.",
        prerequisites_note="بر پایهٔ DTO قرارداد (`RAJ04`) و Endpoint Routing (`RAJ07`).",
        review_deep_summary="فقط برای تغییرات Breaking (حذف/تغییر نام/تایپ فیلد یا اجباری کردن ورودی تازه) نسخهٔ جدید بساز؛ افزودن فیلد اختیاری به پاسخ ایمن است. نسخه‌بندی Path (`/api/v1/`) برای کش و کلاینت شفاف‌ترین است و Header (`X-Api-Version`) نیازمند توجه به `Vary` است. هنگام حذف نسخه از `Deprecation` و `Sunset` استفاده کن. در `.NET 9/10` پکیج رسمی `Microsoft.AspNetCore.OpenApi` + `Scalar` جایگزین مدرن Swashbuckle است و در Production نباید بدون کنترل دسترسی باز بماند.",
        red_flags=[
            "ایجاد تغییرات Breaking روی `v1` زنده (حذف یا تغییر نوع فیلد) به جای انتشار `v2`",
            "استفاده از نسخه‌بندی Header بدون ست کردن `Vary` در لایه کش/CDN",
            "باز گذاشتن عمومی مستندات Swagger/Scalar/OpenAPI برای API خصوصی در Production",
        ],
        project_checklist=[
            "به **Ticketing API** پکیج `Microsoft.AspNetCore.OpenApi` (و در محیط Development رابط Scalar) را اضافه کن و از نمایش تمام `TypedResults` خطا و موفقیت مطمئن شو.",
            "مسیرهای Ticketing را با پیشوند `/api/v1/tickets` استاندارد کن و سربرگ‌های پشتیبانی نسخه را در تست بررسی کن.",
        ],
        interview=interview_challenge(
            "استراتژی API Versioning، تغییرات غیرمخرب و ابزار مستندسازی `.NET 10`",
            "اپلیکیشن موبایل شرکت روی نسخه ۱ کار می‌کند و نمی‌توانیم همهٔ کاربران را مجبور به آپدیت اجباری کنیم. می‌خواهیم هم فیلد `assigneeName` را به خروجی تیکت اضافه کنیم و هم نوع فیلد `status` را از عدد `1` به آبجکت ساختاریافته تبدیل کنیم! کدام به `v2` نیاز دارد، کدام روش Versioning برای CDN امن‌تر است و وضعیت Swagger در `.NET 10` چیست؟",
            """
// Candidate changes on GET /api/v1/tickets/{id}:
// A) Add optional property "assigneeName": "Sara"
// B) Change "status": 1 -> "status": { "code": "OPEN", "color": "green" }
""",
            [
                "قبل از خاموش کردن کامل `/api/v1/` بعد از شش ماه، چه سربرگ‌های استانداردی را به پاسخ‌های نسخه ۱ اضافه می‌کنی؟",
            ],
            "افزودن فیلد اختیاری `assigneeName` به خروجی JSON یک تغییر **Non-Breaking** است (کلاینت‌های قدیمی فیلد ناشناخته را نادیده می‌گیرند) و در همان `v1` قابل انجام است؛ اما تبدیل `status` از عدد به آبجکت ساختاریافته یک تغییر **Breaking** است چون دی‌سریالایزر کلاینت‌های قدیمی می‌شکند؛ بنابراین حتماً باید نسخهٔ `/api/v2/tickets` ساخته شود. در انتخاب بین URI Path (`/api/v2/...`) و Header Versioning (`X-Api-Version: 2`)، روش URI Path برای کش‌های CDN و دیباگ بسیار امن‌تر و شفاف‌تر است چون هر نسخه URI یکتا دارد؛ ولی روش Header نیازمند تنظیم دقیق هدر `Vary` است تا کش نسخه‌ها مخلوط نشود. در `.NET 9/10` مایکروسافت به جای Swashbuckle از پکیج بومی **`Microsoft.AspNetCore.OpenApi`** (هم‌خوان با `TypedResults` و سریع‌تر) همراه رابط مدرن **Scalar** استفاده می‌کند که در Production برای جلوگیری از Reconnaissance باید محدود یا قفل شود. پیش از خاموش کردن `v1` هم سربرگ‌های استاندارد **`Deprecation`**، **`Sunset`** (تاریخ دقیق قطع) و `api-deprecated-versions` را ارسال می‌کنیم.",
            [
                rubric_item("تفکیک درست تغییر Non-Breaking (افزودن فیلد اختیاری) از Breaking (تغییر تایپ status نیازمند v2)", 35, "اجباری دانستن نسخه ۲ برای افزودن یک فیلد اختیاری یا تغییر دادن تایپ status روی v1 زنده"),
                rubric_item("تحلیل فنی URI Path در برابر Header Versioning (اثر مستقیم روی Cache/CDN و هدر Vary)", 30, "بی‌اطلاعی از ریسک قاطی شدن کش در Header Versioning"),
                rubric_item("شناخت `Microsoft.AspNetCore.OpenApi` + Scalar در .NET 9/10 و سربرگ‌های `Deprecation`/`Sunset`", 35, ""),
            ],
        ),
    ),
)


RAJ13 = ra_unit(
    13,
    2,
    "فایل‌های بزرگ، استریم (Range / SSE) و کارهای زمان‌بر ناهمزمان (202 + Webhooks)",
    "خطر حافظهٔ IFormFile روی فایل ۵۰۰ مگابایتی vs استریم MultipartReader vs Presigned S3/Blob URLs؛ امنیت Path Traversal، Magic Bytes، MaxRequestBodySize و nosniff؛ 206 Partial Content و SSE (TypedResults.ServerSentEvents) در .NET 10؛ Polling vs SSE vs WebSockets؛ الگوی 202 Accepted + Webhooks (امضای HMAC روی timestamp.body + ضد Replay + Idempotency)",
    "طراحی آپلود بدون پر کردن رم سرور و اجرای پردازش‌های چنددقیقه‌ای بدون Timeout با کمک الگوی ۲۰۲ و Webhook امن",
    "اگر آپلود فایل ۱ گیگابایتی یا ساخت گزارش ۳ دقیقه‌ای اکسل را وسط یک Request معمولی HTTP بنویسی، یا رم سرور منفجر می‌شود یا `504 Gateway Timeout` می‌گیری! اینجا راهکار استاندارد صنعتی آن را می‌آموزی.",
    prerequisites=["RAJ03", "RAJ08", "RAJ11"],
    example='''
using System.Security.Cryptography;
using System.Text;

var secret = Encoding.UTF8.GetBytes("whsec_ticketing_prod_secret");
var payload = """{"event":"ticket.exported","ticketId":42}""";
long ts = 1780000000;

string sig = ComputeHmac(secret, ts, payload);
bool verified = VerifyHmac(secret, ts, payload, sig, nowUnix: 1780000060);
bool oldReplay = VerifyHmac(secret, ts, payload, sig, nowUnix: 1780000600);
bool tampered = VerifyHmac(secret, ts, """{"event":"ticket.exported","ticketId":99}""", sig, nowUnix: 1780000060);
bool badHex = VerifyHmac(secret, ts, payload, new string('z', 64), nowUnix: 1780000060);

Console.WriteLine($"Signature valid={verified}, OldReplay rejected={!oldReplay}, Tampered rejected={!tampered}, BadHex safe={!badHex}");

static string ComputeHmac(byte[] key, long timestamp, string body) =>
    Convert.ToHexStringLower(HMACSHA256.HashData(key, Encoding.UTF8.GetBytes($"{timestamp}.{body}")));

static bool VerifyHmac(byte[] key, long timestamp, string body, string? providedHex, long nowUnix)
{
    if (Math.Abs(nowUnix - timestamp) > 300 || string.IsNullOrEmpty(providedHex) || providedHex.Length != 64)
        return false;
    byte[] actual;
    try { actual = Convert.FromHexString(providedHex); }
    catch (FormatException) { return false; }

    var expected = HMACSHA256.HashData(key, Encoding.UTF8.GetBytes($"{timestamp}.{body}"));
    return CryptographicOperations.FixedTimeEquals(expected, actual);
}
''',
    example_output="""
Signature valid=True, OldReplay rejected=True, Tampered rejected=True, BadHex safe=True
""",
    sessions=[
        session(
            "آپلود فایل: `IFormFile` در برابر استریم `MultipartReader` و معماری Presigned URLs",
            "پرهیز از پر شدن رم و دیسک با فایل‌های بزرگ، استفاده از S3 Presigned URL و بستن رخنهٔ Path Traversal",
            """> **به زبان ساده:** اگر کاربری فایل ۵۰۰ مگابایتی می‌فرستد یا گزارشی چند دقیقه طول می‌کشد، نباید رم سرور پر شود یا ارتباط HTTP قفل بماند؛ فایل را مستقیم به انبار ابری بفرست و برای گزارش طولانی رسید پیگیری (`202`) بده.

### مشکل `IFormFile` روی فایل‌های بزرگ (تلهٔ رم و Buffering!)

استفاده از `IFormFile` برای عکس پروفایل ۱ مگابایتی کاملاً ساده و خوب است. اما اگر بگذاری کاربران ویدیو یا ضمیمهٔ ۵۰۰ مگابایتی تیکت را با `IFormFile` بفرستند، ASP.NET Core مجبور است کل فایل را پیش از ورود به متد در حافظه یا فایل موقت دیسک Buffered کند و رشته‌های درخواست (`Thread`/Connection) برای مدت طولانی اشغال می‌مانند!

### دو جایگزین مقیاس‌پذیر برای فایل‌های حجیم

1. **استریم مستقیم در سرور (`MultipartReader`):** بایت‌به‌بایت بخش‌های فرم را از `HttpRequest.Body` می‌خواند و مستقیم به دیسک یا فضای ذخیره‌سازی ابری منتقل می‌کند بدون اینکه کل ۵۰۰ مگابایت یک‌جا وارد رم شود! نکتهٔ ASP.NET Core: در کنترلرها برای جلوگیری از بافر خودکار باید یک صفت سفارشی `IResourceFilter` مانند `[DisableFormValueModelBinding]` بسازی (صفت آمادهٔ توکار نیست)، اما در Minimal API با خواندن مستقیم `HttpRequest` این سربار از اساس وجود ندارد.
2. **بهترین معماری (Presigned S3 / Object Storage URL):** کلاینت از API تو فقط یک **آدرس امضاشدهٔ موقت (Presigned PUT URL)** با عمر ۵ دقیقه‌ای و سقف سایز مشخص می‌گیرد، سپس **فایل را مستقیم به فضای ذخیره‌سازی اشیا (Object Storage مانند MinIO / S3 / Azure Blob) آپلود می‌کند** و اصلاً پهنای باند و Threadهای وب‌API تو را اشغال نمی‌کند!

### چهار قید امنیتی و ظرفیتی آپلود که نباید فراموش کنی

- **Path Traversal (`../../appsettings.json`):** هرگز از `file.FileName` کاربر برای ذخیره روی دیسک استفاده نکن! همیشه خودت نام یکتا (`Guid.NewGuid() + ".bin"`) تولید کن و فایل‌های آپلودشده را داخل ریشهٔ اجرای برنامه (`wwwroot`) ذخیره و اجرا نکن.
- **بررسی جادویی بایت‌ها (Magic Bytes):** مهاجم می‌تواند یک فایل مخرب `.exe` یا `.html` را تغییر نام داده و با پسوند `.png` بفرستد؛ فقط به پسوند و `Content-Type` اعتماد نکن و چند بایت ابتدایی فایل را چک کن. هنگام سرو کردن فایل دانلودی نیز هدرهای **`X-Content-Type-Options: nosniff`** و `Content-Disposition: attachment` بگذار تا مرورگر فایل آپلودی را به عنوان HTML/XSS (تزریق و اجرای اسکریپت مخرب در مرورگر) اجرا نکند!
- **سقف بدنهٔ Kestrel (`MaxRequestBodySize`):** برای کنترل اندازه با صفت `[RequestSizeLimit(10_485_760)]` سقف ۱۰ مگابایت بگذار؛ تنها در مسیرهای استریم مستقیم (`MultipartReader`) از `[DisableRequestSizeLimit]` کنترل‌شده استفاده کن.
- **دانلود بازه‌ای (`206 Partial Content`) و کنترل دسترسی (`BOLA`):** برای دانلود ویدیو با `Results.File(..., enableRangeProcessing: true)` ادامهٔ دانلود فعال می‌شود؛ همچنین پیش از دانلود مستقیم یا صدور `Presigned URL` حتماً مالکیت و `TenantId` را کنترل کن تا رخنهٔ **`BOLA`** رخ ندهد.""",
            """
// ایمن‌سازی نام فایل برای جلوگیری از Path Traversal (../../etc/passwd):
string attackerName = "../../wwwroot/evil.exe";
string cleanExtension = Path.GetExtension(Path.GetFileName(attackerName));
bool allowedExt = cleanExtension is ".png" or ".pdf";
string safeStorageKey = $"{Guid.NewGuid():N}.dat";

Console.WriteLine($"AllowedExt={allowedExt}, Stored safely as random key={safeStorageKey.Length > 20}");
""",
            """
AllowedExt=False, Stored safely as random key=True
""",
            "پذیرفتن `IFormFile` بدون سقف حجم روی سرور برای فایل‌های چندصد مگابایتی، یا چسباندن `Path.Combine(dir, file.FileName)` بدون تغییر نام یکتا.",
            "بگو چرا دادن یک `Presigned URL` با اعتبار ۵ دقیقه به کلاینت برای آپلود فایل ۳۰۰ مگابایتی تیکت به Object Storage خیلی بهتر از آپلود از طریق خود وب‌API است.",
            "حذف مصرف پهنای باند، رم و اشغال Threadهای سرور API توسط ترافیک سنگین باینری و واگذاری انتقال مستقیم به سرویس ذخیره‌سازی.",
            ["raj13-upload-choice"],
            resume_index=0,
            after_text="""حالا به سراغ بخش دوم فصل می‌رویم: اگر تولید گزارش یا پردازش ویدیو ۳ دقیقه طول بکشد چه کار کنیم تا مرورگر و Proxy وسط کار `504` ندهند؟""",
        ),
        session(
            "کارهای طولانی: `202 Accepted` + Polling، استریم `SSE` (.NET 10) و امنیت Webhooks",
            "طراحی چرخهٔ Polling بدون Timeout، ارسال رخداد لحظه‌ای با SSE، و ایمن‌سازی Webhook با امضای HMAC و Idempotency",
            """### قانون زمان در HTTP: هر درخواست سنگین را از حلقهٔ پاسخ فوری خارج کن!

در وب، Reverse Proxyهایی مثل Nginx یا Cloudflare معمولاً بعد از ۳۰ تا ۶۰ ثانیه ارتباط بی‌پاسخ را قطع و **`504 Gateway Timeout`** می‌دهند. بنابراین ساخت گزارش ۱۰۰ هزار تیکتی نباید منتظر بماند!

### الگوی اول: **`202 Accepted` + Polling vs SSE (.NET 10) vs WebSockets**

1. کلاینت می‌فرستد `POST /api/reports/tickets-export`.
2. سرور فقط درخواست را ثبت و در صف پس‌زمینه (`Channel<T>` یعنی صف ناهمزمان درون‌پروسسی، یا Worker با Hangfire/RabbitMQ) می‌اندازد و در ۵۰ میلی‌ثانیه پاسخ **`202 Accepted`** به همراه هدر `Location: /api/reports/jobs/991` برمی‌گرداند (سپس کلاینت با `GET /api/reports/jobs/991` وضعیت را می‌پرسد: تا پایان کار `200 OK` با `{"status":"Running","progress":60}` و پس از آماده‌شدن لینک دانلود یا `303 See Other` می‌گیرد!).
3. برای پیگیری نتیجه، سه انتخاب داری: **Polling** (درخواست‌های دوره‌ای به آدرس `Location` با هدر `Retry-After`)، **SSE (`Server-Sent Events` روی HTTP معمولی با `text/event-stream`)** برای استریم یک‌طرفه از سرور با **`TypedResults.ServerSentEvents(...)` در `.NET 10`** (پشت Nginx هدر **`X-Accel-Buffering: no`** بفرست و با `Last-Event-ID` ادامه بده!)، یا **WebSockets** برای ارتباط دوطرفه!

```csharp
app.MapGet("/api/reports/jobs/{id}/events", (CancellationToken ct) =>
    TypedResults.ServerSentEvents(StreamProgressAsync(ct), eventType: "progress"));
```

```output
// خروجی ساختار: .NET 10 به‌صورت بومی فرمت استاندارد text/event-stream را روی IAsyncEnumerable خروجی می‌دهد
```

### الگوی دوم: اطلاع‌رسانی رویدادمحور با **Webhooks** (و ۳ لایهٔ امنیت آن!)

وقتی سیستم بیرونی (مثل درگاه پرداخت) می‌خواهد خودش هنگام تغییر وضعیت خبرت کند، از **Webhook** استفاده می‌کند. چون این آدرس در اینترنت باز است، از **HMAC (کد اصالت‌سنجی متقارن پیام)** استفاده می‌کنیم: فرستنده و سرور یک راز مشترک (`Secret`) دارند و هش SHA-256 آن را روی متن پیام می‌سازند (در فصل ۱۴ امضای نامتقارن `RS256` را می‌بینی). باید سه لایهٔ زیر رعایت شوند:

1. **امضای متقارن روی `$"{timestamp}.{rawBody}"` (HMAC-SHA256)، خواندن خام بدنه و چرخش کلید بدون قطعی:** ابتدا با **`Request.EnableBuffering()`** و `new StreamReader(Request.Body, leaveOpen: true)` متن بایت‌به‌بایت خام را بخوان و `Request.Body.Position = 0` بگذار (تا JSON تغییر نکند و باز هم قابل Deserialize باشد!). سپس با **`CryptographicOperations.FixedTimeEquals`** روی کلید فعلی یا کلید قبلی چک کن (برخلاف **`SequenceEqual`** که روی اولین بایت ناهمخوان متوقف می‌شود و زمان را لو می‌دهد، و با **Dual-Secret Rotation** هر دو کلید موقع چرخش پذیرفته می‌شوند تا **Timing Attack** خنثی شود).
2. **ممانعت از Replay Attack:** هدر Timestamp را چک کن (پیام بیش از ۵ دقیقه قدیمی نباشد؛ چون Timestamp داخل خود امضا آمده قابل دستکاری نیست و تکرار درون همین پنجرهٔ ۵ دقیقه‌ای هم با لایهٔ ۳ خنثی می‌شود!).
3. **پردازش Idempotent با `eventId` و پاسخ سریع `200/202`:** دریافت‌کننده اول رویداد را ذخیره و فوری پاسخ سریع بدهد تا فرستنده دوباره همان Webhook را Retry نکند، و در صورت دریافت تکراری `eventId` عملیات را تکرار نکند.
4. **ثبت قابل‌اعتماد با Transactional Outbox و سطح ایزولاسیون DB:** هنگام تغییر وضعیت سفارش و نیاز به ارسال رویداد بیرونی، پیام رویداد را در همان تراکنش محلی جدول `Outbox` بنویس؛ برای هم‌خوانی تراکنش‌ها سطح ایزولاسیون PostgreSQL/SQL را میان **`Read Committed`** (پیش‌فرض)، **`Repeatable Read`** (جلوگیری از تغییر ردیفِ خوانده‌شده در طول تراکنش) و **`Serializable`** آگاهانه انتخاب کن.""",
            """
using Microsoft.AspNetCore.Http;

// چرخهٔ عمر پاسخ 202 Accepted برای کار غیرهمزمان گزارش‌گیری:
var jobId = "job-991";
var ctx = new DefaultHttpContext();
ctx.Response.StatusCode = StatusCodes.Status202Accepted;
ctx.Response.Headers.Location = $"/api/exports/{jobId}";
ctx.Response.Headers.RetryAfter = "5";

Console.WriteLine($"Status={ctx.Response.StatusCode} | PollAt={ctx.Response.Headers.Location} | RetryAfter={ctx.Response.Headers.RetryAfter}s");
""",
            """
Status=202 | PollAt=/api/exports/job-991 | RetryAfter=5s
""",
            "طول دادن پاسخ `POST` برای ساخت فایل اکسل ۳ دقیقه‌ای، یا مقایسهٔ رشتهٔ امضای Webhook با `==` معمولی و رها کردن احتمال تکرار رویداد هنگام Retry.",
            "بگو اگر دریافت‌کنندهٔ Webhook قبل از تمام کردن یک پردازش ۱۰ ثانیه‌ایِ سنگین پاسخ `200 OK` ندهد چه مشکلی پیش می‌آید و راه‌حل چیست.",
            "Timeout در سرویس ارسال‌کننده و ارسال مکرر (Retry Storm) همان Webhook؛ راه‌حل تایید صحت امضا، درج سریع در صف داخلی (با کنترل یکتای `EventId`) و برگرداندن آنی `200/202` است.",
            ["raj13-webhook-match", "raj13-hmac-blank"],
            resume_index=1,
            after_text="""عالی! فاز ۲ نیز با تسلط بر پایپ‌لاین، Routing، مدل‌بایندینگ، لایهٔ داده و کارهای زمان‌بر کامل شد. در فاز ۳ وارد قلب **امنیت API و OWASP API Top 10** می‌شویم!""",
        ),
    ],
    activities=[
        choice_act(
            "raj13-upload-choice",
            "انتخاب معماری امن برای آپلود ضمیمه حجیم",
            "کاربران قرار است فایل‌های لاگ و ویدیو تا حجم ۵۰۰ مگابایت را روی تیکت آپلود کنند و می‌خواهیم سرور API زیر بار ترافیک سنگین باینری کم حافظه نیاورد. کدام معماری بهترین انتخاب است؟",
            [
                "ارسال `Presigned Upload URL` کوتاه‌عمر مستقیم به S3/Blob",
                "گرفتن فایل درون `List<IFormFile>` و تبدیل فوری کل آن به رشتهٔ Base64 در ساختار JSON",
                "افزایش زمان انتظار Kestrel به ۳۰ دقیقه تا درخواست `POST` معمولی با `byte[]` کامل شود",
                "ذخیرهٔ مستقیم فایل با نام اصلی `file.FileName` کاربر درون پوشهٔ `wwwroot/uploads` سرور",
            ],
            [0],
            [
                "",
                "تبدیل به Base64 حجم داده را ۳۳٪ بیشتر کرده و رم و **GC** (`Garbage Collector`: جمع‌آوری‌کنندهٔ خودکار حافظه) را با آرایه‌های غول‌پیکر در حافظهٔ اشیای بزرگ نابود می‌کند!",
                "نگه داشتن کانکشن‌ها و Threadها برای ۳۰ دقیقه منجر به قفل شدن سرویس و `504` در Proxy می‌شود.",
                "استفاده از `file.FileName` خام آسیب‌پذیری Path Traversal و ذخیرهٔ مستقیم زیر `wwwroot` خطر اجرای فایل مخرب می‌سازد.",
            ],
            "وقتی فایل لازم نیست از داخل حافظهٔ کد تجاری تو رد شود، مستقیم مسیر ابریِ امضاشده بده.",
            "الگوی `Presigned URL` بار شبکه، رم و پهنای باند انتقال باینری را از سرور API به S3/Blob Storage منتقل می‌کند؛ در سمت خود سرور هم نام فایل همیشه تصادفی (نه `FileName` کاربر) تولید می‌شود.",
        ),
        match_act(
            "raj13-webhook-match",
            "اتصال هر نیاز غیرهمزمان یا استریم به الگوی صحیح",
            "هر سناریو را به الگوی ارتباطی استاندارد آن متصل کن.",
            [
                "تولید و دانلود فایل گزارش مالی پس از ۳ دقیقه محاسبه",
                "پخش تدریجی پاسخ چت یا پیشرفت لحظه‌ای یک Job به سمت کلاینت (یک‌طرفه)",
                "ارسال پیام رویداد پرداخت از سرور بانکی به سرور ما همراه تایید اصالت",
                "ادامهٔ دانلود ویدیوی قطع‌شده با خواندن از بایت ۱٬۰۰۰٬۰۰۰ به بعد",
            ],
            [
                "Webhook + HMAC-SHA256",
                "206 Partial Content (Range)",
                "202 Accepted + Polling Location",
                "SSE (Server-Sent Events / text/event-stream)",
            ],
            [2, 3, 0, 1],
            "کار سنگین غیرفوری -> ۲۰۲، استریم یک‌طرفه متنی -> SSE، اطلاع‌رسانی سرور به سرور -> Webhook، و دانلود تکه به تکه -> Range ۲۰۶.",
            "شناخت دقیق ابزار جایگزین `POST` منتظرمانده و نحوهٔ ایمن کردن هر یک از آن‌ها برای طراحی سیستم‌های مقیاس‌پذیر الزامی است.",
        ),
        fill_blank_act(
            "raj13-hmac-blank",
            "مقایسه امضای دیجیتال وب‌هوک با زمان ثابت",
            "برای جلوگیری از حملهٔ تحلیل زمانی (Timing Attack) هنگام تطبیق هشِ دریافتیِ Webhook با هش محاسبه‌شده توسط سرور، جای خالی را با متد استاندارد .NET پر کن.",
            """
bool isValid = CryptographicOperations.___(expectedBytes, providedBytes);
""",
            "FixedTimeEquals",
            ["FixedTimeEquals"],
            "متد مقایسهٔ زمان‌ثابت آرایه‌های بایت در CryptographicOperations را بنویس",
            "این متد تمام بایت‌ها را در زمانی یکسان مقایسه می‌کند تا هکر از روی میلی‌ثانیه‌های تاخیر نتواند بایت درست را حدس بزند.",
            "`CryptographicOperations.FixedTimeEquals` مقایسهٔ امن و Constant-Time ارائه می‌دهد؛ برخلاف `SequenceEqual` که در اولین بایت ناهمخوان متوقف می‌شود.",
        ),
    ],
    job_ready=job_ready_meta(
        problem_solved="حذف انفجار رم در آپلودهای سنگین و حذف خطاهای `504 Timeout` در کارهای زمان‌بر، با معماری امنِ Presigned URL، پاسخ `202 Accepted`، استریم SSE و دریافت ایمن Webhook.",
        when_not_to_use="برای ارسال یک عکس پروفایل یا سند زیر ۲ مگابایت با سقف مشخص و نام تصادفی، `IFormFile` کافی و ساده است و نیاز به Presigned S3 نیست.",
        prerequisites_note="مکمل `RAJ03` (کدهای `202` و `206`) و `RAJ11` (مبحث Cancellation و مدیریت منابع).",
        review_deep_summary="برای فایل حجیم از `IFormFile` (بافر کردن در رم) پرهیز و با `MultipartReader` استریم یا ترجیحاً `Presigned URL` صادر کن؛ نام فایل را تصادفی (`Guid`) بگذار تا Path Traversal بسته شود. کارهای بالای چند ثانیه را با `202 Accepted` + `Location` Polling یا **SSE (`text/event-stream`)** انجام بده. در **Webhookها** حتماً امضای HMAC را با `CryptographicOperations.FixedTimeEquals` و زمان آن را (ضد Replay) بررسی و با کلید رویداد Idempotent پردازش کن.",
        red_flags=[
            "نگه داشتن درخواست HTTP به مدت ۵ دقیقه برای تمام شدن اکسل یا گزارش سنگین (خطر `504`)",
            "استفاده مستقیم از `IFormFile.FileName` داخل `Path.Combine` (حفرهٔ Path Traversal)",
            "قبول کردن Webhook بدون تایید امضای HMAC (`FixedTimeEquals`)، بدون بررسی Timestamp یا بدون محافظت در برابر ارسال تکراری",
        ],
        project_checklist=[
            "در **Ticketing API** یک Endpoint ساخت گزارش خروجی (`POST /api/reports/export`) بنویس که فوری `202 Accepted` و `Location` به مسیر پیگیری وضعیت Job برگرداند.",
            "مسیر آپلود ضمیمهٔ تیکت را بررسی کن که حجم و Magic Bytes را کنترل کند و با نام تصادفی `Guid` (هرگز `FileName` خام) ذخیره شود.",
        ],
        interview=interview_challenge(
            "معماری آپلود ۵۰۰ مگابایتی، کار پس‌زمینه `202 Accepted` و ایمن‌سازی Webhook",
            "دو چالش در سیستم گزارش شده: ۱) آپلود فایل‌های ۴۰۰ مگابایتی ضمیمهٔ تیکت با `IFormFile` رم سرور را پر می‌کند و اسم‌های خطرناکی مثل `../../test` دیده شده! ۲) گزارش‌گیری جامع تیکت‌ها ۲ دقیقه طول می‌کشد و در Nginx خطای `504` می‌دهد. چه طرحی ارائه می‌دهی و اگر سرویس بیرونی نتیجه را با Webhook اطلاع بدهد چطور آن را امن می‌کنی؟",
            """
// Current fragile upload + blocking report:
[HttpPost("export")] public async Task<IActionResult> Export(CancellationToken ct) => File(await GenerateHeavyZipAsync(ct), "application/zip");
""",
            [
                "اگر دریافت‌کنندهٔ Webhook از `SequenceEqual` به جای `CryptographicOperations.FixedTimeEquals` استفاده کند یا Event ID را نگه ندارد چه دو خطری ایجاد می‌شود؟",
            ],
            "۱) برای فایل ۴۰۰ مگابایتی باید استفاده از `IFormFile` را متوقف کنیم (چون پیش از ورود به اکشن کل فایل را بافر می‌کند): بهترین گزینه دادن یک **`Presigned Upload URL`** کوتاه‌عمر و محدود به حجم به کلاینت است تا مستقیم به S3/MinIO آپلود کند، یا در صورت اجبار سرور استریم با **`MultipartReader`**. نام فایل کاربر را هیچ‌وقت مستقیم در مسیر دیسک نمی‌گذاریم (`Guid` تولید و Magic Bytes فایل چک می‌شوند تا Path Traversal بسته بماند). ۲) گزارش ۲ دقیقه‌ای را از حلقهٔ درخواست HTTP خارج می‌کنیم: Endpoint با **`202 Accepted`** و هدر **`Location`** فوری برمی‌گردد؛ کار در صف پس‌زمینه می‌افتد و کلاینت وضعیت را Poll (یا با **SSE `text/event-stream`** دنبال) می‌کند تا لینک دانلود آماده شود. ۳) برای امنیت Webhook سه لایه می‌گذاریم: بررسی امضای `HMAC-SHA256` با `CryptographicOperations.FixedTimeEquals` (جلوگیری از **Timing Attack** در برابر `==`/`SequenceEqual`)، بررسی Timestamp (ممانعت از **Replay Attack**) و ذخیرهٔ `EventId` یکتا تا در Retryهای احتمالی عملیات تکراری رخ ندهد و پاسخ سریع `200/202` به فرستنده برگردد.",
            [
                rubric_item("حذف IFormFile برای فایل‌های ۴۰۰MB (ارائه Presigned URL یا MultipartReader) + دفاع در برابر Path Traversal", 35, "توجیه استفاده از `IFormFile` یا ذخیره با `FileName` کاربر پس از `Replace(\"../\", \"\")` ساده"),
                rubric_item("استفاده از الگوی `202 Accepted` + `Location` Polling / SSE برای حذف `504 Gateway Timeout`", 30, "پیشنهاد بالا بردن Timeout در Nginx به ۵ دقیقه"),
                rubric_item("سه لایه امنیت Webhook (HMAC + FixedTimeEquals ضد Timing، چک Timestamp ضد Replay و Idempotency با EventId)", 35, ""),
            ],
        ),
    ),
)

MODULES_P2 = [RAJ06, RAJ07, RAJ08, RAJ09, RAJ10, RAJ11, RAJ12, RAJ13]
