"""Modular v4 specs & PRIMM PracticalLabs orchestrator for csharp-core P3..P4 (CSJ13..CSJ17, CSJ19..CSJ24)."""
from __future__ import annotations

import sys
from pathlib import Path

TOOLS_DIR = Path(__file__).resolve().parents[1]
CSHARP_DIR = Path(__file__).resolve().parent
for p in (str(TOOLS_DIR), str(CSHARP_DIR)):
    if p not in sys.path:
        sys.path.insert(0, p)

from modular_v4_common import apply_modular_v4_to_lesson
from primm_csj13_17 import LABS_CSJ13_17
from primm_csj19_24 import LABS_CSJ19_24

_ALL_LABS = {**LABS_CSJ13_17, **LABS_CSJ19_24}

SPECS: dict[str, dict] = {
    "CSJ13": {
        "briefing_minutes": 6,
        "interview_minutes": 22,
        "session_minutes": [14, 14, 15],
        "core_question": "در زبان مدیریت‌شدهٔ .NET نشت حافظه (`Memory Leak`) دقیقاً چگونه با `GC Roots` ساخته می‌شود و آستانهٔ `LOH` چگونه با `ArrayPool<T>` مهار می‌شود؟",
        "big_picture": "در پردازش فایل‌ها و رویدادهای `ShopCore`، اشتراک ماندگار روی `Static Event` یا کش بدون محدودیت شیء را در `Gen2` حبس می‌کند و آرایه‌های ۸۵٬۰۰۰+ بایتی مستقیم به `LOH` می‌روند.",
        "labs": _ALL_LABS["CSJ13"],
        "rubric_links": {
            0: [(1, "CSJ13-LAB-02"), (1, "CSJ13-LAB-02"), (1, "CSJ13-LAB-02"), (2, "CSJ13-LAB-01")],
            1: [(2, "CSJ13-LAB-01"), (1, "CSJ13-LAB-02"), (2, "CSJ13-LAB-01")],
            2: [(2, "CSJ13-LAB-01"), (2, "CSJ13-LAB-01"), (2, "CSJ13-LAB-01")],
        },
    },
    "CSJ14": {
        "briefing_minutes": 6,
        "interview_minutes": 20,
        "session_minutes": [14, 14],
        "core_question": "چرا به جای تکیه بر `~Finalizer` غیرقطعی از `IDisposable` و `using` استفاده می‌کنیم و نقش `GC.SuppressFinalize(this)` و `SafeHandle` چیست؟",
        "big_picture": "نگه‌داشتن سوکت یا هندل فایل داخل جریان پرداخت `ShopCore` تا رسیدن نوبت Finalizer سرریز منبع می‌سازد؛ `IDisposable` همگام + گارد Idempotency و `SafeHandle` آزادسازی فوری و ایمن را تضمین می‌کنند.",
        "labs": _ALL_LABS["CSJ14"],
        "rubric_links": {
            0: [(0, "CSJ14-LAB-01"), (1, "CSJ14-LAB-02"), (1, "CSJ14-LAB-02"), (1, "CSJ14-LAB-02")],
            1: [(1, "CSJ14-LAB-02"), (1, "CSJ14-LAB-02"), (0, "CSJ14-LAB-01")],
        },
    },
    "CSJ15": {
        "briefing_minutes": 6,
        "interview_minutes": 20,
        "session_minutes": [14, 14, 13],
        "core_question": "چگونه `System.Text.Json` چرخهٔ Entityها و هزینهٔ ساخت مکرر `JsonSerializerOptions` را حل می‌کند و `JsonDocument` و Source Gen در `AOT` چه نقشی دارند؟",
        "big_picture": "در پاسخ‌دهی JSON برای سفارش‌ها و ردیف‌های سبد `ShopCore`، ارسال مستقیم Entityهای دوطرفه منجر به `JsonException` چرخه‌ای می‌شود و ساخت `new JsonSerializerOptions()` داخل هر درخواست حافظهٔ سرسام‌آوری می‌بلعد.",
        "labs": _ALL_LABS["CSJ15"],
        "rubric_links": {
            0: [(0, "CSJ15-LAB-01"), (0, "CSJ15-LAB-02"), (1, "CSJ15-LAB-03")],
            1: [(1, "CSJ15-LAB-03"), (1, "CSJ15-LAB-03"), (2, "CSJ15-LAB-04")],
        },
    },
    "CSJ16": {
        "briefing_minutes": 6,
        "interview_minutes": 18,
        "session_minutes": [14, 13],
        "core_question": "چرا بررسی آرگومان (`ArgumentException`) درون متد `yield return` هنگام فراخوانی اجرا نمی‌شود و چه فرقی میان `IEnumerable<T>`، `IReadOnlyCollection<T>` و `IReadOnlyList<T>` است؟",
        "big_picture": "در صفحه‌بندی جریان سفارش‌های `ShopCore` با `yield return`، تا لحظهٔ `foreach` هیچ خطی اجرا نمی‌شود؛ این باعث به تأخیر افتادن خطای ورودی و حتی بسته‌شدن زودهنگام منابع `using` می‌شود.",
        "labs": _ALL_LABS["CSJ16"],
        "rubric_links": {
            0: [(0, "CSJ16-LAB-01"), (0, "CSJ16-LAB-01"), (1, "CSJ16-LAB-02")],
            1: [(0, "CSJ16-LAB-01"), (1, "CSJ16-LAB-02"), (1, "CSJ16-LAB-02")],
        },
    },
    "CSJ17": {
        "briefing_minutes": 6,
        "interview_minutes": 20,
        "session_minutes": [14, 14],
        "core_question": "تفاوت `Func<T, bool>` در `IEnumerable<T>` با `Expression<Func<T, bool>>` در `IQueryable<T>` چیست و خطای `ObjectDisposedException` در کوئری تنبل چگونه رخ می‌دهد؟",
        "big_picture": "کست کردن یک `IQueryable<Order>` از `ShopCore` به `IEnumerable` پیش از `Where` کل جدول دیتابیس را در RAM می‌آورد؛ برعکس، برگرداندن `IQueryable` بعد از خروج از `using var db` باعث سقوط آنی کوئری می‌شود.",
        "labs": _ALL_LABS["CSJ17"],
        "rubric_links": {
            0: [(0, "CSJ17-LAB-01"), (1, "CSJ17-LAB-02"), (0, "CSJ17-LAB-01"), (1, "CSJ17-LAB-02")],
            1: [(0, "CSJ17-LAB-01"), (0, "CSJ17-LAB-01"), (0, "CSJ17-LAB-01")],
            2: [(0, "CSJ17-LAB-01"), (0, "CSJ17-LAB-01"), (1, "CSJ17-LAB-02")],
        },
    },
    "CSJ19": {
        "briefing_minutes": 6,
        "interview_minutes": 20,
        "session_minutes": [14, 15],
        "core_question": "در `async/await` «نبود ترد هنگام I/O» چگونه به مقیاس‌پذیری کمک می‌کند و چرا حذف `await` داخل بلوک `using` (Async Elision) فاجعهٔ `ObjectDisposedException` می‌سازد؟",
        "big_picture": "در سرویس‌های شبکه و دیتابیس `ShopCore`، پیچیدن کد I/O داخل `Task.Run` ترد دیگری را اشغال می‌کند و الگوهای نادرست elision وسط `using` پیش از پایان کار ناهمگام منابع را می‌بندند.",
        "labs": _ALL_LABS["CSJ19"],
        "rubric_links": {
            0: [(1, "CSJ19-LAB-02"), (0, "CSJ19-LAB-02"), (0, "CSJ19-LAB-02"), (0, "CSJ19-LAB-02")],
            1: [(0, "CSJ19-LAB-02"), (1, "CSJ19-LAB-01"), (1, "CSJ19-LAB-01")],
            2: [(0, "CSJ19-LAB-02"), (0, "CSJ19-LAB-02"), (1, "CSJ19-LAB-02"), (1, "CSJ19-LAB-01")],
        },
    },
    "CSJ20": {
        "briefing_minutes": 6,
        "interview_minutes": 20,
        "session_minutes": [15, 14],
        "core_question": "چرا `.Result`/`.Wait()` در ASP.NET Core باعث `Thread Pool Starvation` می‌شود، چرا `async void` کل پروسه را می‌کشد و چگونه همهٔ خطاهای `Task.WhenAll` را حفظ کنیم؟",
        "big_picture": "در هستهٔ پردازش موازی سبد خرید `ShopCore`، یک `.Result` در ترافیک بالا باعث گرسنگی تردها و تاخیر شدید الگوریتم Hill Climbing می‌شود و `async void` خطای غیرقابل‌مهار به AppDomain می‌فرستد.",
        "labs": _ALL_LABS["CSJ20"],
        "rubric_links": {
            0: [(0, "CSJ20-LAB-02"), (1, "CSJ20-LAB-01"), (0, "CSJ20-LAB-02"), (1, "CSJ20-LAB-03")],
            1: [(0, "CSJ20-LAB-02"), (0, "CSJ20-LAB-02"), (1, "CSJ20-LAB-04")],
        },
    },
    "CSJ21": {
        "briefing_minutes": 6,
        "interview_minutes": 20,
        "session_minutes": [13, 14, 14],
        "core_question": "چگونه بین لغو کاربر و تایم‌اوت سرور با `CreateLinkedTokenSource` تفکیک قائل شویم، کجا نباید `CancellationToken` پاس بدهیم و `IAsyncDisposable` چه ارزشی دارد؟",
        "big_picture": "در تسویهٔ نهایی پرداخت `ShopCore`، بستن تب توسط کاربر بعد از کسر پول و پیش از `SaveChangesAsync` می‌تواند داده را ناقص بگذارد؛ باید توکن تایم‌اوت لینک‌شده با `using` و مرز ایمن `CancellationToken.None` برای Commit نهایی داشته باشیم.",
        "labs": _ALL_LABS["CSJ21"],
        "rubric_links": {
            0: [(0, "CSJ21-LAB-01"), (1, "CSJ21-LAB-01"), (0, "CSJ21-LAB-01"), (1, "CSJ21-LAB-02")],
            1: [(1, "CSJ21-LAB-02"), (0, "CSJ21-LAB-01"), (0, "CSJ21-LAB-01")],
            2: [(2, "CSJ21-LAB-03"), (2, "CSJ21-LAB-03"), (2, "CSJ21-LAB-03")],
        },
    },
    "CSJ22": {
        "briefing_minutes": 6,
        "interview_minutes": 20,
        "session_minutes": [13, 14, 14],
        "core_question": "چرا ساختن `using new HttpClient()` سوکت سرور را تمام می‌کند، Jitter چگونه از `Thundering Herd` جلوگیری می‌کند و چه فرقی بین `Parallel.ForEachAsync` و Fire-and-Forget هست؟",
        "big_picture": "اتصال سرویس `ShopCore` به درگاه پرداخت یا انبار اگر هر بار `new HttpClient()` بسازد در وضعیت `TIME_WAIT` پورت کم می‌آورد و اگر با Fire-and-Forget روی `DbContext` بسته کار کند منفجر می‌شود.",
        "labs": _ALL_LABS["CSJ22"],
        "rubric_links": {
            0: [(0, "CSJ22-LAB-01"), (2, "CSJ22-LAB-03"), (1, "CSJ22-LAB-02"), (2, "CSJ22-LAB-03")],
            1: [(1, "CSJ22-LAB-02"), (1, "CSJ22-LAB-02"), (1, "CSJ22-LAB-02")],
        },
    },
    "CSJ23": {
        "briefing_minutes": 6,
        "interview_minutes": 22,
        "session_minutes": [15, 14, 15],
        "core_question": "چرا در قفل `lock` نمی‌توان `await` نوشت و چرا `ConcurrentDictionary.GetOrAdd` می‌تواند `factory` را چند بار صدا بزند؟ چه زمانی `Channel<T>` انتخاب اول است؟",
        "big_picture": "در موجودی‌شماری هم‌زمان `ShopCore`، `counter++` گم می‌شود، فراخوانی مکرر کش بدون `Lazy<Task<T>>` هجوم درخواست (`Cache Stampede`) می‌سازد و صف نامحدود حافظه را پر می‌کند.",
        "labs": _ALL_LABS["CSJ23"],
        "rubric_links": {
            0: [(0, "CSJ23-LAB-01"), (1, "CSJ23-LAB-03"), (0, "CSJ23-LAB-02"), (2, "CSJ23-LAB-04")],
            1: [(1, "CSJ23-LAB-03"), (1, "CSJ23-LAB-03"), (0, "CSJ23-LAB-01")],
            2: [(2, "CSJ23-LAB-04"), (2, "CSJ23-LAB-04"), (0, "CSJ23-LAB-02")],
        },
    },
    "CSJ24": {
        "briefing_minutes": 6,
        "interview_minutes": 20,
        "session_minutes": [14, 15, 12],
        "core_question": "قوانین مصرف `ValueTask<T>` چیست، چرا `Span<T>` یک `ref struct` است و پارس صفر-تخصیص با `ReadOnlySpan<char>` و `SearchValues` چه تفاوتی می‌سازد؟",
        "big_picture": "در مسیرهای داغ خوانش کش و پارس هدرهای مالی `ShopCore`، زیر پا گذاشتن قرارداد یک‌بار-مصرفِ `ValueTask<T>` باگ هم‌زمانی پنهان می‌آفریند، ولی به‌کارگیری درست `ValueTask` و `ReadOnlySpan<char>` مصرف Heap را به صفر می‌رساند.",
        "labs": _ALL_LABS["CSJ24"],
        "rubric_links": {
            0: [(1, "CSJ24-LAB-02"), (0, "CSJ24-LAB-01"), (0, "CSJ24-LAB-01"), (1, "CSJ24-LAB-02")],
            1: [(0, "CSJ24-LAB-01"), (0, "CSJ24-LAB-01"), (1, "CSJ24-LAB-02")],
        },
    },
}


def apply(by_id: dict[str, dict], assess_map: dict[str, list]) -> None:
    """Apply Modular v4 upgrade to csharp-core CSJ13..CSJ17 and CSJ19..CSJ24."""
    for lid, spec in SPECS.items():
        apply_modular_v4_to_lesson(by_id[lid], assess_map, spec)
