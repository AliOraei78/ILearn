"""Authoritative second FollowUp questions for all 100 remaining CSJ & RAJ interview scenarios."""
from __future__ import annotations

FOLLOWUP_SECOND: dict[tuple[str, str, int], str] = {
    # === C# Core (35) ===
    ("CSJ01", "AdditionalInterviews", 1): "چگونه می‌توان در `.NET` مدرن بدون کپی اضافی و با `CollectionsMarshal.AsSpan(list)` یا بازطراحی ایندکس با `ref struct` ایمن، آرایهٔ درونی لیست را بدون تخصیص بررسی کرد و چه ریسکی دارد؟",
    ("CSJ02", "AdditionalInterviews", 0): "چرا کپی `with` در یک `record` دارای فیلد مرجع (`List<T>`) فقط کپی کم‌عمق (Shallow Copy) می‌سازد و با چه ساختاری (`ImmutableArray` یا کپی دفاعی) جلوی تغییر ناخواسته را می‌گیریم؟",
    ("CSJ02", "AdditionalInterviews", 1): "برای مدل‌های مقداریِ دامنه (مثل `Money`) درون یک Entity جدول در `EF Core`، مقایسهٔ `OwnsOne` / `ComplexProperty` در برابر تبدیل کل Entity به `record` چیست؟",
    ("CSJ03", "AdditionalInterviews", 0): "هنگام مقایسهٔ رشتهٔ رمز یا امضای هدر Webhook (که با امنیت سرور طرف است)، چرا به‌جای `==` یا `string.Equals` باید از `CryptographicOperations.FixedTimeEquals` استفاده کنیم؟",
    ("CSJ03", "AdditionalInterviews", 1): "تفاوت `string.Create` با `DefaultInterpolatedStringHandler` برای ساخت رشته‌های قالب‌بندی‌شده بدون تخصیص رشته‌های میانی چیست؟",
    ("CSJ04", "AdditionalInterviews", 0): "هنگام تغییر ساعت تابستانی (Spring-Forward یا Fall-Back)، چگونه `TimeZoneInfo.IsInvalidTime` و `IsAmbiguousTime` از باگ‌های زمان مبهم جلوگیری می‌کنند؟",
    ("CSJ05", "AdditionalInterviews", 0): "اگر از صفات `required` و `init` استفاده کنیم، در کنار سازنده‌های کمکیِ کلاس‌های پایه/فرزند چه نکته‌ای برای حفظ مقداردهی در وراثت با `[SetsRequiredMembers]` وجود دارد؟",
    ("CSJ06", "AdditionalInterviews", 0): "چرا صدا زدن یک متد `virtual` درون سازندهٔ کلاس پایه هشدار `CA2214` می‌گیرد و چرا `sealed` کردن کلاس فرزند به‌تنهایی مشکل فراخوانی قبل از مقداردهی را حل نمی‌کند؟",
    ("CSJ07", "AdditionalInterviews", 0): "چگونه می‌توان در یک کلاس `Singleton` بدون ایجاد `Captive Dependency`، هر بار یک پیاده‌سازی `Scoped` (مثلاً با `IServiceScopeFactory` یا کلید `Keyed`) دریافت و آزاد کرد؟",
    ("CSJ07", "AdditionalInterviews", 1): "چرا متدهایی مثل `ExecuteUpdateAsync` و `ExecuteDeleteAsync` در `EF Core` از `ChangeTracker` رد می‌شوند و پنهان کردن `DbContext` پشت `IGenericRepository` چه بلایی سر آن‌ها می‌آورد؟",
    ("CSJ08", "AdditionalInterviews", 0): "اگر کتابخانه‌ای نسخهٔ بعدی‌اش را منتشر کند و یک `Instance Method` هم‌نام با `Extension Method` خودت روی آن نوع اضافه کند، در زمان کامپایل مجدد کدام متد صدا زده می‌شود؟",
    ("CSJ09", "AdditionalInterviews", 0): "تفاوت برگرداندن نوع متمایز `Result<T, DomainError>` در مقایسه با ساخت زیرکلاس‌های مختلف `Exception` هنگام بررسی کامل همهٔ شاخه‌ها (`switch` جامع) چیست؟",
    ("CSJ09", "AdditionalInterviews", 1): "درون یک بلوک `catch (Exception ex)` تفاوت مرگبار نوشتن `throw ex;` با `throw;` برای پیدا کردن خط دقیق خطا در لاگ Production چیست؟",
    ("CSJ10", "AdditionalInterviews", 0): "چرا در `C#` تبدیل `IEnumerable<Order>` به `IEnumerable<object>` مجاز است (Covariance با `out`) ولی `List<Order>` به `List<object>` خطای کامپایل می‌دهد؟",
    ("CSJ11", "AdditionalInterviews", 0): "اگر از `Static Event` یا یک سرویس Publisher طولانی‌عمر عضو (`+=`) شویم، چه مکانیزمی (`IDisposable` + `-=` یا `WeakReference`) مانع حبس شیء مشترک در حافظه توسط `Closure` می‌شود؟",
    ("CSJ12", "AdditionalInterviews", 0): "در `.NET 9` و `.NET 10`، ویژگی `Dictionary<string, T>.GetAlternateLookup<ReadOnlySpan<char>>()` چگونه بدون ساخت رشتهٔ جدید با `Span` در دیکشنری جست‌وجو می‌کند؟",
    ("CSJ12", "AdditionalInterviews", 1): "اگر مقادیر درون یک `FrozenDictionary<string, OrderConfig>` کلاس‌های دارای `set` باشند، آیا `FrozenDictionary` تغییر هم‌زمان پراپرتی‌های داخل آن مقادیر را هم امن (Thread-Safe) می‌کند؟",
    ("CSJ13", "AdditionalInterviews", 0): "چگونه فراموش‌کردن سقف اندازه (`SizeLimit`) یا حذف نشدن یک کش استاتیک در سرویس، اشیا را آرام‌آرام از `Gen 0` به `Gen 2` ترفیع داده و سبب بالا رفتن مداوم مصرف رم سرور می‌شود؟",
    ("CSJ13", "AdditionalInterviews", 1): "برای بافرهای موقت خیلی بزرگ‌تر از حد پیش‌فرض `ArrayPool<byte>.Shared`، چرا ساخت یک `ArrayPool<byte>.Create(...)` اختصاصی یا اجتناب از `Return` نادرست اهمیت پیدا می‌کند؟",
    ("CSJ14", "AdditionalInterviews", 0): "چرا برای بستن پوینتر یا Handle خام سیستم‌عامل، پیچیدن آن درون `SafeHandle` بسیار ایمن‌تر و سبک‌تر از نوشتن `~Finalizer` دستی روی کلاس خودمان است؟",
    ("CSJ15", "AdditionalInterviews", 0): "چرا ساخت `new JsonSerializerOptions()` درون متد یک کنترلر به‌سرعت حافظهٔ `Gen 2` را پر می‌کند و پیش‌فرض `JsonSerializerOptions.Web` یا `[JsonSerializable]` چطور مشکل را حل می‌کنند؟",
    ("CSJ16", "AdditionalInterviews", 0): "چرا بررسی شرط `if (pageSize <= 0) throw ...` مستقیم در متد دارای `yield return` هنگام فراخوانی اولیه اجرا نمی‌شود و الگوی Outer Wrapper + Local Function چطور حلش می‌کند؟",
    ("CSJ17", "AdditionalInterviews", 0): "در اندپوینت‌های پرترافیک `EF Core` که یک کوئری ثابت بارها با پارامترهای مختلف اجرا می‌شود، چه زمانی `EF.CompileAsyncQuery` سربار پردازش Expression Tree را کاهش می‌دهد؟",
    ("CSJ17", "AdditionalInterviews", 1): "اگر درون `.Select(o => new OrderDto(...))` یک متد کمکیِ محلی C# را در وسط آرگومان `new` فراخوانی کنیم، چرا EF Core خطای ترجمه یا هشدار می‌دهد و جای درست فرمت‌دهی کجاست؟",
    ("CSJ18", "AdditionalInterviews", 0): "اگر حین استقرار غلتان (Rolling Deploy) بخواهیم ستون `LegacyCode` را بدون خطای نسخهٔ قدیمی API در جدول `Orders` حذف کنیم، دو مرحلهٔ دقیق `Expand-Contract` چیست؟",
    ("CSJ18", "AdditionalInterviews", 1): "اگر یک سفارش ۲۰ قلم و ۲ پرداخت دارد و کوئری دو کالکشن را هم‌زمان می‌خواند، چه زمانی به‌جای `AsSplitQuery()` بهتر است از دو کوئری صریح و پروجکشن DTO جداگانه استفاده کنیم؟",
    ("CSJ18", "AdditionalInterviews", 2): "اگر جدول `Orders` ده میلیون ردیف داشته باشد، چرا فیلتر کردن + گروه‌بندی مستقیم در SQL (`IQueryable`) و استفاده از ایندکس پوشاننده (`INCLUDE`) صدها بار سریع‌تر از واکشی و اجرا با `CountBy` در حافظه است؟",
    ("CSJ19", "AdditionalInterviews", 0): "چرا صدا زدن `.Result` یا `.GetAwaiter().GetResult()` درون یک متد وب‌سرور به **Thread Pool Starvation** می‌انجامد درحالی‌که `await` ترد را آزاد می‌کند؟",
    ("CSJ20", "AdditionalInterviews", 0): "تفاوت منتظر ماندن برای تکمیل همهٔ درخواست‌ها با `Task.WhenAll` نسبت به پردازش جریانی نتایج هم‌زمان که هر کدام زودتر تمام شدند با `Task.WhenEach` چیست؟",
    ("CSJ21", "AdditionalInterviews", 0): "تفاوت استفاده از `CancellationToken.CreateLinkedTokenSource(ct, timeoutCts.Token)` برای داشتن مهلتِ مستقل در تماس با درگاه بیرونی بدون ریسک ابطال زودهنگام ثبت رسید محلی چیست؟",
    ("CSJ21", "AdditionalInterviews", 1): "اگر یک اکشن `IAsyncEnumerable<Order>` را مستقیم از کنترلر استریم کنیم ولی اتصالِ `DbContext` را تا پایان پیمایش باز نگه داریم، زیر کندی اینترنت کلاینت چه بر سر Connection Pool می‌آید؟",
    ("CSJ22", "AdditionalInterviews", 0): "چرا استفاده از `Parallel.ForEachAsync` با تنظیم `MaxDegreeOfParallelism` روی عملیات شبکه‌ای یا کوئری‌های موازی بسیار ایمن‌تر از `Task.WhenAll` بدون سقف هم‌زمانی روی ۱٬۰۰۰ آیتم است؟",
    ("CSJ23", "AdditionalInterviews", 0): "چرا درون قفل مدرن **`System.Threading.Lock`** (یا `lock`) همچنان نمی‌توان `await` نوشت و برای هماهنگی ناهمگام باید سراغ **`SemaphoreSlim(1, 1)`** رفت؟",
    ("CSJ23", "AdditionalInterviews", 1): "تفاوت شکستن `Deadlock` از طریق ترتیب ثابت قفل‌ها (Lock Ordering با ID کوچکتر اول) نسبت به انتقال کل وضعیت اشتراکی به یک Consumer تک‌رشته‌ایِ `Channel<T>` چیست؟",
    ("CSJ24", "AdditionalInterviews", 0): "چرا `Span<T>` به عنوان `ref struct` نمی‌تواند فیلد کلاس باشد یا از یک `await` عبور کند، و برای حمل برش بافر بین بخش‌های `async` از چه نوعی (`Memory<T>` / `ReadOnlyMemory<T>`) استفاده می‌کنیم؟",

    # === REST API Core (65) ===
    ("RAJ00", "Interview", 0): "در ASP.NET Core تفاوت رفتار `Results.Created` و `TypedResults.Created<T>` از نظر کشف خودکار Schema در OpenAPI و نوشتن Unit Test مستقیم بدون وب‌سرور چیست؟",
    ("RAJ01", "Interview", 0): "برای تغییر وضعیت تجاری خاصی مثل `/api/orders/{id}/cancel` که منطق دامنه و رویداد مالی دارد، چطور قرارداد Level 2 را بدون افتادن در دام RPC کل سایت حفظ می‌کنی؟",
    ("RAJ01", "AdditionalInterviews", 0): "اگر شناسهٔ یک زیرمنبع مثل `/api/comments/{commentId}` به تنهایی در دیتابیس یکتا (`PRIMARY KEY`) باشد، چه مزیتی دارد که از `/api/organizations/5/orders/42/comments/18` به مسیر تخت‌تر منتقل شود؟",
    ("RAJ01", "AdditionalInterviews", 1): "چرا در میان ۶ قید `REST`، قید **Code-On-Demand** اختیاری است و چگونه رعایت `Stateless` و `Layered System` به CDN اجازهٔ کش شفاف پاسخ‌های `GET` را می‌دهد؟",
    ("RAJ02", "Interview", 0): "اگر کاربر با همان کلید `Idempotency-Key` یکسان درخواست را دوباره بفرستد ولی این بار مبلغ یا اقلام سفارش را تغییر داده باشد، چرا باید با **`409 Conflict` / `422`** رد شود نه Replay پاسخ قبلی؟",
    ("RAJ02", "AdditionalInterviews", 0): "چگونه در پذیرش `JSON Patch (RFC 6902)` جلوی دستکاری مسیرهای غیرمجاز مثل `{\"op\":\"replace\",\"path\":\"/totalAmount\",\"value\":0}` (Mass Assignment روی فیلدهای حساس مثل قیمت) را می‌گیری؟",
    ("RAJ02", "AdditionalInterviews", 1): "اگر فراخوانی اول `DELETE /api/orders/10` پاسخ `204` بدهد و درخواست تکراری دوم `404 Not Found` برگرداند، آیا `DELETE` همچنان `Idempotent` محسوب می‌شود؟ چرا؟",
    ("RAJ03", "Interview", 0): "تفاوت فنی ریشهٔ خطای **`502 Bad Gateway`** با **`503 Service Unavailable`** و **`504 Gateway Timeout`** پشت Reverse Proxy چیست و در زمان کندی شدید دیتابیس کدام را می‌بینیم؟",
    ("RAJ03", "AdditionalInterviews", 0): "تفاوت دقیق خطای **`415 Unsupported Media Type`** (مربوط به بدنهٔ ارسالی کلاینت) و **`406 Not Acceptable`** (مربوط به فرمت خروجی درخواستی کلاینت) در چیست؟",
    ("RAJ03", "AdditionalInterviews", 1): "چرا استفادهٔ اشتباه از ریدایرکت دائم `301`/`308` در تست یا مسیر موقت، حتی پس از اصلاح باگ همچنان تا پاک شدن کش مرورگرهای کاربران گیر می‌ماند؟",
    ("RAJ04", "Interview", 0): "چرا گذاشتن `[JsonIgnore]` روی فیلدهای حساس یک `Entity` کافی نیست و طراحی یک `CreateOrderDto` مجزا در ورودی به همراه `OrderResponseDto` در خروجی چطور ریسک `BOPLA` را ریشه‌کن می‌کند؟",
    ("RAJ04", "AdditionalInterviews", 0): "چگونه صفت **`[JsonUnmappedMemberHandling(JsonUnmappedMemberHandling.Disallow)]`** از عبور بی‌سروصدای فیلدهای غلط املایی در ورودی JSON کلاینت جلوگیری می‌کند؟",
    ("RAJ04", "AdditionalInterviews", 1): "در Minimal API چگونه یک `IEndpointFilter` سبک برای قوانین ساختاری همگام، پیش از بازشدن تراکنش دیتابیس و اجرای قوانین دامنه‌ای Async زنجیره می‌شود؟",
    ("RAJ05", "Interview", 0): "فیلد `type` (لینک نوع خطا) و `instance` در استاندارد **RFC 9457 (`ProblemDetails`)** چه کمکی به کلاینت‌های فرانت‌اند و موبایل در تفکیک خطاها می‌کنند؟",
    ("RAJ05", "AdditionalInterviews", 0): "چگونه می‌توانیم با تنظیم `CustomizeProblemDetails` تمام خطاهای ۴۰۴، ۴۰۵ و ۵۰۰ را به‌صورت متمرکز دارای `traceId` یکسان با OpenTelemetry کنیم؟",
    ("RAJ05", "AdditionalInterviews", 1): "چرا فعال ماندن تصادفی `UseDeveloperExceptionPage()` در محیط `Staging` عمومی یا `Production` یکی از خطرناک‌ترین نشت‌های امنیتی API است؟",
    ("RAJ06", "Interview", 0): "بین دو روش رفع `Captive Dependency` در Middleware — یعنی تزریق سرویس `Scoped` در پارامتر **`InvokeAsync`** یک Conventional Middleware در برابر پیاده‌سازی اینترفیس **`IMiddleware`** — چه تفاوتی در ثبت DI و تست‌پذیری هست؟",
    ("RAJ06", "AdditionalInterviews", 0): "تفاوت معماری **`app.Map(\"/webhooks\", ...)`** (جداشدن کامل شاخه) با **`app.UseWhen(...)`** (بازگشت به ادامهٔ پایپ‌لاین اصلی و رسیدن به Endpointها) در چیست؟",
    ("RAJ06", "AdditionalInterviews", 1): "اگر **`app.UseCors()`** را پیش از **`app.UseExceptionHandler()`** بگذاریم چه رخ می‌دهد، و چرا ترتیب صحیح `ExceptionHandler -> ForwardedHeaders -> Cors -> Authentication -> Authorization` است؟",
    ("RAJ07", "Interview", 0): "اگر بخواهیم یک `IEndpointFilter` مشترک روی ۵۰ Endpoint بسازیم که پارامترهایشان نظم متفاوتی دارند (مثل قرار گرفتن `CancellationToken` اول)، چرا `Arguments.OfType<T>()` از `GetArgument<T>(0)` امن‌تر است؟",
    ("RAJ07", "AdditionalInterviews", 0): "در مقایسه‌ای بین `IActionFilter` کلاسیک و `IEndpointFilter` در Minimal API، چه زمانی خطاهای Model Validation در اولی پیش از اجرای اکشن کوتاه می‌شوند ولی در دومی به فیلتر سفارشی نیاز دارند؟",
    ("RAJ07", "AdditionalInterviews", 1): "صفت **`[ApiController]`** در کنترلرها علاوه بر اعتبارسنجی خودکار ۴۰۰ چه امکانات دیگری (مثل استنباط منبع `[FromBody]` vs Route) فراهم می‌کند و در Minimal API چطور مشابه آن عمل می‌کنیم؟",
    ("RAJ08", "Interview", 0): "اگر هم یک Middleware امنیتی (مثل بررسی امضای HMAC) و هم کنترلر نیاز به خواندن بدنهٔ خام JSON داشته باشند، چرا جریان `Request.Body` بدون `EnableBuffering()` خالی می‌شود و چه سقفی برای جلوگیری از OOM لازم است؟",
    ("RAJ08", "AdditionalInterviews", 0): "هنگام ترکیب Route، Query، Header و Dependency در یک متد Minimal API، چطور **`[AsParameters]`** خوانایی کد را با کنترلرهای `[FromQuery]` حفظ می‌کند؟",
    ("RAJ08", "AdditionalInterviews", 1): "اگر درون یک Endpoint ناهمگام یک کار پس‌زمینهٔ مستقل با `Task.Run` شروع شود و داخلش به `IServiceProvider` اسکوپ درخواست فعلی ارجاع دهد، چرا بلافاصله با `ObjectDisposedException` سقوط می‌کند؟",
    ("RAJ09", "Interview", 0): "برای پشتیبانی از Keyset Pagination روی `(TenantId, CreatedUtc DESC, Id DESC)` در جدول پنج میلیون سطری سفارش‌های `ShopCore`، دقیقاً چه ایندکس ترکیبی (`Composite Index`) در PostgreSQL لازم است؟",
    ("RAJ09", "AdditionalInterviews", 0): "چرا پذیرش فیلد سورت دلخواه مثل `?sort=-totalAmount,+id` تنها با نگاشت صریح `switch` به ستون‌های دارای ایندکس امن است و چه آسیبی از تغییر نام DTO جلوگیری می‌کند؟",
    ("RAJ09", "AdditionalInterviews", 1): "تفاوت اثر افزوده‌شدن سفارش جدید میان دریافت دو صفحهٔ متوالی بر رفتار **Offset (`Skip/Take`)** در برابر **Keyset Cursor (`Where`)** از دید کاربر نهایی چیست؟",
    ("RAJ10", "Interview", 0): "در `EF Core` همراه `PostgreSQL`، چگونه می‌توان به‌جای مدیریت دستی شمارندهٔ نسخه، مستقیم از ستون سیستمی **`xmin`** با `.UseXminAsConcurrencyToken()` برای بررسی هم‌زمانی خوش‌بینانه بهره برد؟",
    ("RAJ10", "AdditionalInterviews", 0): "اگر کلاینتی بخواهد دانلود قطع‌شدهٔ یک فایل بزرگ را با هدر `Range` ادامه دهد، چرا سرور فقط باید **`Strong ETag`** را بپذیرد و با `Weak ETag` (`W/`) رد کند؟",
    ("RAJ10", "AdditionalInterviews", 1): "وقتی مرورگر هنگام ذخیرهٔ ویرایش سفارش خطای `412 Precondition Failed` می‌گیرد، UX و روند فنی ایمن برای بازخوانی نسخهٔ تازه و جلوگیری از پاک‌شدن داده چیست؟",
    ("RAJ11", "Interview", 0): "وقتی پروجکشن با `.Select(...)` کوئری خلاصهٔ سفارش را می‌سازد، چرا `EF Core` بدون نیاز به `.Include()` جدول مرتبط (`Users`) را خودکار `JOIN` می‌زند؟",
    ("RAJ11", "AdditionalInterviews", 0): "در کوئری‌هایی که ناچاریم دو Navigation کلکسیونی مرتبط را همراه کل موجودیت بگیریم (`AsSplitQuery`)، چه زمانی نیاز است کوئری را داخل تراکنش **`IsolationLevel.RepeatableRead`** ببندیم؟",
    ("RAJ11", "AdditionalInterviews", 1): "از آنجا که الگوی **Transactional Outbox** ارسال پیام با ضمانت At-Least-Once می‌دهد، مصرف‌کنندهٔ پیام (Consumer) چگونه باید با Idempotency از پردازش مضاعف رویداد جلوگیری کند؟",
    ("RAJ12", "Interview", 0): "تفاوت نگهداری نسخه‌بندی با بسته‌بندی استاندارد **`Asp.Versioning.Http`** (`NewApiVersionSet` و `HasDeprecatedApiVersion`) در مقایسه با مسیرهای متنی دستی و تأثیر آن بر OpenAPI چندنسخه‌ای چیست؟",
    ("RAJ12", "AdditionalInterviews", 0): "چگونه می‌توان Endpointهای مدیریتی و داخلی را از مستندات عمومی OpenAPI / Scalar پنهان کرد (`.ExcludeFromDescription()`) درحالی‌که مسیرهای عمومی برای شرکای تجاری مستند بمانند؟",
    ("RAJ13", "Interview", 0): "هنگام پذیرش فایل آپلودی از کاربر، چرا هرگز نباید نام فایل ارسالی (`file.FileName`) را مستقیم در `Path.Combine` روی دیسک بگذاریم و روش امن ذخیره‌سازی نام چیست؟",
    ("RAJ13", "AdditionalInterviews", 0): "در الگوی **`202 Accepted`**، اگر شناسهٔ پیگیری جاب گزارش‌گیری `/api/exports/{jobId}` به شکل عدد ترتیبی ساده باشد و مالکیت در Endpoint استعلام چک نشود، چه حفره‌ای (`BOLA`) باز می‌شود؟",
    ("RAJ14", "Interview", 0): "هنگام تنظیم `JwtBearerOptions` در `.NET 10`، غیرفعال بودن هر کدام از پرچم‌های `ValidateIssuer`، `ValidateAudience` یا بالا گذاشتن `ClockSkew` چه پنجرهٔ حمله‌ای می‌سازد؟",
    ("RAJ14", "AdditionalInterviews", 0): "چطور فیلد **`kid` (Key ID)** درون هدر توکن و اندپوینت `/jwks.json` امکان **Key Rotation** بدون از کار افتادن توکن‌های صادرشدهٔ دقایق قبل را فراهم می‌کند؟",
    ("RAJ14", "AdditionalInterviews", 1): "اگر پس از خروج کاربر (`Logout`) عمر کلید `jti` در لیست سیاه Redis را برابر با TTL باقیماندهٔ توکن بگذاریم (مثلاً ۵ دقیقه)، این کار چه اثری بر مصرف حافظهٔ Redis دارد؟",
    ("RAJ15", "Interview", 0): "وقتی توکن Refresh در کوکی **`HttpOnly; Secure; SameSite=Strict`** قرار می‌گیرد، در برابر درخواست‌های میان‌سایتی (`CSRF`) هنگام `POST /auth/refresh` چه لایهٔ دفاع مضاعفی (مثل هدر دلخواه یا Anti-Forgery + پیشوند `__Host-`) پیشنهاد می‌شود؟",
    ("RAJ15", "AdditionalInterviews", 0): "اگر کاربری با موبایل و لپ‌تاپ هم‌زمان لاگین است و یک Refresh Token از موبایل دزدیده شود، چطور ساختار `FamilyId` جداگانه برای هر نشست مانع خروج کاربر از لپ‌تاپ می‌شود؟",
    ("RAJ15", "AdditionalInterviews", 1): "چرا در مرحلهٔ بازگشت **`Auth Code + PKCE`** سرور احراز هویت باید آدرس `redirect_uri` را دقیقاً (`Exact String Match`) با مقدار ثبت‌شده مقایسه کند تا حملهٔ Open Redirect Token Theft مسدود شود؟",
    ("RAJ16", "Interview", 0): "چه زمانی برگرداندن **`404 Not Found`** به جای `403 Forbidden` برای کاربری که به شناسهٔ سفارش فرد دیگری سرک می‌کشد، از لو رفتن وجود آن رکورد (ID Enumeration) جلوگیری می‌کند؟",
    ("RAJ16", "AdditionalInterviews", 0): "هنگام اجرای کوئری‌های بروزرسانی/حذف دسته‌جمعی مانند **`ExecuteUpdateAsync`** یا SQL خام، چرا نباید صرفاً به چک DTO در لایهٔ کنترلر تکیه کرد و شرط صریح `TenantId` در `Where` SQL الزامی است؟",
    ("RAJ16", "AdditionalInterviews", 1): "اگر درون `AuthorizationHandler<OrderOwnerRequirement, Order>` برای هر آیتم داخل یک لیست ۱۰۰تایی کوئری مجزا به دیتابیس بفرستیم چه مشکلی پیش می‌آید و راه‌حل چیست؟",
    ("RAJ17", "Interview", 0): "در پیکربندی **`UseCors`** برای محیط Production، چرا علاوه بر قید مبدأ دقیق (`.WithOrigins`), محدود کردن صریح متدها و هدرهای مجاز بهتر از `.AllowAnyHeader().AllowAnyMethod()` است؟",
    ("RAJ17", "AdditionalInterviews", 0): "در سامانه‌های چندسازمانی که ده‌ها ساب‌دامین یا دامنهٔ اختصاصی دارند، پیاده‌سازی پویا با `SetIsOriginAllowed(origin => allowlist.Contains(origin))` بدون باگ Prefix Matching (`https://shop.ir.evil.com`) چگونه انجام می‌شود؟",
    ("RAJ18", "Interview", 0): "مقایسهٔ رفتار **`SlidingWindowRateLimiter`** و **`TokenBucketRateLimiter`** در برابر جهش ترافیک ناگهانی (Burst) کاربران اپلیکیشن موبایل چیست؟",
    ("RAJ18", "AdditionalInterviews", 0): "چرا استفاده از `.ValidateDataAnnotations().ValidateOnStart()` روی کلاس‌های تنظیمات (`JwtOptions`, `RateLimitOptions`) از کرش ناگهانی ساعات بعد در Production جلوگیری می‌کند؟",
    ("RAJ19", "Interview", 0): "وقتی محصول یا قیمت سفارشی در مدیریت تغییر می‌کند، چگونه **`IOutputCacheStore.EvictByTagAsync`** فوراً کش مرتبط را در `OutputCache` پاک می‌کند تا کاربر قیمت قدیم را نبیند؟",
    ("RAJ19", "AdditionalInterviews", 0): "اگر Endpoint کاتالوگ از `?category=...` پشتیبانی کند ولی هدرهای کش بدون محدود کردن **`SetVaryByQuery`** هر پارامتر دلخواهی را کش کنند، مهاجم چگونه با ارسال `?rnd=1..100000` حملهٔ **Cache Flooding** می‌زند؟",
    ("RAJ19", "AdditionalInterviews", 1): "اگر یک Endpoint احراز هویت شده بخواهد کش اختصاصی به ازای هر `TenantId` یا `Role` نگه دارد (نه عمومی)، چگونه با `VaryByValue` در `OutputCache` نشت بین‌سازمانی را ناممکن می‌کنی؟",
    ("RAJ20", "Interview", 0): "تنظیم **`MaximumPayloadBytes`** و **`MaximumKeyLength`** درون `HybridCacheOptions` چگونه از پر شدن رم پاد در برابر خروجی‌های حجیم یا کلیدهای غیرمتعارف محافظت می‌کند؟",
    ("RAJ20", "AdditionalInterviews", 0): "هنگام انتشار نسخهٔ جدید اپلیکیشن (Rolling Update) که ساختار DTO تغییر کرده و پادهای قدیم و جدید هم‌زمان از یک Redis مشترک می‌خوانند، چگونه پیشوند نسخهٔ کلید (`orders:v2:`) جلوی خطای Deserialization را می‌گیرد؟",
    ("RAJ21", "Interview", 0): "چرا در `Microsoft.Extensions.Http.Resilience` فعال‌سازی **`options.Retry.DisableForUnsafeHttpMethods()`** یا الزامی بودن `Idempotency-Key` برای `POST` از ثبت چندبارهٔ سفارش جلوگیری می‌کند؟",
    ("RAJ21", "AdditionalInterviews", 0): "اگر روی یک درخواست کند به دیتابیس یا میکروسرویس دیگر از الگوی **Hedging** (`AddStandardHedgingHandler` — ارسال هم‌زمان درخواست دوم در صورت تاخیر) استفاده کنیم، روی فشار سیستم چه خطری دارد و برای متدهای تغیردهنده چرا ممنوع است؟",
    ("RAJ21", "AdditionalInterviews", 1): "تنظیم **`MinimumThroughput`** در `CircuitBreaker` چه نقشی ایفا می‌کند و چرا اگر روی ترافیک خیلی کم (مثلاً ۲ درخواست در ۳۰ ثانیه) تنظیم نشود مدار بی‌موقع باز می‌شود؟",
    ("RAJ22", "Interview", 0): "در اجرای تست‌های یکپارچگی موازی با **`WebApplicationFactory`** و **`Testcontainers`**، چرا ایزوله‌سازی هر تست با `TenantId` یکتا یا پاکسازی سریع با `Respawn` از کندی ساخت کانتینر جدید برای هر تست بهتر است؟",
    ("RAJ22", "AdditionalInterviews", 0): "چه رفتارهایی (مانند `Middleware`, `Routing`, `Auth Policies`, `Unique Constraints` در PostgreSQL و سریال‌سازی `System.Text.Json`) فقط در تست یکپارچگی روی `WebApplicationFactory` لو می‌روند نه در Unit Test ساده؟",
    ("RAJ23", "Interview", 0): "تنظیم **`ForwardLimit = 1`** کنار لیست صریح `KnownProxies` در `ForwardedHeadersOptions` چه خطری را هنگام قرارگیری بیش از یک Load Balancer یا ارسال هدرهای جعلی چندتایی می‌بندد؟",
    ("RAJ23", "AdditionalInterviews", 0): "چگونه استاندارد **W3C `traceparent`** باعث می‌شود وقتی API فروش به سرویس پرداخت HTTP صدا می‌زند، هر دو در یک نمودار **Distributed Trace** واحد زیر یک `TraceId` یکسان دیده شوند؟",
    ("RAJ24", "Interview", 0): "در لحظهٔ استقرار نسخهٔ جدید روی Kubernetes (`SIGTERM`)، ترتیب صحیح **Graceful Shutdown** برای تمام کردن درخواست‌های در حال اجرا و احترام به `stoppingToken` در پس‌زمینه چیست؟",
    ("RAJ24", "AdditionalInterviews", 0): "در دفاع از حملهٔ **`BREACH`** روی `HTTPS`، چرا غیرفعال کردن فشرده‌سازی پاسخ‌های حاوی راز/CSRF یا انتقال توکن به هدرهای جداگانه اهمیت دارد؟",
}


def apply_followups_to_lesson(lid: str, lesson: dict) -> None:
    """Populate the missing second FollowUp on all covered CSJ/RAJ interview scenarios."""
    jr = lesson.get("JobReady") or {}
    if jr.get("Interview"):
        key = (lid, "Interview", 0)
        iv = jr["Interview"]
        fu = list(iv.get("FollowUps") or [])
        if key in FOLLOWUP_SECOND and len(fu) == 1:
            fu.append(FOLLOWUP_SECOND[key])
            iv["FollowUps"] = fu

    for idx, iv in enumerate(jr.get("AdditionalInterviews") or []):
        key = (lid, "AdditionalInterviews", idx)
        fu = list(iv.get("FollowUps") or [])
        if key in FOLLOWUP_SECOND and len(fu) == 1:
            fu.append(FOLLOWUP_SECOND[key])
            iv["FollowUps"] = fu
