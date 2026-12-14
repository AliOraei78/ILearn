"""Modular v4 specs & PRIMM PracticalLabs orchestrator for rest-api-core P0..P1 (RAJ00..RAJ07)."""
from __future__ import annotations

import sys
from pathlib import Path

TOOLS_DIR = Path(__file__).resolve().parents[1]
REST_DIR = Path(__file__).resolve().parent
for p in (str(TOOLS_DIR), str(REST_DIR)):
    if p not in sys.path:
        sys.path.insert(0, p)

from modular_v4_common import apply_modular_v4_to_lesson
from primm_raj00_07 import LABS_RAJ00_07


SPECS: dict[str, dict] = {
    "RAJ00": {
        "briefing_minutes": 6,
        "interview_minutes": 18,
        "session_minutes": [12, 14, 12],
        "core_question": "پاکت خام HTTP چگونه بین کلاینت و Kestrel ردوبدل می‌شود، تفاوت `Results` و `TypedResults` در Minimal API چیست و نشانه‌های C# درون Endpointها چه نقشی دارند؟",
        "big_picture": "در اولین APIهای `ShopCore` روی .NET 10، شناخت دقیق Status Code، سربرگ‌های `Accept`/`Content-Type` و خروجی تایپ‌شدهٔ `TypedResults` زیربنای تمام مستندسازی OpenAPI و تست‌پذیری Endpoint است.",
        "labs": LABS_RAJ00_07["RAJ00"],
        "rubric_links": {
            0: [(0, "RAJ00-LAB-01"), (1, "RAJ00-LAB-01"), (0, "RAJ00-LAB-01")],
        },
    },
    "RAJ01": {
        "briefing_minutes": 6,
        "interview_minutes": 20,
        "session_minutes": [14, 14],
        "core_question": "معنای واقعی `Stateless` در REST چیست (فرق `Session State` با `Resource State`) و چگونه APIهای RPC-گونه را به URI منبع‌محور سطح ۲ Richardson تبدیل کنیم؟",
        "big_picture": "در طراحی Endpointهای `ShopCore`، نگه داشتن سبد یا وضعیت کاربر در حافظهٔ لوکال یک سرور قید `Stateless` را می‌شکند و نام‌گذاری فعلی مانند `/api/createOrder` قرارداد یکپارچهٔ REST را خراب می‌کند.",
        "labs": LABS_RAJ00_07["RAJ01"],
        "rubric_links": {
            0: [(0, "RAJ01-LAB-01"), (1, "RAJ01-LAB-02"), (1, "RAJ01-LAB-02")],
            1: [(1, "RAJ01-LAB-02"), (1, "RAJ01-LAB-02"), (1, "RAJ01-LAB-02")],
            2: [(0, "RAJ01-LAB-01"), (1, "RAJ01-LAB-02"), (0, "RAJ01-LAB-01")],
        },
    },
    "RAJ02": {
        "briefing_minutes": 6,
        "interview_minutes": 20,
        "session_minutes": [13, 14, 15],
        "core_question": "تفاوت عملی `PUT` و `PATCH` در بروزرسانی جزئی چیست و چگونه `Idempotency-Key` برای `POST /api/orders` زیر هجوم هم‌زمان خطای تکراری و سوءاستفادهٔ Payload می‌بندد؟",
        "big_picture": "درگاه سفارش و پرداخت `ShopCore` بدون `Idempotency-Key` در قطع اینترنت موبایل یک سفارش را دو بار ثبت می‌کند و استفادهٔ اشتباه از `PUT` برای ویرایش یک فیلد سایر ستون‌ها را صفر/خالی می‌کند.",
        "labs": LABS_RAJ00_07["RAJ02"],
        "rubric_links": {
            0: [(1, "RAJ02-LAB-01"), (2, "RAJ02-LAB-02"), (2, "RAJ02-LAB-02")],
            1: [(1, "RAJ02-LAB-01"), (1, "RAJ02-LAB-01"), (1, "RAJ02-LAB-01")],
            2: [(1, "RAJ02-LAB-01"), (0, "RAJ02-LAB-01"), (0, "RAJ02-LAB-01")],
        },
    },
    "RAJ03": {
        "briefing_minutes": 6,
        "interview_minutes": 18,
        "session_minutes": [13, 13],
        "core_question": "چرا برگرداندن `200 { ok: false }` به CDN، Retry و کلاینت‌ها آسیب می‌زند و تفاوت عملی `401`، `403`، `406`، `415` و `201` vs `202` چیست؟",
        "big_picture": "کد وضعیت HTTP قرارداد زبانی با پروکسی‌ها، Load Balancerها و مرورگر است؛ مخلوط کردن `401` و `403` کلاینت را در حلقهٔ رفرش توکن گیر می‌اندازد و `200` روی خطا گزارش شکست واقعی مانیتورینگ را کور می‌کند.",
        "labs": LABS_RAJ00_07["RAJ03"],
        "rubric_links": {
            0: [(0, "RAJ03-LAB-01"), (0, "RAJ03-LAB-01"), (0, "RAJ03-LAB-02")],
            1: [(0, "RAJ03-LAB-01"), (1, "RAJ03-LAB-03"), (0, "RAJ03-LAB-01")],
            2: [(0, "RAJ03-LAB-02"), (0, "RAJ03-LAB-02"), (0, "RAJ03-LAB-02")],
        },
    },
    "RAJ04": {
        "briefing_minutes": 6,
        "interview_minutes": 20,
        "session_minutes": [14, 14],
        "core_question": "چرا هرگز نباید Entity دیتابیس را مستقیماً در ورودی/خروجی Endpoint بگذاریم (`BOPLA` / Over-Posting) و تفاوت `[ApiController]` با Minimal API در Validation چیست؟",
        "big_picture": "حملهٔ `OWASP BOPLA` (تزریق فیلدهای حساسی مثل `TotalAmount` یا `IsAdmin` در JSON ورودی) وقتی رخ می‌دهد که مدل دیتابیس مستقیم Bind شود؛ همچنین در Minimal API برعکس کنترلرها اعتبارسنجی DataAnnotations خودکار اجرا نمی‌شود.",
        "labs": LABS_RAJ00_07["RAJ04"],
        "rubric_links": {
            0: [(0, "RAJ04-LAB-01"), (0, "RAJ04-LAB-01"), (1, "RAJ04-LAB-02")],
            1: [(0, "RAJ04-LAB-01"), (0, "RAJ04-LAB-01"), (1, "RAJ04-LAB-02")],
            2: [(1, "RAJ04-LAB-02"), (1, "RAJ04-LAB-02"), (0, "RAJ04-LAB-01")],
        },
    },
    "RAJ05": {
        "briefing_minutes": 6,
        "interview_minutes": 20,
        "session_minutes": [14, 11],
        "core_question": "زنجیرهٔ `IExceptionHandler` و `ProblemDetails` (RFC 9457) چگونه خطاها را یکپارچه و بدون لو دادن اطلاعات داخلی سرو می‌کنند و چرا `Response.HasStarted` حیاتی است؟",
        "big_picture": "در تولید `ShopCore` هیچ Stack Trace یا پیام داخلی PostgreSQL نباید به کلاینت برود؛ `IExceptionHandler` زنجیره‌ای خطاها را به JSON استاندارد `ProblemDetails` با `traceId` نگاشت می‌کند.",
        "labs": LABS_RAJ00_07["RAJ05"],
        "rubric_links": {
            0: [(0, "RAJ05-LAB-01"), (1, "RAJ05-LAB-02"), (1, "RAJ05-LAB-02")],
            1: [(0, "RAJ05-LAB-01"), (0, "RAJ05-LAB-01"), (0, "RAJ05-LAB-01")],
            2: [(0, "RAJ05-LAB-01"), (0, "RAJ05-LAB-01"), (0, "RAJ05-LAB-01")],
        },
    },
    "RAJ06": {
        "briefing_minutes": 6,
        "interview_minutes": 20,
        "session_minutes": [13, 14, 13],
        "core_question": "ترتیب طلایی `Middleware`ها در ASP.NET Core چیست (مثلاً چرا `UseCors` باید پیش از `UseAuthorization` باشد) و چه فرقی میان Middleware قراردادی (`Singleton` پنهان!) و `IMiddleware` است؟",
        "big_picture": "در پایپ‌لاین `ShopCore`، یک جابه‌جایی کوچک میان `UseCors` و `UseAuthorization` تمام درخواست‌های Preflight مرورگر را با `401` می‌اندازد و تزریق `DbContext` درون سازندهٔ Middleware قراردادی منجر به خطای مرگبار `Captive Dependency` می‌شود.",
        "labs": LABS_RAJ00_07["RAJ06"],
        "rubric_links": {
            0: [(1, "RAJ06-LAB-01"), (2, "RAJ06-LAB-02"), (1, "RAJ06-LAB-01")],
            1: [(0, "RAJ06-LAB-01"), (0, "RAJ06-LAB-01"), (2, "RAJ06-LAB-02")],
            2: [(1, "RAJ06-LAB-01"), (1, "RAJ06-LAB-01"), (1, "RAJ06-LAB-01")],
        },
    },
    "RAJ07": {
        "briefing_minutes": 6,
        "interview_minutes": 20,
        "session_minutes": [13, 14, 14],
        "core_question": "چرا `{id:guid}` روی خطای ورودی `404` می‌دهد نه `400`، مزیت `TypedResults` در Minimal API چیست و چرا `context.GetArgument<T>(0)` در `IEndpointFilter` شکننده است؟",
        "big_picture": "در طراحی مسیرها و فیلترهای `ShopCore`، محدودکنندهٔ مسیر خطا را به جای `400 ProblemDetails` به `404` می‌برد و اندیس ثابت `GetArgument(0)` با اضافه‌شدن یک `CancellationToken` جدید در پارامترهای Endpoint از کار می‌افتد.",
        "labs": LABS_RAJ00_07["RAJ07"],
        "rubric_links": {
            0: [(0, "RAJ07-LAB-01"), (2, "RAJ07-LAB-02"), (1, "RAJ07-LAB-01")],
            1: [(2, "RAJ07-LAB-02"), (2, "RAJ07-LAB-02"), (2, "RAJ07-LAB-02")],
            2: [(1, "RAJ07-LAB-01"), (1, "RAJ07-LAB-01"), (1, "RAJ07-LAB-01")],
        },
    },
}


def apply(by_id: dict[str, dict], assess_map: dict[str, list]) -> None:
    """Apply Modular v4 upgrade to rest-api-core P0..P1 (RAJ00..RAJ07)."""
    for lid, spec in SPECS.items():
        apply_modular_v4_to_lesson(by_id[lid], assess_map, spec)
