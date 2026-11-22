# مسیر فصل دوم · ASP.NET Core Web API

تمرین‌ها روی یک کتابخانه پیش می‌روند. ابتدا پیام‌ها را می‌خوانی. بعد قرارداد کتاب و امانت را روی localhost اجرا می‌کنی. در پروژهٔ آخر همان قرارداد را با دادهٔ پایدار، کنترل دسترسی و آزمون تحویل می‌دهی.

| فاز | واحد | چیزی که بازیکن می‌سازد یا می‌سنجد |
| --- | --- | --- |
| HTTP و اولین API | API001–API006 | منبع و نمایش، پیام و curl، وضعیت، روش و تکرار، مذاکرهٔ محتوا، نخستین GET روی .NET 10 |
| میزبانی، مسیر و ورودی | API007–API012 | ترتیب میان‌افزار، انتخاب endpoint و قید مسیر، کنترلر و Minimal API، منبع اتصال پارامتر، DTO و قرارداد JSON |
| قرارداد و عملیات روی منابع | API013–API018 | اعتبارسنجی، Problem Details، ایجاد و Location، جایگزینی و تغییر جزئی و حذف، فیلتر و صفحه‌بندی، ETag و پیش‌شرط |
| سرویس، داده و هم‌زمانی | API019–API023 | تزریق وابستگی، async و لغو، EF Core و SQLite، migration و تراکنش، پرس‌وجو و رابطه و قید یکتا |
| امنیت API | API024–API028 | هویت و توکن، policy و مالکیت، CORS و ضدجعل، محدودیت ورودی و نرخ، HTTPS و مدیریت راز |
| قرارداد عمومی، کلاینت و آزمون | API029–API033 | OpenAPI، نسخه‌بندی و سازگاری، HttpClient و timeout و retry، آزمون HTTP یکپارچه، کلید تکرارناپذیری و عملیات پذیرفته‌شده |
| کارایی و بهره‌برداری | API034–API038 | کش HTTP و output cache، health check، لاگ و متریک و trace، انتشار و reverse proxy، فایل و پاسخ جریانی |
| پروژهٔ کتابخانه | API039–API042 | طراحی قرارداد، پیاده‌سازی برش کتاب و امانت، سنجش امنیت و هم‌زمانی، تحویل همراه دستور اجرا و آزمون |

هر واحد چند جلسهٔ کوچک دارد. هر جلسه یک رفتار را توضیح می‌دهد، مثال و خطای رایج دارد، و با خودسنجی، تمرین مستقل و یک بازی همان رفتار را می‌سنجد. کارگاه آخر جلسه‌ها را ترکیب می‌کند. بازیکن کد را محلی اجرا می‌کند و در آموزشگاه با پاسخ مرجع و معیارهای همان تمرین مقایسه می‌کند.

فایل‌های تألیف قبلی در `artifacts/curriculum-legacy/authoring/rest_api_content` آرشیو شده‌اند. `python -B verification/author_rest_api.py` دادهٔ انتقالی را بازتولید می‌کند. نسخهٔ وب محتوا را از PostgreSQL می‌خواند. [راهنمای انتقال و انتشار محتوا](../POSTGRES.md)

برای بررسی کارگاه‌های اجرایی از `node verification/rest-api-references.cjs` استفاده کن. اسکریپت پاسخ‌های مرجع را در پروژه‌های موقت .NET 10 می‌سازد و قراردادشان را روی loopback می‌سنجد. می‌توانی کد واحدهایی مانند `API015 API018` را به فرمان بدهی تا فقط همان نمونه‌ها اجرا شوند. برای بررسی جلسه، بازی، ذخیره و مرور اشتباه، `verification/rest-api-flow.cjs` را در برابر بستهٔ منتشرشدهٔ آفلاین اجرا کن.

مبنای فنی فاز اول. [معنای پیام، روش و وضعیت در RFC 9110](https://www.rfc-editor.org/rfc/rfc9110.html) · [راهنمای Minimal API در .NET 10](https://learn.microsoft.com/en-us/aspnet/core/fundamentals/minimal-apis?view=aspnetcore-10.0)

مبنای فنی ترتیب میان‌افزار و انتخاب مسیر. [میان‌افزار ASP.NET Core](https://learn.microsoft.com/en-au/aspnet/core/fundamentals/middleware/?view=aspnetcore-10.0) · [قواعد routing](https://learn.microsoft.com/en-us/aspnet/core/fundamentals/routing?view=aspnetcore-10.0)

مبنای کنترلر، اتصال ورودی و قرارداد JSON. [API با کنترلر](https://learn.microsoft.com/en-us/aspnet/core/web-api/?view=aspnetcore-10.0) · [اتصال پارامترهای Minimal API](https://learn.microsoft.com/en-us/aspnet/core/fundamentals/minimal-apis/parameter-binding?view=aspnetcore-10.0) · [نام‌گذاری System.Text.Json](https://learn.microsoft.com/en-us/dotnet/standard/serialization/system-text-json/customize-properties)

مبنای اعتبارسنجی، تغییر و پاسخ خطا. [اعتبارسنجی .NET 10](https://learn.microsoft.com/en-us/aspnet/core/fundamentals/validation?view=aspnetcore-10.0) · [Problem Details در ASP.NET Core](https://learn.microsoft.com/en-us/aspnet/core/fundamentals/error-handling-api?view=aspnetcore-10.0) · [JSON Patch](https://learn.microsoft.com/en-us/aspnet/core/web-api/jsonpatch?view=aspnetcore-10.0) · [پیش‌شرط‌های HTTP](https://www.rfc-editor.org/rfc/rfc9110.html#section-13)

مبنای عمر سرویس و لغو. [عمرهای تزریق وابستگی](https://learn.microsoft.com/en-gb/dotnet/core/extensions/dependency-injection/service-lifetimes) · [RequestAborted در HttpContext](https://learn.microsoft.com/en-us/aspnet/core/fundamentals/use-http-context?view=aspnetcore-10.0)

مبنای داده و تغییر طرح. [SQLite provider](https://learn.microsoft.com/en-us/ef/core/providers/sqlite/) · [بستهٔ موتور SQLite در نمونه](https://www.nuget.org/packages/SQLitePCLRaw.bundle_e_sqlite3/3.0.5) · [اعمال migration](https://learn.microsoft.com/en-us/ef/core/managing-schemas/migrations/applying) · [تراکنش EF Core](https://learn.microsoft.com/en-us/ef/core/saving/transactions)

مبنای کارگاه‌های امنیت. [Bearer و سیاست در Minimal API](https://learn.microsoft.com/en-us/aspnet/core/fundamentals/minimal-apis/security?view=aspnetcore-10.0) · [مجوز وابسته به منبع](https://learn.microsoft.com/en-us/aspnet/core/security/authorization/resource-based?view=aspnetcore-10.0) · [CORS](https://learn.microsoft.com/en-us/aspnet/core/security/cors?view=aspnetcore-10.0) · [ضدجعل درخواست](https://learn.microsoft.com/en-us/aspnet/core/security/anti-request-forgery?view=aspnetcore-10.0) · [محدودیت نرخ](https://learn.microsoft.com/en-us/aspnet/core/performance/rate-limit?view=aspnetcore-10.0) · [رازهای محیط توسعه](https://learn.microsoft.com/en-us/aspnet/core/security/app-secrets?view=aspnetcore-10.0)

مبنای قرارداد عمومی و کلاینت. [OpenAPI در ASP.NET Core](https://learn.microsoft.com/en-us/aspnet/core/fundamentals/openapi/overview?view=aspnetcore-10.0) · [Deprecation](https://www.rfc-editor.org/rfc/rfc9745.html) · [Sunset](https://www.rfc-editor.org/rfc/rfc8594.html) · [IHttpClientFactory](https://learn.microsoft.com/en-us/dotnet/core/extensions/http-client) · [آزمون یکپارچه](https://learn.microsoft.com/en-us/aspnet/core/test/integration-tests?view=aspnetcore-10.0)

مبنای بهره‌برداری و پروژه. [کش خروجی](https://learn.microsoft.com/en-us/aspnet/core/performance/caching/output?view=aspnetcore-10.0) · [بررسی سلامت](https://learn.microsoft.com/en-us/aspnet/core/host-and-deploy/health-checks?view=aspnetcore-10.0) · [متریک‌ها](https://learn.microsoft.com/en-us/aspnet/core/metrics/overview?view=aspnetcore-10.0) · [میزبانی پشت proxy](https://learn.microsoft.com/en-us/aspnet/core/host-and-deploy/proxy-load-balancer?view=aspnetcore-10.0) · [پاسخ فایل و جریان](https://learn.microsoft.com/en-us/aspnet/core/fundamentals/minimal-apis/responses?view=aspnetcore-10.0) · [کنترل هم‌زمانی EF Core](https://learn.microsoft.com/en-us/ef/core/saving/concurrency)

## ممیزی تحویل

- **محتوا** — ۴۲ واحد در ۸ فاز. هر واحد سه جلسه، سه بازی مرتبط و یک کارگاه دارد. متن‌های ۱۲۶ جلسه و صورت ۱۶۸ فعالیت یکتا هستند. بازی‌ها در ۱۵ قالب اجرا می‌شوند. شناسه‌ها و فایل خروجی از اجرای دوبارهٔ نویسنده یکسان به دست آمدند.
- **وب و آفلاین** — در مرورگر آفلاین هر ۱۲۶ خودسنجی و هر ۱۶۸ فعالیت تکمیل شد. آزمون برگشت به جلسه، مرور اشتباه، پاسخ چندفایلی، کُد روم و آرشیو C# را هم بررسی کرد. `rest-api-web-flow.cjs` نسخهٔ منتشرشدهٔ Blazor Server را با حساب و SMTP آزمایشی و PostgreSQL یک‌بارمصرف بررسی کرد و ثبت پاسخ بازی را مستقیماً از ذخیرهٔ PostgreSQL خواند.
- **کد و قرارداد** — ۲۴۱ تست ILearn با runtime محلی .NET 10.0.14 پاس شد. `rest-api-references.cjs` نمونه‌های API006 تا API038 را ساخت و قراردادهای اجرایی را آزمود. برای API022، تغییر طرح `InitialCatalog` به `AddShelf` با EF CLI انجام شد و ردیف قبلی و امکان درج تازه بررسی شد.
- **پروژهٔ پایانی** — قرارداد API039 با API040 مقایسه شد. تست‌های API041 رقابت امانت، مالکیت و رقابت ویرایش را روی SQLite و Bearer آزمایشی بررسی کردند. مراحل آماده‌سازی API042 اجرا شد و DLL منتشرشده پس از migration و پس از راه‌اندازی دوباره، پاسخ‌ها و دادهٔ قبلی را حفظ کرد.
- **محیط آزمون** — اجرای آفلاین در مرورگر و اجرای Bearer با توکن Development بررسی شد. برای APK و اتصال به صادرکنندهٔ هویت Production آزمون جداگانه انجام نشده است.
