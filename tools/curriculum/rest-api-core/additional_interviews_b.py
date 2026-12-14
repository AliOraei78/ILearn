from core_builder import interview_challenge, rubric_item

ADDITIONAL_INTERVIEWS_B = {
    "RAJ13": [
        interview_challenge(
            "مقایسهٔ `SSE (text/event-stream)`، `202 Accepted` Polling و WebSockets برای پیشرفت کارهای API",
            "می‌خواهیم درصد پیشرفتِ پردازش یک فایل ۱ گیگابایتی یا پاسخ تدریجی چت هوش مصنوعی را به مرورگر و موبایل برسانیم. بین Polling دوره‌ای بعد از `202 Accepted`، **SSE (`text/event-stream` در `.NET 10`)** و WebSockets چه تفاوتی است و چرا برای گزارش کار پس‌زمینه SSE یا Polling بر نگه داشتن کانکشن بازِ `POST` برتری دارد؟",
            "// .NET 10 Server-Sent Events (SSE) for one-way live updates:\n// Content-Type: text/event-stream",
            ["در سرور پشت Reverse Proxy هنگام استفاده از SSE یا `206 Partial Content` برای ویدیوها چه نکتهٔ عملی باید رعایت شود؟"],
            "نگه داشتن درخواست `POST` اصلی تا اتمام کار طولانی باعث `504 Gateway Timeout` در Nginx/Cloudflare و اتلاف تردها می‌شود؛ پس شروع کار همیشه با **`202 Accepted` + `Location`** است. حالا برای پیگیری نتیجه: اگر کلاینت فقط هر ۵–۱۰ ثانیه چک کند، **Polling با `Location` و هدر `Retry-After`** ساده‌ترین و بدون وضعیت‌ترین روش است؛ اما اگر نمایش لحظه‌ای یک‌طرفه از سرور به کلاینت (مثل پیشرفت لحظه‌ای یا تایپ چت) نیاز باشد، **SSE (`text/event-stream`)** روی همان HTTP استاندارد کار می‌کند، سبک‌تر از WebSocket است و قابلیت قطع و وصل خودکار (`Last-Event-ID`) دارد (در `.NET 10` با `TypedResults.ServerSentEvents` بسیار تمیز است). **WebSockets** تنها وقتی لازم است که ارتباط **دوطرفهٔ هم‌زمان (Full-Duplex)** مثل بازی یا گفت‌وگوی پرسرعتِ دوطرفه نیاز باشد. پشت Proxy باید Buffering پاسخ برای SSE خاموش (`X-Accel-Buffering: no`) و `enableRangeProcessing: true` روی `Results.File` برای `206` فعال باشد.",
            [
                rubric_item("تفکیک دقیق Polling (`202`), SSE (یک‌طرفهٔ لحظه‌ای روی HTTP), و WebSocket (دوطرفهٔ سنگین)", 40, "اجبار استفاده از WebSockets یا SignalR برای پیشرفت ساده‌ای که SSE یا 202 Polling حلش می‌کند"),
                rubric_item("تاکید بر غیرمسدودکننده بودن `202 Accepted` در مقایسه با نگه داشتن HTTP Request چنددقیقه‌ای (`504`)", 35, "نگه داشتن `POST` به مدت ۱۰ دقیقه و انتظار طولانی در Proxy تا پایان پردازش فایل"),
                rubric_item("آگاهی از خاموش کردن Proxy Buffering روی SSE و استفاده از `enableRangeProcessing` برای `206`", 25, ""),
            ],
        ),
    ],
    "RAJ14": [
        interview_challenge(
            "حملات جعل الگوریتم JWT (`alg: none` و `RS256 -> HS256 Key Confusion`)",
            "هکری توکن `RS256` API تو را گرفته، کلید عمومی (`Public Key`) را از `/jwks.json` برداشته، هدر JWT را به `\"alg\": \"HS256\"` تغییر داده، نقش را `Admin` گذاشته و کل توکن را با همان `Public Key` به‌عنوان کلیدِ مخفی `HS256` امضا کرده است! چطور این حمله (**Key Confusion**) در پیکربندی اشتباه کار می‌کرد و چطور در .NET به کلی سد می‌شود؟",
            "// Tampered JWT header: { \"alg\": \"HS256\", \"typ\": \"JWT\" }\n// Signed with server's PUBLIC RSA key used as HMAC secret!",
            ["اگر یک مهاجم به جای تغییر به `HS256` هدر را به `\"alg\": \"none\"` تغییر دهد و بخش سوم (Signature) را خالی بفرستد، چه تنظیمی جلو آن را می‌گیرد؟"],
            "این دو حملهٔ تاریخی JWT دقیقاً به دلیل **اعتماد کردن کتابخانه به مقدار `alg` داخل هدر نامطمئن توکن** شکل می‌گرفتند! در **Key Confusion** مهاجم از عمومی بودنِ `Public Key` سوءاستفاده می‌کند: اگر سرور به صرف خواندن `\"alg\":\"HS256\"` همان کلید RSA را به‌عنوان Secret متقارن برای HMAC چک کند، امضای جعلی قبول می‌شود! در ASP.NET Core و `Microsoft.IdentityModel`: ۱) `SecurityKey` را تایپ‌ایستا (`RsaSecurityKey` نه کلید متقارن!) بده، ۲) در `TokenValidationParameters` صراحتاً **`ValidAlgorithms = [SecurityAlgorithms.RsaSha256]`** تنظیم کن تا هر توکنی با `HS256` یا `none` بلافاصله با `401` رد شود، ۳) `RequireSignedTokens = true` را دست‌نخورده (پیش‌فرض روشن) نگه دار، و ۴) با قرار دادن شناسهٔ **`kid`** (Key ID) در هدر و انتشار هر دو کلید قدیمی و جدید درون `/jwks.json` می‌توانی **Key Rotation** را بدون شکستن توکن‌های صادرشدهٔ دقایق پیش اجرا کنی.",
            [
                rubric_item("تشریح دقیق مکانیزم حملهٔ Key Confusion (استفاده از Public Key عمومی به‌عنوان کلید مخفی HS256)", 40, "ادعای اینکه استفاده از RS256 خودکار بدون محدود کردن ValidAlgorithms از هر جعل الگوریتمی مصون است"),
                rubric_item("تنظیم دقیق `ValidAlgorithms = [SecurityAlgorithms.RsaSha256]` و نگهداری `RequireSignedTokens = true` در `TokenValidationParameters`", 35, "باز گذاشتن `ValidAlgorithms` به شکل null و اجازه دادن به انتخاب الگوریتم از هدر توکن"),
                rubric_item("درک بسته شدن حملهٔ `alg: none` توسط `ValidAlgorithms` و بررسی اجباری امضا", 25, ""),
            ],
        ),
        interview_challenge(
            "اختلاف ساعت، ابطال جمعی با `SecurityStamp` و توازن Stateless vs Redis",
            "هنگام تغییر رمز عبور یک کاربر یا حذف نقش مدیریتی او، باید تمام JWTهای فعلی او فوری از کار بیفتند اما سرور نباید برای هر درخواست عادی سراغ دیتابیس رابطه‌ای SQL برود! بهترین معماری کدام است؟",
            "// Claim embedded at login:\nnew Claim(\"token_version\", user.TokenVersion.ToString())",
            ["چرا بهتر است توکن با کلید `jti` یا `token_version` درون Redis چک شود نه مستقیم داخل `Users` جدول SQL؟"],
            "با ترکیب **دو تکنیک سبک** هم کارایی Stateless را حفظ می‌کنیم و هم ابطال فوری می‌گیریم: ۱) قرار دادن یک شمارهٔ نسخه (**`SecurityStamp` یا `TokenVersion`**) درون Claim توکن هنگام صدور و تغییر این عدد در هنگام تغییر رمز عبور، قفل حساب یا کاهش نقش؛ ۲) کش کردن نسخهٔ معتبر کاربر (یا لیست `jti`های باطل‌شده) درون **Redis در حافظه** با زمان انقضای متناسب با Access Token! با این کار درون `OnTokenValidated` (یا فیلتر Auth) یک چک کمتر از ۱ میلی‌ثانیه‌ای داخل Redis انجام می‌شود و اگر `claimVersion != cachedVersion` بود، فوری `context.Fail(...)` (`401`) می‌خورد — بدون اینکه زیر ترافیک بالا هیچ فشاری به PostgreSQL یا جدول `Users` وارد شود!",
            [
                rubric_item("طراحی الگوی `TokenVersion` / `SecurityStamp` در Claim + افزایش آن در تغییر رمز/دسترسی", 40, "پیشنهاد تغییر دادن `SecretKey` کل سیستم هنگام تغییر رمز یک کاربر!"),
                rubric_item("استفاده از Redis Cache برای چک کمتر از میلی‌ثانیه بدون کوئری سنگین SQL روی هر Request", 35, "اجبار به `SELECT` زدن جدول `Users` SQL در هر درخواست"),
                rubric_item("تنظیم TTL متناظر با عمر کوتاه Access Token (۵–۱۵ دقیقه) در کش/DenyList", 25, ""),
            ],
        ),
    ],
    "RAJ15": [
        interview_challenge(
            "چرخش Refresh Token روی کلاینت با دو تب هم‌زمان (Concurrent Requests Race)",
            "کاربری سایت تیکتینگ را در دو تب مرورگر هم‌زمان باز کرده و هر دو تب با یک Access Token منقضی‌شده تقریباً در یک ثانیه درخواست `POST /api/auth/refresh` را با `rt-1` می‌فرستند! با وجود Reuse Detection تهاجمی، نشستِ کاربرِ خودمان ناگهان به‌خاطر تب دوم باطل می‌شود! چرا و راه مهندسی آن چیست؟",
            "// Tab 1 calls /refresh(rt-1) at t=0ms -> issues rt-2, marks rt-1 USED\n// Tab 2 calls /refresh(rt-1) at t=25ms -> triggers Reuse Detection and revokes family!",
            ["تفاوت ذخیرهٔ خام Refresh Token در دیتابیس با ذخیرهٔ هش (`SHA-256`) آن در زمان نشت Backup دیتابیس چیست؟"],
            "وقتی دو تب یا دو درخواست هم‌زمانِ خود کاربر با فاصلهٔ ۲۰ میلی‌ثانیه همان `rt-1` را برای Refresh می‌فرستند، تب دوم `rt-1` را مصرف‌شده می‌بیند و Reuse Detection بیگناه کل خانواده را می‌سوزاند! دو راه حل مکمل داریم: ۱) در **سمت کلاینت (SPA / Interceptor مثل Axios)** یک **قفل / Promise مشترک (`refreshInProgressPromise`)** بگذاریم تا در هر لحظه فقط یک فراخوانی Refresh برود و سایر درخواست‌های هم‌زمان منتظر همان پاسخ تازه بمانند (بین تب‌ها هم `BroadcastChannel`/`navigator.locks` کمک می‌کند). ۲) در **سمت سرور** در صورت نیاز یک **Grace Window خیلی کوتاه (مثلاً ۵–۱۰ ثانیه)** فقط در صورتی که پاسخ همان `rt-2` با قفل اتمیک برگردد، در حالی که استفادهٔ بعدی پس از این پنجره همچنان Reuse Detection فوری و Revoke کل خانواده را فعال کند. ذخیره کردن **هش SHA-256** به‌جای متن خام Refresh Token هم باعث می‌شود اگر مهاجمی نسخهٔ پشتیبان (Backup) دیتابیس را بدزدد نتواند مستقیماً از توکن‌های زندهٔ کاربران سوءاستفاده کند.",
            [
                rubric_item("تشخیص Race Condition دو تب/درخواست هم‌زمان با Reuse Detection روی یک `rt-1`", 35, "پیشنهاد حذف کامل Reuse Detection برای رفع مشکل تب دوم"),
                rubric_item("ارائهٔ صف/قفل فرانت‌اند (`BroadcastChannel`/Single in-flight refresh) یا پنجرهٔ امان چندثانیه‌ای کنترل‌شده", 35, "نداشتن هماهنگی میان تب‌ها هنگام Refresh و باطل کردن بی‌مورد نشست کاربر"),
                rubric_item("توضیح الزام ذخیرهٔ هش `SHA-256` Refresh Token در DB (محافظت هنگام نشت دیتابیس/بکاپ)", 30, ""),
            ],
        ),
        interview_challenge(
            "چرا `Implicit Flow` مرد و چرا `BFF (Backend-for-Frontend)` امن‌ترین الگوی مرورگر است؟",
            "مدیر فنی قدیمی پیشنهاد می‌دهد برای کم کردن درخواست‌ها از جریان `Implicit Flow` (`response_type=token`) استفاده کنیم تا همان‌جا توکن از آدرس مرورگر خوانده شود، یا اگر از `PKCE` استفاده شد توکن را در `sessionStorage` بگذاریم. نقد دقیق امنیت این دو تصمیم و معرفی الگوی `BFF` چیست؟",
            "// Deprecated Implicit redirect:\nhttps://app.ticketing.ir/callback#access_token=eyJhbG...",
            ["در الگوی `BFF` چه چیزی اصلاً دست کد جاوااسکریپت مرورگر نمی‌رسد؟"],
            "**Implicit Flow** به دلایل امنیتی در استاندارد OAuth 2.1 کاملاً منسوخ شده است: توکن مستقیم درون URL Redirect (`#access_token=...`) برمی‌گردد که در تاریخچهٔ مرورگر، لاگ برخی ابزارها و Extensionها لو می‌رود و اصلاً امکان دادن امنِ Refresh Token یا تایید هویت کلاینت گیرنده (`PKCE`) ندارد؛ امروزه جایگزینش **Authorization Code + PKCE** است. دوماً نگهداری توکن در `sessionStorage` یا `localStorage` همچنان در برابر **XSS** آسیب‌پذیر است (هر اسکریپتی می‌تواند `sessionStorage.getItem` صدا بزند). امن‌ترین الگوی امروزی برای وب‌اپ‌های حساس **BFF (Backend-for-Frontend)** است: یک سرور یا Gateway سبک در همان مبدأ فرانت‌اند تبادل PKCE (با **`state`** ضد CSRF روی Redirect و **`nonce`** ضد بازپخش `ID Token`) را انجام می‌دهد، خود Access/Refresh Token را سمت سرور (در Redis/Session ایمن با سقف انقضای مطلق **`AbsoluteExpiration`**) نگه می‌دارد و به مرورگر تنها یک کوکی **`HttpOnly; Secure; SameSite=Lax`** رمزگذاری‌شده می‌دهد (چرا `Lax` برای BFF؟ تا هنگام بازگشت Redirect از سایت بیرونی Auth کوکی نشست گم نشود، در حالی که برای Endpoint اختصاصی `/api/auth/refresh` درون همان سایت `SameSite=Strict` می‌گذاریم!) — بنابراین **هیچ JWT یا Refresh Tokenای اصلاً وارد جاوااسکریپت مرورگر نمی‌شود!**",
            [
                rubric_item("نقد فنی منسوخ شدن `Implicit Flow` (افشای توکن در URL/تاریخچه و نبود PKCE) و جایگزینی با `Auth Code + PKCE`", 35, "تایید Implicit Flow برای پروژه‌های جدید React/Angular"),
                rubric_item("توضیح آسیب‌پذیری یکسان `sessionStorage` و `localStorage` در برابر حملات جاوااسکریپتی XSS", 30, "ادعای اینکه sessionStorage به‌کلی در برابر XSS غیرقابل دسترسی است"),
                rubric_item("تشریح الگوی `BFF`: پنهان ماندن کامل توکن‌های OAuth از مرورگر و ارسال تنها کوکی `HttpOnly` روی همان دامنه (Same-Origin)", 35, ""),
            ],
        ),
    ],
    "RAJ16": [
        interview_challenge(
            "آسیب‌پذیری `Over-Posting` + تغییر دستکاری `TenantId` در متد ویرایش و ثبت تیکت",
            "کد زیر در ظاهر `[Authorize]` دارد و هنگام ثبت تیکت توسط کاربر شرکت A استفاده می‌شود. مهاجمی درخواست زیر را به `POST /api/tickets` می‌فرستد و تیکت را درون سازمان رقیب (شرکت B) ثبت و تخصیص می‌دهد! خطای طراحی کجاست؟",
            "[Authorize]\n[HttpPost]\npublic async Task<IActionResult> Create([FromBody] CreateTicketInput input)\n{\n    var entity = new Ticket { Title = input.Title, TenantId = input.TenantId, OwnerId = input.UserId };\n    db.Tickets.Add(entity); await db.SaveChangesAsync();\n    return Created(...);\n}",
            ["چگونه **EF Core Global Query Filter** از خواندن تصادفی رکورد شرکت دیگر حتی در صورت فراموش شدن `.Where()` توسط برنامه‌نویس جدید جلوگیری می‌کند؟"],
            "دو ایراد مرگبار در کنترل دسترسی وجود دارد: پذیرفتن **`TenantId` و `OwnerId` از بدنهٔ درخواست کلاینت (`input`)**! این یک ترکیب کشنده از **BOPLA/Mass Assignment** و **BOLA** است چون مهاجم به‌راحتی `input.TenantId = \"org-B\"` و `input.UserId = \"victim\"` می‌فرستد! `TenantId` و `UserId` **هرگز** نباید در DTO ورودی کاربر دریافت شوند (حتی اگر از Query String یا هدر خوانده شوند!)؛ بلکه سرور موظف است آن‌ها را **منحصراً از `ClaimsPrincipal` (`User.FindFirstValue(...)`) که داخل توکن امضاشده آمده است** استخراج کند. به عنوان یک لایهٔ دفاعی مضاعف، تعریف **`modelBuilder.Entity<Ticket>().HasQueryFilter(t => t.TenantId == _tenantContext.TenantId)`** در EF Core تضمین می‌کند تمام کوئری‌های خواندن (`ToListAsync`, `FirstOrDefaultAsync`) به‌صورت خودکار فقط تیکت‌های سازمان جاری را ببینند (البته به شرط عدم استفادهٔ ناآگاهانه از `IgnoreQueryFilters()` و توجه به اینکه `FindAsync` در EF Core همیشه ابتدا کش محلی `ChangeTracker` را چک می‌کند — بدون اجرای مجدد `HasQueryFilter` روی موجودیت‌های ردیابی‌شده و بدون امکان Projection — پس `FirstOrDefaultAsync(t => t.Id == id)` همراه `.Select(...)` مطمئن‌تر است).",
            [
                rubric_item("کشف خطای خواندن `TenantId`/`OwnerId` از DTO کلاینت و الزام استخراج منحصراً از Claims توکن سرور", 45, "تایید گرفتن TenantId در بدنهٔ JSON در کنار `[Authorize]`"),
                rubric_item("طراحی DTO ورودی فاقد فیلدهای مالکیت/سازمان", 25, "فرستادن `Entity` کامل دارای فیلد `TenantId` در متد `[HttpPost]`"),
                rubric_item("توضیح کارکرد EF Core `HasQueryFilter` برای منزوی کردن خودکار داده‌های Multi-Tenant", 30, ""),
            ],
        ),
        interview_challenge(
            "پیچیدگی دسترسی مرکب: `Policy` کلی در برابر قوانین وابسته به وضعیت منبع",
            "شرط ویرایش تیکت این است: «فقط سازندهٔ تیکت (یا مدیر همان بخش) می‌تواند تیکت را ویرایش کند، آن هم فقط زمانی که کمتر از ۲ ساعت از ثبتش گذشته باشد و تیکت هنوز باز (`Open`) باشد!» آیا می‌توان این منطق را با `[Authorize(Roles = \"...\")]` حل کرد و طراحی تمیز ASP.NET Core چیست؟",
            "// Needs both Claims (User) + Loaded Entity state (ticket.CreatedUtc, ticket.Status, ticket.OwnerId)\nvar authResult = await authService.AuthorizeAsync(User, ticket, \"EditTicketPolicy\");",
            ["در تست واحدِ آن `AuthorizationHandler` بدون بالا آوردن وب‌سرور، تست کردن منطق مجوز چقدر آسان می‌شود؟"],
            "قطعاً با `[Authorize(Roles = ...)]` یا Policy سادهٔ بدون منبع حل نمی‌شود، چون سه شرط مهم آن (`OwnerId`, `CreatedUtc`, `Status`) مستقیماً درون **خودِ شیء `Ticket` در دیتابیس** هستند و هنگام اجرای فیلتر پیش از متد اصلاً لود نشده‌اند! راه‌حل دقیق ASP.NET Core الگوی **Resource-Based Authorization** است: ۱) یک `TicketEditRequirement` تعریف و کلاس `TicketEditHandler : AuthorizationHandler<TicketEditRequirement, Ticket>` می‌سازیم؛ ۲) متد کنترلر ابتدا تیکت را (با رعایت Tenant Filter) از DB می‌خواند؛ ۳) سپس **`await _authorizationService.AuthorizeAsync(User, ticket, new TicketEditRequirement())`** را صدا می‌زند (و اگر رد شد با توجه به نوع، `403 Forbid()` یا برای بیگانه `404` می‌دهد). چون کل منطق تصمیم‌گیری در یک کلاس C# خالص (`AuthorizationHandler`) جمع شده، هم دیگر کنترلرها شلوغ و تکراری نمی‌شوند و هم به‌راحتی می‌توان در xUnit ده‌ها حالت (کاربر عادی، زمان بیش از ۲ ساعت، تیکت بسته، مدیر) را در کسری از میلی‌ثانیه بدون دیتابیس تست کرد!",
            [
                rubric_item("تشریح چرایی ناتوانی `[Authorize(Roles/Policy)]` پیش‌از-اکشن وقتی مجوز وابسته به دادهٔ داخل Entity است", 35, "پیشنهاد خواندن تیکت درون یک ActionFilter تکراری با DB دستی به‌جای IAuthorizationService"),
                rubric_item("پیاده‌سازی کامل ساختار `IAuthorizationRequirement` + `AuthorizationHandler<TReq, Ticket>` + `IAuthorizationService.AuthorizeAsync`", 40, "درهم‌آمیزی شرط‌های پیچیدهٔ مالکیت و زمان داخل ده اکشن تکراری کنترلر"),
                rubric_item("اشاره به تست‌پذیری مستقیم و جداسازی منطق مجوز از کنترلرها", 25, ""),
            ],
        ),
    ],
    "RAJ17": [
        interview_challenge(
            "چرایی شکست `OPTIONS Preflight` در مرورگر، کش کردن آن (`SetPreflightMaxAge`) و تلهٔ `curl`",
            "توسعه‌دهندهٔ بک‌اند می‌گوید: «API کاملاً سالم است چون در Postman و `curl` کد `200 OK` می‌گیرم، پس مشکل از React خودتان است!» اما فرانت‌اند هنگام زدن `PUT /api/tickets/5` همراه با هدر `Authorization: Bearer ...` خطای CORS می‌گیرد. از نظر شبکه چه اتفاقی در مرورگر می‌افتد و چطور سربار تکرار `OPTIONS` را در ترافیک زیاد کم کنیم؟",
            "// Browser sends BEFORE PUT:\nOPTIONS /api/tickets/5\nOrigin: https://app.ticketing.ir\nAccess-Control-Request-Method: PUT\nAccess-Control-Request-Headers: authorization,content-type",
            ["چرا برای کاهش ترافیک اضافی `OPTIONS Preflight` در مرورگرها از `.SetPreflightMaxAge(TimeSpan.FromMinutes(10))` استفاده می‌کنیم؟"],
            "دلیل کارکردن `curl` و Postman این است که **CORS فقط توسط مرورگرهای وب (Same-Origin Policy) اجرا می‌شود** و هیچ ارتباطی به تست غیرمرورگری ندارد! هنگام اجرای `PUT` همراه هدر `Authorization` و `Content-Type: application/json`، چون این درخواست «ساده (Simple Request)» نیست، مرورگر پیش از فرستادن `PUT` خودکار یک درخواست **`OPTIONS Preflight`** بدون توکن به سرور می‌فرستد. اگر در سرور `UseCors` نباشد، یا **بعد از `UseAuthorization()` قرار گرفته باشد** (`UseAuthentication` فقط هویت `HttpContext.User` را می‌سازد و خودش `401` برنمی‌گرداند، اما `UseAuthorization` درخواست `OPTIONS` بی‌توکن را فوری با `401` رد می‌کند!)، یا `WithOrigins`/`WithMethods(\"PUT\")`/`WithHeaders(\"Authorization\", \"Content-Type\")` را نداشته باشد، مرورگر درخواست اصلی `PUT` را اصلاً نمی‌فرستد و خطای CORS نمایش می‌دهد! همچنین برای جلوگیری از دو-برابر شدن تعداد درخواست‌های HTTP توسط مرورگر، در تنظیمات `CorsPolicyBuilder` از **`.SetPreflightMaxAge(TimeSpan.FromMinutes(10))`** استفاده می‌کنیم تا مرورگر پاسخ تایید `OPTIONS` را به مدت ۱۰ دقیقه (یا تا سقف مجاز مرورگر) کش کند.",
            [
                rubric_item("تشریح اجرای انحصاری Same-Origin Policy در مرورگر (کارکردن Postman/curl) و نحوهٔ ارسال `OPTIONS Preflight` پیش از PUT/JSON/Bearer", 40, "ادعای اینکه CORS جلوی Postman را هم می‌گیرد یا درخواست OPTIONS هم هدر Authorization می‌فرستد"),
                rubric_item("تشخیص سه علت شکست Preflight: نبود مبدأ دقیق، نبود متد/هدر مجاز، یا قرارگیری `UseCors` بعد از `UseAuthorization`", 35, "تجویز `.AllowAnyOrigin().AllowCredentials()` یا قرار دادن `UseCors` پس از `UseAuthorization`"),
                rubric_item("کاربرد `.SetPreflightMaxAge(...)` برای کش کردن نتیجهٔ `OPTIONS` در مرورگر و کاهش ترافیک", 25, ""),
            ],
        ),
    ],
    "RAJ18": [
        interview_challenge(
            "انتخاب الگوی Rate Limit، جلوگیری از حملهٔ `413` Kestrel و مسدود کردن `/health` در پیک ترافیک",
            "در روز حراج، اپلیکیشن فروش بلیت روی Endpoint ایجاد سفارش محدودیت جهانی (`Global`) گذاشت تا فشار کم شود؛ ناگهان Kubernetes کل کانتینرهای سالم را ری‌استارت کرد! و در عین حال کاربران یک فایل JSON پنجاه مگابایتی آپلود کردند و رم سرویس پر شد. علت ری‌استارت پادها و راه‌حل دقیق کنترل نرخ و حجم در `.NET 10` چیست؟",
            "// Global limiter inadvertently rate-limited Kubernetes probes on /health/live -> 429!",
            ["تفاوت `QueueLimit > 0` با رد فوری (`429`) + هدر `Retry-After` در `RateLimiter` زیر ترافیک سنگین چیست؟"],
            "ری‌استارت کانتینرها به این خاطر رخ داد که محدودیت سراسری `RateLimiter` به Endpoint سلامت (`/health/live`) هم اعمال شد و پراب مکرر Kubernetes یا Load Balancer به خاطر دریافت **`429 Too Many Requests`** به جای `200 OK` با شکست مواجه شده و پادها را Kill/Restart کرده است! همیشه باید مسیرهای Health Check را با `.DisableRateLimiting()` مستثنا کرد (یا RateLimiter را فقط روی گروه مسیرهای API اعمال نمود). برای حجم ۵۰ مگابایتی هم باید سقف بدنهٔ Kestrel (`MaxRequestBodySize`) یا `[RequestSizeLimit(1_048_576)]` روی Endpointهای JSON قرار داد تا قبل از خواندن بدنه با **`413 Content Too Large`** رد شوند. دربارهٔ `QueueLimit`: اگر `QueueLimit > 0` باشد درخواست‌های اضافه در حافظه صف می‌مانند که زیر حملهٔ طولانی ممکن است حافظه و کانکشن‌ها را پر و تاخیر را زیاد کند؛ در APIهای عمومی معمولاً **`QueueLimit = 0` و رد فوری `429` + `Retry-After`** همراه پارتیشن `UserId`/`ApiKey` پایدارتر است.",
            [
                rubric_item("کشف دلیل ری‌استارت پادها (Rate Limit خوردن `/health/live` و الزام `.DisableRateLimiting()` روی Health Checks)", 40, "فراموش کردن تاثیر 429 روی Liveness/Readiness Probes"),
                rubric_item("بستن بدنه‌های حجیم با `RequestSizeLimit` / `MaxRequestBodySize` -> کد `413` پیش از بافر کردن در رم", 30, "بررسی دستی `Request.ContentLength` پس از بایند شدن کل JSON در حافظهٔ اکشن"),
                rubric_item("تحلیل دقیق `QueueLimit = 0` در برابر صف‌بندی (جلوگیری از انباشت درخواست و Latency) + ارسال `Retry-After`", 30, ""),
            ],
        ),
    ],
    "RAJ19": [
        interview_challenge(
            "تلهٔ هدر `Vary` در CDN و مقایسه `max-age` با `stale-while-revalidate`",
            "مهندسی برای API لیست دسته‌بندی‌های عمومی که JSON خیلی بزرگی دارد هدر `Cache-Control: public, max-age=60` و **`Vary: User-Agent`** گذاشته است! اما پس از استقرار، نرخ Cache Hit روی CDN از ۹۵٪ به کمتر از ۵٪ سقوط کرده و رم سرور پر شده است! چرا `Vary: User-Agent` کش را نابود کرد و چه سربرگ `Vary` واقعی لازم است؟",
            "// Cache busting misconfiguration:\nResponse.Headers.Vary = \"User-Agent\"; // Breaks cache hit ratio!",
            ["افزودن `, stale-while-revalidate=30` کنار `max-age=60` چه تجربه‌ای هنگام منقضی شدن کش به کلاینت می‌دهد؟"],
            "سربرگ **`Vary`** به کش سرور (`OutputCache`) و CDN می‌گوید: «برای هر مقدار متمایزی از این هدر، یک کپی کش *جداگانه* بساز!» چون مرورگرها و موبایل‌های دنیا ده‌ها هزار رشتهٔ `User-Agent` متفاوت دارند (هر نسخهٔ Chrome، iOS، Android متفاوت است)، گذاشتن **`Vary: User-Agent`** عملاً کلید کش را به هزاران کپی تکراری می‌شکند و نرخ Hit کش را نابود می‌کند! در REST API فقط هدرهایی را درون `Vary` بگذار که واقعاً پاسخ را تغییر می‌دهند، معمولاً **`Accept`** (یا `Accept-Encoding` که خود فشرده‌ساز می‌گذارد، نه `User-Agent` و نه `Cookie` در مسیر عمومی!). افزودن **`stale-while-revalidate=30`** کنار `max-age=60` به معنای آن است که بین ثانیهٔ ۶۰ تا ۹۰، کش به جای معطل نگه داشتن کلاینت برای رفتن به دیتابیس، همان پاسخ قبلی را **آنی (۰ میلی‌ثانیه تاخیر!)** برمی‌گرداند و هم‌زمان در پس‌زمینه کش تازه را بازسازی می‌کند.",
            [
                rubric_item("تشخیص علت نابودی Cache Hit Ratio با `Vary: User-Agent` (تکه-تکه شدن کش به هزاران نسخه مرورگر/موبایل)", 45, "پیشنهاد گذاشتن تمام هدرهای درخواست در `Vary` جهت اطمینان"),
                rubric_item("انتخاب درست هدرهای `Vary` (`Accept`, `Accept-Encoding` در برابر پرهیز از `User-Agent`)", 30, "قرار دادن `Cookie` یا `Authorization` داخل `Vary` به‌عنوان راه‌حل برای مسیر عمومی"),
                rubric_item("تبیین دقیق رفتار `stale-while-revalidate` برای سرعت آنی همراه تازه‌سازی در پس‌زمینه", 25, ""),
            ],
        ),
        interview_challenge(
            "سیاست امنیتی `OutputCache` وقتی برخی درخواست‌ها Cookie یا Token دارند",
            "روی یک گروه مسیرِ `/api/public/catalog` هم کاربران لاگین‌نشده درخواست می‌زنند و هم کاربرانی که توکن `Authorization: Bearer` (یا کوکی آنالیتیکس) در مرورگر دارند. با اضافه کردن `.CacheOutput()`, می‌بینیم فقط برای کاربران بدون توکن کش کار می‌کند و برای کاربران لاگین‌شده اصلاً Hit نمی‌شود! علت چیست و چه زمانی دست زدن به این رفتار پیش‌فرض خطرناک است؟",
            "// Program.cs:\napp.MapGet(\"/api/public/catalog\", ...).CacheOutput(p => p.Expire(TimeSpan.FromMinutes(5)));\n// Cache HIT = 0 whenever Authorization header is present!",
            ["اگر مطمئن باشیم خروجیِ `/api/public/catalog` ۱۰۰٪ برای همه کاربران یکسان و عمومی است چطور اجازهٔ کش شدن می‌دهیم و چه زمانی این کار ممنوع است؟"],
            "این یکی از هوشمندترین ویژگی‌های امنیتی **`OutputCache`** در ASP.NET Core است: در سیاست پیش‌فرض، به محض اینکه درخواستی دارای هدر **`Authorization`** یا روش احراز هویت دیگر باشد (یا پاسخ `Set-Cookie` بگذارد)، `OutputCache` **به‌طور خودکار کش را برای آن درخواست غیرفعال می‌کند** تا هرگز یک توسعهٔ اشتباه دادهٔ خصوصی کاربر را کش نکرده و به بقیه ندهد! اگر ۱۰۰٪ مطمئنیم این داده کاملاً عمومی و بدون تفاوت برای همهٔ کاربران است (مثل لیست کشورها یا دسته‌بندی عمومی)، باید یک `IOutputCachePolicy` اختصاصی یا `AddPolicy(..., b => b.Cache().Expire(...), excludeDefaultPolicy: true)` بسازیم که چک پیش‌فرض `Authorization` را کنار بگذارد؛ اما برای هر Endpointی که حتی یک فیلدش به کاربر یا سازمان (`TenantId`) بستگی دارد، برداشتن این قفل **بدون افزودن تفکیک کلید در `IOutputCachePolicy` (`context.CacheVaryByRules.VaryByValues[\"tenant_id\"] = ...`) یا در `OutputCachePolicyBuilder` همراه `excludeDefaultPolicy: true` و `VaryByValue` / `SetVaryByHeader` / `SetVaryByQuery` سفیدلیست‌شده** فوراً حفرهٔ شدید نشت داده می‌سازد!",
            [
                rubric_item("شناخت رفتار پیش‌فرض محافظه‌کارانه `OutputCache` (کش نکردن درخواست‌های دارای `Authorization` / `Set-Cookie`)", 40, "فکر کردن اینکه کش به اشتباه کلاً کار نمی‌کند یا باید `ResponseCaching` جایش بیاید"),
                rubric_item("هشدار قاطع دربارهٔ نشت دادهٔ بین‌کاربری اگر قفل Auth بدون `VaryByValue(userId/tenantId)` برداشته شود", 40, "توصیه به کش بدون شرط تمام درخواست‌ها صرف‌نظر از `Authorization`"),
                rubric_item("نحوهٔ مجاز کردن کشِ دادهٔ صددرصد عمومی با Policy صریح در کنترلرهای کاتالوگ عمومی", 20, ""),
            ],
        ),
    ],
    "RAJ20": [
        interview_challenge(
            "مشکل Mutable Object در کش محلی (`L1`) و تفاوت `HybridCache` با `IDistributedCache`",
            "برنامه‌نویس یک `List<TicketDto>` را درون کش حافظه‌ای ذخیره کرده و هر متدی که لیست را می‌خواند یک آیتم موقتی به ابتدای لیست اضافه یا فیلد `IsHighlighted` را روی همان آبجکت کش‌شده تغییر می‌دهد! ناگهان کل کاربران سایت آن آیتم جعلی را می‌بینند! این چه باگی است و `HybridCache` چطور جلوی آن را می‌گیرد؟",
            "var items = await cache.GetOrCreateAsync(\"top-tickets\", ...);\nitems.Add(new TicketDto(0, \"Injected by caller!\"));\nitems[0].IsHighlighted = true; // Mutates shared reference and cached item field in L1 RAM!",
            ["اگر یک مدل فقط فیلدهای خواندنی داشته باشد (`sealed`) و با صفت `[ImmutableObject(true)]` علامت بخورد، `HybridCache` چه بهینه‌سازی هوشمندانه‌ای در حافظه L1 انجام می‌دهد؟"],
            "در `IMemoryCache` معمولی، مرجعِ یک شیءِ مشترک داخل همان پروسس به همهٔ درخواست‌ها داده می‌شود (`Reference Sharing`). اگر شیء از نوع قابل تغییر (`List<T>`, کلاس دارای `set`) باشد، تغییر آن در یک درخواست تمام درخواست‌های بعدی که از کش می‌خوانند را فاسد می‌کند (**Shared State Mutation Bug / Thread Safety Issue**)! در **`HybridCache`** رفتار پیش‌فرض امن‌تر است: داده‌ها برای نگهداری سریالایز و هنگام خواندنِ متعارف کپی مجزا ساخته می‌شوند تا دستکاری مصرف‌کننده به نسخهٔ داخل کش آسیب نزند؛ اما اگر کلاس یا record را **`sealed`** تعریف کنی و صفت **`[ImmutableObject(true)]`** را بالای آن بگذاری (نکته: این بهینه‌سازی شامل واسط‌هایی مثل `IReadOnlyList` نمی‌شود چون پشتشان می‌تواند `List` قابل تغییر باشد)، `HybridCache` مطمئن می‌شود نمونه تغییر نمی‌کند و در L1 بدون کپی اضافه با بالاترین سرعت به اشتراک می‌گذارد!",
            [
                rubric_item("تشخیص خطای اشتراک مرجع قابل تغییر در `IMemoryCache` و فساد کش بین کاربران/تردها", 40, "ادعای اینکه `IMemoryCache` خودش به‌طور پیش‌فرض هنگام واکشی همیشه Deep Clone می‌زند"),
                rubric_item("توضیح رفتار ایزوله‌سازی پیش‌فرض `HybridCache` همراه تغییرناپذیری (`sealed` + `[ImmutableObject(true)]`)", 35, "دستکاری مستقیم لیستِ دریافت‌شده از کش بدون کپی یا اکتفا به `IReadOnlyList`"),
                rubric_item("درک نقش بهینه‌سازی Zero-Copy روی L1 فقط برای انواع مرجع `sealed` و صریحاً تغییرناپذیر", 25, ""),
            ],
        ),
    ],
    "RAJ21": [
        interview_challenge(
            "معماری Timeout Budget میان API Gateway، کنترلر و کلاینت‌های خروجی",
            "درخواستی از کاربر به API تیکتینگ می‌آید (`Timeout = 10s`) و این API دو سرویس بیرونی دیگر (احراز هویت و استعلام شرکت) را صدا می‌زند. توسعه‌دهنده برای Polly `AttemptTimeout` را روی ۵ ثانیه با ۴ بار Retry و `TotalRequestTimeout` را روی ۳۰ ثانیه گذاشته است! چرا تحت اختلال جزئی سرویس بیرونی، Gateway ما به کاربر **`504 Gateway Timeout`** می‌دهد در حالی که کلاینت خروجی هنوز در حال Retry است؟",
            "// Mismatched timeouts:\n// Reverse Proxy / Gateway timeout: 10s\n// HttpClient TotalRequestTimeout: 30s (4 retries * 5s)",
            ["در کار با `AddStandardResilienceHandler` چه رابطه‌ای باید بین زمان Gateway، کنترلر (سقف زمان اجرای کل درخواست با `UseRequestTimeouts`، تفصیل در فصل ۲۴) و `TotalRequestTimeout` کلاینت بیرونی برقرار باشد؟"],
            "این کلاسیک‌ترین باگ **ناسازگاری بودجهٔ زمان (Timeout Budget Mismatch)** است: Gateway بیرون پس از ۱۰ ثانیه خسته شده و اتصال را با `504` قطع کرده است؛ اما چون `TotalRequestTimeout` روی `HttpClient` ۳۰ ثانیه گذاشته شده (و یا `HttpContext.RequestAborted` به متد پاس داده نشده!)، سرویس ما همچنان ۲۰ ثانیهٔ دیگر به Retry بیهوده ادامه داده و منابع CPU و سوکت‌ها را هدر داده! قانون طلایی Timeout Budgeting: **کل بودجهٔ زمان داخلی باید کوچکتر از مهلت Gateway باشد!** (مثلاً اگر Gateway ۱۰ ثانیه است، کنترلر سقف ۸ ثانیه با `RequestTimeouts` دارد، و `TotalRequestTimeout` فراخوانی HttpClient باید حدود ۳ تا ۵ ثانیه باشد که درونش ۲–۳ تلاش ۱.۵ ثانیه‌ای با Circuit Breaker جای بگیرند)، و همیشه `CancellationToken` درخواست به کنترلر و کلاینت خروجی عبور داده شود.",
            [
                rubric_item("کشف تناقض ۳۰ ثانیه Retry داخلی با ۱۰ ثانیه Gateway Timeout (ادامهٔ کار بیهوده و 504 شدن پاسخ)", 45, "پیشنهاد بالا بردن Timeout کل سیستم و کلاینت‌ها به ۶۰ ثانیه برای حل مشکل!"),
                rubric_item("تنظیم سلسله‌مراتبی Timeoutها: `AttemptTimeout < TotalRequestTimeout < ControllerTimeout < GatewayTimeout`", 35, "تنظیم `AttemptTimeout` بزرگتر از `TotalRequestTimeout` یا حذف `CancellationToken`"),
                rubric_item("الزام عبور `CancellationToken` تا `HttpClient` برای قطع فوری Retry پس از لغو درخواست کاربر", 20, ""),
            ],
        ),
        interview_challenge(
            "چرایی خطر طوفان Retry هم‌زمان بدون Jitter و تشخیص شکست آبشاری با Circuit Breaker",
            "سرویس بیرونی پیامک به دلیل شلوغی فقط ۲ ثانیه کند شد؛ ولی در عرض ۱۰ ثانیه کل تیکتینگِ ما هم از کار افتاد و حتی وقتی سرویس پیامک خوب شد تا ۵ دقیقه دوباره کرش می‌کرد! دو مکانیزم کلیدی Polly v8 اینجا چه نقشی داشتند؟",
            "// Fixed retry without randomness: 1000 callers wait EXACTLY 1000ms -> spike repeats!",
            ["تفاوت رفتار `Exponential Backoff` ساده با افزودن **`Jitter`** چیست و `Circuit Breaker` چه زمانی از ارسال درخواست به سرویس نیمه‌جان دست برمی‌دارد؟"],
            "دو مشکل رخ داده است: ۱) **طوفان هم‌زمان Retry (Thundering Herd بدون Jitter):** اگر ۵۰۰ درخواست با هم در یک ثانیه خطا بخورند و همه دقیقاً راس +۲۰۰۰ms دوباره Retry بزنند، به جای پراکنده شدن بار، هر ۲ ثانیه یک موج ۵۰۰تایی مثل پتک بر سر سرویس در حال بازیابی می‌کوبد! **Jitter (لرزهٔ تصادفی)** تاخیر را در بازه‌ای پخش می‌کند (مثلاً بین ۱۴۰۰ms تا ۲۲۰۰ms) تا بار یکنواخت شود. ۲) **Cascading Failure (نبود Circuit Breaker):** بدون مدارشکن، تمام تردهای وب‌سرور تیکتینگ پشت انتظارِ ۱۰ ثانیه‌ایِ پیامک صف می‌کشند و صف کل سایت پر می‌شود! **Circuit Breaker** با دیدن نرخ خطای بالا (مثلاً بالای ۵۰٪ خطا در بازهٔ ۱۰ ثانیه) مدار را به حالت **`Open`** می‌برد، به مدت `BreakDuration` درخواست جدیدی به پیامک نمی‌فرستد (هم خطای فوری و سریع برمی‌گرداند و هم به سرویس پیامک اجازهٔ بازیابی می‌دهد)، و سپس در حالت **`Half-Open`** یک تست تکی می‌فرستد تا در صورت سلامت مدار را دوباره `Closed` کند.",
            [
                rubric_item("تبیین دقیق نقش **Jitter** برای شکستن هم‌زمانی امواج Retry (جلوگیری از Thundering Herd)", 35, "ادعای اینکه تاخیر ثابت یا تصاعدی بدون تصادفی‌سازی همیشه کافی است"),
                rubric_item("تشریح چرخهٔ `Closed -> Open -> Half-Open` در Circuit Breaker و جلوگیری از اشغال Threadهای کل API (Fail-Fast)", 45, "فقط توضیح Retry و نادیده گرفتن مدارشکن در قطع طوفان بار"),
                rubric_item("ارائهٔ رفتار جایگزین (Fallback / Degrade یا صف مجزا برای پیامک غیرحیاتی هنگام باز بودن مدار)", 20, ""),
            ],
        ),
    ],
    "RAJ22": [
        interview_challenge(
            "استقلال تست‌های موازی در دیتابیس تست و ساخت کلاینت جعلی امن با `TestAuthHandler`",
            "وقتی ۱۰ فایل تست یکپارچگی با `WebApplicationFactory` و `Testcontainers` هم‌زمان در CI اجرا می‌شوند، گاهی دو تست روی نام یکسان یا شمارش تعداد تیکت‌های دیتابیس به هم برخورد می‌کنند (`Flaky Tests`)! چگونه بدون راه‌اندازی ۱۰ کانتینر Docker مجزا تست‌ها را ۱۰۰٪ مستقل، سریع و هم‌زمان نگه می‌داریم و برای `[Authorize]` در تست چه می‌کنیم؟",
            "// Shared Postgres container across suite via ICollectionFixture / IAsyncLifetime\n// Must isolate test state cleanly!",
            ["چرا در تست یکپارچگی به‌جای غیرفعال کردن کامل `[Authorize]` با `AllowAnonymous`، همیشه باید از `TestAuthHandler` با نقش‌ها و Claimهای واقعی استفاده کرد؟"],
            "راه‌اندازی ۱ کانتینر PostgreSQL به ازای هر تک‌تست خیلی کند است؛ بنابراین یک کانتینر مشترک با **`ICollectionFixture` + `IAsyncLifetime`** در کل مجموعه می‌سازیم، و برای ایزولاسیون بین تست‌ها یا ۱) **دیتابیس را میان تست‌ها با ابزار سریع `Respawn`** (پاکسازی امن ردیف‌ها بدون Drop کردن جداول) ریست می‌کنیم (با `[Collection]` سریالایز)، یا ۲) بهترین الگوی مدرن برای اجرای صددرصد موازی: هر تست **داده‌های خود را با `TenantId` / `Guid` یکتای خودش** ثبت و روی همان Assert می‌زند بی‌آنکه روی COUNT کل جدول حساب کند! دربارهٔ احراز هویت: حذف `[Authorize]` در تست باعث می‌شود باگ‌های `401`، `403` و `BOLA` اصلاً تست نشوند! به‌جای آن یک **`TestAuthHandler` (`AuthenticationSchemeOptions`)** در `ConfigureTestServices` می‌گذاریم که از هدرهای تستی مثل `X-Test-User` و `X-Test-Roles` یک `ClaimsPrincipal` واقعی بسازد تا بتوانیم در هر تست نقش Admin، مشتری A و مشتری B را دقیق بسنجیم.",
            [
                rubric_item("رفع تداخل تست‌ها با کانتینر مشترک (`ICollectionFixture`) + `Respawn` یا ایزوله کردن داده با `TenantId`/ID یکتا (نه Count کلی)", 35, "توصیه به راه‌اندازی یک کانتینر PostgreSQL نو به ازای هر `[Fact]` یا استفاده از InMemory"),
                rubric_item("رد غیرفعال‌سازی `[Authorize]` در تست و استفاده از `TestAuthHandler` قابل تنظیم برای شبیه‌سازی ۴۰۱/۴۰۳/BOLA", 45, "پیشنهاد گذاشتن `.AllowAnonymous()` روی تست‌ها تا راحت‌تر پاس شوند"),
                rubric_item("آگاهی از Assert زدن دقیق روی `ContentType = application/problem+json` در شکست‌ها", 20, ""),
            ],
        ),
    ],
    "RAJ23": [
        interview_challenge(
            "لاگ ساختاریافته (Structured Logging)، بستن نشت PII و همبسته‌سازی خطا با `TraceId`",
            "کد زیر در کنترلر ورود و ثبت تیکت برای لاگ‌گیری نوشته شده است! از دید استاندارد تولید و **OpenTelemetry** چند مشکل در آن می‌بینی و چگونه لاگ را به Trace کاربر متصل می‌کنی؟",
            "_logger.LogInformation($\"Login for {req.Email} failed with token {authHeader} and password {req.Password}\");",
            ["چرا نوشتن رشتهٔ Interpolated `$\"...\"` در لاگر به جای Message Template خطای عملکردی و تحلیلی دارد؟"],
            "این یک خط کد حداقل سه فاجعهٔ جدی دارد: ۱) **نشت شدید اطلاعات محرمانه و PII (حریم خصوصی و امنیت):** ثبت رمز عبور (`req.Password`) و هدر `Authorization` (توکن خام JWT) و ایمیل خام درون لاگ یعنی هر کس به داشبورد لاگ یا فایل‌های بکاپ دسترسی داشته باشد می‌تواند تمام حساب‌ها را تصاحب کند! ۲) **ضدالگوی String Interpolation (`$\"...\"`):** به جای استفاده از قالب ساختاری (`_logger.LogInformation(\"Login failed for tenant {TenantId}\", tenantId)`), رشته‌سازی معمولی باعث می‌شود همیشه روی Heap تخصیص برود (حتی وقتی سطح Log خاموش است!) و در سامانه‌هایی مثل Elasticsearch / Loki / OTel نتوان روی فیلد مجزا جست‌وجو کرد؛ بلکه به شکل متن تخت ذخیره می‌شود. ۳) در استاندارد **OpenTelemetry** و `.NET 10`, لاگر به‌صورت خودکار با `Activity.Current` همگام است و فیلدهای **`TraceId` و `SpanId`** را درون هر رکورد لاگ ساختاریافته تزریق می‌کند تا بلافاصله به پاسخ `ProblemDetails.Extensions[\"traceId\"]` وصل شود و قابل پیگیری بدون لو دادن هیچ رمز یا توکنی باشد!",
            [
                rubric_item("کشف نشت شدید امنیتی (`req.Password`, `authHeader` JWT و PII خام در لاگ‌ها)", 40, "نادیده گرفتن لاگ شدن توکن یا پسورد"),
                rubric_item("تشخیص ضرر `String Interpolation` (`$\"...\"`) و جایگزینی با Structured Message Templates (`\"{Field}\"`) + `[LoggerMessage]`", 35, "تایید استفاده از `$` چون خوانا و سریع است"),
                rubric_item("توضیح اتصال خودکار `TraceId`/`SpanId` میان Activity/OpenTelemetry، Structured Log و `traceId` خروجی کاربر", 25, ""),
            ],
        ),
    ],
    "RAJ24": [
        interview_challenge(
            "چالش N+1 در GraphQL، حفاظت Depth Limiting و انتخاب بین پروتکل‌ها در موبایل و B2B",
            "تیمی برای حل مشکل Over-fetching (گرفتن فیلدهای اضافی) روی پروژهٔ تیکتینگ سراغ GraphQL رفته ولی دو هفته بعد متوجه می‌شوند: ۱) کوئریِ یک کاربرِ کلاینت که ۵۰ تیکت همراه با نظرات و نویسندگانشان را خواسته **۱۵۰ کوئری SQL (`N+1`)** به دیتابیس زده؛ ۲) شخصی با کوئری تودرتوی ۵۰ سطحی (`ticket { author { tickets { author ... } } }`) CPU سرور را ۱۰۰٪ کرده؛ ۳) کش CDN هم کار نمی‌کند! راه‌حل دقیق هر سه در GraphQL چیست و چه زمانی REST همچنان برنده است؟",
            "// Malicious nested GraphQL query:\n{ tickets { comments { author { tickets { comments { author { id } } } } } } }",
            ["اگر یکپارچه‌سازی پرسرعت میان دو میکروسرویس داخلی (مثلاً تیکتینگ و موتور رتبه‌بندی AI) داشته باشیم چرا به جای REST و GraphQL سراغ gRPC می‌رویم؟"],
            "سه چالش واقعی GraphQL دقیقاً همین‌ها هستند: ۱) **مشکل `N+1` در Resolverها:** چون هر فیلد تو در تو به‌طور مستقل Resolve می‌شود، بدون تجمیع کلیدها برای ۵۰ تیکت، ۵۰ کوئری جدا برای `author` یا `comments` می‌زند! راه‌حل اجباری استفاده از الگوی **`DataLoader`** است که تمام شناسه‌های یک سطح را جمع‌آوری (`Batching`) و با یک کوئری `WHERE Id IN (...)` می‌خواند. ۲) **حملهٔ DoS با کوئری‌های چرخه‌ای عمیق:** حتماً باید **`Query Depth Limiting`** (مثلاً حداکثر عمق ۵) و **`Query Complexity / Cost Analysis`** فعال شود و گرنه هر کلاینتی می‌تواند کل گراف رابطه‌ای را تا قفل شدن سرور باز کند. ۳) **کش CDN:** چون غالب درخواست‌های GraphQL به‌صورت `POST /graphql` با بدنهٔ متفاوت ارسال می‌شوند، کش سادهٔ URI-محور HTTP و CDN در برابر REST (`GET` + `ETag` + `Cache-Control`) به‌شدت محدود است (مگر با **Persisted Queries** — یعنی ذخیرهٔ هش کوئری در سرور و فراخوانی آن با `GET`). بنابراین برای API عمومی با نیاز بالای کش و قرارداد ساده، **REST** برنده است؛ و برای ارتباطات پرسرعت داخلیِ سرویس-به-سرویس به خاطر **Protobuf باینری کوچک، تایپ سفت `.proto`، و Multiplexing/Streaming روی HTTP/2** انتخاب اول **gRPC** است.",
            [
                rubric_item("ارائه `DataLoader` (Batching کلیدها با `IN`) برای رفع N+1 و `Depth/Complexity Limiting` ضد حمله چرخه‌ای در GraphQL", 40, "ادعای اینکه GraphQL به‌طور خودکار در خودِ کتابخانه جلوی تمام N+1ها را می‌گیرد"),
                rubric_item("توضیح ضعف کش HTTP/CDN روی `POST /graphql` در برابر برتری ذاتی `GET` + `ETag` در REST (مگر با Persisted Queries)", 30, "ادعای اینکه درخواست‌های `POST /graphql` پیش‌فرض در تمام CDNها کش می‌شوند"),
                rubric_item("تشریح دقیق برتری‌های gRPC بین میکروسرویس‌های داخلی (Protobuf باینری، قرارداد سخت، HTTP/2 Streaming)", 30, ""),
            ],
        ),
    ],
}
