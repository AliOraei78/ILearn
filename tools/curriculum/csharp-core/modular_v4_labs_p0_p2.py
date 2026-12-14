"""Modular v4 specs & PRIMM PracticalLabs orchestrator for csharp-core P0..P2 (CSJ00..CSJ12)."""
from __future__ import annotations

import sys
from pathlib import Path

TOOLS_DIR = Path(__file__).resolve().parents[1]
CSHARP_DIR = Path(__file__).resolve().parent
for p in (str(TOOLS_DIR), str(CSHARP_DIR)):
    if p not in sys.path:
        sys.path.insert(0, p)

from modular_v4_common import apply_modular_v4_to_lesson
from primm_csj00_05 import LABS_CSJ00_05
from primm_csj06_12 import LABS_CSJ06_12

_ALL_LABS = {**LABS_CSJ00_05, **LABS_CSJ06_12}

SPECS: dict[str, dict] = {
    "CSJ00": {
        "briefing_minutes": 6,
        "interview_minutes": 18,
        "session_minutes": [12, 12, 12, 12],
        "core_question": "کد C# از لحظهٔ نوشتن تا اجرا روی .NET 10 چه مراحلی طی می‌کند و چگونه با نوع دقیق مالی، جست‌وجوی سریع و کلاس ایمن از خطای زمان اجرا جلوگیری کنیم؟",
        "big_picture": "در هستهٔ `ShopCore`، تمام عملیات قیمت‌گذاری، کنترل `null` و شمارش سفارش‌ها بر پایهٔ چند اصل ساده بنا شده‌اند: `decimal` برای پول دقیق، حلقه و `TryGetValue` برای جست‌وجوی ایمن بدون کرش، و ساختن کلاس‌های ساده و منظم.",
        "labs": _ALL_LABS["CSJ00"],
        "rubric_links": {
            0: [(2, "CSJ00-LAB-02"), (2, "CSJ00-LAB-02"), (2, "CSJ00-LAB-02")],
        },
    },
    "CSJ01": {
        "briefing_minutes": 6,
        "interview_minutes": 20,
        "session_minutes": [14, 15],
        "core_question": "تفاوت واقعی `Value Type` و `Reference Type` در معنای کپی چیست و چرا `struct` می‌تواند روی `Heap` بنشیند یا در مسیر اینترفیسی دچار `Boxing` پنهان شود؟",
        "big_picture": "انتخاب نادرست بین `struct` و `class` یا ارسال `struct` به متدهای اینترفیسی غیراختصاصی در حلقهٔ ثبت سفارش `ShopCore` باعث تخصیص پنهان `Boxing` و کپی‌های دفاعی سنگین می‌شود.",
        "labs": _ALL_LABS["CSJ01"],
        "rubric_links": {
            0: [(0, "CSJ01-LAB-01"), (1, "CSJ01-LAB-02"), (1, "CSJ01-LAB-02"), (0, "CSJ01-LAB-01")],
            1: [(0, "CSJ01-LAB-01"), (1, "CSJ01-LAB-02"), (0, "CSJ01-LAB-01")],
            2: [(0, "CSJ01-LAB-01"), (0, "CSJ01-LAB-01"), (0, "CSJ01-LAB-01")],
        },
    },
    "CSJ02": {
        "briefing_minutes": 6,
        "interview_minutes": 20,
        "session_minutes": [14, 14],
        "core_question": "تفاوت واقعی `class`، `record class` و `record struct` در مقایسه و حافظه چیست و چرا جهش فیلد کلید درون `Dictionary` داده را گم می‌کند؟",
        "big_picture": "در طراحی مدل‌های `ShopCore`، `Entity`ها با هویت (`Id`) `class` می‌مانند اما DTOها و Value Objectها `record` می‌شوند تا تساوی ساختاری درست داشته باشند؛ کلیدهای هش‌شده نیز هرگز نباید تغییر کنند.",
        "labs": _ALL_LABS["CSJ02"],
        "rubric_links": {
            0: [(1, "CSJ02-LAB-02"), (1, "CSJ02-LAB-02"), (1, "CSJ02-LAB-02"), (0, "CSJ02-LAB-01")],
            1: [(0, "CSJ02-LAB-01"), (1, "CSJ02-LAB-02"), (0, "CSJ02-LAB-01")],
            2: [(0, "CSJ02-LAB-01"), (0, "CSJ02-LAB-01"), (0, "CSJ02-LAB-01")],
        },
    },
    "CSJ03": {
        "briefing_minutes": 6,
        "interview_minutes": 20,
        "session_minutes": [14, 14],
        "core_question": "چرا اتصال رشته با `+=` در حلقه حافظهٔ LOH می‌سازد، `ToLower()` در فرهنگ `tr-TR` چه باگی دارد و چرا عملگر `!` (NRT) ضمانت زمان اجرا نیست؟",
        "big_picture": "در تولید گزارش‌های متنی، پارس کدهای کوپن و خواندن ورودی‌های API فروشگاه `ShopCore`، تخصیص بی‌رویهٔ رشته و اعتماد کاذب به NRT عامل قطعی فشار GC و خطای `NullReferenceException` است.",
        "labs": _ALL_LABS["CSJ03"],
        "rubric_links": {
            0: [(0, "CSJ03-LAB-01"), (0, "CSJ03-LAB-01"), (1, "CSJ03-LAB-02"), (1, "CSJ03-LAB-03")],
            1: [(0, "CSJ03-LAB-01"), (0, "CSJ03-LAB-01"), (1, "CSJ03-LAB-03")],
            2: [(1, "CSJ03-LAB-02"), (0, "CSJ03-LAB-01"), (0, "CSJ03-LAB-01")],
        },
    },
    "CSJ04": {
        "briefing_minutes": 6,
        "interview_minutes": 20,
        "session_minutes": [14, 15],
        "core_question": "چرا `double` برای مبلغ مالی و `DateTime.Now` برای زمان جهانی/DST خطاساز است و چگونه با `decimal` و `TimeProvider` رفتار قطعی بسازیم؟",
        "big_picture": "درگاه مالی و سررسید اشتراک `ShopCore` نباید به ساعت سیستم‌عامل یا فرهنگ لوکال سرور وابسته باشد؛ `decimal` با `InvariantCulture` و زمان UTC به کمک `TimeProvider` این قطعیت را تضمین می‌کنند.",
        "labs": _ALL_LABS["CSJ04"],
        "rubric_links": {
            0: [(0, "CSJ04-LAB-01"), (1, "CSJ04-LAB-03"), (1, "CSJ04-LAB-03")],
            1: [(1, "CSJ04-LAB-04"), (1, "CSJ04-LAB-04"), (1, "CSJ04-LAB-04")],
        },
    },
    "CSJ05": {
        "briefing_minutes": 6,
        "interview_minutes": 20,
        "session_minutes": [14, 15],
        "core_question": "تفاوت `const` با `static readonly` در کامپایل میان‌پروژه‌ای چیست و چرا فیلد `readonly List<T>` جلوی تغییر محتوای لیست را نمی‌گیرد؟",
        "big_picture": "در تنظیمات مالیات و ارزهای مجاز `ShopCore`، `readonly` فقط مرجع فیلد را قفل می‌کند نه محتوای لیست را؛ هم‌زمان `required` + `init` و قراردادهای `static readonly` مانع دادهٔ ناقص و ناهماهنگی نسخه می‌شوند.",
        "labs": _ALL_LABS["CSJ05"],
        "rubric_links": {
            0: [(0, "CSJ05-LAB-03"), (1, "CSJ05-LAB-04"), (1, "CSJ05-LAB-01")],
            1: [(0, "CSJ05-LAB-02"), (0, "CSJ05-LAB-02"), (1, "CSJ05-LAB-04")],
        },
    },
    "CSJ06": {
        "briefing_minutes": 6,
        "interview_minutes": 20,
        "session_minutes": [12, 13, 12],
        "core_question": "تفاوت چندریختی واقعی (`virtual/override`) با مخفی‌سازی (`new`) چیست، چرا نباید متد مجازی را در Constructor صدا زد و `sealed` چه کمکی به JIT می‌کند؟",
        "big_picture": "در موتور قوانین تخفیف و کسر موجودی `ShopCore`، وراثت ناامن با `new` یا `CA2214` (فراخوانی متد `virtual` پیش از مقداردهی فرزند) باعث باگ‌های خاموش می‌شود؛ انتخاب اول `Composition` و `sealed` برای کلاس‌های برگ است.",
        "labs": _ALL_LABS["CSJ06"],
        "rubric_links": {
            0: [(1, "CSJ06-LAB-02"), (1, "CSJ06-LAB-02"), (1, "CSJ06-LAB-01"), (1, "CSJ06-LAB-01")],
            1: [(2, "CSJ06-LAB-02"), (2, "CSJ06-LAB-02"), (2, "CSJ06-LAB-02")],
            2: [(1, "CSJ06-LAB-02"), (1, "CSJ06-LAB-02"), (1, "CSJ06-LAB-01")],
        },
    },
    "CSJ07": {
        "briefing_minutes": 6,
        "interview_minutes": 22,
        "session_minutes": [14, 13, 14],
        "core_question": "چگونه با `SOLID` واقعی (`ISP`، `OCP` با `Keyed Services`)، پرهیز از `IGenericRepository` و رفع `Captive Dependency` معماری تمیز در `.NET 10` بسازیم؟",
        "big_picture": "در سرویس پرداخت و گزارش‌گیری `ShopCore`، یک اینترفیس بزرگ و تزریق `Scoped` داخل `Singleton` پایداری سرور را از بین می‌برد؛ راه‌حل اینترفیس‌های باریک، `Keyed Services` و استفادهٔ مستقیم از `DbContext` یا `IServiceScopeFactory` است.",
        "labs": _ALL_LABS["CSJ07"],
        "rubric_links": {
            0: [(1, "CSJ07-LAB-01"), (2, "CSJ07-LAB-03"), (0, "CSJ07-LAB-02"), (1, "CSJ07-LAB-01")],
            1: [(0, "CSJ07-LAB-02"), (0, "CSJ07-LAB-02"), (0, "CSJ07-LAB-02")],
            2: [(2, "CSJ07-LAB-03"), (2, "CSJ07-LAB-03"), (2, "CSJ07-LAB-03")],
            3: [(2, "CSJ07-LAB-03"), (2, "CSJ07-LAB-03"), (2, "CSJ07-LAB-03")],
        },
    },
    "CSJ08": {
        "briefing_minutes": 6,
        "interview_minutes": 18,
        "session_minutes": [12, 13],
        "core_question": "تفاوت `ref`/`out`/`in` روی `struct` چیست، `Extension Method` چه زمانی با `null` یا هم‌نامی متد نمونه غافلگیرکننده است و چرا `Pattern Matching` جای `dynamic` را می‌گیرد؟",
        "big_picture": "در پارسر رویدادهای پرداخت و توابع سطح پایین `ShopCore`، `in` بدون `readonly struct` کپی دفاعی پنهان می‌سازد، هم‌نامی Extension با متد نمونه نادیده گرفته می‌شود و `dynamic` بررسی زمان کامپایل را از بین می‌برد.",
        "labs": _ALL_LABS["CSJ08"],
        "rubric_links": {
            0: [(0, "CSJ08-LAB-03"), (0, "CSJ08-LAB-01"), (1, "CSJ08-LAB-02")],
            1: [(1, "CSJ08-LAB-03"), (1, "CSJ08-LAB-02"), (1, "CSJ08-LAB-03")],
        },
    },
    "CSJ09": {
        "briefing_minutes": 6,
        "interview_minutes": 20,
        "session_minutes": [14, 15],
        "core_question": "تفاوت `throw;` و `throw ex;` در حفظ ردیف خطا چیست، فیلتر `when` قبل از پاک‌شدن Stack چه مزیتی دارد و چه زمانی `Result<T>` جایگزین `throw` می‌شود؟",
        "big_picture": "در هستهٔ ثبت سفارش `ShopCore`، پاک‌کردن Call Stack با `throw ex;` عیب‌یابی تولید را کور می‌کند و پرتاب استثنا برای خطاهای معمول بیزینسی (مثل تمام‌شدن موجودی) CPU می‌سوزاند.",
        "labs": _ALL_LABS["CSJ09"],
        "rubric_links": {
            0: [(0, "CSJ09-LAB-01"), (0, "CSJ09-LAB-01"), (1, "CSJ09-LAB-02"), (1, "CSJ09-LAB-02")],
            1: [(1, "CSJ09-LAB-02"), (1, "CSJ09-LAB-02"), (1, "CSJ09-LAB-02")],
            2: [(0, "CSJ09-LAB-01"), (0, "CSJ09-LAB-01"), (0, "CSJ09-LAB-01")],
        },
    },
    "CSJ10": {
        "briefing_minutes": 6,
        "interview_minutes": 20,
        "session_minutes": [14, 14],
        "core_question": "چرا `IEnumerable<out T>` کوواریانت است اما `List<T>` اینواریانت می‌ماند و JIT برای `Value` vs `Reference` در ژنریک‌ها چه کدی می‌سازد؟",
        "big_picture": "کوواریانس ناامن آرایه‌ها در .NET خطای `ArrayTypeMismatchException` زمان اجرا می‌سازد؛ در `ShopCore` برای لیست محصولات از `IEnumerable<out T>` (فقط خواندنی) و برای `struct`ها از قید ژنریک اختصاصی بهره می‌بریم.",
        "labs": _ALL_LABS["CSJ10"],
        "rubric_links": {
            0: [(1, "CSJ10-LAB-01"), (0, "CSJ10-LAB-02"), (1, "CSJ10-LAB-01"), (0, "CSJ10-LAB-02")],
            1: [(0, "CSJ10-LAB-02"), (0, "CSJ10-LAB-02"), (0, "CSJ10-LAB-02")],
        },
    },
    "CSJ11": {
        "briefing_minutes": 6,
        "interview_minutes": 20,
        "session_minutes": [12, 14, 12],
        "core_question": "چرا Lambda در حلقهٔ `for` همه روی آخرین مقدار قفل می‌شوند، `Closure` کی شیء می‌سازد و در `MulticastDelegate` خطای یک عضو چه بلایی سر بقیه می‌آورد؟",
        "big_picture": "صف اعلان‌های پس از ثبت سفارش `ShopCore` اگر متغیر حلقه را مستقیم Capture کند یا با `?.Invoke` مستقیماً همهٔ Subscriberها را صدا بزند، اعلان‌ها با شمارهٔ تکراری یا ناقص از بین می‌روند.",
        "labs": _ALL_LABS["CSJ11"],
        "rubric_links": {
            0: [(2, "CSJ11-LAB-01"), (1, "CSJ11-LAB-02"), (1, "CSJ11-LAB-02"), (1, "CSJ11-LAB-03")],
            1: [(1, "CSJ11-LAB-02"), (1, "CSJ11-LAB-02"), (1, "CSJ11-LAB-03")],
        },
    },
    "CSJ12": {
        "briefing_minutes": 6,
        "interview_minutes": 20,
        "session_minutes": [14, 14],
        "core_question": "چرا حذف عضو در `foreach` روی `List<T>` به‌خاطر `_version` منفجر می‌شود، چرا `HashSet` جست‌وجو را `O(n+m)` می‌کند و فرق `ReadOnly` vs `FrozenDictionary` چیست؟",
        "big_picture": "در تطبیق کدهای کالای انبار و فیلتر سفارش‌های لغوشدهٔ `ShopCore`، تغییر لیست حین `foreach` و جست‌وجوی تو در توی `List.Contains` سرور را قفل می‌کنند؛ انتخاب کالکشن مناسب سرعت و تغییرناپذیری واقعی می‌آورد.",
        "labs": _ALL_LABS["CSJ12"],
        "rubric_links": {
            0: [(0, "CSJ12-LAB-01"), (0, "CSJ12-LAB-02"), (1, "CSJ12-LAB-03"), (0, "CSJ12-LAB-02")],
            1: [(0, "CSJ12-LAB-01"), (0, "CSJ12-LAB-02"), (0, "CSJ12-LAB-02")],
            2: [(1, "CSJ12-LAB-03"), (1, "CSJ12-LAB-03"), (0, "CSJ12-LAB-01")],
            3: [(0, "CSJ12-LAB-02"), (0, "CSJ12-LAB-02"), (0, "CSJ12-LAB-02")],
        },
    },
}


def apply(by_id: dict[str, dict], assess_map: dict[str, list]) -> None:
    """Apply Modular v4 upgrade to csharp-core CSJ00..CSJ12."""
    for lid, spec in SPECS.items():
        apply_modular_v4_to_lesson(by_id[lid], assess_map, spec)
