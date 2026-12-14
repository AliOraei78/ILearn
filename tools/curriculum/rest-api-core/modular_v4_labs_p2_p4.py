"""Modular v4 specs & PRIMM PracticalLabs orchestrator for rest-api-core P2..P4 (RAJ08..RAJ24)."""
from __future__ import annotations

import sys
from pathlib import Path

TOOLS_DIR = Path(__file__).resolve().parents[1]
REST_DIR = Path(__file__).resolve().parent
for p in (str(TOOLS_DIR), str(REST_DIR)):
    if p not in sys.path:
        sys.path.insert(0, p)

from modular_v4_common import apply_modular_v4_to_lesson
from primm_raj08_15 import LABS_RAJ08_15
from primm_raj16_24 import LABS_RAJ16_24

_ALL_LABS = {**LABS_RAJ08_15, **LABS_RAJ16_24}


SPECS: dict[str, dict] = {
    "RAJ08": {
        "briefing_minutes": 6,
        "interview_minutes": 20,
        "session_minutes": [14, 14],
        "core_question": "ترتیب Model Binding و `[AsParameters]` در ASP.NET Core چگونه است و چرا نگهداری `Scoped` داخل `Singleton` یا استفاده از `IHttpContextAccessor` بیرون از درخواست خطرناک است؟",
        "big_picture": "در سرویس‌های `ShopCore`، گرفتن غیرضروری `IHttpContextAccessor` داخل لایهٔ دامین باعث وابستگی پنهان به HTTP و `NullReferenceException` در جاب‌های پس‌زمینه می‌شود.",
        "labs": _ALL_LABS["RAJ08"],
        "rubric_links": {
            0: [(1, "RAJ08-LAB-02"), (1, "RAJ08-LAB-02"), (1, "RAJ08-LAB-02")],
            1: [(0, "RAJ08-LAB-01"), (0, "RAJ08-LAB-01"), (0, "RAJ08-LAB-01")],
            2: [(1, "RAJ08-LAB-02"), (1, "RAJ08-LAB-02"), (1, "RAJ08-LAB-02")],
        },
    },
    "RAJ09": {
        "briefing_minutes": 6,
        "interview_minutes": 20,
        "session_minutes": [14, 14],
        "core_question": "چرا `OFFSET/Skip` در میلیون‌ها سطر کند می‌شود و دچار `Data Drift` است، و چگونه با `Keyset Pagination`، ترفند `limit + 1` و Whitelist مرتب‌سازی این مشکل را حل کنیم؟",
        "big_picture": "در فهرست سفارش‌های `ShopCore`، صفحه‌بندی با `Skip(100_000)` صدهزار ردیف را می‌شمارد و دور می‌ریزد؛ Keyset با `(SortField, Id)` پایدار و ترفند `limit + 1` هم پرش صفحه و هم کوئری اضافهٔ `COUNT(*)` را حذف می‌کنند.",
        "labs": _ALL_LABS["RAJ09"],
        "rubric_links": {
            0: [(0, "RAJ09-LAB-02"), (1, "RAJ09-LAB-02"), (1, "RAJ09-LAB-01")],
            1: [(1, "RAJ09-LAB-01"), (1, "RAJ09-LAB-01"), (1, "RAJ09-LAB-01")],
            2: [(1, "RAJ09-LAB-02"), (0, "RAJ09-LAB-02"), (1, "RAJ09-LAB-02")],
        },
    },
    "RAJ10": {
        "briefing_minutes": 6,
        "interview_minutes": 20,
        "session_minutes": [14, 14],
        "core_question": "چگونه `ETag` و `If-Match` از `Lost Update` بدون قفل دیتابیس جلوگیری می‌کنند و `If-None-Match` چگونه ترافیک خواندن را با `304 Not Modified` کم می‌کند؟",
        "big_picture": "در ویرایش هم‌زمان یک سفارش بین دو اپراتور در `ShopCore`، نبود `If-Match` باعث بازنویسی خاموش تغییر نفر اول می‌شود (`412 Precondition Failed` مانع آن است)؛ در `GET` نیز `If-None-Match` پاسخ `304` بدون بدنه می‌دهد.",
        "labs": _ALL_LABS["RAJ10"],
        "rubric_links": {
            0: [(0, "RAJ10-LAB-02"), (0, "RAJ10-LAB-02"), (1, "RAJ10-LAB-01")],
            1: [(1, "RAJ10-LAB-01"), (0, "RAJ10-LAB-02"), (0, "RAJ10-LAB-02")],
            2: [(0, "RAJ10-LAB-02"), (0, "RAJ10-LAB-02"), (0, "RAJ10-LAB-02")],
        },
    },
    "RAJ11": {
        "briefing_minutes": 6,
        "interview_minutes": 20,
        "session_minutes": [13, 14, 13],
        "core_question": "چرا چک کردن `AnyAsync()` پیش از درج در برابر تداخل هم‌زمان کافی نیست، پروجکشن مستقیم چگونه `N+1` را می‌بندد و `RequestAborted` چه فرقی با خطای ۵۰۰ دارد؟",
        "big_picture": "در سرویس `ShopCore`، چک یکتایی ایمیل یا شمارهٔ فاکتور تنها با `AnyAsync` تحت هم‌زمانی دوتایی شکسته و با `UNIQUE INDEX` + تبدیل خطای `23505` به `409 Conflict` کامل می‌شود.",
        "labs": _ALL_LABS["RAJ11"],
        "rubric_links": {
            0: [(1, "RAJ11-LAB-02"), (0, "RAJ11-LAB-01"), (2, "RAJ11-LAB-03")],
            1: [(0, "RAJ11-LAB-01"), (0, "RAJ11-LAB-01"), (0, "RAJ11-LAB-01")],
            2: [(1, "RAJ11-LAB-02"), (1, "RAJ11-LAB-02"), (1, "RAJ11-LAB-02")],
        },
    },
    "RAJ12": {
        "briefing_minutes": 6,
        "interview_minutes": 18,
        "session_minutes": [13, 13],
        "core_question": "تفاوت تغییر Breaking و Non-Breaking چیست، چه تفاوتی میان URI Versioning با Header Versioning روی کش وجود دارد و OpenAPI/Scalar در Production چه محدودیتی دارد؟",
        "big_picture": "در انتشار نسخه‌های API `ShopCore`، پاک‌کردن یا تغییر نوع یک فیلد قرارداد تمام کلاینت‌های موبایل قدیمی را می‌اندازد؛ علاوه بر این باز گذاشتن رابط OpenAPI/Scalar بدون گارد روی اینترنت عمومی سطح حملهٔ سیستم را نشان می‌دهد.",
        "labs": _ALL_LABS["RAJ12"],
        "rubric_links": {
            0: [(0, "RAJ12-LAB-01"), (0, "RAJ12-LAB-01"), (1, "RAJ12-LAB-02")],
            1: [(1, "RAJ12-LAB-02"), (1, "RAJ12-LAB-02"), (1, "RAJ12-LAB-02")],
        },
    },
    "RAJ13": {
        "briefing_minutes": 6,
        "interview_minutes": 20,
        "session_minutes": [14, 14],
        "core_question": "چرا با `IFormFile` فایل ۴۰۰MB مشکل رم و OOM می‌سازد، جریان `202 Accepted` چگونه با Polling/SSE کار می‌کند و سه لایهٔ امنیت Webhook چیست؟",
        "big_picture": "در آپلود و پردازش گزارش‌های بزرگ و وب‌هوک‌های پرداخت `ShopCore`، بافر کردن کل فایل در RAM سرور را ساقط می‌کند و نداشتن امضای `FixedTimeEquals` و پنجرهٔ Timestamp راه را برای حملهٔ Timing و Replay باز می‌گذارد.",
        "labs": _ALL_LABS["RAJ13"],
        "rubric_links": {
            0: [(0, "RAJ13-LAB-01"), (1, "RAJ13-LAB-01"), (1, "RAJ13-LAB-02")],
            1: [(1, "RAJ13-LAB-01"), (1, "RAJ13-LAB-01"), (0, "RAJ13-LAB-01")],
        },
    },
    "RAJ14": {
        "briefing_minutes": 6,
        "interview_minutes": 20,
        "session_minutes": [13, 14, 13],
        "core_question": "چرا Payload توکن JWT فقط Base64Url است نه رمزنگاری‌شده، چرا پیش‌فرض ۵ دقیقه‌ای `ClockSkew` در آزمون خطا می‌سازد و چگونه JWT را پیش از انقضا باطل کنیم؟",
        "big_picture": "در احراز هویت `ShopCore`، اعتماد به `alg: none` یا باقی‌ماندن توکن فرد اخراج‌شده تا زمان انقضا فاجعه است؛ پیکربندی سخت‌گیرانهٔ `TokenValidationParameters` + بررسی `jti` در کش باطل‌کننده این حفره را می‌بندد.",
        "labs": _ALL_LABS["RAJ14"],
        "rubric_links": {
            0: [(0, "RAJ14-LAB-01"), (2, "RAJ14-LAB-02"), (1, "RAJ14-LAB-02")],
            1: [(1, "RAJ14-LAB-01"), (1, "RAJ14-LAB-01"), (1, "RAJ14-LAB-01")],
            2: [(2, "RAJ14-LAB-02"), (2, "RAJ14-LAB-02"), (2, "RAJ14-LAB-02")],
        },
    },
    "RAJ15": {
        "briefing_minutes": 6,
        "interview_minutes": 20,
        "session_minutes": [14, 14],
        "core_question": "چرا جریان `Implicit` منسوخ و `PKCE` جایگزین آن شد، کوکی Refresh Token چه پرچم‌هایی باید داشته باشد و `Refresh Token Rotation + Reuse Detection` چگونه سرقت توکن را خنثی می‌کند؟",
        "big_picture": "در ورود کاربران `ShopCore`، ذخیرهٔ توکن در `localStorage` هدف سادهٔ XSS است و ارسال بدون `Rotation` امکان استفادهٔ مخفی سارق را می‌دهد؛ کوکی `HttpOnly; SameSite=Strict` + Rotation خانوادگی این خطر را قطع می‌کند.",
        "labs": _ALL_LABS["RAJ15"],
        "rubric_links": {
            0: [(1, "RAJ15-LAB-01"), (1, "RAJ15-LAB-02"), (0, "RAJ15-LAB-01")],
            1: [(1, "RAJ15-LAB-02"), (1, "RAJ15-LAB-02"), (1, "RAJ15-LAB-02")],
            2: [(0, "RAJ15-LAB-01"), (1, "RAJ15-LAB-01"), (1, "RAJ15-LAB-01")],
        },
    },
    "RAJ16": {
        "briefing_minutes": 6,
        "interview_minutes": 22,
        "session_minutes": [14, 15, 14],
        "core_question": "چرا `[Authorize]` ساده جلوی حملهٔ `BOLA/IDOR` و `BFLA` را نمی‌گیرد، چگونه با `IAuthorizationService` و قید `TenantId` در EF امنیت را قفل کنیم و کجا به‌جای `403` از `404` استفاده کنیم؟",
        "big_picture": "حفرهٔ `OWASP API1 (BOLA/IDOR)` خطرناک‌ترین آسیب‌پذیری APIهای دنیاست: کاربر احراز هویت شده شمارهٔ سفارش `/api/orders/105` مشتری دیگر را می‌خواند و سیستم فقط چک کرده آیا توکن دارد یا نه!",
        "labs": _ALL_LABS["RAJ16"],
        "rubric_links": {
            0: [(1, "RAJ16-LAB-01"), (0, "RAJ16-LAB-02"), (2, "RAJ16-LAB-01")],
            1: [(1, "RAJ16-LAB-01"), (1, "RAJ16-LAB-01"), (2, "RAJ16-LAB-03")],
            2: [(0, "RAJ16-LAB-02"), (0, "RAJ16-LAB-02"), (0, "RAJ16-LAB-02")],
        },
    },
    "RAJ17": {
        "briefing_minutes": 6,
        "interview_minutes": 18,
        "session_minutes": [13, 13],
        "core_question": "چرا ترکیب `SetIsOriginAllowed(_ => true)` و `AllowCredentials()` حفرهٔ حیاتی است، چرا CORS جلوی `curl` را نمی‌گیرد و چرا CSRF در کوکی مهم است اما در هدر `Bearer` نه؟",
        "big_picture": "خطای پیکربندی CORS در `ShopCore` می‌تواند هر وب‌سایت مخربی را قادر سازد از طریق مرورگر کاربر با کوکی‌های نشست او درخواست ارسال کند؛ در عین حال دانستن مرز میان CORS (سیاست مرورگر) و CSRF ضروری است.",
        "labs": _ALL_LABS["RAJ17"],
        "rubric_links": {
            0: [(0, "RAJ17-LAB-01"), (1, "RAJ17-LAB-02"), (1, "RAJ17-LAB-02")],
            1: [(0, "RAJ17-LAB-01"), (0, "RAJ17-LAB-01"), (0, "RAJ17-LAB-01")],
        },
    },
    "RAJ18": {
        "briefing_minutes": 6,
        "interview_minutes": 20,
        "session_minutes": [13, 14],
        "core_question": "تفاوت پارتیشن نرخ‌گذاری پرکاربر با IP پشت Proxy چیست، الگوریتم `TokenBucket` چه برتری بر `FixedWindow` دارد و چرا `ValidateOnStart()` در تنظیمات امنیتی حیاتی است؟",
        "big_picture": "در محیط عملی `ShopCore`، محدودیت نرخ بر پایهٔ IP خام بدون `UseForwardedHeaders` تمام کاربرانِ پشت یک NAT را با هم مسدود می‌کند و نبود `ValidateOnStart` باعث می‌شود خطای نبودِ `SigningKey` تازه نصفه‌شب کشف شود.",
        "labs": _ALL_LABS["RAJ18"],
        "rubric_links": {
            0: [(0, "RAJ18-LAB-01"), (0, "RAJ18-LAB-01"), (1, "RAJ18-LAB-02")],
            1: [(0, "RAJ18-LAB-01"), (1, "RAJ18-LAB-02"), (0, "RAJ18-LAB-01")],
        },
    },
    "RAJ19": {
        "briefing_minutes": 6,
        "interview_minutes": 20,
        "session_minutes": [13, 14],
        "core_question": "تفاوت `Cache-Control: no-cache` با `no-store` و خطر نشت دادهٔ خصوصی با `public` چیست، و چرا `OutputCache` با تگ و ابطال (`EvictByTagAsync`) برتر از `ResponseCaching` است؟",
        "big_picture": "کَش کردن پاسخ پروفایل سفارش‌های یک مشتری با `public` روی CDN باعث دیدن فاکتور یک کاربر توسط کاربر دیگر می‌شود؛ استفاده از `private, no-store` برای اطلاعات محرمانه و `OutputCache` با تگ برای کاتالوگ فروشگاه حیاتی است.",
        "labs": _ALL_LABS["RAJ19"],
        "rubric_links": {
            0: [(0, "RAJ19-LAB-01"), (1, "RAJ19-LAB-02"), (1, "RAJ19-LAB-02")],
            1: [(0, "RAJ19-LAB-01"), (0, "RAJ19-LAB-01"), (0, "RAJ19-LAB-01")],
            2: [(1, "RAJ19-LAB-02"), (1, "RAJ19-LAB-02"), (1, "RAJ19-LAB-02")],
        },
    },
    "RAJ20": {
        "briefing_minutes": 6,
        "interview_minutes": 20,
        "session_minutes": [13, 14],
        "core_question": "چرا `IMemoryCache` در استقرار چندپادی (`Pod A/B`) ناهماهنگ می‌شود و چگونه الگوی دو-لایه (`HybridCache`: `L1 + L2`) همراه با Coalescing از `Cache Stampede` و تکرار کش منفی جلوگیری می‌کند؟",
        "big_picture": "وقتی قیمت کالا در پاد A آپدیت می‌شود، `IMemoryCache` در پاد B تا پایان TTL قیمت قدیمی نشان می‌دهد؛ `HybridCache` .NET 9/10 لایهٔ سریع L1 + مشترک L2 و جلوگیری هم‌زمان از Stampede را یکپارچه می‌کند.",
        "labs": _ALL_LABS["RAJ20"],
        "rubric_links": {
            0: [(0, "RAJ20-LAB-01"), (1, "RAJ20-LAB-02"), (0, "RAJ20-LAB-01")],
            1: [(0, "RAJ20-LAB-01"), (1, "RAJ20-LAB-02"), (1, "RAJ20-LAB-02")],
        },
    },
    "RAJ21": {
        "briefing_minutes": 6,
        "interview_minutes": 20,
        "session_minutes": [10, 14, 14],
        "core_question": "چرا `using new HttpClient()` دچار `Socket Exhaustion` و `static HttpClient` دچار `DNS Stale` می‌شود و چرا Retry روی `POST` بدون `Idempotency-Key` ممنوع (`DisableForUnsafeHttpMethods`) است؟",
        "big_picture": "در ارتباط `ShopCore` با سرویس درگاه پرداخت، اجرای دوبارهٔ خودکار روی `POST /pay` هنگام قطع تایم‌اوت یعنی دو بار برداشت از حساب مشتری؛ در مقابل `DisableForUnsafeHttpMethods` فقط درخواست‌های Safe (`GET`/`HEAD`) را Retry می‌زند.",
        "labs": _ALL_LABS["RAJ21"],
        "rubric_links": {
            0: [(0, "RAJ21-LAB-01"), (2, "RAJ21-LAB-02"), (1, "RAJ21-LAB-01")],
            1: [(1, "RAJ21-LAB-02"), (1, "RAJ21-LAB-02"), (1, "RAJ21-LAB-02")],
            2: [(1, "RAJ21-LAB-02"), (1, "RAJ21-LAB-02"), (1, "RAJ21-LAB-02")],
        },
    },
    "RAJ22": {
        "briefing_minutes": 6,
        "interview_minutes": 20,
        "session_minutes": [14, 14],
        "core_question": "چرا `EF Core InMemory` تست یکپارچگی را فریب می‌دهد (از دست رفتن `UNIQUE`/`SQL`/مهاجرت‌ها) و تفاوت `ConfigureTestServices` با `ConfigureServices` در `WebApplicationFactory` چیست؟",
        "big_picture": "در تست‌های یکپارچگی `ShopCore`، `InMemoryDatabase` نه `UNIQUE CONSTRAINT` را اعمال می‌کند و نه با `ExecuteSqlRaw` و قیدهای تراکنشِ PostgreSQL هم‌خوانی دارد؛ همچنین جایگزینی درگاه پرداخت باید داخل `ConfigureTestServices` (بعد از `Program.cs`) انجام شود.",
        "labs": _ALL_LABS["RAJ22"],
        "rubric_links": {
            0: [(1, "RAJ22-LAB-01"), (1, "RAJ22-LAB-02"), (0, "RAJ22-LAB-01")],
            1: [(1, "RAJ22-LAB-01"), (0, "RAJ22-LAB-02"), (1, "RAJ22-LAB-02")],
        },
    },
    "RAJ23": {
        "briefing_minutes": 6,
        "interview_minutes": 20,
        "session_minutes": [13, 14],
        "core_question": "تفاوت حیاتی `/health/live` با `/health/ready` در Kubernetes چیست، چه خطری در حذف `KnownProxies` در `UseForwardedHeaders` هست و `High Cardinality` در Metrics چیست؟",
        "big_picture": "در زیرساخت کانتینری `ShopCore`، وصل‌کردن دیتابیس به `/health/live` باعث ری‌استارت زنجیره‌ای کل پادها سر یک افت کوتاه PostgreSQL می‌شود؛ علاوه بر آن ثبت `OrderId` درون برچسب متریک Prometheus حافظه را منفجر می‌کند.",
        "labs": _ALL_LABS["RAJ23"],
        "rubric_links": {
            0: [(0, "RAJ23-LAB-01"), (0, "RAJ23-LAB-03"), (1, "RAJ23-LAB-02")],
            1: [(1, "RAJ23-LAB-02"), (1, "RAJ23-LAB-02"), (1, "RAJ23-LAB-02")],
        },
    },
    "RAJ24": {
        "briefing_minutes": 6,
        "interview_minutes": 20,
        "session_minutes": [14, 14],
        "core_question": "در معماری طراحی سیستم، مرز انتخاب میان REST، gRPC و GraphQL چیست، حملهٔ `BREACH` روی فشرده‌سازی چگونه خنثی می‌شود و چگونه Graceful Shutdown را تضمین کنیم؟",
        "big_picture": "برای لانچ نهایی `ShopCore` در Production، ترکیب صحیح پروتکل‌ها (REST برای Edge، gRPC برای سرویس‌های داخلی، Batching/Depth-Limit برای GraphQL)، امنیت فشرده‌سازی در برابر BREACH و توقف محترمانه در Graceful Shutdown نقشهٔ راه بلوغ بک‌اند است.",
        "labs": _ALL_LABS["RAJ24"],
        "rubric_links": {
            0: [(0, "RAJ24-LAB-02"), (0, "RAJ24-LAB-03"), (1, "RAJ24-LAB-01")],
            1: [(0, "RAJ24-LAB-03"), (0, "RAJ24-LAB-02"), (0, "RAJ24-LAB-02")],
        },
    },
}


def apply(by_id: dict[str, dict], assess_map: dict[str, list]) -> None:
    """Apply Modular v4 upgrade to rest-api-core P2..P4 (RAJ08..RAJ24)."""
    for lid, spec in SPECS.items():
        apply_modular_v4_to_lesson(by_id[lid], assess_map, spec)
