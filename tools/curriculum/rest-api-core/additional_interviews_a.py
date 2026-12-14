from core_builder import interview_challenge, rubric_item

ADDITIONAL_INTERVIEWS_A = {
    "RAJ01": [
        interview_challenge(
            "طراحی URIهای پیچیده: انتقال وضعیت تجاری و عمق سلسله‌مراتب",
            "برنامه‌نویسی برای زیرمنابع سیستم تیکتینگ نشانی `GET /api/organizations/5/projects/9/tickets/42/comments/18/reactions` و برای بستن تیکت نشانی `POST /api/closeTicket?id=42` ساخته است! دو اشکال ساختاری این طراحی چیست و جایگزین تمیز کدام است؟",
            "// Problematic routes:\nGET  /api/organizations/5/projects/9/tickets/42/comments/18/reactions\nPOST /api/closeTicket?id=42",
            ["چه زمانی به جای تغییر سادهٔ فیلد status با PATCH، از الگوی action sub-resource مانند `/tickets/42/close` استفاده می‌کنیم؟"],
            "اشکال اول **تودرتویی بیش از حد (Deep Nesting)** است: وقتی `comments/18` یا `tickets/42` شناسهٔ یکتای خود را دارند، نیازی نیست زنجیرهٔ ۵ سطحی سازمان و پروژه را همیشه حمل کنیم؛ حداکثر ۱ تا ۲ سطح تودرتو (`/api/comments/18/reactions` یا `/api/tickets/42/comments`) هم خواناتر است و هم کش‌پذیری و امنیت را ساده می‌کند. اشکال دوم **نام‌گذاری فعلی (RPC Style)** در `closeTicket` است. برای عملیات‌های تغییر وضعیتِ دارای عوارض جانبی تجاری (مانند بستن تیکت همراه ارسال ایمیل، لاگ ممیزی و بستن ویرایش)، الگوی تمیز سطح ۲ زیرمنبعِ فرمان یعنی **`POST /api/tickets/42/close`** (یا ساخت منبع رویداد `/api/tickets/42/resolutions`) به‌جای فعل RPC است؛ در حالی که صرفاً اصلاح یک فیلد ساده بدون منطق تجاری پیچیده می‌تواند با `PATCH /api/tickets/42` انجام شود.",
            [
                rubric_item("انتقاد از تودرتویی ۴–۵ سطحی و پیشنهاد مسیر تخت‌تر برای منابع دارای شناسهٔ یکتا (حداکثر ۱–۲ سطح)", 40, "تایید مسیرهای پنج-سطحی به‌عنوان اجباری در REST"),
                rubric_item("تبدیل نام‌گذاری RPC (`closeTicket`) به الگوی منبع‌محور `/api/tickets/42/close`", 35, "تغییر به `GET /api/tickets/42/close` برای تغییر وضعیت"),
                rubric_item("تبیین مرز انتخاب `POST /tickets/{id}/close` (منطق تجاری و Side Effects) در برابر `PATCH` ساده", 25, ""),
            ],
        ),
        interview_challenge(
            "تشخیص فرق Layered System و قید Cacheable در ۶ قید معماری REST",
            "چرا گفته می‌شود یک REST API خوب از نظر قید **Layered System** و **Stateless** باید مستقل از سرورِ فیزیکی کار کند و اگر فیلترهای جست‌وجوی تیکت درون URL به شکل `/api/tickets/status-open` گذاشته شوند به جای `?status=open` چه مشکلی پیش می‌آید؟",
            "// Bad URL filter path:\nGET /api/tickets/status-open/priority-high",
            ["در ۶ قید Roy Fielding چرا «Uniform Interface» قلب تپندهٔ REST نامیده می‌شود؟"],
            "**Layered System** یعنی کلاینت نباید بداند مستقیماً به Kestrel وصل است یا میان راه Nginx، Load Balancer یا API Gateway قرار دارد، و **Stateless** یعنی بدون حافظهٔ Session روی رم یک نود خاص، هر کانتینری می‌تواند پاسخ دهد. گذاشتن فیلترها درون Path به‌جای **Query String (`?status=open&priority=high`)** هم مسیرهای Routing را نامنظم و منفجر می‌کند و هم تعریف کشینگ استاندارد روی کلکسیون `/api/tickets` را برهم می‌زند؛ Path باید معرف **هویت منبع** باشد و Query String معرف **فیلتر، مرتب‌سازی و صفحه‌بندی**. در پاسخ به Uniform Interface نیز استفادهٔ هم‌زمان از شناسه‌های منبع (URI)، متدهای استاندارد HTTP (`GET/POST/PUT/DELETE`)، نمایش JSON/HTTP خودتوصیف‌گر و (در سطح ۳) لینک‌های کنترلی سبب می‌شود هر کلاینت و Proxy بدون اطلاع از کد داخلی سرور با سرویس تعامل کند.",
            [
                rubric_item("تشریح دقیق Layered System (Proxy/LB شفاف) و Statelessness برای مقیاس افقی", 35, "محدود کردن Stateless به نداشتن حافظهٔ ذخیره در دیتابیس"),
                rubric_item("تمایز روشن Path (هویت منبع) در برابر Query String (فیلتر و Sort)", 35, "قرار دادن پارامترهای جست‌وجوی ترکیبی درون بخش‌های Path"),
                rubric_item("توضیح چهار رکن Uniform Interface در معماری REST", 30, ""),
            ],
        ),
    ],
    "RAJ02": [
        interview_challenge(
            "تحلیل تفاوت JSON Patch (RFC 6902) در برابر JSON Merge Patch (RFC 7396) و مشکل `null`",
            "یک کلاینت می‌خواهد فقط `priority` تیکت را بدون دست زدن به فیلد `description` عوض کند، و در درخواست دیگری می‌خواهد دقیقاً `description` را به `null` پاک کند. اگر DTO ساده زیر را برای `PATCH` بنویسی چه باگی پیش می‌آید و بین RFC 6902 و RFC 7396 چه انتخابی داری؟",
            "public sealed record PatchTicketDto(string? Priority, string? Description);",
            ["در کدام موقعیت استفاده از JSON Patch (`application/json-patch+json`) نسبت به Merge Patch ارجحیت قطعی دارد؟"],
            "با DTO عادی `PatchTicketDto(string? Priority, string? Description)` اگر کاربر `{\"priority\":\"High\"}` بفرستد، مقدار `Description` در C# برابر `null` می‌شود و اگر `{\"priority\":\"High\", \"description\": null}` بفرستد هم دقیقاً `null` می‌شود! یعنی سرور هیچ‌وقت نمی‌فهمد کاربر خواست توضیحات پاک شود یا اصلاً دست نخورد! در **Merge Patch (RFC 7396)** این مشکل با بررسی صریح کلید (`JsonDocument.TryGetProperty` یا `Optional<T>`) حل می‌شود که `null` یعنی پاک کردن و نبود کلید یعنی بی‌تغییر ماندن. اما اگر نیاز به عملیات دقیق‌تر روی آرایه‌ها یا عملیات‌های چندگانهٔ شرطی (مثل `add`، `remove`، `move` یا `test` روی یک آرایهٔ برچسب بدون بازنویسی کل آرایه) داشته باشیم، **JSON Patch (RFC 6902)** با آرایهٔ عملیات `{ \"op\": \"replace\", \"path\": \"/priority\", ... }` انتخاب برتر است.",
            [
                rubric_item("تشخیص باگ ابهام `null` در DTO معمولی برای `PATCH` (عدم تمایز کلید ارسال‌نشده با مقدار صریح `null`)", 40, "ادعای اینکه در C# می‌توان با `string?` بدون wrapper یا `JsonElement` این دو حالت را تشخیص داد"),
                rubric_item("ارائهٔ راه‌حل `JsonDocument.TryGetProperty` / `Optional<T>` در Merge Patch (RFC 7396)", 35, "پیشنهاد استفاده از `PUT` به جای `PATCH` برای فیلدهای جزئی"),
                rubric_item("بیان برتری JSON Patch (RFC 6902) در دستکاری دقیق اعضای آرایه بدون جایگزینی کامل آن", 25, ""),
            ],
        ),
        interview_challenge(
            "چرایی غیرهم‌توان بودن برخی عملیات‌های `PATCH` و کاربرد `HEAD` / `OPTIONS`",
            "دو متد `HEAD` و `OPTIONS` از نظر Safe و Idempotent چه تفاوت و تشابهی دارند و آیا می‌توان ادعا کرد «`PATCH` همیشه Idempotent است»؟ مثال نقض بده.",
            "PATCH /api/tickets/42\nContent-Type: application/json-patch+json\n\n[{ \"op\": \"add\", \"path\": \"/tags/-\", \"value\": \"urgent\" }]",
            ["چرا در متد `HEAD` سرور نباید هرگز Body برگرداند اما سربرگ‌های `Content-Length` و `Last-Modified` را مثل `GET` می‌فرستد؟"],
            "هر دو متد **`HEAD` و `OPTIONS` هم Safe هستند و هم Idempotent**: وضعیت منبع را تغییر نمی‌دهند. `OPTIONS` متدهای مجاز و قوانین CORS Preflight را استعلام می‌گیرد و `HEAD` دقیقاً همان متادیتا و سربرگ‌های `GET` (از جمله `Content-Length` و `Last-Modified` — و در فصل‌های بعدی `ETag`) را **بدون انتقال Body** می‌فرستد تا کلاینت بفهمد حجم فایل چقدر است یا منبع تغییر کرده یا نه بدون دانلود مگابایت‌ها داده! اما دربارهٔ **`PATCH`:** برخلاف `PUT`، `PATCH` به طور ذاتی **هم‌توان نیست!** اگر یک عملیات RFC 6902 با `\"op\": \"add\"` و مسیر انتهای آرایه (`\"/tags/-\"`) بفرستد، ۳ بار تکرارش ۳ بار تگ تکراری ته لیست اضافه می‌کند (یا افزایش نسبی موجودی). `PATCH` تنها زمانی رفتار هم‌توان پیدا می‌کند که با مقدار مطلق (`\"op\": \"replace\"` یا ست کردن فیلد مشخص) طراحی شود.",
            [
                rubric_item("رد هم‌توان بودنِ ذاتی `PATCH` با ارائهٔ مثال افزودن به انتهای آرایه (`\"op\": \"add\"` روی `\"/tags/-\"`) یا افزایش نسبی", 40, "قرار دادن PATCH در همان دستهٔ قطعی Idempotency مانند PUT/DELETE"),
                rubric_item("تشریح دقیق Safe و Idempotent بودن `HEAD` و `OPTIONS` و کارکرد بدون بدنه در `HEAD`", 35, "نوشتن اینکه `HEAD` خودِ پاسخ JSON کوچک را می‌فرستد یا کش نمی‌شود"),
                rubric_item("بیان کاربرد `Last-Modified`/`Content-Length` در `HEAD` برای بررسی پیش از دانلود", 25, ""),
            ],
        ),
    ],
    "RAJ03": [
        interview_challenge(
            "انتخاب ظریف بین `400 Bad Request`، `422 Unprocessable Content` و `409 Conflict`",
            "در API تیکتینگ سه خطا رخ داده: ۱) JSON ارسال‌شده یک کاما جا انداخته و قابل پارس نیست؛ ۲) JSON صحیح است و فیلد `closeDate` از `openDate` کوچکتر است؛ ۳) کلاینت می‌خواهد تیکتی را ببندد که از قبل در وضعیت `Closed` قرار دارد. کدام کد وضعیت دقیق‌ترین انتخاب برای هر کدام است؟",
            "// Scenario 1: Malformed JSON body\n// Scenario 2: { \"openDate\": \"2026-06-10\", \"closeDate\": \"2026-06-01\" }\n// Scenario 3: Ticket is already Closed in DB",
            ["اگر یک API بدون تغییر فیلد `Accept` کلاینت (مثلاً `Accept: text/csv`) همچنان `application/json` برگرداند، کدام ویژگی پیش‌فرض ASP.NET Core فعال بوده و چطور خطای `406` را اجباری می‌کنیم؟"],
            "۱) برای JSON خراب و غیرقابل Deserialize حتماً **`400 Bad Request`** برمی‌گردد (خطای نحوی/ساختاری در خود درخواست). ۲) وقتی JSON سالم بایند شده اما از نظر منطقی-دامنه‌ای غیرممکن است (`closeDate < openDate`), دقیق‌ترین کد **`422 Unprocessable Content`** است (هرچند بسیاری APIها برای اعتبارسنجی مدل `400` یا `422` را در قالب یک ساختار خطای یکپارچهٔ JSON می‌دهند، تمایز معنایی ۴۰۰ نحوی و ۴۲۲ منطقی مهم است). ۳) وقتی وضعیت کنونی منبع در سرور مانع اجرای عملیات می‌شود (تیکت پیش‌تر بسته شده یا ایمیل تکراری)، کد دقیق **`409 Conflict`** است. در ASP.NET Core به‌طور پیش‌فرض وقتی Formatter متناسب با هدر `Accept` نباشد برای راحتی JSON برمی‌گرداند؛ با ست کردن `options.ReturnHttpNotAcceptable = true` در `AddControllers`، سرور در نبود فرمت خواسته شده کد **`406 Not Acceptable`** برمی‌گرداند.",
            [
                rubric_item("تمایز درست `400` (نحو JSON خراب) از `422` (سالم نحوی، خطای منطقی/اعتباری) و `409` (تعارض وضعیت فعلی منبع)", 45, "یکسان دانستن `409 Conflict` با خطای `404` یا برگرداندن `500`"),
                rubric_item("شناخت `ReturnHttpNotAcceptable = true` و تولید `406 Not Acceptable` به جای پیش‌فرض JSON", 35, "اشتباه گرفتن `406` (مرتبط با `Accept`) با `415` (مرتبط با `Content-Type`)"),
                rubric_item("اصرار به ساختار خطای یکپارچه (JSON منسجم با کد و پیام دقیق) در خطاهای ۴۰۰ و ۴۲۲", 20, ""),
            ],
        ),
        interview_challenge(
            "تلهٔ ریدایرکت‌های HTTP (`301`/`302` در برابر `307`/`308`) و تفاوت `404` با `410`",
            "کلاینت موبایل هنگام ارسال `POST /old-tickets` و دریافت `302 Redirect` از سرور می‌بیند درخواست دومی که به آدرس جدید رفته ناگهان تبدیل به **`GET`** شده و بدنهٔ JSON پاک گردیده! چرا این اتفاق افتاد و کدام کد ریدایرکت تضمینی متد `POST` و بدنه را حفظ می‌کند؟ همچنین تفاوت `404` و `410 Gone` را بگو.",
            "HTTP/1.1 302 Found\nLocation: /api/v2/tickets\n// Client unexpectedly follows with GET instead of POST!",
            ["آیا استفاده از کد `410 Gone` در صفحهٔ وضعیت حذف دائمی API می‌تواند چه کمکی به کلاینت‌ها و خزنده‌ها کند؟"],
            "در تاریخچهٔ مرورگرها و کلاینت‌های قدیمی HTTP، کدهای **`301 Moved Permanently` و `302 Found`** به کلاینت‌ها اجازه می‌دادند هنگام دنبال کردن `Location` متد `POST` را به `GET` تغییر دهند و Body را دور بریزند! به همین دلیل استاندارد HTTP کدهای **`307 Temporary Redirect`** و **`308 Permanent Redirect`** را معرفی کرد که **قید سخت حفظ متد (`POST`) و بدنهٔ اصلی** را دارند. دربارهٔ `404` و `410`: **`404 Not Found`** فقط می‌گوید اکنون یافت نشد (شاید بعداً اضافه شود یا به‌طور امنیتی مخفی شده)؛ اما **`410 Gone`** یعنی این منبع عمداً و برای **همیشه حذف یا بازنشسته** شده است و کلاینت‌ها/خزنده‌ها باید درخواست‌های مکرر و ارجاعات ذخیره شده به آن را به‌طور دائم پاک کنند.",
            [
                rubric_item("تشخیص تغییر ناخواستهٔ `POST` به `GET` در ریدایرکت `301/302` و انتخاب `307`/`308` برای حفظ متد و Body", 45, "گفتن اینکه `301` همیشه متد `POST` را دست‌نخورده حفظ می‌کند"),
                rubric_item("تفکیک دقیق `404 Not Found` (وضعیت موقت/نامعلوم) از `410 Gone` (حذف دائمی و قطعی منبع)", 35, "یکی دانستن ۴۱۰ با ۴۰۴ یا ۴۰۳"),
                rubric_item("بیان تاثیر `410` در پاک‌سازی کش/لینک‌ها توسط کلاینت و خزنده‌ها", 20, ""),
            ],
        ),
    ],
    "RAJ04": [
        interview_challenge(
            "مسئلهٔ Serialize شدن عدد Enum و Region/Timezone ناپایدار در JSON",
            "دوتا مشکل در خروجی JSON گزارش شده: ۱) فیلد `priority` با مقدار `1` برگشته که بعد از اضافه شدن یک سطح جدید وسط `enum Priority`، کل پنل ادمین برچسب‌های اشتباه نشان می‌دهد؛ ۲) فیلد تاریخ از `DateTime.Now` پر شده و ساعت را دو ساعت اشتباه در مرورگر کلاینت نشان می‌دهد! راه‌حل دقیق در `System.Text.Json` چیست؟",
            "public enum Priority { Low, Normal, High }\n// If Urgent is inserted at index 0, all existing integer enums shift!",
            ["وقتی کلاینتی یک مقدار ناموجود برای Enum مثلاً `\"SuperUrgent\"` می‌فرستد، Model Binding ASP.NET Core چه کدی برمی‌گرداند؟"],
            "۱) با افزودن **`JsonStringEnumConverter`** در گزینه‌های `System.Text.Json`، خروجی به جای عدد حساس به ترتیب (`0, 1, 2`) به نام متنی معنادار (`\"High\"`) تبدیل می‌شود تا اضافه شدن عضو جدید وسط Enum قرارداد را نشکند (برای سازگاری بعدی می‌توان نام فیلدهای جدید را هم واضح نگه داشت و نام‌ها را بدون نسخه عوض نکرد). ۲) هرگز `DateTime.Now` (بدون اطلاع از Offset یا وابسته به ساعت کانتینر) در API نفرست؛ همیشه از **`DateTimeOffset.UtcNow`** (که در استاندارد ISO-8601 با `Z` یا `+00:00` سریالایز می‌شود) استفاده کن تا مرورگر و موبایل بر اساس منطقهٔ زمانی خودِ کاربر نمایش دهند. هنگام فرستادن رشتهٔ نامعتبر Enum در ورودی، دی‌سریالایزر `JsonException` می‌دهد که لایهٔ مدل‌بایندینگ آن را به **`400 Bad Request` (`ValidationProblemDetails`)** تبدیل می‌کند.",
            [
                rubric_item("تجویز `JsonStringEnumConverter` برای تبدیل Enum به متن و شرح شکنندگی اعداد ترتیبی", 40, "پیشنهاد تغییر ندادن تنظیمات و نگه داشتن عدد خام به‌جای متن"),
                rubric_item("استفاده از `DateTimeOffset.UtcNow` با ISO-8601 به‌جای `DateTime.Now` وابسته به سرور", 35, "پیشنهاد فرستادن تاریخ به صورت رشتهٔ فارسی دستی بدون Offset در JSON"),
                rubric_item("شناخت تبدیل خطای پارس Enum نامعتبر به `400 Bad Request` در Model Binding", 25, ""),
            ],
        ),
        interview_challenge(
            "مرز DTO Validation و Domain Invariants: چرا `[Required]` کافی نیست؟",
            "کلاینت JSON معتبری با `{\"ticketId\": 5, \"newStatus\": \"Closed\"}` می‌فرستد. تمام صفت‌های `DataAnnotations` پاس می‌شوند، ولی تیکت نباید بسته شود چون هنوز هیچ یادداشت پاسخی (`ResolutionNote`) ثبت نشده است! چرا اینجا جای FluentValidation یا EF Attribute نیست و کجا باید این شرط را گذاشت؟",
            "public sealed record CloseTicketDto([property: Required] string NewStatus);",
            ["چرا در Minimal API اعتبارسنجی مدل بدون کنترلر مثل `[ApiController]` رفتار نمی‌کند و تفاوت `.NET 10 AddValidation()` با `FluentValidation` در اجرای قوانین پیچیده چیست؟"],
            "`DataAnnotations` و DTO Validation فقط مسوول **صحت ساختار ورودی (Input Shape)** هستند (مثلاً خالی نبودن متن یا طول مناسب)، و نباید با دسترسی به دیتابیس درهم شوند. قانون «بستن تیکت بدون ResolutionNote مجاز نیست» یک **Domain Invariant** وابسته به وضعیت کنونی خودِ موجودیت در دیتابیس است؛ بنابراین باید درون **متد دامنه (`ticket.Close(...)`) یا Application Service** پس از خواندن تیکت بررسی شود تا هم از HTTP API و هم از Message Bus یا Background Job همیشه رعایت شود (و در صورت نقض با `409`/`422` یا الگوی `Result` برگردد). در Minimal API سنتی برخلاف `[ApiController]`، صفت‌های مدل خودکار چک نمی‌شدند؛ در **`.NET 10`** می‌توان از `builder.Services.AddValidation()` برای اعتبارسنجی بومیِ ساختار DTO استفاده کرد، ولی اگر پروژه به قوانین پیچیده‌ترِ `FluentValidation` نیاز داشته باشد، باید صریحاً اعتبارسنجی را پیش از منطق اصلی صدا بزنیم (که در فصل ۷ نحوهٔ خودکارسازی سراسری آن را با فیلتر Endpoint می‌سازیم).",
            [
                rubric_item("تفکیک دقیق Input Shape Validation در مرز API از Domain Invariants وابسته به وضعیت موجودیت در دیتابیس", 40, "توصیه به تزریق `AppDbContext` درون Attribute `DataAnnotations`"),
                rubric_item("تبیین تفاوت `.NET 10 AddValidation()` برای شکل ورودی در Minimal API با نیاز به اجرای صریح `FluentValidation` (یا فیلتر فصل ۷)", 35, "تصور اینکه Minimal API به محض `AddFluentValidation` بدون پیکربندی اضافه مثل کنترلر عمل می‌کند"),
                rubric_item("حفظ قوانین دامنه داخل Domain Entity/Service برای محافظت در برابر کانال‌های غیر-HTTP", 25, ""),
            ],
        ),
    ],
    "RAJ05": [
        interview_challenge(
            "تبدیل خطاهای ۴۰۴ و ۴۰۵ بدون Exception به ساختار واحد RFC 9457",
            "سرویس ما `IExceptionHandler` را برای گرفتن استثناها تنظیم کرده، اما وقتی کلاینت درخواست به یک مسیر ناموجود (`404`) یا با متد اشتباه (`405 Method Not Allowed`) می‌زند، یک پاسخ خالی بدون JSON برمی‌گردد و مفسر `ProblemDetails` کلاینت خطا می‌دهد! چگونه پاسخ‌های غیر-Exception را هم یک‌دست `ProblemDetails` می‌کنی؟",
            "app.UseExceptionHandler();\n// Missing middleware causes 404/405 responses without body!",
            ["تفاوت بین خروجی `application/problem+json` در پاسخ‌های خطای یکسان‌سازی‌شده و استاندارد قبلی چیست؟"],
            "`UseExceptionHandler()` تنها زمانی اجرا می‌شود که در پایپ‌لاین **یک Exception پرتاب شده باشد**؛ اما وقتی Endpointی پیدا نمی‌شود (`404`) یا متد اشتباهی (`POST` روی مسیر فقط `GET` -> `405`) می‌رسد، هیچ Exception پرتاب نمی‌شود و پاسخ با بدنهٔ خالی می‌ماند! با افزودن **`app.UseStatusCodePages()`** پس از ثبت **`builder.Services.AddProblemDetails()`** در `Program.cs`، ASP.NET Core به‌طور خودکار پاسخ‌های خطای بدون بدنه (`400`..`599`) را نیز به ساختار استاندارد **RFC 9457** (نسخهٔ جدید و جایگزین RFC 7807) با **`Content-Type: application/problem+json`** (شامل `type`, `title`, `status` و `traceId` از `CustomizeProblemDetails` به‌جای فرمت‌های دلخواه قدیمی) تبدیل می‌کند تا کل API یک قرارداد واحد داشته باشد.",
            [
                rubric_item("تشخیص علت خالی ماندن ۴۰۴/۴۰۵ (عدم پرتاب Exception) و رفع آن با `app.UseStatusCodePages()` + `AddProblemDetails()`", 45, "نوشتن اینکه `UseExceptionHandler` خودش تمام ۴۰۴ها را به ProblemDetails تبدیل می‌کند"),
                rubric_item("شناخت فرمت دقیق `application/problem+json` و فیلدهای استاندارد RFC 9457 + Customize برای `traceId`", 35, "برگرداندن یک JSON دلخواه مثل `{ \"err\": \"not found\" }` به‌جای استاندارد ProblemDetails"),
                rubric_item("تشریح هم‌دستی لایه Endpoint و StatusCodePages در بازگرداندن پاسخ یکدست", 20, ""),
            ],
        ),
        interview_challenge(
            "چینش زنجیره چندین `IExceptionHandler` و مقایسه رفتار در Development vs Production",
            "دو Handler به نام `DomainConflictExceptionHandler` و `GlobalFallbackExceptionHandler` در پروژه ثبت شده است. ترتیب ثبت آن‌ها در DI چگونه باید باشد و اگر `ex.InnerException` حاوی پیام خطای دقیق PostgreSQL باشد، `Detail` در محیط Production چه شکلی باید باشد؟",
            "builder.Services.AddExceptionHandler<GlobalFallbackExceptionHandler>(); // Registered first!\nbuilder.Services.AddExceptionHandler<DomainConflictExceptionHandler>();",
            ["چرا در کد مثال بالا، `DomainConflictExceptionHandler` اصلاً شانس اجرا پیدا نمی‌کند؟"],
            "در `.NET 8/9/10` زنجیرهٔ `IExceptionHandler` دقیقاً به **ترتیب ثبت در DI Container** صدا زده می‌شود؛ اولین Handlerی که `true` برگرداند زنجیره را پایان می‌دهد! در کد بالا `GlobalFallbackExceptionHandler` اول ثبت شده پس تمام استثناها (حتی `DomainConflictException`) را می‌گیرد و ۵۰۰ می‌دهد و هرگز نوبت به دومی نمی‌رسد! پس **همیشه Handlerهای تخصصی‌تر (`DomainConflict`, `Validation`) را اول ثبت کن و `GlobalFallback` را در آخر بگذار** (و Handler تخصصی برای خطاهای غیرمربوط حتماً باید `false` برگرداند). در محیط **Production** و **Staging عمومی** هرگز `UseDeveloperExceptionPage()` را فعال نگذار و متن `ex.Message` یا `ex.InnerException.Message` خطای SQL را درون `Detail` نریز تا کد منبع، مسیرها، نام جداول و اسرار محیط فاش نشوند؛ پیام امن کلی همراه `traceId` بده و جزئیات واقعی را فقط سمت سرور لاگ کن.",
            [
                rubric_item("کشف خطای ترتیب ثبت Handlerها در DI (تخصصی اول، Fallback آخر) و برگشت `false` در موارد نامرتبط", 40, "ادعای اینکه ترتیب ثبت مهم نیست یا Handlerها برعکس اجرا می‌شوند"),
                rubric_item("بستن کامل نشت `ex.Message` / `InnerException` در Production همراه حفظ لاگ و `traceId`", 35, "نمایش مستقیم خطای PostgreSQL به کاربر برای کمک به رفع خطا"),
                rubric_item("برگرداندن `409 Conflict` از Handler تعارض دامنه به‌جای سقوط به ۵۰۰", 25, ""),
            ],
        ),
    ],
    "RAJ06": [
        interview_challenge(
            "کالبدشکافی Short-Circuiting در `app.Run`، `app.Use`، `app.Map` و `app.UseWhen`",
            "در `Program.cs` توسعه‌دهنده‌ای برای افزودن یک هدر لاگ، کد زیر را با `app.Run` بالای فایل نوشته است؛ بعد از آن هیچ‌کدام از کنترلرها و Endpointها اجرا نمی‌شوند! علت چیست و چه تفاوتی میان `app.Map` و `app.UseWhen` در شاخه‌بندی پایپ‌لاین وجود دارد؟",
            "app.Run(async ctx => {\n    ctx.Response.Headers[\"X-Api\"] = \"Ticketing\";\n});\napp.MapControllers();",
            ["چرا حتی اگر یک خط بعد از `await next(ctx)` در `app.Use` هدر `Response.Headers` اضافه کنیم ممکن است به استثنا بخوریم؟"],
            "`app.Run` یک **Terminal Middleware** است؛ هیچ پارامتر `next` دریافت نمی‌کند و پایپ‌لاین را همان‌جا **Short-Circuit** (متوقف) می‌کند! پس `MapControllers()` اصلاً اجرا نمی‌شود؛ باید از **`app.Use(async (ctx, next) => { ... await next(ctx); })`** استفاده کرد. تفاوت `app.Map` و `app.UseWhen`: **`app.Map` شاخهٔ جدا می‌سازد و دیگر به پایپ‌لاین اصلی برنمی‌گردد** (مثل یک بن‌بست انشعابی)، ولی **`app.UseWhen` بعد از اجرای شرطش دوباره به مسیر اصلی ادامه می‌دهد** تا به `MapControllers` برسد. و علت خطای افزودن هدر بعد از `await next(ctx)` این است که اگر Endpoint پاسخ JSON را نوشته باشد، **`Response.HasStarted` برابر `true`** است و هدرها پیش‌تر روی شبکه ارسال شده‌اند؛ راه‌حل استفاده از **`ctx.Response.OnStarting(...)`** *پیش از* `await next(ctx)` است.",
            [
                rubric_item("تشخیص Terminal بودن `app.Run` و نیاز به `app.Use` با فراخوانی `await next()`", 35, "ادعای اینکه `app.Run` خودش بعدی را صدا می‌زند"),
                rubric_item("تمایز روشن `app.Map` (شاخهٔ برگشت‌ناپذیر) و `app.UseWhen` (بازگشت به زنجیرهٔ اصلی)", 35, "یکی دانستن رفتار انشعاب در Map و UseWhen"),
                rubric_item("تشریح `Response.HasStarted == true` و اصلاح با `ctx.Response.OnStarting(...)`", 30, ""),
            ],
        ),
        interview_challenge(
            "تاثیر ترتیب `UseOutputCache`، `UseRateLimiter` و `UseForwardedHeaders` در `Program.cs`",
            "در پروژه‌ای ترتیب این سه خط به صورت `UseOutputCache -> UseRateLimiter -> UseAuthentication -> UseForwardedHeaders` نوشته شده است. سه باگی که دقیقاً از این چینش اشتباه در Production رخ می‌دهد را نام ببر و ترتیب صحیح را بنویس.",
            "app.UseOutputCache();\napp.UseRateLimiter();\napp.UseAuthentication();\napp.UseForwardedHeaders();\napp.MapControllers();",
            ["اگر در یک پروژهٔ داخلی قرار نباشد `RateLimiter` بر پایهٔ `UserId` پارتیشن‌بندی شود (فقط محدودیت عمومی IP دارد)، آیا باز هم `UseRateLimiter` باید *بعد* از `UseAuthentication` باشد؟"],
            "سه باگ واقعی این چینش: ۱) **`UseForwardedHeaders` در پایین قرار گرفته**؛ پس `UseRateLimiter` IP لوپ‌بک Proxy (`127.0.0.1`) را به عنوان IP همهٔ کاربران می‌بیند و کل ترافیک سایت با هم بلاک می‌شوند و Auth نیز طرح `https` را نمی‌بیند! ۲) **`UseOutputCache` پیش از `UseAuthentication` است** (و اگر Cors بود پیش از Cors)؛ ممکن است پاسخ کش شده بدون اجرای CORS یا با نادیده گرفتن احراز هویت/کوکی برگردد. ۳) **`UseRateLimiter` پیش از `UseAuthentication` است**؛ اگر پارتیشن بر اساس `UserId` باشد `HttpContext.User` هنوز خالی است! ترتیب درست: `ExceptionHandler` -> **`UseForwardedHeaders`** -> `HttpsRedirection` -> `UseRouting` -> `UseCors` -> `UseAuthentication` -> `UseAuthorization` -> **`UseRateLimiter`** (اگر کاربرمحور است؛ اگر صرفاً برای حملهٔ پیش از Parse توکن روی IP است قبل از `UseAuthentication` پس از `ForwardedHeaders` می‌تواند بنشیند!) -> **`UseOutputCache`** -> `MapControllers`.",
            [
                rubric_item("تشخیص جابه‌جایی `UseForwardedHeaders` (شکست IP و Scheme در Middlewareهای قبلی)", 35, "بی‌توجهی به جایگاه ForwardedHeaders در راس"),
                rubric_item("تحلیل دقیق جایگاه `UseRateLimiter` نسبت به `UseAuthentication` (IP-based پیش از Auth برای حفاظت CPU vs User-based پس از Auth)", 35, "اعلام تنها یک جایگاه مطلق بدون بررسی نوع کلید پارتیشن"),
                rubric_item("نقد قرارگیری `UseOutputCache` پیش از Auth و نوشتن ترتیب کامل مرجع پایپ‌لاین", 30, ""),
            ],
        ),
    ],
    "RAJ07": [
        interview_challenge(
            "مقایسه دقیق پنج فیلتر MVC (`Authorization/Resource/Action/Exception/Result`) و ترتیب اجرا",
            "هنگام ورود یک درخواست به یک Controller در ASP.NET Core، پنج نوع فیلتر چه زمانی نسبت به Model Binding و اجرای متد Action وارد عمل می‌شوند و چه فرقی میان `ResourceFilter` و `ActionFilter` برای یک کشِ سبک هست؟",
            "// 1. Authorization Filter -> 2. Resource Filter -> Model Binding -> 3. Action Filter -> Execution -> Result Filter",
            ["اگر `ResourceFilter` در حالت Cache Hit درخواست را با `ctx.Result = ...` متوقف کند، چه مرحلهٔ سنگینی در مصرف CPU کاملاً دور زده می‌شود؟"],
            "در پایپ‌لاین MVC ترتیب اجرا دقیقاً این است: ابتدا **Authorization Filters** (بررسی هویت و مجوز پیش از هر کاری)؛ سپس **Resource Filters** (دور کلِ باقی مسیر شامل Model Binding می‌نشیند)؛ بعد **Model Binding & Validation**؛ سپس **Action Filters** (قبل و بعد از خود متد اکشن، زمانی که پارامترهای C# و `ActionArguments` آماده شده‌اند)؛ در صورت خطا **Exception Filters**؛ و در پایان **Result Filters** (قبل و بعد از اجرای `IActionResult` مانند تغییر هدر پیش از سریالایز). برتری `ResourceFilter` برای کشینگ این است که پیش از **Model Binding** اجرا می‌شود؛ پس با Cache Hit حتی هزینهٔ Deserialize کردن مدل و فرمت کردن ورودی‌ها هم پرداخت نمی‌شود (برخلاف `ActionFilter` که بعد از Model Binding می‌آید)!",
            [
                rubric_item("چینش صحیح ترتیب ۵ فیلتر MVC در ارتباط با Model Binding", 40, "قرار دادن Action Filter قبل از Authorization یا پیش از Model Binding"),
                rubric_item("تشخیص برتری ResourceFilter بر ActionFilter برای Short-Circuit کردن Model Binding", 35, "ادعای اینکه ResourceFilter و ActionFilter در یک لحظهٔ دقیق اجرا می‌شوند"),
                rubric_item("تطبیق نحوهٔ استفاده از Result Filter در برابر `IEndpointFilter` در Minimal API", 25, ""),
            ],
        ),
        interview_challenge(
            "مقایسه عمیق Minimal API + `MapGroup` در برابر `ControllerBase` در پروژه‌های بزرگ",
            "در تیمی بین انتخاب `Minimal API` و کنترلرهای `ControllerBase` اختلاف نظر هست: طرفداران کنترلر می‌گویند با ۱۲۰ Endpoint فایل `Program.cs` غیرقابل نگهداری می‌شود، و طرفداران Minimal API روی سرعت و `TypedResults` تاکید دارند. چگونه با `MapGroup` و سازمان‌دهی Endpointها هر دو را حل می‌کنی و چه محدودیتی را هم یادآوری می‌کنی؟",
            "var ticketsGroup = app.MapGroup(\"/api/v1/tickets\")\n    .RequireAuthorization()\n    .AddEndpointFilter<ValidationFilter>();",
            ["تفاوت `TypedResults.Ok(dto)` با `Results.Ok(dto)` هنگام نوشتن Unit Test بدون `WebApplicationFactory` چیست؟"],
            "هیچ الزامی به نوشتن ۱۲۰ Endpoint داخل `Program.cs` نیست! با **`IEndpointRouteBuilder` Extension Methods (یا الگوی Vertical Slice / Carter)**، هر ماژول (`TicketEndpoints.MapTicketRoutes(this IEndpointRouteBuilder app)`) با **`app.MapGroup(\"/api/v1/tickets\")`** در فایل جداگانه قرار می‌گیرد و فیلترهای مشترک مثل `.RequireAuthorization()`, `.WithTags(...)` و `AddEndpointFilter` یکجا روی گروه اعمال می‌شوند. از نظر کارایی، Minimal API لایهٔ Action Discovery و فیلترهای سنگین MVC را ندارد، تخصیص حافظه‌اش کمتر است و با **Native AOT** سازگارتر است. البته اگر پروژه متکی به `OData`، Model Binderهای خیلی پیچیدهٔ کلاسیک MVC یا قراردادهای پویای `ApplicationModel` باشد، `ControllerBase` راحت‌تر است (و ترکیب هر دو در یک پروژه هم مجاز است). در تست واحد هم `TypedResults.Ok(dto)` نوع ملموس **`Ok<TicketDto>`** برمی‌گرداند پس بدون شبیه‌ساز HTTP می‌توانی مستقیماً در xUnit بنویسی `Assert.IsType<Ok<TicketDto>>(result.Result)` (برخلاف `Results.Ok` که فقط `IResult` مبهم برمی‌گرداند).",
            [
                rubric_item("سازمان‌دهی Minimal APIهای بزرگ با `MapGroup` + Extension Methods به‌جای ریختن همه در `Program.cs`", 35, "ادعای اینکه Minimal API فقط برای پروژه‌های تک‌فایلی کوچک با کمتر از ۱۰ مسیر مناسب است"),
                rubric_item("تحلیل فنی مزایای Minimal API (تخصیص کمتر، Native AOT) در برابر نیازهای MVC (`ControllerBase`)", 35, ""),
                rubric_item("تشریح دقیق تست‌پذیری تایپ‌ایستای `TypedResults` (`Ok<T>`) در برابر `Results` (`IResult`)", 30, "نگه داشتن نوع بازگشتی مبهم `IResult` بدون متادیتا و تست سخت‌تر"),
            ],
        ),
    ],
    "RAJ08": [
        interview_challenge(
            "چرایی شکست تست یا خطای Binding وقتی پارامترهای Query و Route زیاد می‌شوند (`[AsParameters]`)",
            "اکشنی برای جست‌وجوی پیشرفته تیکت ۷ پارامتر ورودی (`status`, `priority`, `fromDate`, `toDate`, `pageSize`, `db`, `ct`) دارد و توسعه‌دهنده سعی کرده همه را در یک کلاس با `[FromBody]` روی `GET /api/tickets` بگیرد! چه اشکالی دارد و چگونه در Minimal API و Controller تمیز اصلاحش می‌کنی؟",
            "// Anti-pattern: GET /api/tickets?status=Open&priority=High&fromDate=2026-01-01&toDate=2026-06-01&pageSize=20\n[HttpGet(\"tickets\")] public Task<IActionResult> Search([FromBody] SearchFilterDto filter) ...",
            ["چرا فرستادن بدنه (`Body`) در متد `GET` توسط برخی Proxyها، CDNها و کلاینت‌های HTTP مردود یا حذف می‌شود؟"],
            "طبق استاندارد HTTP و بسیاری از Proxyها/CDNها/کلاینت‌های جاوااسکریپت (`fetch` مرورگر حتی اجازهٔ داشتن `body` در متد `GET` را نمی‌دهد و استثنا می‌اندازد!)، متد `GET` نباید `[FromBody]` داشته باشد. در **`ControllerBase`** برای جمع کردن پارامترهای جست‌وجو یک مدل ساده با صفت **`[FromQuery]`** می‌گذاریم (`Search([FromQuery] TicketQuery q, CancellationToken ct)`). در **Minimal API** هم اگر بخواهیم Route، Query، Header و سرویس‌های DI (`AppDbContext` و `CancellationToken`) را یک‌جا در یک رکورد یا کلاس جمع کنیم بی‌آنکه متد دراز شود، از صفت مدرن **`[AsParameters]`** استفاده می‌کنیم که هم مدل را مرتب نگه می‌دارد و هم برای هر فیلد `[FromQuery]`/`[FromRoute]`/`[FromHeader]` را دقیق اعمال می‌کند.",
            [
                rubric_item("رد دریافت `[FromBody]` در متد `GET` (ممنوعیت در مرورگر `fetch` و حذف در Proxy/CDN کش‌ها)", 40, "توصیه به فرستادن JSON Body در درخواست‌های `GET`"),
                rubric_item("انتخاب `[FromQuery]` برای کلاس فیلتر در کنترلر و `[AsParameters]` در Minimal API برای ترکیب تمیز پارامترها", 40, "پراکنده کردن ده پارامتر شلخته یا نوشتن مدل‌بایند دستی غیرضروری به‌جای `[AsParameters]`"),
                rubric_item("عدم مخلوط کردن سرویس DI درون فیلدهای `[FromBody]`", 20, ""),
            ],
        ),
        interview_challenge(
            "مقایسه `IServiceScopeFactory` با `IDbContextFactory<AppDbContext>` در سرویس‌های `Singleton`",
            "در سرویس پس‌زمینه (`HostedService`) برای پردازش صف تیکت، هم می‌توانیم از `IServiceScopeFactory` استفاده کنیم و هم از `IDbContextFactory<AppDbContext>`. تفاوت عملی این دو در چیست و اگر سرویس‌های دامنهٔ ما خودشان `Scoped` باشند کدام یک راحت‌تر است؟",
            "// Singleton background service:\npublic sealed class TicketEscalationJob(IServiceScopeFactory scopeFactory) : BackgroundService { ... }",
            ["آیا می‌توان یک `BackgroundService` را مستقیم با `AddScoped` ثبت کرد؟ چرا؟"],
            "`BackgroundService` (`IHostedService`) ذاتاً یک **Singleton** است که در طول عمر اپلیکیشن روی Startup ساخته و شروع به کار می‌کند؛ پس نمی‌توان آن را با `AddScoped` ثبت کرد (حتی در ASP.NET Core مجاز نیست و در زمان Build با خطا یا Captive Dependency روبه‌رو می‌شود). برای دسترسی به سرویس‌های اسکوپ‌شده داخلش دو انتخاب داریم: ۱) **`IServiceScopeFactory`** یک `IServiceScope` کامل می‌سازد (`using var scope = ...CreateScope()`)؛ اگر درون هر دورِ حلقه نیاز داری سرویس‌های دامنه (مثل `ITicketNotificationService`, `UserManager` و `AppDbContext`) که خودشان وابستگی مشترک روی یک Scope دارند با هم ساخته و پایان کار یکجا `Dispose` شوند، **`IServiceScopeFactory`** انتخاب عالی است. ۲) **`IDbContextFactory<AppDbContext>`** بسیار سبک و عالی است وقتی فقط می‌خواهی به شکل ایزوله و سریع در یک متد (یا حتی به صورت موازی در چند تسکِ مجزا!) نمونه‌های جدید `DbContext` بگیری بدون درگیر کردن کل کانتینر DI.",
            [
                rubric_item("تشریح چرایی Singleton بودن ذاتی `BackgroundService` و عدم امکان ثبت `Scoped` برای آن", 30, "توصیه به نوشتن `services.AddScoped<MyWorker>()` و پاس دادن به HostedService"),
                rubric_item("مقایسه دقیق `IServiceScopeFactory` (ساخت کل درخت سرویس‌های اسکوپ‌شده + Dispose یکجا) با `IDbContextFactory` (ساخت ایزولهٔ صرفاً DbContext)", 45, "یکی دانستن `IServiceScopeFactory` با تزریق مستقیم `AppDbContext` درون سازنده Singleton"),
                rubric_item("الزام بستن Scope با `using` در پایان هر چرخه کار پس‌زمینه برای جلوگیری از نشت حافظه و کانکشن DB", 25, ""),
            ],
        ),
    ],
    "RAJ09": [
        interview_challenge(
            "پاکسازی باگ `Sort` دلخواه و حملهٔ `SQL Injection` / کرش در EF Core",
            "در API تیکتینگ کاربر می‌فرستد `?sort=-createdAt` یا نام دلخواه فیلد؛ برنامه‌نویسی برای حلش پکیج یا متد رفلکشن مستقیم نوشته تا بر اساس رشتهٔ `sortBy` روی جدول `OrderBy` بزند و هیچ محدودیتی هم روی `pageSize` نگذاشته است! چه خطراتی وجود دارد و راه درست کدام است؟",
            "// Risky dynamic sorting:\nvar sorted = db.Tickets.OrderByDynamic(query.SortBy).Take(query.PageSize);",
            ["اگر برای یک فیلد مرتب‌سازیِ Whitelist‌شده ایندکس مناسب در دیتابیس نباشد، روی ۵ میلیون تیکت چه رخ می‌دهد؟"],
            "دو آسیب‌پذیری جدی وجود دارد: ۱) **Dynamic Injection / Denial of Service:** قبول هر رشتهٔ خام `sortBy` می‌تواند در SQL خام به **SQL Injection** منجر شود، یا در Dynamic LINQ به هکر اجازه بدهد با فرستادن فیلدهای دارای ارتباط (`OrderBy(t => t.Owner.PasswordHash)`) یا فیلدهای بدون ایندکس، کل جدول ۵ میلیونی را وارد عملیات سنگین `Filesort` یا خطای زمان اجرا کند (یا با فرستادن `pageSize=5000000` رم سرور را پر کند!). ۲) **نبود Tie-Breaker:** اگر `sortBy = \"priority\"` چندین ردیف برابر داشته باشد، ترتیب ردیف‌ها بین صفحات نامطمئن و درهم می‌شود! راه‌حل: ۱) محدود کردن اجباری `Math.Clamp(pageSize, 1, 100)`؛ ۲) **Whitelist صریح** با `switch` یا Dictionary از نام‌های مجاز به Expressionهای دارای **ایندکس دیتابیس**؛ ۳) حتماً اضافه کردن `.ThenByDescending(t => t.Id)` در انتهای `OrderBy` تا مرتب‌سازی کاملاً قطعی (Deterministic) شود.",
            [
                rubric_item("کشف خطرات رشته‌های خام `sortBy` (SQLi، Sort روی ستون محرمانه/بی‌ایندکس -> Filesort سنگین) و بی‌سقف بودن `pageSize`", 40, "تایید پاس دادن مستقیم نام ستون به Dynamic LINQ برای تمام پراپرتی‌های Entity"),
                rubric_item("ارائهٔ الگوی Whitelist با `switch` + محدودسازی `Math.Clamp(pageSize, 1, 100)`", 35, "رها کردن `pageSize` نامحدود و اجازه گرفتن هر عددی از کلاینت"),
                rubric_item("الزام افزودن ستون یکتا (`ThenBy(t => t.Id)`) و ایندکس دیتابیس روی ستون‌های قابل Sort", 25, ""),
            ],
        ),
        interview_challenge(
            "چالش طراحی Cursor Opaque و مشکل «پرش به صفحه ۵۰» در Keyset Pagination",
            "مدیر محصول می‌گوید: «چرا لینک Next در Keyset Pagination به شکل `?cursor=eyJjIjoiMjAyNi0...` مرموز است و اگر مشتری بخواهد مستقیم صفحهٔ ۵۰ را باز کند چه می‌کنیم؟» چگونه تفاوت Opaque Cursor و محدودیت پرش به صفحهٔ میانی را در طراحی سیستم دفاع می‌کنی؟",
            "// Response envelope:\n{ \"items\": [...], \"nextCursor\": \"eyJ0IjoiMjAyNi0wNS0xMCIsImlkIjoxMDR9\", \"hasMore\": true }",
            ["اگر یک درخواست Cursor حاوی Base64 دستکاری‌شده و خراب ارسال شود، API چه کد وضعیتی باید برگرداند؟"],
            "**Opaque Cursor (نشانگر مبهم‌شده با Base64Url)** یعنی کلاینت به جای ساختن دستی `?afterCreated=...&afterId=...` که باعث گره‌خوردن کلاینت به اسم ستون‌های جدول می‌شود، یک رشتهٔ کدگذاری‌شدهٔ بی‌تفسیر را عیناً به سرور برمی‌گرداند؛ این به ما آزادی می‌دهد فردا بدون شکستن اپ موبایل معیار Cursor (یا حتی امضای HMAC آن در برابر دستکاری) را تغییر دهیم. دربارهٔ **پرش به صفحهٔ ۵۰**: این نقطهٔ ضعف ذاتی Keyset Pagination است (چون مکان ردیف ۵۰ بدون اسکن ایندکس معلوم نیست). در پلتفرم‌های مدرن به‌جای پرش شماره‌ای روی جداول ۵ میلیونی، **فیلتر قوی‌تر (جست‌وجوی تاریخ، برچسب، کارشناس و وضعیت)** و اسکرول پیوسته/صفحهٔ بعدی-قبلی قرار می‌دهیم؛ تنها در بخش‌های کوچکِ تحت کنترل (مثل صفحهٔ تنظیمات با چند صد ردیف) Offset قابل قبول است. اگر کلاینت `cursor` خراب یا دستکاری‌شده فرستاد باید خطای صریح **`400 Bad Request` (`ProblemDetails`)** برگردانیم نه خطای `500 FormatException`!",
            [
                rubric_item("تبیین دلیل Opaque کردن Cursor (محرمانگی ساختار جدول و انعطاف تغییر داخلی بدون شکستن کلاینت)", 35, "قرار دادن نام واقعی ستون‌های SQL داخل URL واضح به عنوان بهترین کار"),
                rubric_item("تحلیل صادقانه Trade-off بین Keyset و نیاز پرش تصادفی به صفحه N (جایگزینی با جست‌وجو/فیلتر قوی)", 35, "ادعای اینکه Keyset به همان راحتی Offset می‌تواند مستقیم بدون کوئری اضافه به صفحه ۱۰۰۰ بپرد"),
                rubric_item("مدیریت خطای دی‌کد Cursor خراب با `400 Bad Request` (نه سقوط `500`)", 30, ""),
            ],
        ),
    ],
    "RAJ10": [
        interview_challenge(
            "مقایسهٔ Weak ETag (`W/\"...\"`) با Strong ETag در `If-Match` و `If-None-Match`",
            "در کد تولید ETag، سروری مقدار `W/\"v7\"` تولید کرده است. وقتی کلاینت با `If-None-Match: W/\"v7\"` یک `GET` می‌فرستد کد `304` می‌گیرد و کار می‌کند، ولی در `PUT` با `If-Match: W/\"v7\"` طبق استاندارد RFC 9110 شکست می‌خورد (`412`)! علت تفاوت `Strong` و `Weak` ETag در HTTP چیست؟",
            "// Weak ETag fails Strong Comparison in If-Match:\nGET  -> ETag: W/\"v7\" + If-None-Match -> 304 OK (Weak match allowed)\nPUT  -> If-Match: W/\"v7\" -> MUST reject with 412 (Strong comparison required!)",
            ["اگر یک پراکسی یا کلاینت فراموش کند هنگام `PATCH` پرحجم هدر `If-Match` را بفرستد، کدام کد وضعیت به او یادآوری می‌کند که این Endpoint بدون شرط نسخه کار نمی‌کند؟"],
            "در مشخصات HTTP (RFC 9110)، **Strong ETag (`\"v7\"`)** تضمین می‌کند منبع *بایت‌به‌بایت* یکسان است (مناسب ویرایش و ادامهٔ دانلود بازه‌ای `Range`)؛ اما **Weak ETag (`W/\"v7\"`)** فقط هم‌ارزی معنایی دارد (مثلاً JSON با فاصله‌گذاری متفاوت یا کامپریشن Gzip متفاوت). استاندارد HTTP دو الگوریتم مقایسه دارد: برای **`If-None-Match` (`GET`)** مقایسهٔ Weak مجاز است و `304` می‌دهد؛ اما برای **`If-Match` (`PUT`/`PATCH`/`DELETE`)** همیشه مقایسهٔ **Strong** اجباری است تا از تداخل بایتی هم جلوگیری شود و Weak ETag اصلاً برابر حساب نمی‌شود! پس برای کنترل هم‌زمانی Optimistic همیشه باید **Strong ETag** تولید کنی. اگر کلاینتی اصلاً هدر `If-Match` را نفرستد و سیاست API اجبار به کنترل هم‌زمانی داشته باشد، کد استاندارد **`428 Precondition Required`** برگردانده می‌شود.",
            [
                rubric_item("توضیح تفاوت بایت‌به‌بایت Strong ETag در برابر هم‌ارزی معنایی Weak ETag (`W/`)", 40, "یکی دانستن Weak و Strong ETag در تمام متدهای HTTP"),
                rubric_item("تطبیق مقایسه Weak در `If-None-Match` (`GET`) با الزام مقایسه Strong در `If-Match` (`PUT/PATCH`)", 35, ""),
                rubric_item("دانستن کد `428 Precondition Required` برای زمانی که هدر `If-Match` اصلاً فرستاده نشده است", 25, "ارسال کد `404` یا `500` هنگام نبود `If-Match`"),
            ],
        ),
        interview_challenge(
            "چالش ذخیره کردن بدون ارسال ETag با `ConcurrencyToken` در EF Core",
            "در پروژهٔ تیکتینگ یک کارشناس با فرانت‌اند قدیمی، فرم تیکت را ۵ دقیقه باز نگه داشته، ولی یک اکشن `PATCH` بدون گرفتن هیچ هدر `If-Match` و فقط با خواندن آخرین رکورد از DB (`FindAsync`) قبل از آپدیت کار می‌کند! چرا هنوز هم باگ **Lost Update** اتفاق می‌افتد؟",
            "// Still vulnerable to Lost Update!\nvar ticket = await db.Tickets.FindAsync(id);\nticket.Title = dto.Title;\nawait db.SaveChangesAsync();",
            ["چرا حتی اگر هنگام باز شدن فرم، `Version` را در بدنهٔ JSON فرم بیاوریم و داخل SQL چک کنیم باز هم از دید REST استاندارد بهتر است همان را درون `ETag`/`If-Match` بگذاریم؟"],
            "چون تغییرِ کارشناس اول در ۵ دقیقهٔ گذشته رخ داده است! وقتی `PATCH` بدون بررسی نسخه‌ای که کارشناس دوم در صفحه دیده بود، مجدداً `FindAsync(id)` می‌زند، آخرین نسخهٔ دیتابیس را می‌خواند و بی‌پرسش تغییر کارشناس اول را بازنویسی و نابود می‌کند (**Classic Web Lost Update**)! تنها راه بستن کامل این حفره این است که کلاینت حتماً نسخهٔ خوانده‌شده را (در قالب HTTP استاندارد **`ETag` -> `If-Match`**) برگرداند تا `DbContext` آن را روی `OriginalValue` ستون `[Timestamp]` / `IsConcurrencyToken()` بگذارد و فقط در صورت تطابق نسخه آپدیت کند. قرارداد دادن نسخه در هدرهای استاندارد `ETag`/`If-Match` باعث می‌شود کلاینت‌ها، Gatewayها و Proxyهای HTTP نیز بدون اختراع فیلد سفارشی درون هر DTO به صورت خودکار آن را درک و با `304`/`412` مدیریت کنند و DTOهای دامنه تمیز بمانند.",
            [
                rubric_item("تشریح اینکه `FindAsync` دوباره پیش از ذخیره، تغییر کاربر قبلی را نمی‌بیند و دوباره Lost Update می‌سازد", 45, "ادعای اینکه چون در زمان ذخیره `FindAsync` زدیم دیگر تداخل رخ نمی‌دهد"),
                rubric_item("تاکید بر حمل نسخهٔ خوانده‌شده از کلاینت تا سرور و اتصال به `OriginalValue` + `IsConcurrencyToken`", 35, "رها کردن هدر `If-Match` و به‌روزرسانی مستقیم فیلدها بدون بررسی نسخهٔ مبدا"),
                rubric_item("برتری حمل نسخه با هدر استاندارد `ETag`/`If-Match` بر آلوده کردن تمام DTOها با فیلد سفارشی", 20, ""),
            ],
        ),
    ],
    "RAJ11": [
        interview_challenge(
            "خطر تبدیل زودهنگام `IQueryable` به `IEnumerable` و سربار `Include` غیرضروری",
            "کد زیر در ریپازیتوری پروژهٔ تیکتینگ نوشته شده و تمام اطلاعات یک شرکت با ۳۰۰ هزار تیکت را می‌خواند؛ اما فقط برای گرفتن ۲۰ تیکت اول بهینه به نظر می‌رسید! دقیقاً چه خطی باعث فاجعهٔ مصرف ۴ گیگابایت رم در سرور شده است؟",
            "public async Task<List<Ticket>> GetOpenAsync()\n{\n    IEnumerable<Ticket> q = await _db.Tickets.ToListAsync();\n    return q.Where(t => t.Status == \"Open\").Take(20).ToList();\n}",
            ["تفاوت `AsNoTrackingWithIdentityResolution()` با `AsNoTracking()` معمولی در کوئری‌های دارای `.Include(...)` چندگانه چیست؟"],
            "فاجعه در سطر سوم است: فراخوانی **`await _db.Tickets.ToListAsync()`** پیش از `.Where()` و `.Take(20)` کل جدول ۳۰۰ هزار تیکتی را بدون هیچ فیلتر `WHERE` یا `LIMIT` از دیتابیس می‌کشد (Materialize می‌کند) و داخل رم می‌آورد؛ سپس `.Where` و `.Take` روی **`IEnumerable` در حافظهٔ C#** اجرا می‌شوند (علاوه بر آن ردیاب ChangeTracker نیز نسخهٔ اسنپ‌شات تمام ۳۰۰ هزار شیء را نگه می‌دارد!). همیشه باید فیلتر، مرتب‌سازی و `Take` روی **`IQueryable`** بسته شوند و ترجیحاً مستقیم با `.Select(...)` به DTO بروند. دربارهٔ پیگیری: `AsNoTracking()` در حالت‌های پیچیده با چند Include اگر یک والد مشترک تکراری باشد چند نمونه شیء مختلف در رم می‌سازد؛ **`AsNoTrackingWithIdentityResolution()`** ضمن خاموش ماندن ردیاب تغییرات (بدون نیاز به SaveChanges)، از ساختن نمونه‌های تکراریِ یکسان جلوگیری و حافظه را بهینه‌تر نگه می‌دارد.",
            [
                rubric_item("کشف فاجعهٔ `ToListAsync()` قبل از `Where` و `Take` (کشیدن کل جدول به حافظه و اجرای فیلتر در RAM)", 45, "فقط گفتن اینکه باید `AsNoTracking()` اضافه کنیم تا `ToListAsync()` کل جدول خوب شود!"),
                rubric_item("نگهداری زنجیرهٔ `IQueryable` تا آخرین مرحله و Projection مستقیم با `.Select(...)`", 30, "کشیدن کل جدول با `.Include(...)` کامل به‌جای `.Select(...)` به DTO"),
                rubric_item("شناخت کاربرد `AsNoTrackingWithIdentityResolution()` در مقایسه با `AsNoTracking()` عادی", 25, ""),
            ],
        ),
        interview_challenge(
            "مدیریت قفل‌های دیتابیس و مرز تراکنش در تماس با سرویس‌های بیرونی",
            "در متد ساخت تیکت بحرانی، برنامه‌نویس کل متد (از درج تیکت تا صدا زدن `_httpClient.PostAsJsonAsync` به سرویس Slack برای ارسال اعلان که گاهی ۵ ثانیه طول می‌کشد!) را داخل یک `using var tx = await db.Database.BeginTransactionAsync(ct);` گذاشته است! چرا زیر بار واقعی، Pool کانکشن‌های PostgreSQL خالی می‌شود؟",
            "await using var tx = await db.Database.BeginTransactionAsync(ct);\ndb.Tickets.Add(ticket); await db.SaveChangesAsync(ct);\nawait _slackClient.NotifyAsync(ticket, ct); // Can hang 5-10 seconds!\nawait tx.CommitAsync(ct);",
            ["الگوی Outbox چطور هم سازگاری دیتابیس را حفظ می‌کند و هم قفل تراکنش را برای تماس شبکه باز نمی‌گذارد؟"],
            "نگه داشتن یک **تراکنش دیتابیس (`Transaction`) در طول تماس شبکه (`HTTP Call`)** یکی از مخرب‌ترین آنتی‌پترن‌های عملکردی است! در آن ۵ تا ۱۰ ثانیه که سرور منتظر پاسخ Slack است، هم یک **Connection واقعی از Pool اشغال مانده** (اگر ۱۰۰ درخواست هم‌زمان برسد کل Pool صدتایی تمام شده و سایت با خطای Connection Pool Timeout پایین می‌آید!) و هم **قفل ردیف/جدول در دیتابیس** باعث معطلی بقیهٔ درخواست‌ها می‌شود؛ علاوه بر آن اگر Slack موفق شود ولی `CommitAsync` شکست بخورد، اعلان رفته اما تیکت ثبت نشده! راه‌حل صحیح بستن فوری تراکنش دیتابیس فقط برای داده‌های محلی، و برای کار مطمئنِ بیرونی پیاده‌سازی **Transactional Outbox Pattern**: یعنی پیام رویداد را در **همان تراکنش کوتاه محلی** درون جدول `OutboxMessages` درج و فوری Commit کن تا Worker پس‌زمینه خارج از تراکنش DB آن را مطمئن بفرستد.",
            [
                rubric_item("تشریح علت تخلیه Connection Pool و ماندن قفل‌های DB به خاطر انتظار HTTP درون Transaction", 45, "توجیه اینکه تا وقتی Commit نکرده‌ایم اشکالی ندارد با شبکه تماس بگیریم"),
                rubric_item("ارائه الگوی `Transactional Outbox` (ثبت هم‌زمان داده و پیام رویداد در یک تراکنش کوتاه محلی و ارسال توسط Worker)", 35, "تماس مستقیم با HTTP سرویس بیرونی و رها کردن قفل در صورت خطا"),
                rubric_item("کوتاه نگه داشتن حداکثری عمر هر تراکنش دیتابیس", 20, ""),
            ],
        ),
    ],
    "RAJ12": [
        interview_challenge(
            "تشخیص تفاوت `Swashbuckle` با `Microsoft.AspNetCore.OpenApi` + انتخاب مکان صحیح نگهداری فایل‌های قرارداد",
            "توسعه‌دهنده‌ای که از `.NET 6` آمده در پروژهٔ `.NET 10` دنبال `builder.Services.AddSwaggerGen()` می‌گردد و می‌پرسد چرا در قالب‌های جدید نیست و آیا باید کل Swagger را در Production برای کلاینت‌ها باز بگذاریم؟",
            "// .NET 9/10 built-in approach:\nbuilder.Services.AddOpenApi();\n// UI via Scalar or gated Swagger UI",
            ["چگونه در تست یا CI مطمئن شویم تغییر یک DTO ناخواسته قرارداد OpenAPI نسخه `v1` را نشکسته است؟"],
            "از `.NET 9` مایکروسافت به خاطر مسائل نگهداری و ناسازگاری‌های Native AOT، پکیج شخص ثالث `Swashbuckle` را از قالب‌های رسمی خارج و کتابخانهٔ بومی و یکپارچهٔ **`Microsoft.AspNetCore.OpenApi`** را ارائه کرده است (همراه تولید Build-time و هماهنگی مستقیم با `TypedResults`). برای رابط کاربری تعاملی در کنار `/openapi/v1.json` می‌توان از **`Scalar.AspNetCore`** (`MapScalarApiReference`) استفاده کرد. در **Production** برای APIهای خصوصی داخلی نباید UI و نقشهٔ Endpointها برای کل اینترنت باز باشد (کاهش سطح شناسایی حمله / Reconnaissance) — فقط در Development یا پشت VPN/Auth ادمین مجاز است. برای تست رگرسیون قرارداد در CI هم می‌توان فایل `openapi.json` تولیدشده توسط `Microsoft.AspNetCore.OpenApi` یا Build-time generation را در گیت نگهداری یا در تست `WebApplicationFactory` مقایسه/Snapshot گرفت تا هیچ Breaking Changeای مخفی نماند.",
            [
                rubric_item("توضیح جایگزینی Swashbuckle با `Microsoft.AspNetCore.OpenApi` و `Scalar` در .NET 9/10 و هم‌خوانی با `TypedResults`", 40, "ادعای اینکه OpenAPI جدید اصلاً از Minimal API پشتیبانی نمی‌کند یا Swashbuckle هنوز ابزار بومی مایکروسافت است"),
                rubric_item("محدودسازی نمایش UI/Spec مستندات API خصوصی در Production به Dev یا پشت Auth/شبکه داخلی", 35, "باز گذاشتن آزاد `/scalar` و `/openapi/v1.json` برای عموم در سرورهای محرمانه"),
                rubric_item("پیشنهاد تست قرارداد یا مقایسهٔ اسکیمای OpenAPI در CI برای شکار Breaking Change", 25, ""),
            ],
        ),
    ],
}
