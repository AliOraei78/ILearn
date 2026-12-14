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


RAJ19 = ra_unit(
    19,
    4,
    "کش HTTP (Cache-Control / Vary) و کش خروجی سرور (OutputCache)",
    "کالبد Cache-Control (public، private، max-age، s-maxage، تفاوت کلیدی no-cache و no-store، stale-while-revalidate)؛ هدر Vary و نشت دادهٔ خصوصی؛ ASP.NET Core OutputCache vs ResponseCaching (تگ‌ها، EvictByTagAsync، Stampede Protection و رفتار با Authorization)",
    "کم کردن شدید بار دیتابیس روی ترافیک خواندنی با کش استاندارد HTTP و OutputCache بدون خطر لو رفتن تیکت یک کاربر به کاربر دیگر",
    "بیشترین خطای کشینگ در مصاحبه دربارهٔ معنی **`no-cache`** است: بیشتر افراد فکر می‌کنند اصلاً کش نکن، در حالی که برای جلوگیری کامل از ذخیره روی دیسک فقط **`no-store`** است! و چطور `OutputCache` جلوی کش شدن دادهٔ کاربر با `Authorization` را می‌گیرد؟",
    prerequisites=["RAJ03", "RAJ06", "RAJ10"],
    example="""
using Microsoft.Net.Http.Headers;

var publicCache = new CacheControlHeaderValue
{
    Public = true,
    MaxAge = TimeSpan.FromSeconds(60),
    SharedMaxAge = TimeSpan.FromMinutes(5)
};

var sensitiveNoStore = new CacheControlHeaderValue
{
    NoStore = true // ممنوعیت مطلق ذخیره روی دیسک و حافظه (بدون ترکیب متناقض no-cache)
};

Console.WriteLine("Public categories: " + publicCache);
Console.WriteLine("Private ticket/auth: " + sensitiveNoStore);
""",
    example_output="""
Public categories: public, max-age=60, s-maxage=300
Private ticket/auth: no-store
""",
    sessions=[
        session(
            "کالبد `Cache-Control` (تفاوت `no-cache` و `no-store`) و نشت با `Vary`",
            "تنظیم دقیق هدرهای کش برای کلاینت و CDN و پیشگیری از سرو شدن پاسخ خصوصی یک کاربر برای کاربر دیگر در Proxy",
            """### نقشهٔ ۳ لایهٔ کش پیش از تنظیم هدرها

در وب‌API سه لایه کش داریم: **۱) کش محلی مرورگر کلاینت**، **۲) کش مشترک CDN / Reverse Proxy میانی** و **۳) کش سمت سرور (`OutputCache` و در فصل بعد `HybridCache`/Redis)**. هدر `Cache-Control` کنترل دقیق لایهٔ اول و دوم را به‌عهده دارد!

### بزرگ‌ترین دام مصاحبهٔ HTTP Caching: `no-cache` در برابر `no-store`!

از اسم‌هایشان گول نخور! این دو دستور کاملاً فرق دارند:

- **`Cache-Control: no-cache`:** به مرورگر و Proxy اجازه می‌دهد پاسخ را **ذخیره کنند**، اما قبل از نشان دادن به کاربر **باید با سرور چک کنند (`ETag` / `If-None-Match` -> `304`)** که آیا نسخه عوض شده است یا نه!
- **`Cache-Control: no-store`:** تنها دستور سخت‌گیرانه‌ای است که می‌گوید **اصلاً هیچ نسخه‌ای را نه در رم و نه در دیسک ذخیره نکن** (الزامی برای داده‌های بانکی، پزشکی یا توکن‌ها!).

### چهار برچسب حیاتی دیگر در `Cache-Control`

| برچسب | معنی و کاربرد | خطر اگر اشتباه گذاشته شود |
| --- | --- | --- |
| **`public` vs `private`** | `public` اجازهٔ کش در CDN/Proxy مشترک بین کاربران می‌دهد؛ `private` فقط روی مرورگرِ همان یک کاربر | گذاشتن `public` روی پاسخ `GET /api/me` دادهٔ شخصی علی را برای رضا در CDN می‌فرستد! |
| **`max-age=60` / `s-maxage=300`** | `max-age` زمان اعتبار در مرورگر است و `s-maxage` مخصوص کش‌های میانی (`Shared Cache` / CDN) | اگر `s-maxage` باشد بر CDN اولویت می‌گیرد |
| **`stale-while-revalidate=30`** | اگر ۶۰ ثانیه تمام شد تا ۳۰ ثانیه همان کش قبلی را آنی نشان بده و پشت‌صحنه تازه کن | UX فوق‌العاده سریع بدون تاخیر بازسازی |
| **`Vary: Accept-Encoding, Accept`** | کلید کش را بر اساس مقادیر هدرهای مشخص تفکیک می‌کند | اگر JSON و XML با یک کلید کش شوند یکی به جای دیگری می‌رود؛ گذاشتن `Vary: User-Agent` هم کش CDN را تکه‌تکه و بی‌اثر می‌کند |""",
            """
// شبیه‌سازی تاثیر پرچم public در برابر private روی یک CDN مشترک:
Console.WriteLine("GET /api/public-faq (public, s-maxage=300) => Cached on CDN? True");
Console.WriteLine("GET /api/tickets/mine (private, no-store)   => Cached on CDN? False (Safe!)");
""",
            """
GET /api/public-faq (public, s-maxage=300) => Cached on CDN? True
GET /api/tickets/mine (private, no-store)   => Cached on CDN? False (Safe!)
""",
            "نوشتن `no-cache` به گمان اینکه دادهٔ محرمانه هیچ‌جا روی دیسک مرورگر نمی‌ماند، یا برگرداندن پاسخ دارای اطلاعات کاربر با `public` پشت CDN.",
            "با زبان ساده بگو چه اتفاقی می‌افتد وقتی یک `GET /api/my-profile` اشتباهاً هدر `Cache-Control: public, max-age=120` بگیرد و پشت Cloudflare/Nginx Cache باشد.",
            "ذخیرهٔ پروفایل کاربر اول درون Shared Cache و ارسال همان پاسخ محرمانه برای کاربر دوم که پس از او درخواست می‌دهد.",
            ["raj19-cachecontrol-choice"],
            resume_index=0,
            after_text="""حالا اگر بخواهیم سرورِ خودِ ASP.NET Core خروجی آمادهٔ یک Endpoint را در حافظه یا Redis نگه دارد، از `ResponseCaching` قدیمی استفاده کنیم یا `OutputCache`؟""",
        ),
        session(
            "چرا `OutputCache` بر `ResponseCaching` پیروز شد: تگ‌ها، `Evict` و محافظت Stampede",
            "ابطال انتخابی کش با EvictByTagAsync، رفتار امن با Authorization و جلوگیری از Cache Stampede",
            """### `ResponseCaching` قدیمی در برابر **`OutputCache`** مدرن (.NET 7 تا 10)

خیلی‌ها با این دو گیج می‌شوند!

- **`UseResponseCaching()` (قدیمی):** فقط از قوانین هدرهای HTTP کلاینت اطاعت می‌کند! یعنی اگر کلاینت کلید `F5` (یا `Cache-Control: no-cache`) بفرستد، **کلاً کش را دور می‌زند**؛ کنترل بر ابطال دستی ندارد و نمی‌داند تگ چیست!
- **`app.UseOutputCache()` (مدرن و پیشنهادی در `.NET 10`):** کنترل کاملِ **سمت سرور** دارد و مدیریت ترافیک API را پیش‌بینی‌پذیر می‌کند.

### سه قابلیت کلیدی `OutputCache` و مقایسهٔ داخل‌حافظه vs **Redis (`AddStackExchangeRedisOutputCache`)**

1. **ابطال هوشمند بر اساس Tag (`IOutputCacheStore.EvictByTagAsync`):** تمام دسته‌بندی‌ها و لیست‌های کش‌شده را با تگ `"tickets"` ذخیره می‌کنی؛ به محض ثبت تیکت تازه در `POST` با یک خط **`await cache.EvictByTagAsync("tickets", ct)`** کل لیست‌های کش‌شده فوری باطل می‌شوند!
2. **محافظت در برابر Cache Stampede (هجوم هم‌زمان):** اگر کش منقضی شود و هم‌زمان ۱٬۰۰۰ درخواست برسد، `OutputCache` قفل هوشمند می‌زند تا فقط **یک درخواست** به دیتابیس برود و بقیهٔ ۹۹۹ تای دیگر همان پاسخ تولیدشده را بگیرند!
3. **ایمنی پیش‌فرض در برابر `Authorization` و کلید تفکیک (`OutputCachePolicyBuilder` vs `IOutputCachePolicy`):** اگر درخواستی `Authorization` یا کوکی داشته باشد `OutputCache` کش نمی‌کند. روی مسیر عمومی با `OutputCachePolicyBuilder` همیشه پارامترهای Query را سفیدلیست کن (`SetVaryByQuery("status", "pageSize")`؛ هرگز `"*"` نگذار چون مهاجم با `?rand=1,2,3` حافظهٔ کش را پر و منفجر می‌کند — **Cache Exhaustion DoS**!). برای مسیر چندسازمانیِ احرازشده، پیاده‌سازی سفارشی `IOutputCachePolicy` درون `VaryByValues["tenant_id"]` می‌نویسد و با `AddStackExchangeRedisOutputCache` در چند پاد مشترک می‌شود:

```csharp
builder.Services.AddOutputCache(o =>
    o.AddPolicy("TicketsPublic", b => b.Expire(TimeSpan.FromMinutes(5)).SetVaryByQuery("status", "pageSize").Tag("tickets")));
app.UseOutputCache();
app.MapGet("/api/public/tickets", () => new[] { "Support" }).CacheOutput("TicketsPublic");
```

```output
// خروجی ساختار: کل پاسخ HTTP با محافظت Stampede و تگ مشترک «tickets» کش می‌شود
```""",
            """
// نمونه سیاست OutputCache با Tag، زمان انقضا و تفکیک بر اساس Query:
using Microsoft.AspNetCore.OutputCaching;

var tag = "tickets-list";
var varyQuery = new[] { "status", "pageSize" };
Console.WriteLine($"OutputCache Policy Tag={tag}, VaryByQuery=[{string.Join(", ", varyQuery)}], StampedeProtection=Enabled");
""",
            """
OutputCache Policy Tag=tickets-list, VaryByQuery=[status, pageSize], StampedeProtection=Enabled
""",
            "فراخوانی `AddResponseCaching` به امید ابطال تگ هنگام `POST`، یا فعال کردن کش روی Endpoint دارای `[Authorize]` با Policy سفارشی بدون تفکیک کلید کش بر اساس `UserId`/`TenantId`.",
            "توضیح بده چرا اگر یک `OutputCache` به‌صورت پیش‌فرض روی Endpoint محافظت‌شده با `[Authorize]` بگذاریم (بدون Policy اختصاصی)، سرور اصلاً پاسخ را کش نمی‌کند و چگونه می‌توانیم امن و درست بر اساس `TenantId` کش کنیم.",
            "قفل امنیتی پیش‌فرض در برابر هدر `Authorization` در `DefaultPolicy` و استفاده از `AddPolicy(..., b => b.Cache().VaryByValue(ctx => new KeyValuePair<string, string>(\"tenant_id\", ctx.User.FindFirstValue(\"tenant_id\") ?? \"anon\")), excludeDefaultPolicy: true)` (یا پیاده‌سازی `IOutputCachePolicy`) برای تفکیک کلید کش به ازای هر `TenantId`.",
            ["raj19-outputcache-blank", "raj19-evict-explain"],
            resume_index=1,
            after_text="""`OutputCache` کل خروجی آمادهٔ HTTP را در لبهٔ کنترلر نگه می‌دارد؛ اما برای کش کردن اشیا و نتایج میانی C# بین چندین کانتینر سرور چه کنیم؟ فصل ۲۰ سراغ **Redis و `.NET 9/10 HybridCache`** می‌رویم!""",
        ),
    ],
    activities=[
        choice_act(
            "raj19-cachecontrol-choice",
            "تفاوت کلیدی دستورهای کنترل کش مرورگر و CDN",
            "در API تیکتینگ یک Endpoint اطلاعاتِ تغییرپذیر مالیِ کاربر را برمی‌گرداند و نباید روی دیسک مرورگر یا هیچ Proxy میانی ذخیره شود. کدام `Cache-Control` درست است؟",
            [
                "`Cache-Control: no-cache` چون هرگونه ذخیرهٔ داده را در رم و دیسک مرورگر کاملاً ممنوع می‌کند",
                "`Cache-Control: private, public` چون `private` اثر `public` را خنثی کرده و فقط یک دقیقه می‌ماند",
                "`Cache-Control: max-age=0, public` چون زمان صفر داده را در CDN قابل کش اما بی‌اثر نگه می‌دارد",
                "`Cache-Control: no-store` چون هرگونه ذخیره در کش مرورگر و Proxy را قدغن می‌کند",
            ],
            [3],
            [
                "`no-cache` اجازهٔ ذخیرهٔ کپی روی دیسک را می‌دهد و فقط کلاینت را مجبور به چک دوباره (`ETag`) می‌کند!",
                "`public` و `private` متضادند و گذاشتن هر دو قرارداد نامعتبر است.",
                "گذاشتن `public` حتی با `max-age=0` روی دادهٔ حساس مالی اشتباه است چون ذخیرهٔ دیسکی رخ می‌دهد.",
                "",
            ],
            "فقط یک کلمه است که ذخیره کردن روی دیسک و حافظه را صددرصد قدغن می‌کند.",
            "`no-store` تنها دستور HTTP است که هیچ نسخه‌ای را هیچ‌جا ذخیره نمی‌کند؛ `no-cache` به معنای «ذخیره کن ولی پیش از نمایش با سرور Revalidate کن» است.",
        ),
        fill_blank_act(
            "raj19-outputcache-blank",
            "ابطال کش خروجی پس از تغییر منبع در سرور",
            "بعد از ثبت یک تیکت تازه در `POST /api/tickets`، جای خالی را با متد استاندارد `IOutputCacheStore` پر کن تا تمام خروجی‌های کش‌شدهٔ گروه `tickets` پاک شوند.",
            """
app.MapPost("/api/tickets", async (CreateTicketDto dto, IOutputCacheStore cache, CancellationToken ct) =>
{
    await SaveTicketAsync(dto, ct);
    await cache.___("tickets", ct);
    return TypedResults.Created("/api/tickets/1", dto);
});
""",
            "EvictByTagAsync",
            ["EvictByTagAsync"],
            "متد ابطال کش بر اساس Tag در IOutputCacheStore را بنویس",
            "این متد تمام ورودی‌های متصل به برچسب مشخص را به‌شکل گروهی ابطال می‌کند.",
            "`await cache.EvictByTagAsync(\"tickets\", ct)` تمام صفحات کش‌شدهٔ دارای تگ `tickets` را بلافاصله باطل می‌کند تا دادهٔ کهنه نمایش داده نشود.",
        ),
        explain_act(
            "raj19-evict-explain",
            "مقایسه OutputCache و ResponseCaching و جلوگیری از Cache Leak",
            "دو عضو تیم می‌خواهند لیست تیکت‌های هر شرکت (Multi-Tenant) را با `[Authorize]` در سمت سرور کش کنند. چرا `ResponseCaching` قدیمی ناکارآمد است و اگر با `OutputCache` یک سیاست سفارشی بنویسند بدون چه تنظیمی ممکن است تیکت‌های شرکت A برای شرکت B برگردد؟",
            [
                "نقص `ResponseCaching`: قابل‌دورزدن با هدر `no-cache` کلاینت، نبود ابطال با Tag و عدم پشتیبانی از Stampede Protection",
                "رفتار امن پیش‌فرض `OutputCache`: رد کردن کش روی درخواست‌های دارای `Authorization`",
                "الزام اضافه کردن تفکیک کلید کش (`VaryByValue` روی `TenantId` از توکن یا `VaryByHeader` کنترل‌شده) در صورت نوشتن Policy سفارشی برای مسیرهای احرازشده",
            ],
            "تفاوت این دو مکانیزم و نحوه تفکیک کلید کش را توضیح بده",
            "هم محدودیت‌های `ResponseCaching` را بگو و هم ریسک امنیت کلید کش در سیستم چندسازمانی.",
            "کش کردن بدون قرار دادن شناسهٔ شرکت/کاربر درون کلید کش خطرناک‌ترین باگ نشت داده در سیستم‌های کش‌شده است.",
            "`ResponseCaching` قدیمی از هدرهای کلاینت تبعیت می‌کند و با یک `Refresh` مرورگر دور زده می‌شود و قابلیت ابطال با Tag یا جلوگیری از Stampede ندارد؛ برعکس `OutputCache` سرور-محور است، `EvictByTagAsync` دارد و جلوی هجوم هم‌زمان را می‌گیرد. به‌طور پیش‌فرض `OutputCache` درخواست‌های دارای `Authorization` را کش نمی‌کند؛ پس اگر با ساخت `IOutputCachePolicy` کش را برای مسیرهای لاگین‌شده باز کردیم، حتماً باید **`tenantId` خوانده‌شده از Claims** را درون کلید کش (`VaryByValue`) بگذاریم تا پاسخ شرکت A هرگز با کلید خالی به شرکت B نرود.",
        ),
    ],
    job_ready=job_ready_meta(
        problem_solved="کاهش چشمگیر تاخیر پاسخ و فشار CPU/DB با کشینگ درست لایهٔ HTTP (`304`, `Cache-Control`) و کش سرور-محور `OutputCache` بدون خطر نشت اطلاعات خصوصی یا ارسال دادهٔ منقضی بعد از `POST/PATCH`.",
        when_not_to_use="برای Endpointهایی که داده‌های لحظه‌ایِ مخصوص تک‌تک کاربران دارند و مدام عوض می‌شوند (مانند آمار زندهٔ مالی هر لحظه)، کش `OutputCache` سودی ندارد یا بار ابطال مداومش بیشتر از خود کوئری است.",
        prerequisites_note="مکمل `ETag`/`If-None-Match` (`RAJ10`) و ترتیب پایپ‌لاین پس از `CORS`/`Auth` (`RAJ06`).",
        review_deep_summary="`no-cache` یعنی ذخیره کن اما پیش از مصرف با سرور چک کن (`304`); فقط `no-store` هیچ کجا ذخیره نمی‌کند. `public` مخصوص دادهٔ مشترک CDN و `private` مخصوص یک کاربر است. در `.NET 10` به جای `ResponseCaching` قدیمی از **`OutputCache`** استفاده کن که هم سرور-محور است، هم `EvictByTagAsync` دارد و هم محافظ **Cache Stampede** دارد. حواست باشد `UseOutputCache()` پس از Auth/Cors بیاید و در کش‌های احرازشده حتماً کلید کش را بر اساس `UserId`/`TenantId` تفکیک کنی.",
        red_flags=[
            "ادعای اینکه `Cache-Control: no-cache` جلوی ذخیره شدن اطلاعات حساس بانکی روی دیسک مرورگر را می‌گیرد",
            "باز کردن کش روی پاسخ خصوصی کاربر با `public` یا نوشتن Policy سفارشی `OutputCache` بدون کلید `UserId`/`TenantId`",
            "پیشنهاد `UseResponseCaching` به جای `UseOutputCache` برای کنترل و ابطال تگ‌های کش سمت سرور",
        ],
        project_checklist=[
            "روی Endpoint دسته‌بندی‌ها یا تنظیمات عمومی **Ticketing API** در `.NET 10` سیاست `OutputCache` با تگ مشخص و `Expire(TimeSpan.FromMinutes(5))` بگذار و هنگام تغییر با `EvictByTagAsync` باطلش کن.",
            "بررسی کن پاسخ‌های حساس کاربری هدر `Cache-Control: no-store` داشته باشند.",
        ],
        interview=interview_challenge(
            "کالبدشکافی `no-cache` vs `no-store`، `OutputCache` و فاجعهٔ نشت داده بین کاربران پشت CDN",
            "شرکتی برای سرعت بخشیدن به `GET /api/tickets/mine` هدر `Cache-Control: public, max-age=60` گذاشته و برای Endpoint حساس صورت‌حساب‌ها هم `no-cache` تنظیم کرده تا «اصلاً کش نشود». دو مشتری حالا دارند تیکت‌های همدیگر را می‌بینند! علت این باگ، معنای واقعی `no-cache` و مزیت استفاده از `OutputCache` چیست؟",
            """
// Broken headers:
app.MapGet("/api/tickets/mine", ...); // emits Cache-Control: public, max-age=60 behind CDN
app.MapGet("/api/billing/secret", ...); // emits Cache-Control: no-cache expecting NO disk storage
""",
            [
                "اگر روی یک سرور ASP.NET Core بخواهیم کل کش یک لیست تیکتِ عمومی را بلافاصله بعد از یک `POST` یا `DELETE` پاک کنیم، `ResponseCaching` این مشکل را چطور هندل می‌کند و `OutputCache` چطور؟",
            ],
            "فاجعهٔ دیده شدن تیکت یک مشتری توسط مشتری دیگر به دلیل گذاشتن **`public`** روی یک مسیر شخصی رخ داده است؛ Proxyها و CDNهای میانی وقتی `public` می‌بینند خروجی کاربر اول را ذخیره کرده و ۶۰ ثانیه به بقیه هم تحویل می‌دهند! مسیرهای خصوصی باید `private, no-store` یا کش سمت سرور تفکیک‌شده با کلید کاربر باشند. دوماً دربارهٔ **`no-cache`**: کلمهٔ گول‌زننده‌ای است! `no-cache` *اجازهٔ ذخیره شدن در حافظه/دیسک را می‌دهد* و صرفاً اجبار به Revalidation (`ETag` -> `304`) می‌گذارد؛ برای منع مطلق ذخیره روی دیسک در داده‌های محرمانه باید حتماً **`Cache-Control: no-store`** بگذاریم. دربارهٔ مقایسه: `ResponseCaching` قدیمی هیچ راهی برای ابطال سریع سمت سرور پس از `POST` ندارد و کلاینت می‌تواند با F5 دورش بزند؛ اما **`OutputCache`** کش را در خود سرور (یا Redis پشتیبانش) نگه می‌دارد، اجازه می‌دهد با **`IOutputCacheStore.EvictByTagAsync(\"tickets\", ct)`** بلافاصله بعد از تغییر باطل شود، از **Cache Stampede** جلوگیری می‌کند و درخواست‌های دارای `Authorization` را به شکل امن به صورت پیش‌فرض کش نمی‌کند.",
            [
                rubric_item("تشخیص نشت `public` بین کاربران روی CDN/Proxy و الزام `no-store` برای منع ذخیره محرمانه (نه `no-cache`)", 40, "ادعای اینکه `no-cache` جلوی هرگونه ذخیره روی دیسک و کش را می‌گیرد"),
                rubric_item("تبیین تفاوت دقیق `OutputCache` (تگ + EvictByTagAsync + محافظت Stampede + ایمنی پیش‌فرض Auth) با `ResponseCaching`", 35, "توجیه اینکه ResponseCaching هم ابطال تگ داخلی دارد"),
                rubric_item("ارائهٔ راه‌حل تفکیک کلید (`VaryByValue` روی `TenantId`/`UserId`) یا پرهیز از کش مشترک برای مسیر خصوصی", 25, ""),
            ],
        ),
    ),
)


RAJ20 = ra_unit(
    20,
    4,
    "کش توزیع‌شده (Redis) و .NET 9/10 HybridCache + مقابله با Stampede",
    "تفاوت IMemoryCache (مشکل چندکانتینری) و IDistributedCache / Redis (سریال‌سازی و Cache Stampede / Dogpile Effect)؛ معماری .NET 9/10 HybridCache (L1 + L2 + Coalescing ضد Stampede + Tag Invalidation)؛ الگوی Cache-Aside، ابطال و Negative Caching کوتاه‌عمر",
    "رفع تناقض کش بین سرورهای متعدد در Kubernetes و مهار هجوم هم‌زمان هزاران درخواست هنگام انقضای کش روی دیتابیس",
    "وقتی API روی دو کانتینر Docker پشت Load Balancer اجرا می‌شود، `IMemoryCache` به کابوس دادهٔ ناهمگون تبدیل می‌شود؛ و اگر کلید Redis یک لحظه منقضی شود، هزار درخواست با هم به دیتابیس حمله می‌کنند (**Cache Stampede**)! اینجاست که **`.NET 9/10 HybridCache`** می‌درخشد.",
    prerequisites=["RAJ19"],
    example="""
using System.Collections.Concurrent;

// نمایش الگوی Request Coalescing (هستهٔ ضد-Stampede در HybridCache هنگام هجوم هم‌زمان ۵ درخواست):
int dbCalls = 0;
var inflight = new ConcurrentDictionary<string, Lazy<Task<string>>>();

var tasks = Enumerable.Range(1, 5).Select(_ => GetOrCreateCoalescedAsync("ticket:summary:10", async () =>
{
    int call = Interlocked.Increment(ref dbCalls);
    await Task.Delay(30);
    return $"Ticket#10 (loaded by DB call #{call})";
}));

var results = await Task.WhenAll(tasks);
Console.WriteLine($"Concurrent callers=5, Actual DB hits={dbCalls}, Sample={results[0]}");

async Task<string> GetOrCreateCoalescedAsync(string key, Func<Task<string>> factory)
{
    var lazy = inflight.GetOrAdd(key, _ => new Lazy<Task<string>>(factory));
    try { return await lazy.Value; }
    finally { inflight.TryRemove(new KeyValuePair<string, Lazy<Task<string>>>(key, lazy)); }
}
""",
    example_output="""
Concurrent callers=5, Actual DB hits=1, Sample=Ticket#10 (loaded by DB call #1)
""",
    sessions=[
        session(
            "چرا `IMemoryCache` در مقیاس‌پذیری می‌شکند و Cache Stampede چیست؟",
            "تشخیص تفاوت کش درون‌پروسسی با کش توزیع‌شده و شناخت خطر Dogpile Effect در لحظهٔ انقضای کلید پربازدید",
            """### سه اصطلاح ضروری + مشکل `IMemoryCache` در سرورهای متعدد

- **پاد (Pod) / کانتینر:** هر یک از نمونه‌های مستقل در حال اجرای API تو در Kubernetes پشت Load Balancer.
- **الگوی `Cache-Aside`:** الگویی که ابتدا برنامه کش را می‌خواند؛ در صورت نبود (`Miss`) از دیتابیس می‌گیرد، درون کش می‌نویسد و به کاربر می‌دهد.
- **Backplane (کانال هماهنگی):** پیامی مثل Redis Pub/Sub که وقتی کش در یک پاد باطل شد، به بقیهٔ پادها هم خبر بدهد حافظهٔ محلی را پاک کنند.

`IMemoryCache` یعنی کشِ داخل حافظهٔ **RAM همان یک نمونه سرور (یک پاد)**. وقتی برنامه روی یک کانتینر است کار می‌کند؛ ولی همین که پشت Load Balancer دو یا پنج پاد داشته باشی:
- پاد ۱ تغییر را باطل می‌کند، اما پاد ۲ همچنان نسخهٔ منقضی‌شدهٔ قدیمی را تا نیم ساعت به کاربران نشان می‌دهد!
- بعلاوه هر پاد رم خودش را پر می‌کند و در صورت ری‌استارت پاد تمام کش می‌پرد.

### `IDistributedCache` / Redis و پدیدهٔ خطرناک **Cache Stampede (هجوم رمه!)**

وقتی برای هماهنگی سراغ **Redis (`IDistributedCache`)** می‌روی، کش بین تمام سرورها مشترک می‌شود؛ اما یک دام کلاسیک دارد:

**سناریوی فاجعه (Cache Stampede / Thundering Herd):** فرض کن صفحهٔ اصلی یا آمار داشبورد با `IDistributedCache` در ثانیه ۱٬۰۰۰ بازدید دارد و کش آن راس ساعت ۱۲:۰۰ منقضی می‌شود. در ثانیهٔ `12:00:00.05` هم‌زمان ۵۰۰ کاربر درخواست می‌فرستند.

هر ۵۰۰ نفر با `GetStringAsync` مقدار `null` می‌گیرند و **هر ۵۰۰ نفر هم‌زمان سنگین‌ترین کوئری `SELECT` را روی PostgreSQL می‌زنند** تا دوباره کش را پر کنند و دیتابیس می‌خوابد! (`IDistributedCache` قدیمی خودش حفاظت Stampede ندارد!)""",
            """
// شبیه‌سازی Cache-Aside ناایمن در برابر Stampede (بدون قفل/Coalescing):
int dbQueries = 0;
string? cached = null; // شبیه‌سازی لحظهٔ انقضای کلید در Redis

await Task.WhenAll(Enumerable.Range(0, 4).Select(async _ =>
{
    if (cached is null) // هر ۴ ترد هم‌زمان Cache Miss می‌بینند!
    {
        Interlocked.Increment(ref dbQueries);
        await Task.Delay(10);
    }
}));

Console.WriteLine($"Without Stampede Protection: 4 callers => {dbQueries} redundant DB hits!");
""",
            """
Without Stampede Protection: 4 callers => 4 redundant DB hits!
""",
            "نگهداری کشِ داده‌های مشترکِ نیازمند هماهنگی (یا لیست سیاه توکن‌ها!) درون `IMemoryCache` وقتی برنامه بیش از یک کانتینر دارد، یا استفاده از الگوی سادهٔ Get-or-Set بدون Stampede Protection روی کلیدهای داغ.",
            "توضیح بده چرا استفاده از `IMemoryCache` برای کش کردن لیست «تیکت‌های فعال سازمان» وقتی ۲ پاد از API در Kubernetes بالاست باگ می‌سازد.",
            "با آپدیت شدن یک تیکت در پاد ۱، پاد ۲ باخبر نمی‌شود و تا اتمام TTL دادهٔ قدیمی به کاربر نشان می‌دهد.",
            ["raj20-stampede-choice"],
            resume_index=0,
            after_text="""خبر خوب `.NET 9` و `.NET 10`: مایکروسافت یک کتابخانهٔ رسمی ساخته که هم مشکل دو-سطحی (سرعت L1 + اشتراک L2) و هم مشکل Stampede را با یک متد حل می‌کند: **`HybridCache`**!""",
        ),
        session(
            "معماری **`.NET 9/10 HybridCache`** (L1+L2، Anti-Stampede، Tagها و کش منفی)",
            "استفاده از HybridCache.GetOrCreateAsync، حذف سربار سریال‌سازی تکراری و جلوگیری از حملهٔ Cache Penetration با Negative Caching",
            """### **`HybridCache`** در `.NET 9/10`: جایگزین مدرن `IMemoryCache` و `IDistributedCache`

**`HybridCache`** در لایهٔ رسمی `Microsoft.Extensions.Caching.Hybrid` سه ابرقدرت دارد:

1. **کش دو-لایهٔ خودکار (L1 + L2):** هر بار درخواست می‌رسد ابتدا با سرعت نانوثانیه در حافظهٔ محلی (**L1 — `IMemoryCache`**) می‌گردد؛ اگر نبود سراغ کش مشترک (**L2 — Redis**) می‌رود و اگر نبود تابع کارخانه (Factory) را اجرا می‌کند! (اگر اصلاً Redis نصب نکنی هم فقط با L1 کار می‌کند و وقتی Redis اضافه کنی خودکار توزیع‌شده می‌شود!)
2. **محافظت توکارِ Cache Stampede (Request Coalescing):** اگر ۱٬۰۰۰ درخواست هم‌زمان روی یک کلید منقضی‌شده برسند، `HybridCache.GetOrCreateAsync(...)` تضمین می‌کند درون هر پروسس فقط **یک بار** دیتابیس صدا زده شود و بقیه منتظر همان `ValueTask` بمانند!
3. **ابطال بر پایهٔ Tag و Zero-Copy ایمن در L1:** با `tags: ["ticket:42"]` می‌توانی گروهی را با `RemoveByTagAsync("ticket:42")` ابطال کنی؛ در **`HybridCacheOptions`** می‌توان سقف اندازه (`MaximumPayloadBytes` و **`MaximumKeyLength`** مثلاً ۵۱۲ کاراکتر) را قفل کرد، و اگر کلاس/رکورد تو **`sealed`** باشد و صفت **`[ImmutableObject(true)]`** بگیرد (برخلاف واسط `IReadOnlyList`) بدون کپی اضافه (**Zero-Copy**) در L1 شریک می‌شود بی‌آنکه کش دستکاری گردد!

```csharp
builder.Services.AddHybridCache(o => {
    o.MaximumPayloadBytes = 1024 * 1024; // جلوگیری از ذخیرهٔ آبجکت غول‌پیکر در L1/L2 (پیش‌فرض ۱ مگابایت)
    o.MaximumKeyLength = 512;
    o.DefaultEntryOptions = new HybridCacheEntryOptions {
        Expiration = TimeSpan.FromMinutes(10),        // L2 (Redis)
        LocalCacheExpiration = TimeSpan.FromSeconds(30) // L1 کوتاه تا اختلاف بین پادها ناچیز باشد!
    };
});
// سربار صفر با پارامتر state (بدون Closure): await cache.GetOrCreateAsync($"t:{id}", id, static async (k, ct) => ...);
```

```output
// خروجی ساختار: هم‌زمان سریع (L1 ۳۰ ثانیه)، مشترک (L2 ۱۰ دقیقه) و مقاوم در برابر Cache Stampede
```

### سه تلهٔ کلیدی کش: **Penetration**، **Avalanche** و **Breakdown**

- **Cache Penetration و تلهٔ `null` در `HybridCache`:** اگر مهاجم مدام `GET /api/tickets/99999999` بفرستد فشار مستقیم به DB می‌خورد (کلید اصلاً نیست). دقت کن **`HybridCache.GetOrCreateAsync` اگر Factory مقدار `null` برگرداند، همان `null` را به اندازهٔ کل `Expiration` تنظیم‌شده کش می‌کند**؛ پس با خواندن اولیه با `DisableUnderlyingData` و `SetAsync(..., Expiration = 15s)` فقط ۱۵ ثانیه کش منفی بگذار!
- **Cache Breakdown (انقضای یک کلید داغ) vs Cache Avalanche (بهمن جمعی):** در **Breakdown** انقضای یک تک‌کلید بسیار داغ باعث هجوم صدها ترد روی یک کوئری می‌شود که `GetOrCreateAsync` (Coalescing) حلش می‌کند؛ اما در **Avalanche** ده هزار کلید هم‌زمان روی یک TTL ثابت منقضی می‌شوند و DB می‌افتد — برای مقابله حتماً **TTL Jitter** تصادفی اضافه کن و موقع تغییر داده همیشه اول DB را Update و سپس کش را Remove کن!""",
            """
// نشان دادن تنظیم کوتاه‌تر L1 (حافظهٔ محلی) نسبت به L2 (Redis) برای کاهش ناهماهنگی بین کانتینرها:
var l2Ttl = TimeSpan.FromMinutes(10);
var l1Ttl = TimeSpan.FromSeconds(20);
Console.WriteLine($"L1={l1Ttl.TotalSeconds}s (Fast local reads), L2={l2Ttl.TotalMinutes}m (Shared Redis), NegativeCache=15s");
""",
            """
L1=20s (Fast local reads), L2=10m (Shared Redis), NegativeCache=15s
""",
            "تنظیم کردن `LocalCacheExpiration` (L1) برابر با ۱ ساعت بدون Backplane، یا قرار دادن یک کلاسِ قابل تغییر (`mutable`) که یکی از اکشن‌ها فیلدهایش را تغییر دهد و کل کش محلی را خراب کند.",
            "بگو چرا بهتر است در `HybridCache` زمان `LocalCacheExpiration` (L1) خیلی کوتاه‌تر از `Expiration` (L2 Redis) باشد یا در تغییر فوری از کلید مستقیم استفاده شود.",
            "ابطال `RemoveAsync` در `HybridCache` روی Redis اثر می‌گذارد، اما L1 در کانتینرهای دیگر تا پایان `LocalCacheExpiration` زنده می‌ماند مگر کوتاه باشد یا Pub/Sub Backplane داشته باشی.",
            ["raj20-hybrid-blank", "raj20-penetration-match"],
            resume_index=1,
            after_text="""در فصل ۲۱ سراغ یکی از پرمصرف‌ترین سوالات مصاحبه در کار با سرویس‌های بیرونی می‌رویم: **چرا `new HttpClient()` سرور را می‌خواباند (`Socket Exhaustion`) و Polly v8 چطور Retry ایمن می‌سازد!**""",
        ),
    ],
    activities=[
        choice_act(
            "raj20-stampede-choice",
            "مهار هجوم هم‌زمان و مشکل حافظه محلی در کش",
            "هنگام انقضای کشِ آمار پربازدید روی Redis با `IDistributedCache`، صدها درخواست هم‌زمان همان کوئری سنگین را روی دیتابیس می‌اندازند و همچنین تیم می‌خواهد بدون سریالایزِ مکرر، سرعت L1 داشته باشد. استاندارد مدرن `.NET 9/10` چیست؟",
            [
                "حذف کش Redis و برگرداندن همهٔ داده‌ها به یک `static Dictionary<string, object>` ساده درون رم سرور",
                "استفاده از `HybridCache` (`GetOrCreateAsync`) با L1/L2، Tag و حفاظت Stampede",
                "گرفتن `lock (obj)` سراسری در کل اپلیکیشن قبل از بررسی `IDistributedCache` برای همهٔ کلیدها",
                "تنظیم TTL کش روی ۱۰۰ روز تا کلیدها هیچ‌وقت در ساعت اوج ترافیک منقضی نشوند",
            ],
            [1],
            [
                "`static Dictionary` نه انقضا (Eviction) دارد، نه Thread-Safe است، و نه بین کانتینرها همگام می‌شود!",
                "",
                "قفل `lock` هم نمی‌تواند `await` داشته باشد و اگر سراسری باشد تمام کلیدهای بی‌ربط را پشت صف قفل می‌کند.",
                "دادهٔ ۱۰۰ روزه کاملاً منقضی و غلط می‌شود و مشکل اصلی لحظهٔ پر کردن اولیه یا حذف کلید را حل نمی‌کند.",
            ],
            "مایکروسافت دقیقاً برای جایگزینی الگوی دستی Get+Deserialize+Lock+Set کتابخانهٔ رسمی دو-سطحی را به `.NET 9/10` اضافه کرد.",
            "`HybridCache.GetOrCreateAsync` کش محلی L1 و توزیع‌شده L2 را کنار Request Coalescing (محافظت توکار در برابر Cache Stampede) فراهم می‌کند.",
        ),
        fill_blank_act(
            "raj20-hybrid-blank",
            "دریافت یا ساخت ایمن کلید در کش ترکیبی دات‌نت",
            "در الگوی جدید `HybridCache` در .NET 9/10 جای خالی را با متد استانداردِ واکشی هم‌زمان ایمنِ دارای محافظت Stampede پر کن.",
            """
var ticket = await hybridCache.___(
    $"ticket:{id}",
    async ct => await db.Tickets.Where(t => t.Id == id).FirstOrDefaultAsync(ct),
    tags: ["tickets"],
    cancellationToken: cancellationToken);
""",
            "GetOrCreateAsync",
            ["GetOrCreateAsync"],
            "متد واکشی یا تولید اتمیک در HybridCache را بنویس",
            "همان متدی است که از Cache Stampede هنگام Miss شدن کلید جلوگیری می‌کند.",
            "`hybridCache.GetOrCreateAsync(...)` کش L1/L2 را چک کرده، جلوی فراخوانی هم‌زمان کارخانه را با Request Coalescing می‌گیرد و پشتیبانی Tag را هم اضافه می‌کند.",
        ),
        match_act(
            "raj20-penetration-match",
            "تشخیص و نام‌گذاری معضلات معروف لایهٔ کشینگ",
            "هر مشکل کشینگ را به راهکار و اصطلاح دقیقش متصل کن.",
            [
                "حمله با شناسه‌های ناموجود (`id=-1..99999`) که کش را دور می‌زنند و به DB می‌خورند",
                "هم‌زمان انقضای یک کلید داغ و هجوم ۵۰۰ ترد به دیتابیس برای ساخت دوباره",
                "آپدیت شدن کش درون کانتینر ۱ ولی ماندن دادهٔ قدیمی در رم کانتینر ۲",
                "بازنویسی اتفاقی یکی از پراپرتی‌های شیء خوانده‌شده از `IMemoryCache` و فساد کش",
            ],
            [
                "Shared L2 (Redis) + L1 کوتاه (HybridCache)",
                "نگهداری اشیای تغییرناپذیر (`record`) / سریالایز امن",
                "Cache Penetration -> Negative Caching کوتاه (۱۵ ثانیه)",
                "Cache Stampede -> Request Coalescing (HybridCache)",
            ],
            [2, 3, 0, 1],
            "شناسه‌های جعلی ناموجود = Penetration؛ هجوم هم‌زمان = Stampede؛ دو کانتینر = L2 Redis؛ و دستکاری شیء درون رم = تغییرناپذیری.",
            "تسلط بر تفاوت اصطلاحات Cache Stampede، Penetration و L1/L2 Inconsistency دقیقاً همان چیزی است که مصاحبه‌گرهای ارشد می‌پرسند.",
        ),
    ],
    job_ready=job_ready_meta(
        problem_solved="پاکسازی ناهماهنگی داده میان چندین Instance بک‌اند، مهار فشار هجوم ناگهانی کوئری‌های هم‌زمان روی دیتابیس (`Cache Stampede`) و مسدود کردن حملهٔ کلیدهای ناموجود (`Cache Penetration`).",
        when_not_to_use="برای داده‌های لحظه‌ای بسیار حساس مثل موجودی دقیق حساب در حین انتقال مالی که هرگز نباید حتی ۵ ثانیه تاخیر L1 داشته باشند، کش خواندنیِ چندلایه جای اشتباهی است؛ یا فقط باید مستقیماً از DB تراکنشی خواند یا L1 را حذف کرد.",
        prerequisites_note="بلافاصله پس از کش HTTP و `OutputCache` در `RAJ19`؛ این دو لایه مکمل هم‌اند.",
        review_deep_summary="`IMemoryCache` در محیط چندکانتینری ناسازگار است و `IDistributedCache` قدیمی خودش حفاظت Stampede و کش L1 ندارد. **`.NET 9/10 HybridCache`** با **`GetOrCreateAsync`** هم لایهٔ سریع L1 (`IMemoryCache`) و L2 (`Redis`) را هماهنگ می‌کند، هم با **Request Coalescing** جلوی **Cache Stampede** را می‌گیرد و هم تگ دارد. L1 را خیلی کوتاه بگذار، برای کلیدهای ناموجود Negative Caching ۱۰–۳۰ ثانیه‌ای بزن و اشیای کش‌شده را تغییرناپذیر نگه دار.",
        red_flags=[
            "قرار دادن `IMemoryCache` برای کش کردن داده‌های تغییرپذیر میان چندین کانتینر بدون اطلاع از ناهماهنگی",
            "نشناختن پدیدهٔ `Cache Stampede / Thundering Herd` هنگام انقضای کلید پربازدید در Redis",
            "کش کردن کلید برای همیشه بدون TTL یا فراموش کردن Negative Caching در برابر IDهای ناموجود",
        ],
        project_checklist=[
            "در **Ticketing API** برای خلاصهٔ آمار یا پروفایل سازمان، **`HybridCache`** را جایگزین خواندن‌های دستی Redis/MemoryCache کن و `LocalCacheExpiration` کوتاه‌تری از `Expiration` بگذار.",
            "یک سناریوی `NotFound` برای شناسه‌های ناموجود تیکت با Negative Cache مثلاً ۱۵ ثانیه‌ای (یا فیلتر سریع `Bloom` — ساختار احتمالیِ سبک برای رد فوری کلیدهای ناموجود — و اعتبارسنجی اولیه) بررسی کن.",
        ],
        interview=interview_challenge(
            "چالش سه‌گانه کش: Multi-Instance MemoryCache، Cache Stampede و Cache Penetration",
            "سه مشکل در سرویس تیکتینگ پس از اسکیل به ۴ پاد در Kubernetes رخ داده: ۱) کارشناسان یک تیکت را می‌بندند ولی تا ۱۰ دقیقه در یکی از درخواست‌ها هنوز باز دیده می‌شود (استفاده از `IMemoryCache`)؛ ۲) هر نیم ساعت به محض انقضای کش داشبورد Redis، CPU دیتابیس ۱۰۰٪ می‌شود؛ ۳) یک بات مدام درخواست `GET /api/tickets/9999999` می‌فرستد و کش اصلاً کمکش نمی‌کند! تحلیل و معماری اصلاح با `.NET 9/10` چیست؟",
            """
// Broken setup (IDistributedCache has no Stampede protection!):
var json = await _distCache.GetStringAsync("dashboard", ct);
if (json is null) {
    var dto = await _db.ComputeHeavyDashboardAsync(ct); // 500 concurrent misses hit DB!
    await _distCache.SetStringAsync("dashboard", JsonSerializer.Serialize(dto), ct);
}
""",
            [
                "اگر از `HybridCache` همراه Redis استفاده کنیم و تنها `RemoveByTagAsync` را در پاد ۱ بزنیم، تکلیف داده‌ای که داخل حافظهٔ محلی (L1) پاد ۲ مانده چه می‌شود؟",
            ],
            "۱) ناهماهنگی بین ۴ پاد ناشی از نگهداری دادهٔ متغیر در `IMemoryCache` محلی هر پاد است؛ هر پاد حافظهٔ مجزا دارد. ۲) جهش ۱۰۰٪ CPU دیتابیس هنگام انقضای کلید در `IDistributedCache` پدیدهٔ **Cache Stampede / Thundering Herd** است چون همهٔ درخواست‌های هم‌زمان Cache Miss می‌گیرند و هم‌زمان کوئری می‌زنند. راه‌حل مدرن جایگزینی با **`.NET 9/10 HybridCache`** است: متد `GetOrCreateAsync` با مکانیزم Request Coalescing تضمین می‌کند فقط یک درخواست کوئری بزند، علاوه بر این L1 سریع + L2 (Redis) و تگ‌ها را می‌دهد. ۳) حملهٔ شناسه‌های ناموجود **Cache Penetration** است؛ با Validation اولیه روی رنج ID و **Negative Caching کوتاه‌عمر** (ذخیرهٔ نبودن کلید به مدت ۱۵–۳۰ ثانیه در کش) دیتابیس محافظت می‌شود. دربارهٔ سؤال پیگیری: `RemoveAsync`/`RemoveByTagAsync` روی L2 Redis اثر می‌گذارد ولی L1 سایر پادها به صورت محلی تا رسیدن به `LocalCacheExpiration` باقی می‌مانند؛ بنابراین یا `LocalCacheExpiration` را کوتاه (مثلاً ۱۰–۲۰ ثانیه) می‌گذاریم یا از Backplane مانند Redis Pub/Sub برای اطلاع‌رسانی ابطال استفاده می‌کنیم.",
            [
                rubric_item("تشخیص علت ناهماهنگی چندپادی `IMemoryCache` و پدیدهٔ `Cache Stampede` در `IDistributedCache`", 35, "توجیه اینکه افزایش سایز Redis به تنهایی مشکل Stampede را حل می‌کند"),
                rubric_item("پیشنهاد معماری `HybridCache` (L1 + L2 + Coalescing ضد Stampede) و Negative Caching برای Penetration", 40, "فراموش کردن کوتاه کردن L1 یا پیشنهاد حذف کامل Redis"),
                rubric_item("تبیین رفتار ابطال بین پادها روی حافظه محلی L1 (`LocalCacheExpiration` کوتاه یا Redis Backplane)", 25, ""),
            ],
        ),
    ),
)


RAJ21 = ra_unit(
    21,
    4,
    "سرویس‌های بیرونی: Socket Exhaustion، IHttpClientFactory و تاب‌آوری Polly v8",
    "چرا using(new HttpClient()) باعث Socket Exhaustion و TIME_WAIT می‌شود؛ چرا static HttpClient باعث Stale DNS می‌گردد؛ IHttpClientFactory و SocketsHttpHandler.PooledConnectionLifetime؛ Captive Dependency در Typed Client؛ Polly v8 AddStandardResilienceHandler، Budget زمان، Retry + Jitter، Circuit Breaker و منع Retry روی POST غیرایدمپوتنت",
    "ساخت کلاینت‌های بیرونی پایدار که نه پورت‌های سرور را تمام کنند، نه تغییر IP/DNS را نادیده بگیرند و نه هنگام کندی درگاه، کل سیستم را از پا بیندازند",
    "دو جملهٔ معروف تمام مصاحبه‌های بک‌اند دات‌نت را یاد بگیر: چرا `using (var c = new HttpClient())` فاجعه است (`Socket Exhaustion`), چرا `static HttpClient` تنها هم مشکل دارد (`Stale DNS`), و چرا نباید روی `POST` بدون کلید هم‌توانی Retry گذاشت!",
    prerequisites=["RAJ02", "RAJ11"],
    example="""
using System.Net.Http;
using Microsoft.Extensions.DependencyInjection;

var services = new ServiceCollection();
services.AddHttpClient("PaymentGateway", client =>
{
    client.Timeout = TimeSpan.FromSeconds(10);
    client.BaseAddress = new Uri("https://payments.example.local");
}).ConfigurePrimaryHttpMessageHandler(() => new SocketsHttpHandler
{
    // چرخش امن کانکشن هر ۵ دقیقه: بدون باگ Socket Exhaustion یا Stale DNS
    PooledConnectionLifetime = TimeSpan.FromMinutes(5)
}).SetHandlerLifetime(Timeout.InfiniteTimeSpan); // عمر پیش‌فرض ۲ دقیقه‌ای کارخانه غیرفعال می‌شود تا تنظیم ۵ دقیقه‌ای دقیق عمل کند

using var sp = services.BuildServiceProvider();
var factory = sp.GetRequiredService<IHttpClientFactory>();
var c1 = factory.CreateClient("PaymentGateway");
var c2 = factory.CreateClient("PaymentGateway");

Console.WriteLine($"Factory BaseAddress={c1.BaseAddress}, Pooled=True, IndependentWrappers={!ReferenceEquals(c1, c2)}");
""",
    example_output="""
Factory BaseAddress=https://payments.example.local/, Pooled=True, IndependentWrappers=True
""",
    sessions=[
        session(
            "`new HttpClient()` (`TIME_WAIT`) در برابر `static HttpClient` (Stale DNS) و `IHttpClientFactory`",
            "فهم عمیق مدیریت سوکت‌ها در سیستم‌عامل و DNS Rotation با SocketsHttpHandler و IHttpClientFactory",
            """### مدیریت `HttpClient` بدون `Socket Exhaustion` و `Stale DNS` (مرجع پایه: `CSJ22`)

- **اتصال TCP، `TIME_WAIT` و `SocketException`:** در `CSJ22` دیدی چرا ساخت `new HttpClient()` در هر درخواست پورت‌های TCP را در قرنطینهٔ `TIME_WAIT` تمام کرده (`Socket Exhaustion`) و `static HttpClient` ساده تغییر **DNS** را نمی‌بیند (`Stale DNS`).
- **Typed Client و `DelegatingHandler`:** کلاس اختصاصی مثل `PaymentClient` با `HttpClient` تزریق‌شده، که می‌تواند رهگیرهای خروجی (`DelegatingHandler`) داشته باشد.

### راه‌حل استاندارد در ASP.NET Core: `IHttpClientFactory` و `SocketsHttpHandler`

در پروژه‌های وب به‌جای `using var client = new HttpClient()` از **`builder.Services.AddHttpClient(...)`** یا `SocketsHttpHandler` با **`PooledConnectionLifetime = TimeSpan.FromMinutes(2)`** استفاده کن تا Pool سوکت‌ها مشترک بماند و چرخش دوره‌ای اتصال، DNS را همیشه تازه نگه دارد.""",
            """
// محاسبهٔ ترافیک پورت‌های TIME_WAIT در الگوی غلط `using (new HttpClient())`:
int callsPerSecond = 200;
int timeWaitSeconds = 120; // استاندارد لینوکس/ویندوز ~1-4 دقیقه
int lockedSockets = callsPerSecond * timeWaitSeconds;

Console.WriteLine($"With 'using new HttpClient()' at {callsPerSecond}/s => {lockedSockets} sockets stuck in TIME_WAIT (Exhaustion!)");
""",
            """
With 'using new HttpClient()' at 200/s => 24000 sockets stuck in TIME_WAIT (Exhaustion!)
""",
            "قرار دادن `new HttpClient()` داخل `using` در هر درخواست وب، یا نگه داشتن `static HttpClient()` با هندلر پیش‌فرض بدون تنظیم `PooledConnectionLifetime`.",
            "با دو جمله توضیح بده چرا `IHttpClientFactory` هم جلوی اتمام سوکت را می‌گیرد و هم مشکل قدیمی ماندن IP در DNS را حل می‌کند.",
            "اشتراک‌گذاری Poolِ `HttpMessageHandler`ها بین درخواست‌ها و چرخش دوره‌ای آن‌ها (هر ۲ دقیقه) برای خواندن DNS تازه بدون بستن زودهنگام کانکشن‌ها.",
            ["raj21-socket-choice"],
            resume_index=0,
            after_text="""اما یک تلهٔ مخفی دقیقاً وسط استفاده از `AddHttpClient<MyTypedClient>()` با سرویس‌های `Scoped` وجود دارد؛ و بعد از آن به قدرت **Polly v8** می‌رسیم!""",
        ),
        session(
            "دام Captive Dependency در Typed Client و تاب‌آوری با Polly v8 (`AddStandardResilienceHandler`)",
            "جلوگیری از اسارت سرویس Scoped داخل Typed HttpClient و تنظیم Timeout، Exponential Backoff + Jitter و Circuit Breaker",
            """### تلهٔ کمتر شناخته‌شده: `AddHttpClient<MyGatewayClient>()` و اسارت سرویس Scoped!

وقتی از Typed Client با `builder.Services.AddHttpClient<SmsClient>()` استفاده می‌کنی، کلاس `SmsClient` با طول عمر `Transient` ساخته می‌شود.

اما **`IHttpClientFactory` هندلر زیرین (`DelegatingHandler`) را درون یک DI Scope خصوصیِ ۲ دقیقه‌ای** (کاملاً جدا از `HttpContext.RequestServices`!) نگه می‌دارد؛ پس اگر در سازندهٔ `DelegatingHandler` یک سرویس **`Scoped`** (مثل `AppDbContext` یا `ITenantContext`) بگیری دچار **Captive Dependency** یا خواندن دادهٔ ناهمسان می‌شوی (اطلاعات درخواست را در صورت نیاز روی `HttpRequestMessage.Options` بفرست!).

همچنین هنگام استفاده از `AddStandardResilienceHandler` حتماً **`client.Timeout = Timeout.InfiniteTimeSpan`** بگذار تا تایم‌اوت ۱۰۰ ثانیه‌ای پیش‌فرض `HttpClient` با بودجهٔ سلسله‌مراتبی **`AttemptTimeout < TotalRequestTimeout < ControllerTimeout < GatewayTimeout`** (همراه **`UseRequestTimeouts`** روی کنترلر در فصل ۲۴) تداخل نکند!

### تاب‌آوری مدرن با **Polly v8 (`AddStandardResilienceHandler`)**

وقتی سرویسی بیرونی کند شده، اگر تمام رشته‌های تو ۳۰ ثانیه منتظر بمانند، خرابی از آن سرویس به کل تیکتینگ تو سرایت می‌کند (**Cascading Failure**)! پکیج `Microsoft.Extensions.Http.Resilience` (بر پایهٔ **Polly v8**) پنج لایه محافظت (بعلاوهٔ **Bulkhead / Concurrency Limiter** برای محدودکردن حداکثر تماس هم‌زمان به سرویس کُند تا همهٔ تردهای سرور حبس نشوند) را می‌آورد:

1. **Rate Limiter** (اختیاری روی کلاینت خروجی)
2. **Total Request Timeout** (مثلاً حداکثر ۳ تا ۵ ثانیه بودجهٔ کل، کوچکتر از مهلت کنترلر و `GatewayTimeout`!)
3. **Retry با Exponential Backoff + Jitter و `AddStandardHedgingHandler`:** فاصلهٔ تلاش‌ها تصاعدی و همراه تصادفی‌سازی (**Jitter**) زیاد می‌شود تا هزار کلاینت روی یک ثانیه حمله نکنند (**Thundering Herd**)! برای درخواست‌های خواندنیِ `GET` نیز با **`AddStandardHedgingHandler`** هنگام کندی پاسخ اول، درخواست کمکی می‌فرستد تا `p99` پایین بماند!
4. **Circuit Breaker (`options.CircuitBreaker`):** در وضعیت **`Closed`** ترافیک عبور می‌کند؛ پس از عبور از حداقل نمونهٔ آماری (**`MinimumThroughput`**، مثلاً ۱۰۰ درخواست) و بالا رفتن نرخ خطا، مدار **`Open`** شده فوری خطا برمی‌گرداند و بعد در **`Half-Open`** یک آزمایش می‌فرستد تا پس از سلامت دوباره **`Closed`** شود.
5. **Attempt Timeout:** مهلت هر تک‌تلاش (مثلاً ۳ ثانیه).""",
            """
// نمایش محاسبهٔ تاخیر Retry با Exponential Backoff + Jitter و بودجهٔ کل زمان:
var baseDelaysMs = Enumerable.Range(0, 3).Select(attempt => (int)(200 * Math.Pow(2, attempt)));
Console.WriteLine("Exponential delays (ms before jitter): " + string.Join(", ", baseDelaysMs));
Console.WriteLine("Total timeout budget keeps client <= 10s across all retries.");
""",
            """
Exponential delays (ms before jitter): 200, 400, 800
Total timeout budget keeps client <= 10s across all retries.
""",
            "گذاشتن Retry بدون **Jitter** (باعث حملهٔ هماهنگ کلاینت‌ها در یک ثانیه می‌شود)، یا نداشتن **Total Timeout** که باعث می‌شود ۳ تلاش × ۱۰ ثانیه درخواست را ۳۰ ثانیه معطل کند!",
            "توضیح بده چه فرقی بین حالت `Open`، `Closed` و `Half-Open` در Circuit Breaker وجود دارد و چه زمانی روی کلرهای بیرونی فایده دارد.",
            "مسدود کردن آنی درخواست‌ها در `Open` هنگام خرابی جدی مقصد برای جلوگیری از تجمع تردها، و ارسال تک‌تست پس از استراحت در `Half-Open` پیش از بازگشت به `Closed`.",
            ["raj21-polly-order"],
            resume_index=1,
            after_text="""اما یک قانون فوق‌العاده خطرناک دربارهٔ Retry باقی است که فصل ۲ را به امنیت پرداخت وصل می‌کند: **چه زمانی Retry زدن خودِ باگ فاجعه‌بار را می‌سازد؟**""",
        ),
        session(
            "ممنوعیت Retry روی `POST` غیرایدمپوتنت (`DisableForUnsafeHttpMethods`)",
            "هماهنگ‌سازی Polly Retry با Idempotency-Key و تنظیم صحیح Timeout Budget بین کنترلر و سرویس بیرونی",
            """### فاجعهٔ ناخواسته: Retry خودکار روی درخواستِ ایجاد پرداخت یا ساخت تیکت!

پیش‌فرض بسیاری از تنظیمات قدیمی Polly وقتی خطای موقت شبکه یا Timeout می‌بیند، درخواست را خودکار ۳ بار تکرار می‌کند! حالا فرض کن به درگاه پرداخت یا سرویس بیرونی `POST /charges` فرستاده‌ای؛ سرور مقصد پول را **کم کرده** ولی حین بازگشت پاسخ Timeout خورده؛ Polly بلافاصله ۲ بار دیگر همان `POST` را می‌زند و **مشتری ۳ بار شارژ می‌شود!**

### قوانین ایمنی Retry روی فراخوانی‌های HTTP بیرونی

1. **منع Retry روی متدهای غیرایدمپوتنت (`DisableForUnsafeHttpMethods` vs `DisableFor`):** متد **`options.Retry.DisableForUnsafeHttpMethods()`** درون `AddStandardResilienceHandler` تمام متدهای غیرایمن (`POST`, `PUT`, `DELETE`, `PATCH`, `CONNECT`) را از Retry متوقف می‌کند.

2. **حالت انتخابی `DisableFor` و نیاز به `Idempotency-Key`:** اگر بخواهی `PUT`/`DELETE` هم‌توان همچنان Retry شوند و فقط **`POST` و `PATCH`** ممنوع بمانند، بنویس **`options.Retry.DisableFor(HttpMethod.Post, HttpMethod.Patch)`** — مگر آنکه مقصد **`Idempotency-Key`** بپذیرد؛ وگرنه وضعیت را Poll کن یا پیام را در **Transactional Outbox** صف بینداز!
3. **فقط خطاهای موقت (`Transient`) را Retry کن:** خطاهای `500/502/503/504`، `429` و `408` قابل تکرارند؛ اما خطاهای **`400 Bad Request`، `401`، `403` و `404` هرگز نباید Retry شوند** چون تکرارشان با همان ورودی ۱۰۰٪ دوباره خطا می‌دهد و فقط ترافیک را چندبرابر می‌کند!
4. **هماهنگی `CancellationToken`, `TotalTimeout` و دفاع SSRF:** به هر متد `HttpClient` حتماً `CancellationToken ct` کنترلر را بده تا اگر کاربر سایت تب را بست، Retry بعدی در پس‌زمینه بیهوده اجرا نشود؛ همچنین اگر URL مقصد توسط کاربر وارد شده (مثل آدرس Webhook)، آدرس‌های شبکهٔ داخلی/خصوصی (Loopback و لینک‌لوکال در IPv4 و IPv6) و دنبال کردن خودکار Redirect را ضد **SSRF (OWASP API7 — سوءاستفاده از سرور برای حمله به شبکهٔ داخلی)** مسدود کن!""",
            """
// جدول تصمیم‌گیری ایمنی Retry در کلاینت‌های خروجی:
Console.WriteLine("GET  + 503 ServiceUnavailable => Retry? " + ShouldRetry("GET", 503, hasIdempotencyKey: false));
Console.WriteLine("POST + 504 (no key)           => Retry? " + ShouldRetry("POST", 504, hasIdempotencyKey: false));
Console.WriteLine("POST + 504 (with Idem-Key)    => Retry? " + ShouldRetry("POST", 504, hasIdempotencyKey: true));
Console.WriteLine("GET  + 400 BadRequest         => Retry? " + ShouldRetry("GET", 400, hasIdempotencyKey: false));

static bool ShouldRetry(string method, int status, bool hasIdempotencyKey)
{
    bool transient = status is 408 or 429 or >= 500;
    if (!transient) return false;
    return method is "GET" or "HEAD" or "PUT" or "DELETE" || hasIdempotencyKey;
}
""",
            """
GET  + 503 ServiceUnavailable => Retry? True
POST + 504 (no key)           => Retry? False
POST + 504 (with Idem-Key)    => Retry? True
GET  + 400 BadRequest         => Retry? False
""",
            "فعال کردن Retry کورکورانه برای همهٔ متدها از جمله `POST` بدون `Idempotency-Key`، یا Retry کردن کدهای خطای دائمی کلاینت مثل `400 Bad Request`.",
            "در کار با درگاه بانکی که `Idempotency-Key` نمی‌فهمد، اگر `POST /pay` با `504 Gateway Timeout` برگشت چه رفتاری ایمن‌تر از Retry خودکار است؟",
            "توقف Retry خودکار (`DisableForUnsafeHttpMethods`) و استعلام وضعیت تراکنش (`GET /pay/{refId}`) با آیدی رفرنس پیش از تصمیم کاربر یا سیستم.",
            ["raj21-post-bug", "raj21-workshop"],
            resume_index=2,
            after_text="""در فصل ۲۲ وارد هنر ساخت **تست یکپارچگی واقعی با `WebApplicationFactory<Program>` و `Testcontainers`** می‌شویم تا این زنجیره‌های Auth، BOLA، ETag و Validation را واقعی تست کنیم!""",
        ),
    ],
    activities=[
        choice_act(
            "raj21-socket-choice",
            "تشخیص باگ اتصال‌های شبکه و کش آدرس سرور",
            "اگر درون یک اکشن پربازدید API بنویسی `using var client = new HttpClient();` در زیر بار چه اتفاقی رخ می‌دهد و اگر یک فیلد `private static readonly HttpClient` ساده بسازی چه مشکل دیگری پدید می‌آید؟",
            [
                "حالت اول باعث `OutOfMemory` و حالت دوم باعث تغییر خودکار پورت روی سرور کلاینت می‌شود",
                "اولی سوکت را در `TIME_WAIT` تمام و دومی تغییر DNS را نادیده می‌گیرد",
                "هر دو حالت باعث باگ دقیقاً یکسانِ تکرار ارسال کوکی بین کاربران می‌شوند",
                "در .NET 10 این دو هیچ تفاوتی ندارند و `using new HttpClient()` بهترین سرعت را می‌سازد",
            ],
            [1],
            [
                "علت خطا اتمام پورت‌های TCP شبکه در سیستم‌عامل است نه کمبود رم برای ساخت آبجکت کوچک HttpClient.",
                "",
                "مشکل کوکی نیست؛ مشکل ماندن سوکت در TIME_WAIT و نبستن اتصال برای به‌روزرسانی DNS است.",
                "`using new HttpClient()` همچنان هر بار هندلر تازه و سوکت تازه باز می‌کند و سوکت را تا چند دقیقه در TIME_WAIT نگه می‌دارد.",
            ],
            "هر دو افراط (خیلی کوتاه بستن و خیلی طولانی باز نگه داشتن بدون چرخش Pool) مشکل شبکهٔ خاص خود را دارند!",
            "`IHttpClientFactory` یا `SocketsHttpHandler` با `PooledConnectionLifetime` با نگه داشتن و چرخش منظم Connection Pool هم سوکت‌ها را از `TIME_WAIT` حفظ می‌کنند و هم DNS را به‌روز نگه می‌دارند.",
        ),
        order_act(
            "raj21-polly-order",
            "ترتیب لایه‌های حفاظتی کلاینت در برابر کندی سرویس بیرونی",
            "زنجیرهٔ استاندارد حفاظت در `AddStandardResilienceHandler` را از لایهٔ بیرونی (ابتدا اجراشونده) به درونی‌ترین لایهٔ متصل به شبکه مرتب کن.",
            [
                "Attempt Timeout (مهلت هر تک‌تلاش شبکه مثلاً ۳ ثانیه)",
                "Circuit Breaker (قطع سریع مدار در خرابی متوالی)",
                "Total Request Timeout (سقف کل زمان همراه تلاش‌های مجدد)",
                "Retry با Exponential Backoff + Jitter (تکرار ایمن)",
            ],
            [2, 3, 1, 0],
            "اول بودجهٔ کل زمان (`Total Timeout`) دور همه‌چیز می‌نشیند؛ داخلش Retry؛ بعد Circuit Breaker جلوی تک‌تک تلاش‌ها؛ و در قلب هر تلاش شبکه Attempt Timeout.",
            "این چینش باعث می‌شود کل درخواست حتی با چندبار Retry هرگز از بودجهٔ کل زمان فراتر نرود و مدارشکن بتواند تلاش‌های اضافی را پیش از رسیدن به شبکه متوقف کند.",
        ),
        bug_line_act(
            "raj21-post-bug",
            "کشف تنظیم خطرناک در پیکربندی کلاینت سرویس پرداخت",
            "کدام خط در پیکربندی `BillingClient` سرویس تیکتینگ هنگام کندی موقت سرویس مقصد بدون وجود `DisableForUnsafeHttpMethods()`، باعث شارژ دوباره یا ثبت تکراری پیام (`POST` غیرایدمپوتنت) در سیستم بیرونی می‌شود؟",
            """
builder.Services.AddHttpClient<BillingClient>()
    .AddStandardResilienceHandler(options =>
    {
        options.TotalRequestTimeout.Timeout = TimeSpan.FromSeconds(10);
        options.Retry.MaxRetryAttempts = 3;
        options.Retry.UseJitter = true;
    });
""",
            5,
            "دقت کن برای ارسال `POST` به یک سرویس بیرونی بدون `Idempotency-Key`، هیچ جلوگیری از تکرار متدهای غیرایدمپوتنت در اینجا ننوشته‌ایم!",
            "وقتی متد بیرونی `POST` غیرایدمپوتنت است، داشتن `MaxRetryAttempts = 3` بدون `options.Retry.DisableForUnsafeHttpMethods()` باعث تکرار خودکار پرداخت/ساخت هنگام Timeout شبکه می‌شود.",
            "options.Retry.MaxRetryAttempts = 3; options.Retry.DisableForUnsafeHttpMethods();",
        ),
        workshop_act(
            "کارگاه چندفایلی: بازسازی امن NotificationGatewayClient با IHttpClientFactory و Polly v8",
            "در کد مرجع، کنترلر روی هر درخواست یک `new HttpClient()` می‌سازد و متد `POST` را بدون هیچ کنترل یا Timeout صدا می‌زند. ثبت سرویس در `Program.cs` و کلاس اصلاح‌شدهٔ `NotificationGatewayClient` را بنویس (حداقل شامل `IHttpClientFactory` / Typed Client، `AddStandardResilienceHandler` با `DisableForUnsafeHttpMethods()` و عبور `CancellationToken`).",
            """
// Program.cs:
builder.Services.AddHttpClient<NotificationGatewayClient>(client =>
{
    client.BaseAddress = new Uri("https://notify.ticketing.local");
}).AddStandardResilienceHandler(options =>
{
    options.TotalRequestTimeout.Timeout = TimeSpan.FromSeconds(8);
    options.Retry.DisableForUnsafeHttpMethods();
});

// Services/NotificationGatewayClient.cs:
public sealed class NotificationGatewayClient(HttpClient http)
{
    public async Task NotifyTicketCreatedAsync(int ticketId, CancellationToken ct)
    {
        using var resp = await http.PostAsJsonAsync("/api/alerts", new { ticketId }, ct);
        resp.EnsureSuccessStatusCode();
    }
}
""",
            "استفاده از `AddHttpClient<NotificationGatewayClient>` سوکت‌ها و چرخش DNS را در Pool مدیریت می‌کند، `AddStandardResilienceHandler` Timeout/CircuitBreaker می‌گذارد و `DisableForUnsafeHttpMethods()` جلوی تکرار خطرناک `POST` را می‌گیرد.",
            "به جای `using (var c = new HttpClient())` از تزریق `HttpClient` ثبت‌شده با `AddHttpClient<T>` و `CancellationToken` استفاده کن.",
            "تبدیل به Typed Client ثبت‌شده در DI با Polly v8 بدون باگ سوکت و بدون Retry خودکار روی `POST`.",
            [
                "حذف `new HttpClient()` از داخل متد سرویس و دریافت `HttpClient` از `AddHttpClient<NotificationGatewayClient>`",
                "پیکربندی `AddStandardResilienceHandler` شامل Timeout و `DisableForUnsafeHttpMethods()` (یا افزودن صریح `Idempotency-Key`)",
                "عبور دادن `CancellationToken ct` به متدهای `PostAsJsonAsync`",
            ],
            placeholder="کد Program.cs و NotificationGatewayClient را اینجا بنویس",
            code="// Replace `using new HttpClient()` with resilient Typed Client",
            files={
                "Services/BrokenAlertSender.cs": """
public sealed class NotificationGatewayClient
{
    public async Task NotifyTicketCreatedAsync(int ticketId)
    {
        using var http = new HttpClient(); // Socket Exhaustion!
        await http.PostAsJsonAsync("https://notify.ticketing.local/api/alerts", new { ticketId }); // No CancellationToken, No Timeout!
    }
}
""",
            },
            act_id="raj21-workshop",
        ),
    ],
    job_ready=job_ready_meta(
        problem_solved="حذف خطاهای Socket Exhaustion (`TIME_WAIT`)، حل ماندن اتصال روی IPهای تغییرکرده (`Stale DNS`) و جلوگیری از آبشاری شدن خرابی سرویس‌های بیرونی یا تکرار خطرناک تراکنش‌های `POST`.",
        when_not_to_use="برای فراخوانی `POST` به سرویسی که صراحتاً `Idempotency-Key` دارد و هر Retry همان کلید ثابت را می‌فرستد، غیرفعال کردن Retry لازم نیست؛ برعکس Retry + Jitter شانس موفقیت در اختلال موقت شبکه را بالا می‌برد.",
        prerequisites_note="بلافاصله به الگوی `Idempotency-Key` (`RAJ02`) و `CancellationToken` (`RAJ11`) تکیه دارد.",
        review_deep_summary="`using new HttpClient()` سوکت‌های سیستم را در حالت `TIME_WAIT` تمام می‌کند (`Socket Exhaustion`) و `static HttpClient` ساده DNS را تازه نمی‌کند (`Stale DNS`). راه‌حل: **`IHttpClientFactory`** (یا `SocketsHttpHandler` با `PooledConnectionLifetime`). مراقب Captive Dependency در `DelegatingHandler`های ۲ دقیقه‌ای باش! برای تاب‌آوری از **Polly v8 (`AddStandardResilienceHandler`)** استفاده کن با `TotalRequestTimeout`، `Retry + Jitter`، `Circuit Breaker` و **`DisableForUnsafeHttpMethods()`** برای منع Retry خودکار روی `POST` غیرایدمپوتنت.",
        red_flags=[
            "پیشنهاد `using var c = new HttpClient()` در متدها به بهانهٔ آزادسازی فوری منابع (سریع‌ترین راه اتمام سوکت!)",
            "نگهداری `static HttpClient` بدون `SocketsHttpHandler.PooledConnectionLifetime`",
            "فعال کردن Retry روی درخواست‌های `POST` پرداخت/سفارش بدون پشتیبانی سرور مقصد از `Idempotency-Key`",
        ],
        project_checklist=[
            "تمام فراخوانی‌های `HttpClient` بیرونی در **Ticketing API** (وب‌هوک یا پیامک) را به `AddHttpClient<T>()` + `AddStandardResilienceHandler` با `DisableForUnsafeHttpMethods()` مجهز کن.",
            "مطمئن شو هیچ `DelegatingHandler`ای مستقیم به `AppDbContext` یا سرویس Scoped در سازنده‌اش وابسته نیست.",
        ],
        interview=interview_challenge(
            "چالش کامل کلاینت خروجی: `TIME_WAIT`، `Stale DNS` و فاجعهٔ Retry روی `POST`",
            "توسعه‌دهنده‌ای وقتی دیده `using var client = new HttpClient();` در ترافیک بالا خطای `SocketException` می‌دهد، آن را به یک فیلد `private static readonly HttpClient _client = new();` تبدیل کرده و روی آن با Polly سه بار Retry بدون شرط گذاشته است! حالا دو مشکل جدید دیده شده: ۱) پس از آپدیت آی‌پیِ سرویس مقصد، اپ هنوز به سرور قدیمی وصل می‌شود؛ ۲) هنگام کندی درگاه پرداخت، برخی پرداخت‌ها ۳ بار ثبت شده‌اند! علت هر ۳ حالت و راه‌حل استاندارد در `.NET 10` چیست؟",
            """
private static readonly HttpClient _client = new(); // Replaced `using new HttpClient()`
// + Blind 3x retry on POST /charge
""",
            [
                "اگر یک `DelegatingHandler` در کنار `IHttpClientFactory` بخواهد یک دادهٔ مخصوص درخواستِ جاری (`Scoped`) را بخواند چرا نباید آن سرویس را در سازندهٔ Handler تزریق کند؟",
            ],
            "۱) `using new HttpClient()` به خاطر قفل ماندن سوکت‌های TCP در حالت **`TIME_WAIT`** (حدود ۱–۴ دقیقه) باعث **Socket Exhaustion** می‌شد. ۲) تغییر آن به `static HttpClient` بدون تنظیم هندلر، ارتباط TCP را باز نگه می‌دارد و منجر به **Stale DNS** می‌شود (IP جدید سرویس مقصد پس از Deploy یا Auto-scale دیده نمی‌شود!). راه‌حل استاندارد استفاده از **`IHttpClientFactory`** (یا دست‌کم `SocketsHttpHandler` با `PooledConnectionLifetime = TimeSpan.FromMinutes(2)` روی استاتیک) است. ۳) ثبت شدن ۳ بارِ پرداخت ناشی از Retry خودکار روی متد غیرایدمپوتنت **`POST`** هنگام Timeout است؛ در `AddStandardResilienceHandler` (Polly v8) حتماً باید **`options.Retry.DisableForUnsafeHttpMethods()`** بگذاریم (مگر درگاه صراحتاً `Idempotency-Key` پشتیبانی کند) و همراه Exponential Backoff + Jitter و `TotalRequestTimeout` استفاده کنیم تا Circuit Breaker هم مدار خراب را قطع نماید. دربارهٔ سؤال پیگیری: `IHttpClientFactory` هندلرها (`DelegatingHandler`) را حدود ۲ دقیقه در Pool نگه می‌دارد (`Singleton/Pooled` نسبت به درخواست) پس تزریق یک سرویس `Scoped` مثل `AppDbContext` در سازنده‌اش باعث **Captive Dependency** می‌شود؛ باید از `IHttpContextAccessor` با دقت یا پاس دادن صریح دیتا یا ساخت Scope استفاده کرد.",
            [
                rubric_item("تشریح دقیق علت `Socket Exhaustion (TIME_WAIT)` در `using new HttpClient()` و `Stale DNS` در `static HttpClient` ساده", 35, "توجیه اینکه Dispose روی HttpClient فوراً پورت TCP را در سیستم‌عامل آزاد می‌کند"),
                rubric_item("ارائه `IHttpClientFactory` / `SocketsHttpHandler.PooledConnectionLifetime` و Polly v8 با Jitter و `DisableForUnsafeHttpMethods`", 40, "اجازه دادن به Retry روی POST پرداخت بدون شرط یا کلید هم‌توانی"),
                rubric_item("تشخیص ریسک Captive Dependency در `DelegatingHandler`های کش‌شده در Pool با سرویس‌های Scoped", 25, ""),
            ],
        ),
    ),
)


RAJ22 = ra_unit(
    22,
    4,
    "تست یکپارچگی APIها با WebApplicationFactory<Program> و Testcontainers",
    "چرا Unit Test روی کنترلر خطاهای Routing/Middleware/Auth/Binding/Validation را نمی‌گیرد؛ WebApplicationFactory<Program> و TestServer درون‌حافظه‌ای؛ ConfigureTestServices؛ Testcontainers (PostgreSQL واقعی) vs تله‌های EF InMemory؛ ماتریس تست API (400/422، 401/403/BOLA، 409/412، ProblemDetails)",
    "نوشتن تست‌های سریع و واقعی HTTP که کل پایپ‌لاین واقعی ASP.NET Core و دیتابیس واقعی را بدون دروغ آزمایش کنند",
    "تست کردن مستقیمِ متد کنترلر با Mock کردن دیتابیس، هیچ‌وقت باگ `UseCors` یا `Route Constraint` یا `ConcurrencyToken` دیتابیس را نمی‌گیرد! این فصل ابزار طلایی تست API دات‌نت را یاد می‌دهد.",
    prerequisites=["RAJ05", "RAJ08", "RAJ10", "RAJ16"],
    example="""
// ماتریس سناریوهای الزامی تست یکپارچگی روی هر Endpoint بحرانی در Ticketing API:
var testMatrix = new (string Scenario, int ExpectedStatus, string CatchesBugIn)[]
{
    ("Happy Path: ثبت تیکت با توکن معتبر", 201, "Routing + DI + Validation + DB Write"),
    ("Validation Error: عنوان دو حرفی", 400, "Model Binding + RFC 9457 ValidationProblemDetails"),
    ("Unauthenticated: بدون هدر Bearer", 401, "Middleware Auth order + FallbackPolicy"),
    ("BOLA / Cross-Tenant: خواندن تیکت شرکت دیگر", 404, "Tenant isolation + Authorization"),
    ("Optimistic Concurrency: If-Match منقضی", 412, "ETag + EF Core ConcurrencyToken")
};

foreach (var row in testMatrix)
    Console.WriteLine($"[{row.ExpectedStatus}] {row.Scenario} => {row.CatchesBugIn}");
""",
    example_output="""
[201] Happy Path: ثبت تیکت با توکن معتبر => Routing + DI + Validation + DB Write
[400] Validation Error: عنوان دو حرفی => Model Binding + RFC 9457 ValidationProblemDetails
[401] Unauthenticated: بدون هدر Bearer => Middleware Auth order + FallbackPolicy
[404] BOLA / Cross-Tenant: خواندن تیکت شرکت دیگر => Tenant isolation + Authorization
[412] Optimistic Concurrency: If-Match منقضی => ETag + EF Core ConcurrencyToken
""",
    sessions=[
        session(
            "چرا Unit Test کنترلر کافی نیست و `WebApplicationFactory<Program>` چطور کار می‌کند؟",
            "آزمایش کل پایپ‌لاین HTTP درون‌حافظه با TestServer و جایگزینی امن سرویس‌های بیرونی با ConfigureTestServices",
            """### محدودیت Unit Test تنها روی متد کنترلر

اگر فقط در Unit Test متد `controller.Create(dto)` را با `new TicketsController(mockDb)` صدا بزنی، **کل بخش‌های زیر اصلاً تست نمی‌شوند**:
- آیا مسیر `[HttpPost("/api/tickets")]` درست مپ شده است؟
- آیا `Model Binding` و `JsonStringEnumConverter` بدنهٔ JSON را درست می‌خوانند؟
- آیا ترتیب Middlewareها (`Cors -> Auth -> RateLimiter`), فیلترها، و `IExceptionHandler` (`ProblemDetails`) درست کار می‌کنند؟

### قدرت `WebApplicationFactory<Program>` + `TestServer`

کلاس **`WebApplicationFactory<Program>`** (در پکیج `Microsoft.AspNetCore.Mvc.Testing`) کل برنامهٔ واقعی تو (`Program.cs`) را در حافظه (`TestServer` بدون باز کردن پورت واقعی شبکه!) بالا می‌آورد و یک **`HttpClient`** واقعی به تو می‌دهد تا واقعی‌ترین درخواست `await client.PostAsJsonAsync(...)` را بفرستی!

- **پیش‌شرط کامپایل و جایگزینی سرویس‌ها (نکتهٔ EF Core 9/10):** انتهای `Program.cs` خط `public partial class Program { }` بگذار. برای جایگزینی سرویس‌ها در `builder.ConfigureTestServices(...)` یادت باشد در **EF Core 9 و 10** علاوه‌بر `RemoveAll<DbContextOptions<AppDbContext>>()` حتماً **`RemoveAll<IDbContextOptionsConfiguration<AppDbContext>>()`** را هم بزنی تا تنظیمات Npgsql قبلی پاک شود!

- **شبیه‌سازی Auth و جلوگیری از بوت تکراری:** با **`IClassFixture<ApiFactory>`** یک سرور مشترک می‌سازی، و با **`TestAuthHandler`** احراز هویت واقعی را شبیه‌سازی می‌کنی (`DefaultAuthenticateScheme = "Test"` و `DefaultChallengeScheme = "Test"` تا به‌جای توکن اصلی استفاده شود):

```csharp
public sealed class ApiFactory : WebApplicationFactory<Program>
{
    protected override void ConfigureWebHost(IWebHostBuilder builder) =>
        builder.ConfigureTestServices(s =>
        {
            s.RemoveAll<IPaymentClient>();
            s.AddSingleton<IPaymentClient, FakePaymentClient>();
            s.RemoveAll<IDbContextOptionsConfiguration<AppDbContext>>();
            s.RemoveAll<DbContextOptions<AppDbContext>>();
            s.AddAuthentication(o => { o.DefaultAuthenticateScheme = "Test"; o.DefaultChallengeScheme = "Test"; })
             .AddScheme<AuthenticationSchemeOptions, TestAuthHandler>("Test", _ => { });
        });
}
// انتهای Program.cs برنامهٔ اصلی:
public partial class Program { }
```

```output
// خروجی ساختار: سرور واقعی ASP.NET Core بدون باز کردن پورت شبکه، کل پایپ‌لاین HTTP و Auth شبیه‌سازی‌شده را اجرا می‌کند
```""",
            """
// نمایش تفاوت چرخهٔ اجرای ConfigureServices vs ConfigureTestServices:
var order = new List<string> { "1. Program.cs registrations", "2. ConfigureTestServices overrides for Test!" };
Console.WriteLine(string.Join(" -> ", order));
""",
            """
1. Program.cs registrations -> 2. ConfigureTestServices overrides for Test!
""",
            "اکتفا به Mock کردن کنترلر و تست نکردن مسیر HTTP واقعی، یا استفاده از `ConfigureServices` به جای `ConfigureTestServices` که باگِ نادیده گرفته شدن Override سرویس در تست می‌سازد.",
            "بگو چرا در تست یکپارچگی با `WebApplicationFactory` برای فرستادن توکن آزمایشی باید دقت کنیم کل پایپ‌لاین واقعی Auth همچنان نزدیک به واقعیت باشد.",
            "استفاده از `TestAuthHandler` با Claimهای قابل تنظیم (برای تست سناریوهای `401`، `403` و `BOLA` به عنوان دو کاربر متفاوت) بدون حذف کل لایهٔ Authorization.",
            ["raj22-waf-choice"],
            resume_index=0,
            after_text="""حالا بزرگ‌ترین سؤال دیتابیس در تست‌های API چیست؟ «برای تست دیتابیس از EF InMemory استفاده کنیم یا **Testcontainers**؟»""",
        ),
        session(
            "فریب `EF Core InMemory` در برابر **Testcontainers (PostgreSQL واقعی)** و ماتریس تست API",
            "چرایی شکست یافتن باگ‌های واقعی Unique Index، Concurrency و Transaction در InMemory و پیاده‌سازی تست‌های ضد-BOLA و ETag",
            """### چرا `UseInMemoryDatabase()` برای تست API یک **دام گول‌زننده** است؟

EF Core InMemory اصلاً یک دیتابیس رابطه‌ای نیست؛ فقط چند `Dictionary` درون رم است! اگر با `InMemory` تست بزنی:
1. **Unique Constraint (`HasIndex().IsUnique()`) اصلاً چک نمی‌شود!** پس تست یکتایی ایمیل و خطای `409 Conflict` که در فصل ۱۱ ساختیم دروغین سبز می‌شود!
2. **تراکنش‌ها و `ConcurrencyToken` / `RowVersion` دیتابیس واقعی یا SQL خام اصلاً عینِ PostgreSQL عمل نمی‌کنند!**
3. **تابع‌های خاص SQL و تاریخ‌ها** رفتار متفاوتی از محیط واقعی دارند!

### راه‌حل حرفه‌ای امروزی: **Testcontainers + `IAsyncLifetime` + `Respawn` + `WireMock.Net`**

کتابخانهٔ **`Testcontainers.PostgreSql`** همراه **`IAsyncLifetime`** (اجرای خودکار `InitializeAsync`/`DisposeAsync` در xUnit) و **`ICollectionFixture`** (اشتراک همین کانتینر Docker میان چند کلاس تست برای سرعت بالا) یک **کانتینر واقعی PostgreSQL** بالا می‌آورد و **`await db.Database.MigrateAsync()`** را می‌زند.

سپس بین هر تست با **`Respawn`** جداول در چند میلی‌ثانیه پاک می‌شوند و برای شبیه‌سازی APIهای بیرونی از **`WireMock.Net`** کمک می‌گیریم تا هر قید یکتا (`409`) و `ConcurrencyToken` (`412`) واقعی تست شود!

```csharp
public sealed class PostgresFixture : IAsyncLifetime
{
    private readonly PostgreSqlContainer _pg = new PostgreSqlBuilder("postgres:17-alpine").Build();
    public Task InitializeAsync() => _pg.StartAsync(); // و سپس MigrateAsync + Respawn بین تست‌ها
    public Task DisposeAsync() => _pg.DisposeAsync().AsTask();
}
```

```output
// خروجی ساختار: تست‌ها با PostgreSQL واقعی و قیدهای SQL واقعی بدون کثیف کردن محیط محلی اجرا می‌شوند
```

- **ماتریس ۵تایی تست و جداسازی موازی:** ۱) مسیر موفق (`200/201`)، ۲) خطای ورودی، **`System.Text.Json`** و `application/problem+json` (`400/422`)، ۳) نبود توکن (`401`)، ۴) حملهٔ BOLA بین کاربران (`404/403`)، و ۵) تضاد یکتایی یا `If-Match` (`409/412`). برای اجرای موازی بی‌خطر، هر تست داده‌اش را با **`TenantId`** / `Guid` یکتا بسازد یا بین تست‌ها با `Respawn` پاک کند.""",
            """
// چک‌های کلیدی که تنها روی دیتابیس واقعی (Testcontainers/SQL) معتبرند:
string[] realDbBehaviors =
[
    "UNIQUE constraint violation -> maps to 409 Conflict",
    "WHERE Id=@id AND Version=@v concurrency failure -> maps to 412",
    "Relational FK / Cascade / SQL projection compatibility"
];

foreach (var item in realDbBehaviors)
    Console.WriteLine("Verified only on real DB: " + item);
""",
            """
Verified only on real DB: UNIQUE constraint violation -> maps to 409 Conflict
Verified only on real DB: WHERE Id=@id AND Version=@v concurrency failure -> maps to 412
Verified only on real DB: Relational FK / Cascade / SQL projection compatibility
""",
            "تکیه بر `UseInMemoryDatabase` در تست یکپارچگی API و فرض اینکه تست سبز یعنی قید یکتا (`409`)، تراکنش و `IsConcurrencyToken` (`412`) در PostgreSQL درست کار می‌کنند.",
            "اگر روی سیستم توسعهٔ یک برنامه فقط یک کلاس تست وجود داشته باشد که بخواهد امنیت **BOLA/IDOR** تیکت شماره ۱۰۲ را روی Ticketing API تایید کند، دقیقاً چه تست HTTPای باید بنویسد؟",
            "ساخت تیکت با کاربر شرکت A -> تغییر هدر کاربر به شرکت B روی همان `HttpClient` با `WebApplicationFactory` -> ارسال `GET /api/v1/tickets/{id}` و Assert بر کد `404` (یا `403`) و چک نشدن نشت اطلاعات.",
            ["raj22-inmemory-blank", "raj22-workshop"],
            resume_index=1,
            after_text="""وقتی تمام تست‌های یکپارچگی سبز شدند، باید آمادهٔ استقرار سرور پشت Nginx/Docker و نظارت در محیط زنده شویم — فصل ۲۳: **ForwardedHeaders، Health Checks و OpenTelemetry!**""",
        ),
    ],
    activities=[
        choice_act(
            "raj22-waf-choice",
            "تفاوت آزمایش سطح متد با آزمایش پایپ‌لاین واقعی HTTP",
            "در API، کدی با `[Authorize(Policy = \"AdminOnly\")]` و Route Constraint نوشته شده اما در Unit Test با ساخت مستقیم `new TicketsController(mockDb)` هیچ خطایی پیدا نمی‌شود. علت چیست و چگونه درست تست شود؟",
            [
                "Unit Test متد، Routing/Binding/Auth را اجرا نمی‌کند؛ باید از `WebApplicationFactory` بهره گرفت",
                "زیرا xUnit در محیط .NET از صفت‌های `[Authorize]` بدون نصب پلاگین مرورگر پشتیبانی نمی‌کند",
                "زیرا کنترلرها فقط در حالت Publish به نسخهٔ Release قابلیت اجرای صحیح Route را پیدا می‌کنند",
                "باید برای تست هر اکشن کنترلر، خودِ فایل `Program.cs` را درون یک پروژهٔ Console دستی کپی کنیم",
            ],
            [0],
            [
                "",
                "موضوع ربطی به پلاگین xUnit ندارد؛ مشکل دور زدن لایهٔ HTTP هنگام صدا زدن مستقیم متد C# به جای فرستادن درخواست به `TestServer` است.",
                "Debug و Release هر دو از همان پایپ‌لاین Routing و Auth استفاده می‌کنند.",
                "`WebApplicationFactory<Program>` دقیقاً بدون کپی‌کاری کل `Program.cs` را در حافظه برای تست اجرا می‌کند!",
            ],
            "وقتی متدی را مستقیم در C# صدا می‌زنی، انگار HTTP و Middleware اصلاً وجود نداشته‌اند.",
            "`WebApplicationFactory<Program>` کل پایپ‌لاین واقعی ASP.NET Core را درون حافظه (`TestServer`) اجرا می‌کند تا Routing، Binding، Auth، ExceptionHandler و `ProblemDetails` واقعی سنجیده شوند.",
        ),
        fill_blank_act(
            "raj22-inmemory-blank",
            "جایگزینی سرویس‌های بیرونی پس از پیکربندی اصلی برنامه در تست",
            "در `CustomWebApplicationFactory` هنگام جایگزینی سرویس پیامک واقعی با Mock در متد `ConfigureWebHost`، برای آنکه ثبت تست *بعد* از سرویس‌های `Program.cs` اعمال شود کدام متد را روی `IWebHostBuilder` صدا می‌زنیم؟",
            """
protected override void ConfigureWebHost(IWebHostBuilder builder)
{
    builder.___(services =>
    {
        services.AddSingleton<ISmsSender, FakeSmsSender>();
    });
}
""",
            "ConfigureTestServices",
            ["ConfigureTestServices"],
            "متد تزریق سرویس مخصوص تست پس از Startup را بنویس",
            "این متد در `Microsoft.AspNetCore.TestHost` دقیقا بعد از `Program.cs` اجرا می‌شود تا Fake جای سرویس واقعی را بگیرد.",
            "`builder.ConfigureTestServices(...)` تضمین می‌کند ثبت سرویس تست همیشه اولویت بالاتری از ثبت عادی در `Program.cs` داشته باشد.",
        ),
        workshop_act(
            "کارگاه چندفایلی: نوشتن تست یکپارچگی کامل (Happy Path + ضد-BOLA + ProblemDetails)",
            "با الهام از `CustomWebApplicationFactory` در فایل مرجع، یک متد تست `[Fact]` بنویس که نشان دهد: ۱) کاربر سازمان A تیکتی می‌سازد (`201 Created`)، و ۲) کاربر سازمان B با توکن خودش نمی‌تواند با `GET /api/v1/tickets/{id}` به آن دسترسی یابد (`404 NotFound`) و پاسخ روی ورودی نامعتبر هم `application/problem+json` دارد.",
            """
[Fact]
public async Task CrossTenant_GetTicket_Returns404_WhileInvalidPost_ReturnsProblemDetails()
{
    var tenantAClient = factory.CreateClientAs("user-a", "tenant-a");
    var createResp = await tenantAClient.PostAsJsonAsync("/api/v1/tickets", new { title = "خطای اول" });
    Assert.Equal(HttpStatusCode.Created, createResp.StatusCode);
    var created = await createResp.Content.ReadFromJsonAsync<TicketSummaryDto>();

    var tenantBClient = factory.CreateClientAs("user-b", "tenant-b");
    var bolaResp = await tenantBClient.GetAsync($"/api/v1/tickets/{created!.Id}");
    Assert.Equal(HttpStatusCode.NotFound, bolaResp.StatusCode);

    var badResp = await tenantAClient.PostAsJsonAsync("/api/v1/tickets", new { title = "" });
    Assert.Equal(HttpStatusCode.BadRequest, badResp.StatusCode);
    Assert.Equal("application/problem+json", badResp.Content.Headers.ContentType?.MediaType);
}
""",
            "نوشتن تست انتها-به-انتهای واقعی روی `WebApplicationFactory` ثابت می‌کند نه‌تنها مسیر و DTO کار می‌کنند، بلکه جداسازی امنیتی BOLA در سطح HTTP و فرمت `application/problem+json` نیز واقعی برقرار است.",
            "دو کلاینت برای دو Tenant بساز، از پاسخ `201` آیدی را بخوان، با Tenant دوم `GET` بزن و انتظار `404` داشته باش؛ و با دادهٔ خالی نوع رسانهٔ `application/problem+json` را چک کن.",
            "تست یکپارچگی کامل برای `201`، حملهٔ متقابل `BOLA -> 404` و فرمت استاندارد `ProblemDetails`.",
            [
                "تایید ساخت تیکت با Tenant A (`201 Created`)",
                "ارسال `GET` به همان شناسه با کاربر Tenant B و Assert دقیق بر `404 NotFound` (تایید عدم BOLA)",
                "تست ورودی نامعتبر و بررسی `StatusCode` و `Content-Type == application/problem+json`",
            ],
            placeholder="متد تست یکپارچگی [Fact] را بنویس",
            code="// Write integration test verifying BOLA protection and ProblemDetails",
            files={
                "Tests/TicketingApiFactory.cs": """
public sealed class TicketingApiFactory : WebApplicationFactory<Program>
{
    public HttpClient CreateClientAs(string userId, string tenantId)
    {
        var client = CreateClient();
        client.DefaultRequestHeaders.Add("X-Test-User", userId);
        client.DefaultRequestHeaders.Add("X-Test-Tenant", tenantId);
        return client;
    }
}
""",
            },
            act_id="raj22-workshop",
        ),
    ],
    job_ready=job_ready_meta(
        problem_solved="کشف واقعی باگ‌های Routing، Model Binding، ترتیب Middleware، امنیت BOLA/Auth و محدودیت‌های دیتابیس پیش از دیپلوی با سرعت بالا و بدون اتکا به تست‌های دروغین InMemory.",
        when_not_to_use="برای آزمایش توابع خالص ریاضی یا قواعد پیچیدهٔ محاسباتیِ Domain بدون وابستگی به HTTP/DB، Unit Test مستقیم خیلی سریع‌تر و بهتر از بالا آوردن `WebApplicationFactory` است.",
        prerequisites_note="مبتنی بر کل لایه‌های `ProblemDetails` (`RAJ05`)، DI (`RAJ08`)، EF/Concurrency (`RAJ10/11`) و `BOLA` (`RAJ16`).",
        review_deep_summary="تست کنترلر به تنهایی پایپ‌لاین HTTP (Routing، Middleware، Auth، ProblemDetails، JSON) را آزمایش نمی‌کند؛ برای آن از **`WebApplicationFactory<Program>` + `TestServer`** و **`ConfigureTestServices`** استفاده کن. از **`EF Core InMemory`** برای تست یکپارچگی API بپرهیز چون Unique Constraints (`409`)، تراکنش و ConcurrencyToken (`412`) را اجرا نمی‌کند؛ جایگزین استاندارد **`Testcontainers` (PostgreSQL واقعی)** است. هر Endpoint حیاتی را با ماتریس ۴۰۱، ۴۰۳/۴۰۴ (BOLA)، ۴۰۰/۴۲۲، و ۴۰۹/۴۱۲ پوشش بده.",
        red_flags=[
            "ادعای تست شدن کل سیستم صرفاً با فراخوانی مستقیم متدهای کنترلر یا با `UseInMemoryDatabase`",
            "فراموش کردن تست سناریوهای منفی امنیت (`401`, `BOLA 404/403`) و اکتفا فقط به Happy Path (`200/201`)",
            "استفاده از `ConfigureServices` به جای `ConfigureTestServices` هنگام Override وابستگی‌ها",
        ],
        project_checklist=[
            "یک پروژهٔ تست یکپارچگی با **`WebApplicationFactory<Program>`** (با افزودن `public partial class Program { }` یا `<InternalsVisibleTo>`) و **Testcontainers PostgreSQL** به **Ticketing API** اضافه کن.",
            "دست‌کم ۵ تست ماتریس را بنویس: `201 Created`، `400 ProblemDetails`، `401` بی‌توکن، `404` ضد-BOLA بین دو Tenant، و `409`/`412` واقعی روی دیتابیس.",
        ],
        interview=interview_challenge(
            "چرایی شکست تست‌های InMemory و طراحی تست یکپارچگی واقعی با `WebApplicationFactory` و `Testcontainers`",
            "تست‌های یکپارچگی فعلی پروژه از `EF Core InMemoryDatabase` استفاده می‌کنند و تمام ۲٬۰۰۰ تست سبز است! ولی بعد از انتشار در سرور، کاربران هنگام ثبت ایمیل تکراری به‌جای `409 Conflict` خطای `500` گرفتند و وقتی دو نفر هم‌زمان تیکت ویرایش کردند، تغییرات همدیگر را پاک کردند بدون اینکه `412` برگردد! چرا تست‌های سبز این دو باگ را نگرفتند و با چه ساختاری تست را اصلاح می‌کنی؟",
            """
// Passing test with hidden production bugs:
services.AddDbContext<AppDbContext>(o => o.UseInMemoryDatabase("FakeDb"));
""",
            [
                "اگر بخواهیم در تست‌های `WebApplicationFactory` سرویس ارسال پیامک واقعی را غیرفعال کنیم و فقط یک Fake بگذاریم، چرا باید در `ConfigureTestServices` ثبت شود نه `ConfigureServices`؟",
            ],
            "تست‌ها به صورت دروغین سبز می‌شدند چون **`EF Core InMemory` یک دیتابیس رابطه‌ای نیست**: قیدهای یکتا (`UNIQUE INDEX`)، خطاهای SQL (`23505` — کد خطای استاندارد PostgreSQL برای نقض قید یکتا)، قفل و تغییر سطح سطر یا کنترل هم‌زمانی رابطه‌ای، و اجرای واقعی SQL را شبیه‌سازی نمی‌کند؛ پس `DbUpdateException` و باگ `WHERE Version = @v` اصلاً در محیط تست رخ نمی‌دهند تا دیده شوند! راه‌حل استاندارد جایگزینی `InMemory` با **`Testcontainers.PostgreSql`** (بالا آوردن یک کانتینر واقعی و ایزولهٔ PostgreSQL درون Docker برای تست‌ها همراه **`WebApplicationFactory<Program>`**) است تا تمام لایه‌های HTTP (Routing، Middleware، Auth/BOLA، ProblemDetails) به‌علاوهٔ رفتار واقعی SQL تست شوند و ماتریس کاملی از ۴۰۰، ۴۰۱، ۴۰۳/۴۰۴، ۴۰۹ و ۴۱۲ را پوشش بدهیم. برای جایگزینی سرویس‌های بیرونی هم باید از **`builder.ConfigureTestServices(...)`** استفاده کنیم؛ زیرا این Callback *بعد* از متد اصلی `Program.cs` اجرا می‌شود و مطمئن می‌شود نسخهٔ Mock واقعاً جای ثبت اصلی را در DI می‌گیرد.",
            [
                rubric_item("تشریح دقیق ناتوانی EF Core InMemory در اجرای Unique Constraint (409)، Concurrency واقعی و رفتار رابطه‌ای SQL", 40, "پیشنهاد باقی گذاشتن InMemoryDatabase و تغییر دادن Assert تست‌ها"),
                rubric_item("طراحی تست واقعی با `WebApplicationFactory<Program>` + `Testcontainers` روی ماتریس کدهای خطا و امنیت BOLA", 35, "تست مستقیم متد کنترلر بدون پایپ‌لاین HTTP"),
                rubric_item("توضیح تفاوت زمان اجرای `ConfigureTestServices` در برابر `ConfigureServices`", 25, ""),
            ],
        ),
    ),
)


RAJ23 = ra_unit(
    23,
    4,
    "استقرار پشت Proxy (ForwardedHeaders)، Health Checks و OpenTelemetry",
    "چیدمان Kestrel پشت Nginx/Docker و تنظیم امن UseForwardedHeaders (جایگاه بالای پایپ‌لاین + KnownProxies ضد Spoofing IP)؛ Health Checks (/health/live vs /health/ready و فاجعهٔ چک DB در /live در Kubernetes)؛ OpenTelemetry (لاگ ساختاریافته با TraceId/SpanId بدون PII، Tracing توزیع‌شده، RED Metrics و دام High Cardinality)",
    "آماده‌سازی API برای استقرار ایمن روی Docker/Kubernetes با ردیابی دقیق درخواست‌ها بدون کرش زنجیره‌ای پادها یا انفجار سیستم مانیتورینگ",
    "چرا قرار دادن چک دیتابیس داخل `/health/live` ممکن است در یک اختلال ۵ ثانیه‌ای دیتابیس باعث ری‌استارت دسته-جمعی کل کلاستر Kubernetes شود؟ و چرا نباید `ticketId` یا `userId` را درون برچسب (Tag) متریک OpenTelemetry بگذاریم؟",
    prerequisites=["RAJ06", "RAJ18", "RAJ22"],
    example="""
using Microsoft.AspNetCore.Http;
using Microsoft.Extensions.Diagnostics.HealthChecks;

// مقایسهٔ دقیق تفکیک Liveness (آیا پروسس زنده است؟) از Readiness (آیا برای دریافت ترافیک به DB وصل است؟):
var checks = new (string Name, string Tag, HealthStatus Result)[]
{
    ("self", "live", HealthStatus.Healthy),
    ("postgres-db", "ready", HealthStatus.Unhealthy),
};

bool isLive = checks.Where(c => c.Tag == "live").All(c => c.Result == HealthStatus.Healthy);
bool isReady = checks.All(c => c.Result == HealthStatus.Healthy);

Console.WriteLine($"/health/live  => {(isLive ? 200 : 503)} (Pod stays running, no cascading restart!)");
Console.WriteLine($"/health/ready => {(isReady ? 200 : 503)} (LoadBalancer stops sending traffic until DB recovers)");
""",
    example_output="""
/health/live  => 200 (Pod stays running, no cascading restart!)
/health/ready => 503 (LoadBalancer stops sending traffic until DB recovers)
""",
    sessions=[
        session(
            "پشت Reverse Proxy (`UseForwardedHeaders`) و تمایز حیاتی `/health/live` با `/health/ready`",
            "جلوگیری از جعل IP کلاینت پشت Nginx و پیشگیری از ری‌استارت زنجیره‌ای پادها در Kubernetes",
            """### اجرای Kestrel پشت Nginx / Cloud Load Balancer: داستان `UseForwardedHeaders`!

وقتی API در Docker پشت Nginx اجرا می‌شود، برای Kestrel تمام درخواست‌ها از طرف IP لوپ‌بک خود Nginx (`127.0.0.1` یا `172.18.0.1`) می‌آیند و ارتباط داخلی هم گاهی HTTP ساده است! بدون `app.UseForwardedHeaders()`:
- `HttpContext.Connection.RemoteIpAddress` همیشه IP پروکسی است (پس Rate Limit همه را با هم بلاک می‌کند!).
- `Request.Scheme` همیشه `http` دیده می‌شود (پس ساخت لینک و Auth ریدایرکت‌ها خراب می‌شود!).

**قیدهای امنیتی `ForwardedHeadersOptions` و خاتمهٔ TLS در لبه:**

- جایگاهش باید **بالای پایپ‌لاین** (پیش از `Cors`, `RateLimiter`, `Authentication`) باشد؛ وقتی گواهی TLS روی Nginx خاتمه می‌یابد (`TLS Termination`), هدر `X-Forwarded-Proto: https` به Kestrel می‌فهماند ارتباط بیرونی امن است.
- هرگز از هر آدرسی `X-Forwarded-For` را قبول نکن: **`KnownProxies`/`KnownIPNetworks`** (در `.NET 10` جایگزین `KnownNetworks` منسوخ) را ست کن و از **`ForwardLimit = 1`** (که پیش‌فرض ASP.NET Core است؛ فقط اگر دو پروکسی مطمئن مثل Cloudflare سپس Nginx در زنجیره داری `ForwardLimit = 2` می‌گذاری) محافظت کن تا مهاجم با هدر جعلی Rate Limiter را دور نزند!

### دام معروف Kubernetes: Startup، Liveness و Readiness Probe!

| مسیر سلامت | سؤال کلیدی | چه چیزهایی باید چک شود؟ | واکنش زیرساخت در خطای ۵۰۳ |
| --- | --- | --- | --- |
| **`/health/live`** | «آیا پروسس اپ قفل یا مرده است؟» | فقط پاسخ سریع خود اپ (`self => Healthy`)؛ **هرگز دیتابیس یا Redis را در `/live` چک نکن!** (اگر اپ بوتِ کندی دارد از `/health/startup` کمک بگیر!) | **Kill و Restart کردن کانتینر!** (اگر DB ۵ ثانیه قطع شود و `/live` خطای ۵۰۳ بدهد، کل پادهای API هم‌زمان Kill و Restart می‌شوند و کل سیستم سقوط می‌کند!) |
| **`/health/ready`** | «آیا آماده‌ام ترافیک مشتری بگیرم؟» | اتصال PostgreSQL، Redis و وابستگی‌های بحرانی (با timeout کوتاه مثلاً ۲ ثانیه) | **قطع موقت ارسال ترافیک** از Load Balancer به این پاد تا دوباره سالم شود (بدون ری‌استارت!) |

```csharp
builder.Services.AddHealthChecks()
    .AddCheck("self", () => HealthCheckResult.Healthy(), tags: ["live"])
    .AddCheck("postgres", () => HealthCheckResult.Healthy(), tags: ["ready"]);

app.MapHealthChecks("/health/live", new HealthCheckOptions { Predicate = r => r.Tags.Contains("live") })
   .AllowAnonymous().DisableRateLimiting();
app.MapHealthChecks("/health/ready", new HealthCheckOptions { Predicate = r => r.Tags.Contains("ready") })
   .AllowAnonymous().DisableRateLimiting();
```

```output
// خروجی ساختار: تفکیک تگ‌های live و ready جلوی ری‌استارت زنجیره‌ای پادها را در قطعی DB می‌گیرد
```

### بسته‌بندی تولیدی با `Dockerfile` چندمرحله‌ای، `compose.yaml` و خط لولهٔ CI

در استقرار واقعی `.NET 10`، ساخت ایمیج سبک با **Multi-stage Build** (مرحلهٔ `sdk` برای Build و تصویر کوچک `aspnet:10.0-chiseled` همراه `USER app` بدون کامپایلر و روت) و هماهنگی با PostgreSQL سالم در `compose.yaml` کنار تست خودکار **GitHub Actions CI** انجام می‌شود:

```dockerfile
FROM mcr.microsoft.com/dotnet/sdk:10.0 AS build
WORKDIR /src
COPY ShopCore.Api/*.csproj ./ShopCore.Api/
RUN dotnet restore ShopCore.Api/ShopCore.Api.csproj
COPY . .
RUN dotnet publish ShopCore.Api/ShopCore.Api.csproj -c Release -o /app/publish

FROM mcr.microsoft.com/dotnet/aspnet:10.0-chiseled AS runtime
WORKDIR /app
USER app
COPY --from=build /app/publish .
ENTRYPOINT ["dotnet", "ShopCore.Api.dll"]
```

```yaml
# compose.yaml (کوتاه‌شده برای توسعه/پیش‌تولید) + CI (ci.yml)
services:
  postgres:
    image: postgres:17-alpine
    healthcheck:
      test: ["CMD-SHELL", "pg_isready -U postgres"]
      interval: 5s
      retries: 5
  api:
    build: .
    depends_on:
      postgres:
        condition: service_healthy
```

```yaml
# GitHub Actions: Restore -> Build (هشدارها خطا) -> Test
- run: dotnet restore
- run: dotnet build --no-restore -warnaserror
- run: dotnet test --no-build
```""",
            """
using Microsoft.AspNetCore.Builder;
using Microsoft.AspNetCore.HttpOverrides;

var fho = new ForwardedHeadersOptions
{
    ForwardedHeaders = ForwardedHeaders.XForwardedFor | ForwardedHeaders.XForwardedProto,
    ForwardLimit = 1
};

Console.WriteLine($"ForwardedHeaders configured cleanly: Limit={fho.ForwardLimit}, Flags={fho.ForwardedHeaders}");
""",
            """
ForwardedHeaders configured cleanly: Limit=1, Flags=XForwardedFor, XForwardedProto
""",
            "گذاشتن چک اتصال PostgreSQL داخل `/health/live` (باعث فاجعهٔ ری‌استارت زنجیره‌ای پادها در اختلال موقت DB)، یا تمیز کردن `KnownProxies.Clear()` در محیط اینترنت مستقیم بدون فایروال پیش‌روی.",
            "بگو اگر ۱۰ کانتینر API به یک PostgreSQL وصل باشند و دیتابیس برای ۳۰ ثانیه **Failover** (جابه‌جایی خودکار به سرور/نود جایگزین هنگام اختلال) کند، گذاشتن چک دیتابیس روی `/health/live` چه فاجعه‌ای رقم می‌زند.",
            "هر ۱۰ پاد هم‌زمان ری‌استارت می‌شوند و همزمان هنگام بوت دوباره با Startup Pool به DB تازه زنده شده هجوم آورده و آن را دوباره از پا می‌اندازند!",
            ["raj23-health-choice", "raj23-cardinality-blank"],
            resume_index=0,
            after_text="""حالا API در کانتینر سالم کار می‌کند؛ اما اگر فردا مشتری گفت «درخواست دیروزم ۲ ثانیه طول کشید»، چطور از میان ۱۰ میکروسرویس دقیقاً همان خط کدِ کند را بیابیم؟ پاسخ: **OpenTelemetry**!""",
        ),
        session(
            "سه ستون **OpenTelemetry** (Logs، Traces، Metrics) و تلهٔ **High Cardinality**",
            "همبسته‌سازی لاگ‌ها با TraceId، الگوی ILogger Message Templates + [LoggerMessage] و جلوگیری از انفجار حافظه متریک",
            """### سه ستون مشاهده‌پذیری (Observability) با **OpenTelemetry (OTel)** در `.NET 10`

در ASP.NET Core، ابزار استاندارد صنعتی **OpenTelemetry** (بدون قفل شدن به یک شرکت خاص) به‌صورت بومی روی **`ActivitySource`** و **`Meter`** دات‌نت نشسته و سه داده می‌سازد:

1. **Traces (ردگیری توزیع‌شده و Head vs Tail Sampling):** مسیر یک درخواست را از API تیکتینگ به SQL و سرویس بیرونی (`HttpClient`) با سربرگ **`traceparent` (W3C)** دنبال می‌کند: در **Head Sampling** همان لحظهٔ شروع درخواست به‌شکل تصادفی مثلاً ۱۰٪ ردیابی انتخاب می‌شود، ولی با **Tail Sampling** (در OpenTelemetry Collector پس از پایان کل مسیر) می‌توانی **۱۰۰٪ خطاها و کندترین درخواست‌ها** را نگه داری و تنها درصد کمی از درخواست‌های سالم را ذخیره کنی!
2. **Structured Logs (`ILogger` Message Templates + `[LoggerMessage]`):** همیشه به جای `$"Ticket {id}"` از الگوی **`logger.LogInformation("Ticket {TicketId} created", id)`** یا سورس‌جنراتور پرسرعت زیر استفاده کن تا فیلدها بدون Alloc اضافی درون **Elasticsearch / Loki** و همراه با `TraceId`/`SpanId` ثبت شوند (هرگز **PII** یا فیلدهای محرمانه مثل **`req.Password`** و **`authHeader`** را لاگ نکن):

```csharp
[LoggerMessage(Level = LogLevel.Information, Message = "Ticket {TicketId} created")]
static partial void LogTicketCreated(ILogger logger, int ticketId);
```

```output
// خروجی ساختار: تولید کد لاگ در زمان کامپایل بدون تخصیص رشته و با فیلدهای ساختاری آمادهٔ جست‌وجو
```

3. **Metrics (متریک‌ها در Prometheus) و عمر `Meter`:** نمودارهای عددی **RED (`Rate` نرخ درخواست، `Errors` نرخ خطا، `Duration` مدت زمان پاسخ)** که در **Prometheus** ذخیره می‌شوند. در `.NET` در تنظیم کلی از `builder.Services.AddOpenTelemetry().WithTracing(...).WithMetrics(...)` استفاده کن و **هرگز به ازای هر درخواست HTTP `new Meter(...)` نساز** (`IMeterFactory` تزریق کن یا `Meter` را `Singleton` نگه دار — نمونهٔ کنسولی پایین فقط دموی یک‌فایلی است!).

### تلهٔ مرگبار مصاحبه در Metrics: **High Cardinality (تنوع بالای برچسب‌ها!)**

مصاحبه‌گر می‌پرسد: «برنامه‌نویسی برای شمارش خطاها، متریک `http_errors_total` را با Tagهای `(status_code, endpoint, user_id, ticket_id)` ثبت کرده! چرا Prometheus (بانک سری‌زمانی متریک‌ها) و مانیتورینگ از کار افتاد؟»

پاسخ دقیق: هر ترکیب جدید Tagها در پایگاه دادهٔ سری‌زمانی یک **Series جدید در حافظه** می‌سازد! `status_code` و `route` (`"/api/tickets/{id}"` نه `"/api/tickets/401"`!) تعداد ثابتی (~۲۰ تا) دارند (**Low Cardinality**).

اما اگر **`user_id`, `ticket_id` یا URL خام با Query String** را در Tag متریک بگذاری، به تعداد میلیون‌ها کاربر میلیون‌ها Series ساخته می‌شود و رم Prometheus منفجر می‌گردد! جای `user_id` و `ticket_id` در **Logs و Traces** است، نه Tagsِ Metrics!""",
            """
using System.Diagnostics;
using System.Diagnostics.Metrics;

using var activitySource = new ActivitySource("Ticketing.Api");
using var meter = new Meter("Ticketing.Api");
var createdCounter = meter.CreateCounter<long>("ticketing_created_total");

// Low-cardinality metric tags ONLY (no ticketId/userId in metric tags!):
createdCounter.Add(1, new KeyValuePair<string, object?>("priority", "High"), new KeyValuePair<string, object?>("channel", "Web"));

Console.WriteLine("Metric emitted with low-cardinality tags (priority, channel) - Safe for Prometheus/OTel!");
""",
            """
Metric emitted with low-cardinality tags (priority, channel) - Safe for Prometheus/OTel!
""",
            "قرار دادن `ticketId`، `userId`، `Request.Path` خام (به جای Route Pattern مثل `/tickets/{id}`) یا `traceId` درون Tagsِ متریک‌های OpenTelemetry (ایجاد High Cardinality)، یا لاگ کردن کل هدرها و توکن JWT.",
            "بگو فرق `/api/tickets/9582` با الگوی `/api/tickets/{id}` در تگ‌های متریک تاخیر (Histogram Duration) چیست و چرا `ILogger` نباید با `$` رشته بسازد.",
            "استفاده از الگوی Route به‌جای مقدار واقعی ID تعداد Series متریک را ثابت نگه می‌دارد (Low Cardinality)، و قالب Message Template (`{TicketId}`) در `ILogger` فیلد ساختاریافته بدون تلفات رشته می‌سازد.",
            ["raj23-otel-bug"],
            resume_index=1,
            after_text="""فقط یک ایستگاه مانده به پایان دوره! در فصل ۲۴ (**REST vs gRPC vs GraphQL، فشرده‌سازی و چک‌لیست نهایی لانچ Production**) کل مسیر را جمع‌بندی می‌کنیم.""",
        ),
    ],
    activities=[
        choice_act(
            "raj23-health-choice",
            "تفکیک بررسی زنده بودن از آماده بودن در استقرار ابری",
            "در پیکربندی Kubernetes، مهندسی هر دو مسیر `/health/live` و `/health/ready` را به چک اتصال PostgreSQL و Redis وصل کرده است. وقتی دیتابیس به مدت ۱۵ ثانیه به خاطر آپدیت شبکه از دسترس خارج می‌شود چه رخ می‌دهد؟",
            [
                "هیچ مشکلی پیش نمی‌آید و Kubernetes مودبانه صبر می‌کند تا دیتابیس پس از ۱۵ ثانیه برگردد",
                "سرویس‌ها به‌طور خودکار تمام کوئری‌های شکست‌خورده را تا وصل شدن دیتابیس در کد `OutputCache` می‌نویسند",
                "`Liveness Probe` خطا می‌دهد و کل پادهای سالم API هم‌زمان Kill و Restart می‌شوند",
                "فقط ترافیک جدید قطع می‌شود ولی هیچ پاد APIای ری‌استارت نخواهد شد",
            ],
            [2],
            [
                "اگر Liveness 503 بدهد، Kubernetes فکر می‌کند خودِ کانتینر اپ هنگ کرده و آن را Kill می‌کند!",
                "`OutputCache` ارتباطی به خطاهای سلامت `/health/live` و صف نوشتن دیتابیس ندارد.",
                "",
                "درست برعکس: عدم ری‌استارت و قطع ترافیک رفتار `Readiness` است؛ رفتار `Liveness` ری‌استارت کردن کانتینر است!",
            ],
            "واکنش شکست Liveness = Restart Container؛ واکنش شکست Readiness = Remove from Load Balancer.",
            "چک دیتابیس/Redis باید تنها در `/health/ready` باشد؛ `/health/live` فقط باید سلامت خود پروسس اپ را بگوید تا اختلال موقت دیتابیس باعث ری‌استارت دسته-جمعی پادها نشود.",
        ),
        bug_line_act(
            "raj23-otel-bug",
            "پیدا کردن باگ انفجار حافظه مانیتورینگ و نشت اطلاعات",
            "کدام خط از این ثبت متریک OpenTelemetry به دلیل تنوع بی‌نهایت مقادیر (**High Cardinality**) باعث منفجر شدن رم Prometheus و سیستم متریک می‌شود؟",
            """
ticketRequests.Add(1,
    new KeyValuePair<string, object?>("http.method", context.Request.Method),
    new KeyValuePair<string, object?>("http.route", "/api/tickets/{id}"),
    new KeyValuePair<string, object?>("user.id", currentUserId),
    new KeyValuePair<string, object?>("status_code", 201));
""",
            4,
            "دقت کن کدام فیلد می‌تواند صدها هزار تا میلیون‌ها مقدار یکتا داشته باشد!",
            "قرار دادن شناسهٔ یکتای کاربر (`user.id`) یا `ticket.id` در برچسب متریک‌ها باعث High Cardinality و انفجار حافظه در Prometheus می‌شود؛ `user.id` را تنها در **Logs و Trace Span Attributeها** بگذار، نه Tags متریک.",
            "// Drop user.id from metric tags; attach userId only to structured Logs/Trace Span if permitted without PII",
        ),
        fill_blank_act(
            "raj23-cardinality-blank",
            "فعال‌سازی خواندن آی‌پی واقعی کلاینت پشت پروکسی معکوس",
            "در `Program.cs` اپلیکیشنی که پشت Nginx/Docker اجرا می‌شود، جای خالی را پر کن تا `X-Forwarded-For` و `X-Forwarded-Proto` پیش از Middlewareهای امنیت و Auth خوانده شوند.",
            """
var app = builder.Build();
app.UseExceptionHandler();
app.___();
app.UseRouting();
""",
            "UseForwardedHeaders",
            ["UseForwardedHeaders"],
            "متد میانی خواندن سربرگ‌های پروکسی معکوس را بنویس",
            "همنام با پکیج و قابلیت `ForwardedHeaders` روی `IApplicationBuilder` است.",
            "`app.UseForwardedHeaders()` در ابتدای پایپ‌لاین باعث می‌شود `RemoteIpAddress` و `Scheme` (`https`) واقعی کلاینت جایگزین IP لوپ‌بک Proxy شوند.",
        ),
    ],
    job_ready=job_ready_meta(
        problem_solved="حذف باگ‌های استقرار پشت Nginx/LoadBalancer (مثل IP جعلی یکسان برای همهٔ کاربران یا ریدایرکت‌های `http` شکسته)، پیشگیری از سقوط زنجیره‌ای پادهای Kubernetes هنگام آپدیت DB و جلوگیری از کرش Prometheus بر اثر High Cardinality.",
        when_not_to_use="قرار دادن `KnownProxies.Clear()` فقط در صورتی که API در یک شبکهٔ ایزوله بوده و ترافیکش ۱۰۰٪ منحصراً از یک Cloud Load Balancer قابل‌اعتماد بگذرد بررسی می‌شود؛ وگرنه هدر `X-Forwarded-For` قابل جعل است.",
        prerequisites_note="مبتنی بر ترتیب پایپ‌لاین (`RAJ06`) و Rate Limiting (`RAJ18`).",
        review_deep_summary="پشت Reverse Proxy حتماً `UseForwardedHeaders()` را ابتدای پایپ‌لاین با `KnownProxies` امن بگذار. `/health/live` فقط سلامت خود پروسس اپ است (**هرگز** DB/Redis چک نشود!) تا از ری‌استارت زنجیره‌ای در Kubernetes جلوگیری شود؛ چک DB و Redis با Timeout کوتاه مخصوص `/health/ready` است. در **OpenTelemetry** سه ستون Logs (ساختاریافته با `TraceId` بدون PII)، Traces (`traceparent`) و Metrics (RED) داریم؛ و **هرگز** `userId`، `ticketId` یا آدرس‌های پارامتردار خام را در Tags متریک نگذار (خطر **High Cardinality**).",
        red_flags=[
            "چک کردن PostgreSQL یا سرویس‌های بیرونی درون `/health/live` (Liveness Probe)",
            "قرار دادن `userId`، `ticketId` یا مسیر خام حاوی ID داخل برچسب‌های متریک OpenTelemetry/Prometheus",
            "حذف `KnownProxies`/`KnownIPNetworks` (`KnownNetworks` قدیمی) بدون حفاظت لبه (امکان Spoofing هدر `X-Forwarded-For` برای دور زدن Rate Limiter)",
        ],
        project_checklist=[
            "در **Ticketing API** دو مسیر صریح `MapHealthChecks(\"/health/live\")` (فقط تگ `\"live\"`) و `MapHealthChecks(\"/health/ready\")` (تگ `\"ready\"` متصل به چک PostgreSQL) را با هم تفکیک کن.",
            "`UseForwardedHeaders()` را پیش از `UseRateLimiter()` اضافه و در لاگ‌ها مطمئن شو `TraceId` ثبت می‌شود ولی هدر `Authorization` یا توکن لاگ نمی‌شوند.",
        ],
        interview=interview_challenge(
            "تشخیص سقوط زنجیره‌ای Kubernetes (`/health/live`)، جعل `X-Forwarded-For` و انفجار متریک",
            "سه حادثهٔ Production در استقرار Kubernetes گزارش شده: ۱) با یک وقفهٔ ۱۰ ثانیه‌ای دیتابیس، تمام ۱۲ پاد API هم‌زمان ری‌استارت شده و کل سیستم را زمین زدند! ۲) مهاجم توانست با ارسال هدر `X-Forwarded-For` ساختگی کل Rate Limiter را دور بزند؛ ۳) سرور Prometheus از کمبود حافظه کرش کرد بعد از اینکه متریکی با تگ `ticket_id` و `path` خام اضافه شد! ریشهٔ هر سه و راه‌حل چیست؟",
            """
app.MapHealthChecks("/health/live"); // includes Npgsql DB check!
builder.Services.Configure<ForwardedHeadersOptions>(o => { o.KnownIPNetworks.Clear(); o.KnownProxies.Clear(); });
counter.Add(1, new("ticket_id", id), new("raw_path", ctx.Request.Path));
""",
            [
                "تفاوت دقیق سه ستون OpenTelemetry (Logs، Traces و Metrics) هنگام پیدا کردن دلیل کندی یک درخواست ۲ ثانیه‌ای در سرویس چیست؟",
            ],
            "۱) **سقوط زنجیره‌ای از `/health/live` بود:** قرار دادن چک دیتابیس داخل **Liveness Probe** باعث می‌شود هنگام قطعی ۱۰ ثانیه‌ای DB، Kubernetes تصور کند خود پروسس‌های .NET مرده‌اند و هم‌زمان همهٔ ۱۲ پاد را Kill و Restart کند (که با هجوم دوباره هنگام بالا آمدن کار را بدتر می‌کند!). چک دیتابیس باید تنها روی **`/health/ready`** باشد (که فقط ترافیک جدید را موقتاً می‌بندد بی‌آنکه پاد را بکشد) و `/live` صرفاً پاسخ `self` بدهد. ۲) پاک کردن کورکورانهٔ **`KnownProxies` و `KnownIPNetworks`** (در نسخه‌های جدید جایگزین `KnownNetworks`) در محیطی که کلاینت مستقیم هم به پورت وصل می‌شود اجازه می‌دهد مهاجم خودش هدر `X-Forwarded-For` جعلی بفرستد و هر دفعه IP تازه‌ای برای Rate Limiter جا بزند! باید فهرست پروکسی‌های واقعی (Subnet یا IP Nginx) ثبت شود. ۳) کرش Prometheus خطای کلاسیک **High Cardinality** است: `ticket_id` و مسیر خام (`/tickets/101`) میلیون‌ها سری زمانی در حافظه می‌سازند؛ در Metrics فقط برچسب‌های کم‌تنوع (`http.route` مثل `/tickets/{id}` و `status_code`) مجازند و `ticket_id` تنها جایگاهش در Structured Logs / Trace Spans (بدون PII) است. و دربارهٔ ۳ ستون: Metric به ما می‌گوید کدام مسیر **p95** (صدک ۹۵ام تاخیر، یعنی کندترین سرعت در ۹۵٪ درخواست‌های عادی) کند شده، Trace (با `traceparent`) نشان می‌دهد دقیقاً کدام گام (`SQL` یا `HttpClient`) از آن ۲ ثانیه زمان برده، و Structured Log با همان `TraceId` جزئیات متنی خطا را نمایش می‌دهد.",
            [
                rubric_item("تفکیک صحیح `/health/live` (فقط اپ، ضد ری‌استارت زنجیره‌ای) از `/health/ready` (DB/Redis)", 35, "تایید قرار دادن چک دیتابیس درون `/health/live`"),
                rubric_item("تشخیص ریسک حذف `KnownProxies`/`KnownIPNetworks` برای جعل IP در RateLimiter و اهمیت `ForwardLimit`", 30, "پیشنهاد `KnownProxies.Clear()` برای همهٔ سرورهای اینترنتی"),
                rubric_item("تحلیل High Cardinality در Metrics (استفاده از route template به جای raw path و ID) و کارکرد ۳ ستون OTel", 35, ""),
            ],
        ),
    ),
)


RAJ24 = ra_unit(
    24,
    4,
    "مقایسهٔ پروتکل‌ها (REST vs gRPC vs GraphQL)، فشرده‌سازی و چک‌لیست لانچ Production",
    "مقایسهٔ مهندسی REST vs gRPC (Protobuf/HTTP2/Streaming بین میکروسرویس‌ها) vs GraphQL (مزایا در برابر چالش N+1 و کش HTTP)؛ Response Compression (Brotli/Gzip و ریسک BREACH روی دادهٔ حساس)؛ UseRequestTimeouts و Graceful Shutdown؛ جمع‌بندی کل Ticketing API",
    "دفاع از انتخاب معماری API در جلسهٔ طراحی سیستم (System Design) و بررسی چک‌لیست نهایی انتشار بدون ریسک به محیط Production",
    "فصل پایانی دورهٔ `REST API`! تقریباً هر مصاحبهٔ سطح Mid/Senior با این سؤال سیستم‌دیزاین تمام می‌شود: «چه زمانی به جای REST سراغ gRPC یا GraphQL می‌رویم، چه زمانی فشرده‌سازی پاسخ خطر امنیتی دارد و پیش از دیپلوی نهایی چه چیزهایی را چک می‌کنی؟»",
    prerequisites=["RAJ12", "RAJ20", "RAJ21", "RAJ23"],
    example="""
// ماتریس تصمیم‌گیری معماری پروتکل در جلسهٔ مصاحبهٔ System Design:
var matrix = new (string Scenario, string Choice, string Reason)[]
{
    ("API عمومی موبایل و وب + کش CDN/ETag", "REST (HTTP/JSON)", "کش استاندارد HTTP، OpenAPI و سادگی ابزارها"),
    ("ارتباط پرسرعت داخلی بین دو میکروسرویس .NET", "gRPC (HTTP/2 + Protobuf)", "قرارداد سفت Protobuf، باینری فشرده و Streaming دوطرفه"),
    ("داشبورد پیچیده با نیازهای متنوع داده بدون Over-fetching", "GraphQL", "انتخاب دقیق فیلدها توسط کلاینت (با DataLoader ضد N+1)")
};

foreach (var m in matrix)
    Console.WriteLine($"{m.Scenario} => {m.Choice} ({m.Reason})");
""",
    example_output="""
API عمومی موبایل و وب + کش CDN/ETag => REST (HTTP/JSON) (کش استاندارد HTTP، OpenAPI و سادگی ابزارها)
ارتباط پرسرعت داخلی بین دو میکروسرویس .NET => gRPC (HTTP/2 + Protobuf) (قرارداد سفت Protobuf، باینری فشرده و Streaming دوطرفه)
داشبورد پیچیده با نیازهای متنوع داده بدون Over-fetching => GraphQL (انتخاب دقیق فیلدها توسط کلاینت (با DataLoader ضد N+1))
""",
    sessions=[
        session(
            "نبرد طراحی سیستم: **REST vs gRPC vs GraphQL**",
            "انتخاب آگاهانهٔ پروتکل بر اساس کلاینت، کش‌پذیری، کارایی شبکه و پیچیدگی توسعه",
            """### سه پروتکل اصلی وب و سه مفهوم کلیدی پیش از مقایسه

- **Protobuf و HTTP/2 Multiplexing (در gRPC):** به جای متن JSON باینری فشرده (**Protobuf**) روی کانال چندلوله‌ای (**Multiplexing**: عبور ده‌ها درخواست هم‌زمان روی یک اتصال TCP) فرستاده می‌شود.
- **DataLoader (در GraphQL):** جمع‌کنندهٔ خودکار کوئری‌های تودرتو درون یک درخواست تا جلوی مشکل **`N+1`** در گراف گرفته شود.

| معیار تصمیم‌گیری | **REST (HTTP + JSON)** | **gRPC (HTTP/2 + Protobuf)** | **GraphQL (تک Endpoint)** |
| --- | --- | --- | --- |
| خوانایی و سادگی دیباگ | عالی (متن JSON، curl، مرورگر) | باینری و ناخوانا بدون ابزار `.proto`؛ نیازمند gRPC-Web در مرورگر | متنی (JSON)، ولی معمولاً تک-آدرسه با متد `POST` |
| کش استاندارد HTTP/CDN | **عالی!** (`ETag`, `304`, `Cache-Control`, URI یکتا) | ضعیف در کش CDN مرورگری | **سخت!** چون اغلب درخواست‌ها `POST /graphql` هستند (مگر با **`Persisted Queries`** روی `GET`) |
| سرعت و حجم در میکروسرویس | خوب | **فوق‌العاده سریع و سبک** (Binary Protobuf + Multiplexing روی HTTP/2 و Streaming دوطرفه) | خوب، ولی در سرور خطر حملهٔ کوئری‌های عمیق و **`N+1`** دارد (نیازمند `DataLoader` و محدودیت Depth!) |
| Over/Under-Fetching | ممکن است فیلد اضافی بفرستد یا دو Request بخواهد | قرارداد دقیق پیام با `.proto` | **بهترین برای UIهای گراف‌مانند:** کلاینت دقیقاً فیلدهای دلخواهش را می‌خواهد |

### بهترین ترکیب در دنیای واقعی + مرز **API Gateway** با سرویس‌ها

در اکثر معماری‌های واقعی بک‌اند `.NET` ترکیب هوشمند **REST در لبه (API Gateway برای احراز هویت/TLS/RateLimit عمومی و کلاینت موبایل و وب)** + **gRPC در ارتباطات داخلی پرفشار بین میکروسرویس‌ها** بهترین کارایی را می‌دهد — با این قید که مجوزهای ظریف مالکیت رکورد (**BOLA/BFLA**) همیشه درون خودِ هر سرویس بماند!

### نقشهٔ ۳۰ دقیقه‌ای طراحی سیستم در مصاحبه (System Design Playbook)

- **۰ تا ۴ دقیقه (مرزبندی و مقیاس):** پرسیدن تعداد کاربر هم‌زمان (RPS)، نسبت خواندن به نوشتن، نیاز ثبات قوی (پرداخت) در برابر نهایی (`Eventual Consistency`) و SLO تاخیر.
- **۵ تا ۱۲ دقیقه (قرارداد و مدل داده):** تعریف Endpointهای REST سطح ۲، جداول اصلی PostgreSQL، کلیدها (`Guid.CreateVersion7()`) و ایندکس ترکیبی برای `Keyset Pagination`.
- **۱۳ تا ۲۴ دقیقه (گلوگاه و مقیاس‌پذیری):** افزودن `HybridCache` (L1+L2 ضد Stampede)، **`Transactional Outbox`** برای تماس‌های نامطمئن بیرونی و `RateLimiter`.
- **۲۵ تا ۳۰ دقیقه (تاب‌آوری و مشاهده‌پذیری):** بررسی Timeout بودجه‌ای (`Polly v8`)، تفکیک `/health/live` و `/health/ready` و ردگیری با `OpenTelemetry`.""",
            """
// نمونه شاخص‌های کنترلی برای امن‌سازی GraphQL در برابر کوئری تودرتوی مخرب vs کش‌پذیری REST:
int maxGraphQlDepth = 5;
bool restUsesHttpCache = true;
Console.WriteLine($"GraphQL requires MaxDepth={maxGraphQlDepth} & DataLoader; REST natively supports HTTP Cache={restUsesHttpCache}");
""",
            """
GraphQL requires MaxDepth=5 & DataLoader; REST natively supports HTTP Cache=True
""",
            "توصیه به بازنویسی تمام REST APIهای عمومی به gRPC بدون در نظر گرفتن محدودیت مرورگرها و CDN، یا رها کردن GraphQL بدون `DataLoader` و سقف عمق کوئری (Query Depth Limiting).",
            "اگر مصاحبه‌گر بگوید «چرا برای API عمومی موبایل‌اپ به جای GraphQL همان REST را نگه داشتی؟» سه دلیل عملی بیار.",
            "کش آمادهٔ HTTP/CDN با `ETag` و `GET`، نبود ریسک کوئری‌های عمیق مخرب (DoS / N+1 پیچیده) و سادگی مانیتورینگ وضعیت‌های `2xx/4xx/5xx`.",
            ["raj24-protocol-match"],
            resume_index=0,
            after_text="""اکنون پیش از زدن دکمهٔ انتشار نهایی در Production، دو ظرافت پایانی (`Response Compression` + خطای BREACH و `Graceful Shutdown` + `UseRequestTimeouts`) و چک‌لیست کل دوره را می‌بینیم.""",
        ),
        session(
            "فشرده‌سازی (`Brotli/Gzip` و هشدار BREACH)، `RequestTimeouts` و چک‌لیست نهایی لانچ",
            "تنظیم درست Compression و Timeoutهای سراسری در .NET 10 و بستن ایمن کانکشن‌های جاری در زمان آپدیت سرور",
            """### فشرده‌سازی پاسخ (`Brotli`/`Gzip`) و حملهٔ طولی **BREACH**

فشرده‌سازی پاسخ (`app.UseResponseCompression()` با **`Brotli`** و سپس `Gzip`) حجم فایل‌های JSON طولانی لیست تیکت‌ها را تا ۷۰–۸۰٪ کم می‌کند!

**تلهٔ BREACH:** پیش‌فرض `.NET` مقدار **`EnableForHttps = false`** است؛ اگر روی پاسخ‌های HTTPS (چه در Kestrel و چه پشت Nginx/TLS Termination) هم راز/کوکی/توکن CSRF و هم متن ورودیِ منعکس‌شدهٔ کاربر با هم فشرده شوند، مهاجم از **تغییر طول بایت خروجی** راز را حدس می‌زند (تنها روی JSON بدون کوکی/رازِ مشترک امن است).

### `UseRequestTimeouts`، **Graceful Shutdown** و ترفند `preStop` در Kubernetes

1. **`AddRequestTimeouts(...)` و `UseRequestTimeouts()`:** فراخوانی خالی `AddRequestTimeouts()` مقدار `DefaultPolicy` را `null` می‌گذارد (هنگام اتصال Debugger در حالت Debug اعمال Timeout برای راحتی دیباگ موقتاً متوقف می‌شود) و **ماهیتاً مشارکتی (Cooperative) از طریق `HttpContext.RequestAborted` است**؛ پس متدهای EF Core و HttpClient حتماً باید `CancellationToken` را چک کنند!
2. **`AddResponseCompression` و `Providers`:** به‌صورت پیش‌فرض هر دو `Brotli` و `Gzip` ثبت می‌شوند (`EnableForHttps = false`)؛ اما به محض اینکه خودت `o.Providers.Add<BrotliCompressionProvider>()` بنویسی لیست پیش‌فرض کنار می‌رود، پس حتماً **`GzipCompressionProvider`** را هم در ادامه اضافه کن!
3. **Graceful Shutdown + `stoppingToken` + `preStop` در Kubernetes (`K8s`):** هنگام حذف پاد، K8s **به‌صورت ناهم‌زمان** هم `SIGTERM` می‌فرستد (تا متدهای `BackgroundService` از طریق **`stoppingToken`** و درخواست‌های جاری با آرامش تمام شوند) و هم **`EndpointSlice`/`kube-proxy`** را آپدیت می‌کند؛ بنابراین **خواب ۵–۱۰ ثانیه‌ای در هوک `preStop`** فرصت می‌دهد Load Balancer ترافیک جدید نفرستد (`502` نشود!)، و `terminationGracePeriodSeconds` باید بزرگ‌تر از `preStop + ShutdownTimeout` باشد:

```csharp
builder.Services.AddResponseCompression(o => {
    o.EnableForHttps = false; // تنها با بررسی نبود ریسک BREACH روشن کن!
    o.Providers.Add<BrotliCompressionProvider>();
    o.Providers.Add<GzipCompressionProvider>();
    o.MimeTypes = ResponseCompressionDefaults.MimeTypes.Concat(["application/problem+json"]);
});
builder.Services.AddRequestTimeouts(o => o.DefaultPolicy = new RequestTimeoutPolicy { Timeout = TimeSpan.FromSeconds(15) });
builder.Services.Configure<HostOptions>(o => o.ShutdownTimeout = TimeSpan.FromSeconds(30));
```

```output
// خروجی ساختار: فشرده‌سازی با Brotli+Gzip، سیاست Timeout پیش‌فرض ۱۵ ثانیه و مهلت تخلیهٔ ۳۰ ثانیه‌ای تنظیم شدند
```

### چک‌لیست ۱۰گانهٔ لانچ Production برای **Ticketing API**

1. **قرارداد REST سطح ۲ و DTO جدا:** بدون افشای Entity (`BOPLA`-ایمن) و مدل‌سازی یکپارچه خطا با `ProblemDetails` RFC 9457 (بدون `StackTrace`).
2. **هم‌توانی و هم‌زمانی:** `Idempotency-Key` با قید یکتا روی `POST`های مالی و `Strong ETag` + `If-Match` (`412`/`428`) روی ویرایش‌ها.
3. **لایهٔ داده مقیاس‌پذیر و امن:** Keyset Pagination (نه `Skip` سنگین)، Projection ضد `N+1`، عبور `CancellationToken` و قید `UNIQUE` واقعی (`409`).
4. **مهاجرت بدون قطعی دیتابیس (`Expand-Contract`):** ستون جدید را اول nullable اضافه و دوگانه پر کن؛ حذف ستون قدیمی را به Deploy بعدی موکول کن!
5. **احراز هویت و دسترسی:** `RS256` + `ValidAudience` + `ValidAlgorithms` + `ClockSkew` کوتاه، بررسی `TenantId`/`OwnerId` سمت سرور (ضد BOLA/BFLA) و `FallbackPolicy`.
6. **امنیت لبه و ورودی‌ها:** `UseCors` دقیق با `.WithOrigins(...)` و `Vary: Origin`، `RateLimiter` با `AddPolicy` روی `UserId`، و `MaxRequestBodySize` (`413`).
7. **حفاظت اسرار و Start خطاشناس:** نبود رمز در Git و اعمال `.ValidateDataAnnotations().ValidateOnStart()`؛ بستن `/openapi` و `/scalar` در Production.
8. **کش و کلاینت خروجی تاب‌آور:** `OutputCache` با Tag و `HybridCache` ضد Stampede + `IHttpClientFactory` و Polly v8 (`DisableForUnsafeHttpMethods`).
9. **تست یکپارچگی واقعی:** پوشش ماتریس `201/400/401/404/409/412` با `WebApplicationFactory<Program>` و **Testcontainers PostgreSQL**.
10. **استقرار ابری و مشاهده‌پذیری:** `UseForwardedHeaders` با `KnownProxies`، جداسازی `/health/live` از `/health/ready` با `.AllowAnonymous().DisableRateLimiting()`، `Graceful Shutdown` + `preStop` و **OpenTelemetry** (لاگ بدون PII و متریک‌های Low Cardinality)!

### چارچوب پاسخ‌دهی مصاحبهٔ رفتاری با روش **STAR**

در سوالات رفتاری («سخت‌ترین باگ تولیدی یا تعارض فنی که حل کردی چه بود؟») از چهار گام **STAR** با دادهٔ عددی واقعی بگو: **Situation** (کندی گزارش سفارش‌ها هنگام اوج فروش)، **Task** (کاهش تاخیر زیر ۲۰۰ms بدون قطعی سرویس)، **Action** (یافتن کوئری `N+1` با پروفایل و تبدیل به Projection + ایندکس پوششی)، **Result** (کاهش تاخیر `p95` از ۲.۴ ثانیه به ۹۰ میلی‌ثانیه).""",
            """
using Microsoft.AspNetCore.Builder;
using Microsoft.Extensions.DependencyInjection;

// تایید پیکربندی آمادهٔ تولید با Graceful Shutdown و Request Timeout پیش‌فرض:
var shutdownGrace = TimeSpan.FromSeconds(30);
var defaultEndpointTimeout = TimeSpan.FromSeconds(15);

Console.WriteLine($"Production Runtime Guard: DefaultTimeout={defaultEndpointTimeout.TotalSeconds}s, ShutdownGrace={shutdownGrace.TotalSeconds}s");
""",
            """
Production Runtime Guard: DefaultTimeout=15s, ShutdownGrace=30s
""",
            "کشتن فوری کانتینرها هنگام Deploy با `SIGKILL` به‌جای `SIGTERM` + Graceful Shutdown (قطع ناگهانی وسط تراکنش‌ها)، یا فعال کردن فشرده‌سازی برای تصاویر باینریِ ازپیش‌فشرده‌شده مثل PNG/ZIP (مصرف CPU بیهوده بدون کم شدن حجم).",
            "توضیح بده چرا در پیکربندی `UseResponseCompression` نباید فایل‌های `.jpg` یا `.png` را دوباره با Brotli فشرده کرد.",
            "تصاویر JPEG/PNG از پیش فشرده شده‌اند؛ تلاش برای فشرده‌سازی مجددشان فقط CPU سرور را مصرف می‌کند و گاهی سایز بایت حتی بیشتر هم می‌شود!",
            ["raj24-launch-choice", "raj24-final-explain"],
            resume_index=1,
            after_text="""تبریک می‌گویم! هر ۲۵ فصل مسیر مصاحبه‌محور `REST API` را با موفقیت پشت سر گذاشتی و آمادهٔ شبیه‌ساز مصاحبهٔ کور (`Blind Mock Interview`) و بازار کار `.NET Backend` هستی!""",
        ),
    ],
    activities=[
        match_act(
            "raj24-protocol-match",
            "انتخاب پروتکل و معماری مناسب برای هر سناریوی سیستم‌دیزاین",
            "هر نیازمندی معماری زیر را به انتخاب درست پروتکل یا کنترل فنی آن متصل کن.",
            [
                "ارتباط پرحجم و کم‌تاخیر میان میکروسرویس پرداخت و میکروسرویس سفارش",
                "API عمومی موبایل با قابلیت کش CDN، ETag و مستندات OpenAPI",
                "سرویس منعطف UI که در یک درخواست فیلدهای متنوع گراف را می‌گیرد",
                "خاموش شدن سرور هنگام آپدیت بدون قطع تراکنش‌های در حال انجام",
            ],
            [
                "GraphQL + DataLoader + Depth Limit",
                "REST سطح ۲ (HTTP/JSON + Cache-Control)",
                "SIGTERM + Graceful Shutdown Timeout",
                "gRPC (HTTP/2 + Protobuf)",
            ],
            [3, 1, 0, 2],
            "بین سرویس‌های داخلی -> gRPC؛ API عمومی کش‌پذیر -> REST؛ کوئری گراف انعطاف‌پذیر -> GraphQL؛ و آپدیت بدون قطع درخواست جاری -> Graceful Shutdown.",
            "انتخاب درست ابزار بر اساس محیط مصرف‌کننده و کش‌پذیری نقطهٔ کلیدی طراحی معماری است.",
        ),
        choice_act(
            "raj24-launch-choice",
            "اصول بهینه‌سازی و امنیت فشرده‌سازی پاسخ در وب‌API",
            "کدام نکته دربارهٔ `UseResponseCompression()` (Brotli/Gzip) و Timeoutهای ASP.NET Core کاملاً صحیح است؟",
            [
                "حتماً باید تصاویر `.jpg` و فایل‌های `.zip` را هم در `MimeTypes` فشرده‌سازی بگذاریم تا ۹۰٪ سبک‌تر شوند",
                "روی JSON عالی است ولی روی دادهٔ حساس منعکس‌شدهٔ کاربر مراقب حملهٔ BREACH باش",
                "فشرده‌سازی پاسخ در `.NET` همیشه باید بعد از نوشتنِ اولین بایت بدنه روی سوکت (`MapControllers`) اجرا شود",
                "`UseRequestTimeouts()` باعث می‌شود کنترلر حتی بدون گرفتن `CancellationToken` رشتهٔ دیتابیس را در یک ثانیه Kill کند",
            ],
            [1],
            [
                "دادهٔ باینری پیش‌فشرده‌شده مثل JPG و ZIP دوباره فشرده نمی‌شود و فقط CPU تلف می‌کند.",
                "",
                "فشرده‌سازی باید قبل از نوشتن خروجی Endpoint (`UseResponseCompression` پیش از Endpointها) انجام و `Content-Encoding` را تنظیم کند.",
                "`RequestTimeouts` توکن لغو را فعال می‌کند؛ کد زیربنایی همچنان برای توقف تمیز باید به `CancellationToken` گوش بدهد!",
            ],
            "حملهٔ BREACH مربوط به هم‌نشینیِ فشرده‌سازی HTTPS با رازهاست و کش/فشرده‌سازی روی فایل‌های متنی (JSON) اثر عالی دارد.",
            "Brotli/Gzip روی JSON و متن عالی عمل می‌کند (نه روی عکس‌های پیش‌فشرده)، ولی هنگام `EnableForHttps = true` نباید روی پاسخ‌هایی فعال شود که هم راز و هم ورودی کاربر را کنار هم دارند.",
        ),
        explain_act(
            "raj24-final-explain",
            "دفاع جامع معماری پیش از لانچ نهایی Ticketing API",
            "به عنوان آخرین بازبینی پیش از انتشار سرویس جدید **Ticketing API** روی محیط Production، پنج کنترل حیاتی از ۵ لایهٔ مختلف (قرارداد HTTP، امنیت OWASP، کشینگ، تاب‌آوری شبکه و مشاهده‌پذیری Production) را که باید تایید شوند فهرست کن و برای هر کدام یک خط «چرایی باگ در صورت نبودش» بنویس.",
            [
                "لایهٔ قرارداد: DTOهای مجزا از Entity (جلوگیری از BOPLA) + `ProblemDetails` RFC 9457 بدون Stack Trace + ETag/Keyset",
                "لایهٔ امنیت: Bearer JWT با `RS256`/قفل‌ها + کنترل مالکیت و Tenant سمت سرور (ضد BOLA/BFLA) + CORS دقیق + RateLimiter با `UserId`",
                "لایهٔ کارایی/تاب‌آوری: `OutputCache`/`HybridCache` (ضد Stampede) + `IHttpClientFactory` و Polly v8 (`DisableForUnsafeHttpMethods`)",
                "لایهٔ استقرار و مشاهده‌پذیری: `UseForwardedHeaders` + `/health/live` جدا از `/health/ready` + OpenTelemetry با Low-Cardinality Metrics و بدون PII در لاگ",
            ],
            "چک‌لیست ۵لایه لانچ نهایی Ticketing API را با دلیل هر مورد بنویس",
            "از فازهای ۱ تا ۴ هر لایه یک خط دفاع حیاتی انتخاب و خطرِ نبودنش را دقیق بیان کن.",
            "جمع‌بندی کلان تمام حفره‌های مهم REST API نشان می‌دهد تمام قطعات دوره مثل چرخ‌دنده به هم وصل‌اند.",
            "۱) قرارداد: تفکیک DTO از Entity برای بستن BOPLA و `ProblemDetails` بدون Stack Trace در Production (پیشگیری از افشای ساختار DB). ۲) امنیت: بررسی سرور-محور `TenantId/OwnerId` برای بستن BOLA/IDOR، CORS با `WithOrigins` دقیق و `RateLimiter` با پارتیشن UserId (ضد Dos/NAT Lock). ۳) کش: `HybridCache` با L1 کوتاه و Coalescing (حذف Stampede و ناهماهنگی چندکانتینری). ۴) تاب‌آوری: `IHttpClientFactory` + Polly v8 با `DisableForUnsafeHttpMethods` (جلوگیری از `Socket Exhaustion` و شارژ دوباره در `POST`). ۵) عملیات: `/health/live` سبک جدا از `/health/ready` (پیشگیری از ری‌استارت زنجیره‌ای Kubernetes)، `UseForwardedHeaders` امن و OpenTelemetry با برچسب‌های Low Cardinality.",
        ),
    ],
    job_ready=job_ready_meta(
        problem_solved="تصمیم‌گیری مهندسی بین REST، gRPC و GraphQL در مصاحبه‌های طراحی سیستم و حصول اطمینان از آمادگی واقعی سرویس برای ترافیک، خطای شبکه و استقرار بدون قطعی (Zero-Downtime).",
        when_not_to_use="هیچ‌گاه صرفاً به‌خاطر ترند بودن سراغ پیچیدگی گیت‌وی GraphQL یا زیرساخت `.proto` در gRPC نرو وقتی کلاینت‌ها فقط به همان عملیات CRUD ساده روی مرورگر/موبایل با کش عالی نیاز دارند.",
        prerequisites_note="جمع‌بندی یکپارچهٔ هر ۲۵ فصل مسیر مصاحبه‌محور `rest-api-core`.",
        review_deep_summary="REST در لبه (CDN/کش عالی، OpenAPI، دیباگ آسان) و gRPC درون میکروسرویس‌ها (سریع و باینری با HTTP/2 + Protobuf) برتری دارند؛ GraphQL با انتخاب دقیق فیلد نیازمند `DataLoader` (ضد `N+1`) و سقف عمق کوئری است. فشرده‌سازی `Brotli/Gzip` عالی برای JSON است ولی مراقب BREACH و پرهیز از فشرده‌سازی دوبارهٔ تصاویر باش. در Production با `UseRequestTimeouts()`، `SIGTERM Graceful Shutdown` و چک‌لیست کامل امنیت/داده/مشاهده‌پذیری لانچ کن.",
        red_flags=[
            "انتخاب ایدئولوژیک GraphQL یا gRPC برای همه‌چیز بدون سنجش کش HTTP، مرورگر و هزینهٔ `N+1`",
            "روشن کردن فشرده‌سازی HTTPS روی پاسخ‌های حاوی راز/CSRF و متن منعکس‌شده کاربر (خطر BREACH) یا روی فایل‌های JPG/PNG",
            "نداشتن استراتژی Graceful Shutdown در کانتینر (قطع درخواست‌های فعال هنگام Deploy جدید)",
        ],
        project_checklist=[
            "فشرده‌سازی `Brotli/Gzip` را برای `application/json` با `UseRequestTimeouts` و `ShutdownTimeout` مناسب درون `Program.cs` پروژهٔ **Ticketing API** تنظیم کن.",
            "یک سناریوی کامل شبیه‌ساز مصاحبهٔ کور (Blind Mock Interview) روی تمام ۲۵ فصل `REST API` برگزار کن و مطمئن شو میانگین بالای ۸۰٪ بدون Red Flag می‌گیری.",
        ],
        interview=interview_challenge(
            "طراحی سیستم و لانچ نهایی: REST vs gRPC vs GraphQL + BREACH و Graceful Shutdown",
            "در انتهای مصاحبهٔ ارشد بک‌اند از تو می‌پرسند: «پلتفرم تیکتینگ بزرگ شده! اکنون هم اپلیکیشن عمومی داریم، هم ۱۰ میکروسرویس داخلی با ترافیک بالا و هم داشبوردی پیچیده؛ و قرار است هفتهٔ آینده نسخهٔ تازه را با فشار ترافیک زیاد دیپلوی کنیم. بین REST، gRPC و GraphQL چطور ترکیب‌بندی می‌کنی، با چه شروطی Response Compression می‌زنی و چطور هنگام Deploy درخواست‌های وسط کار را از دست نمی‌دهی؟»",
            """
// Architecture choices: Edge (REST) vs Internal (gRPC) vs Flexible Dashboard (GraphQL)
// + Compression + RequestTimeouts + SIGTERM ShutdownTimeout
""",
            [
                "بزرگ‌ترین ایراد امنیتی و کارایی GraphQL در مقایسه با REST اگر توسعه‌دهنده مراقبش نباشد چیست؟",
            ],
            "ترکیب مهندسی استاندارد: در **لبهٔ عمومی (Edge/Web/Mobile)** از **REST (سطح ۲)** استفاده می‌کنیم تا از کش استاندارد HTTP/CDN (`ETag`, `304`, `Cache-Control`), `RateLimiter`, قرارداد واضح OpenAPI و سادگی دیباگ بهره ببریم. برای **ارتباط داخلی پرسرعت بین میکروسرویس‌های بک‌اند** از **gRPC (Protobuf + HTTP/2)** استفاده می‌کنیم که حجم بسیار کمتر، سرعت سریالایز بالا و Streaming دوطرفه دارد. اگر برای یک داشبورد تحلیلیِ خاص واقعاً به تغییر مکرر شکل کوئری‌ها نیاز شد، GraphQL فقط برای آن نیازمندی اضافه می‌شود؛ اما دو دام بزرگش باید بسته شوند: **`DataLoader`** برای حل **`N+1`** و **محدودسازی عمق و پیچیدگی کوئری (Query Depth/Cost Limit)** برای جلوگیری از حملهٔ DoS. دربارهٔ **Compression**: از `Brotli/Gzip` فقط روی متن/JSON استفاده می‌کنیم (نه تصاویر) و برای پاسخ‌های دارای توکن/راز به همراه ورودی منعکس‌شده جهت بستن حملهٔ **BREACH** آن را خاموش یا کنترل می‌کنیم. نهایتاً هنگام Deploy از **`UseRequestTimeouts()`** برای محدود کردن درخواست‌های بن‌بست و از **`SIGTERM` همراه `ShutdownTimeout` (`Graceful Shutdown`)** استفاده می‌کنیم تا Kestrel ترافیک تازه را متوقف و درخواست‌های در جریان را پیش از خروج کامل کند.",
            [
                rubric_item("ترکیب آگاهانهٔ REST (Edge/کش) + gRPC (میکروسرویس داخلی/HTTP2/Protobuf) + شرط استفاده از GraphQL", 35, "توصیه به استفاده از gRPC مستقیم برای همهٔ کاربران عمومی مرورگر بدون توجه به کش CDN یا انتخاب کورکورانه GraphQL"),
                rubric_item("کشف خطاهای GraphQL (حمله کوئری تودرتو/عمق زیاد و مشکل N+1 حل‌شده با DataLoader) + ضعف کش HTTP روی POST", 30, "ادعای اینکه GraphQL هیچ‌وقت N+1 نمی‌سازد یا مثل GET به راحتی روی CDN کش می‌شود"),
                rubric_item("تبیین فشرده‌سازی امن (حمله BREACH، حذف باینری) و `Graceful Shutdown` + `UseRequestTimeouts`", 35, ""),
            ],
        ),
    ),
)

MODULES_P4 = [RAJ19, RAJ20, RAJ21, RAJ22, RAJ23, RAJ24]
