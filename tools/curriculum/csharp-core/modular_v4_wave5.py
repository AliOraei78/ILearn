"""Wave 5 curriculum additions & enrichments: CSJ25 (Testing/TDD), CSJ26 (Live Coding/Patterns), and missing C# interview topics."""
from __future__ import annotations

import sys
from pathlib import Path

TOOLS_DIR = Path(__file__).resolve().parents[1]
CSHARP_DIR = Path(__file__).resolve().parent
for p in (str(TOOLS_DIR), str(CSHARP_DIR)):
    if p not in sys.path:
        sys.path.insert(0, p)

from modular_v4_common import apply_modular_v4_to_lesson, deticketize_text
from primm_csj25_26 import LABS_CSJ25_26

PHASE_4_TITLE = "فاز ۴: ناهمزمانی، لغو و استریم، شبکه/موازی‌سازی، هم‌زمانی ایمن و کارایی مدرن"


def _add_csj25_csj26(by_id: dict[str, dict], assess_map: dict[str, list]) -> None:
    csj25 = {
        "Id": "CSJ25",
        "Title": "تست‌نویسی حرفه‌ای در .NET: xUnit، Mock/Stub/Fake، TimeProvider و TDD",
        "Phase": 4,
        "PhaseTitle": PHASE_4_TITLE,
        "CourseId": "csharp-core",
        "Prerequisites": ["CSJ07", "CSJ14", "CSJ20"],
        "Topics": (
            "الگوی AAA و اصول FIRST؛ xUnit (`[Fact]`، `[Theory]`، `[InlineData]`، `[MemberData]` و `IClassFixture<T>`)؛ "
            "تفکیک `Dummy`، `Stub`، `Spy`، `Fake` و `Mock`؛ مقایسهٔ `Moq` و `NSubstitute` و دام `Over-Mocking`؛ "
            "تست زمان با `TimeProvider`/`FakeTimeProvider`، تست ساختار `Code Coverage` و چرخهٔ `TDD` (Red-Green-Refactor)"
        ),
        "Objective": (
            "نوشتن تست‌های واحد سریع، قطعی و مقاوم در برابر بازآرایی با انتخاب درست Test Double و حذف وابستگی شکننده به ساعت و `Thread.Sleep`."
        ),
        "Summary": (
            "تستی که گاهی پاس می‌شود و گاهی می‌شکند از نداشتن تست بدتر است! در این فصل با معماری xUnit، تفاوت دقیق Fake با Mock (`Moq`/`NSubstitute`)، "
            "جایگزینی زمان واقعی با `FakeTimeProvider` و چرخهٔ `TDD` آشنا می‌شوی."
        ),
        "Example": (
            "using System;\n"
            "using Microsoft.Extensions.Time.Testing;\n"
            "\n"
            "var clock = new FakeTimeProvider(new DateTimeOffset(2026, 6, 1, 10, 0, 0, TimeSpan.Zero));\n"
            "var expiresAt = clock.GetUtcNow().AddMinutes(15);\n"
            "Console.WriteLine($\"Before={clock.GetUtcNow() >= expiresAt}\");\n"
            "clock.Advance(TimeSpan.FromMinutes(16));\n"
            "Console.WriteLine($\"After={clock.GetUtcNow() >= expiresAt}\");"
        ),
        "ExampleOutput": "Before=False\nAfter=True",
        "Activities": [],
        "Sessions": [
            {
                "Title": "معماری تست واحد، AAA و FIRST، xUnit و تست زمان با FakeTimeProvider",
                "Goal": "طراحی تست‌های مستقل و سریع با الگوی AAA/FIRST، دادهٔ چندحالتهٔ `[Theory]` و کنترل قطعی زمان با `FakeTimeProvider`.",
                "Text": (
                    "### کالبدشناسی تست تمیز: الگوی AAA و قوانین FIRST\n\n"
                    "هر تست واحد استاندارد از سه بخش شفاف تشکیل می‌شود: **Arrange** (آماده‌سازی ورودی و وابستگی‌ها)، "
                    "**Act** (فراخوانی دقیق همان یک رفتار هدف) و **Assert** (بررسی خروجی یا اثر مورد انتظار).\n\n"
                    "- **Fast و Isolated:** تست واحد نباید به دیتابیس، شبکه یا ترتیب اجرای تست دیگر وابسته باشد؛ هر تست باید با دادهٔ ایزوله در چند میلی‌ثانیه تمام شود.\n"
                    "- **Repeatable و Self-Validating:** تکرار تست روی لپ‌تاپ و CI همیشه نتیجهٔ یکسان می‌دهد و خروجی آن فقط با `Assert` (نه نگاه چشمی به کنسول) قضاوت می‌شود.\n"
                    "- **پرهیز از Logic در Assert:** حلقهٔ `for` و `if` پیچیده در بدنهٔ تست باعث باگ در خود تست می‌شود؛ حالت‌های ورودی متعدد را به پارامترهای `[Theory]` منتقل کن.\n\n"
                    "### ابزارهای xUnit: از `[Fact]` و `[Theory]` تا `IClassFixture<T>`\n\n"
                    "در xUnit برای هر متد تست، به‌طور پیش‌فرض یک نمونهٔ تازه از کلاس تست ساخته می‌شود تا حالت بین تست‌ها نشت نکند.\n\n"
                    "| ویژگی xUnit | کاربرد دقیق | نکتهٔ ایزوله‌سازی |\n"
                    "| :--- | :--- | :--- |\n"
                    "| `[Fact]` | یک سناریوی مشخص بدون پارامتر ورودی | هر بار نمونهٔ تازه از کلاس تست ساخته می‌شود |\n"
                    "| `[Theory]` + `[InlineData]` | تکرار همان منطق با ورودی‌های مرزی ثابت | ایده‌آل برای مقادیر ساده و حالت‌های مرزی |\n"
                    "| `[MemberData]` / `[ClassData]` | ارسال آبجکت‌های پیچیده یا جدول سناریوها | وقتی `[InlineData]` محدودیت Attribute دارد |\n"
                    "| `IClassFixture<T>` | اشتراک یک Fixture سنگین بین تست‌های یک کلاس | هنگام نیاز به راه‌اندازی مشترک در یک کلاس |\n\n"
                    "### قانون طلایی تست زمان: جایگزینی `DateTime.UtcNow` با `FakeTimeProvider`\n\n"
                    "نوشتن `Task.Delay` یا مقایسه با `DateTimeOffset.UtcNow` تست‌ها را کند و ناپایدار (`Flaky`) می‌کند. "
                    "در .NET مدرن به سرویس دامنه یک `TimeProvider` تزریق کن (نیازی به تعریف دستی اینترفیس تکراری `IClock` نیست چون `TimeProvider` قرارداد رسمی خود .NET است) و در تست با **`FakeTimeProvider`** ساعت را با **`FakeTimeProvider.Advance`** فوراً جلو ببر.\n\n"
                    "```csharp\n"
                    "using System;\n"
                    "using Microsoft.Extensions.Time.Testing;\n"
                    "\n"
                    "var fakeClock = new FakeTimeProvider(new DateTimeOffset(2026, 7, 1, 12, 0, 0, TimeSpan.Zero));\n"
                    "var svc = new CartExpiryGuard(fakeClock);\n"
                    "var cartCreated = fakeClock.GetUtcNow();\n"
                    "\n"
                    "Console.WriteLine($\"At10Min={svc.IsExpired(cartCreated, TimeSpan.FromMinutes(15))}\");\n"
                    "fakeClock.Advance(TimeSpan.FromMinutes(16));\n"
                    "Console.WriteLine($\"At16Min={svc.IsExpired(cartCreated, TimeSpan.FromMinutes(15))}\");\n"
                    "\n"
                    "public sealed class CartExpiryGuard(TimeProvider clock)\n"
                    "{\n"
                    "    public bool IsExpired(DateTimeOffset createdAt, TimeSpan ttl) => clock.GetUtcNow() - createdAt >= ttl;\n"
                    "}\n"
                    "```\n"
                    "```output\n"
                    "At10Min=False\n"
                    "At16Min=True\n"
                    "```"
                ),
                "CommonMistake": "استفاده از `Thread.Sleep` یا `DateTime.UtcNow` مستقیم در کد، یا قراردادن داده‌های مشترک درون فیلد `static` که باعث تداخل تست‌های موازی xUnit می‌شود.",
                "ResumeIndex": 0,
                "SessionType": "Lesson",
                "EstimatedMinutes": 15,
                "ActivityIds": [],
            },
            {
                "Title": "انواع Test Double (Fake/Stub/Mock)، مقایسه Moq vs NSubstitute و رویکرد TDD",
                "Goal": "تفکیک پنج نوع Test Double، پرهیز از Over-Mocking، مقایسهٔ Moq و NSubstitute و اجرای چرخهٔ واقعی TDD.",
                "Text": (
                    "### پنج چهرهٔ Test Double: فقط همه‌چیز را «Mock» صدا نزن!\n\n"
                    "در مصاحبهٔ ارشد یکی از نشانه‌های تسلط تست‌نویسی، تفکیک تفاوت بین **بررسی حالت (`State Verification`)** و **بررسی رفتار (`Behavior Verification`)** است.\n\n"
                    "| نوع Test Double | رفتار و کاربرد | مثال ملموس در `ShopCore` |\n"
                    "| :--- | :--- | :--- |\n"
                    "| `Dummy` | فقط برای پرکردن امضای متد پاس داده می‌شود | `NullLogger<T>.Instance` |\n"
                    "| `Stub` | جواب آماده و از پیش تعیین‌شده برمی‌گرداند | تنظیم پاسخ ثابت درگاه استعلام موجودی |\n"
                    "| `Spy` | تماس‌ها را ثبت می‌کند تا بعداً شمارش شوند | ذخیرهٔ تعداد پیامک‌های ارسالی در لیست حافظه |\n"
                    "| `Fake` | پیاده‌سازی سبک ولی واقعی درون حافظه | `FakeTimeProvider` یا `DictionaryOrderRepo` |\n"
                    "| `Mock` | انتظار تعامل دقیق (`Verify`/`Received`) را چک می‌کند | اطمینان از صدازدن `RefundAsync` دقیقاً یک‌بار |\n\n"
                    "### انتخاب بین `Moq` و `NSubstitute` و خطر `Over-Mocking`\n\n"
                    "هر دو کتابخانه شبیه هم عمل می‌کنند، اما `NSubstitute` سینتکس روان‌تر و کمتر-پرحرفی برای خوانایی تست دارد (`Returns` و `Received`) "
                    "و `Moq` روی جداسازی صریح شیء مدیریت‌شده با `.Object`، `Setup(...)` و `Verify(...)` تکیه می‌کند.\n\n"
                    "- **تلهٔ `Over-Mocking`:** اگر تک‌تک متدهای خصوصی یا کلاس‌های میانی را Mock کنی، با کوچک‌ترین Refactor داخلی تمام تست‌ها می‌شکنند بی‌آنکه باگی رخ داده باشد.\n"
                    "- **قاعدهٔ طلایی:** فقط مرزهای بیرونی و `I/O` (درگاه پرداخت، ایمیل، ساعت، کلاینت HTTP) را Fake/Mock کن و تا جای ممکن منطق دامنه را با ورودی/خروجی واقعی بسنج.\n\n"
                    "### پوشش تست (`Code Coverage`) در برابر کیفیت Assert و چرخهٔ `TDD`\n\n"
                    "پوشش خط `100%` به‌تنهایی هیچ تضمینی نمی‌دهد اگر `Assert` ضعیف باشد یا حالات مرزی (`null`، خطای شبکه، تکرار هم‌زمان) سنجیده نشوند. "
                    "در **`TDD` (Red → Green → Refactor)** اول یک تست شکست‌خورده برای رفتار دقیق می‌نویسی، سپس کمترین کد سالم را برای پاس‌شدن آن پیاده می‌کنی و در پایان بدون شکستن تست ساختار را تمیز می‌سازی.\n\n"
                    "```csharp\n"
                    "using Moq;\n"
                    "using NSubstitute;\n"
                    "\n"
                    "var moqGateway = new Mock<IPaymentGateway>();\n"
                    "moqGateway.Setup(g => g.Charge(\"ORD-1\", 500m)).Returns(true);\n"
                    "bool moqResult = moqGateway.Object.Charge(\"ORD-1\", 500m);\n"
                    "moqGateway.Verify(g => g.Charge(\"ORD-1\", 500m), Times.Once);\n"
                    "\n"
                    "var nsubGateway = Substitute.For<IPaymentGateway>();\n"
                    "nsubGateway.Charge(\"ORD-2\", 750m).Returns(true);\n"
                    "bool nsubResult = nsubGateway.Charge(\"ORD-2\", 750m);\n"
                    "nsubGateway.Received(1).Charge(\"ORD-2\", 750m);\n"
                    "\n"
                    "Console.WriteLine($\"Moq={moqResult}, NSub={nsubResult}\");\n"
                    "\n"
                    "public interface IPaymentGateway { bool Charge(string orderCode, decimal amount); }\n"
                    "```\n"
                    "```output\n"
                    "Moq=True, NSub=True\n"
                    "```"
                ),
                "CommonMistake": "Mock کردن خودِ `DbContext` یا تست منطق پیچیدهٔ EF Core با `UseInMemoryDatabase` به‌جای PostgreSQL واقعی در Testcontainers (تفاوت‌های SQL مانند قید یکتا و تراکنش پنهان می‌ماند).",
                "ResumeIndex": 1,
                "SessionType": "Lesson",
                "EstimatedMinutes": 15,
                "ActivityIds": [],
            },
        ],
        "JobReady": {
            "IsFoundationPrimer": False,
            "EssentialPrerequisitesNote": "پیش‌نیاز اصلی: آشنایی عملی با کلاس و اینترفیس، تزریق وابستگی (`CSJ07`) و مدیریت خطا و `async`/`await` (`CSJ09`, `CSJ20`).",
            "ProblemSolved": "پایان‌دادن به تست‌های کُند و تصادفی (`Flaky`)، انتخاب درست میان `Fake` و `Mock`، تزریق `TimeProvider` و تفکیک تست واحد واقعی از تست یکپارچه‌سازی.",
            "WhenNotToUse": "ساخت `Mock` برای DTO، Record ساده یا کلاس منطق دامنه بدون هیچ وابستگی I/O؛ در این موارد فقط تست مستقیم با ورودی و خروجی واقعی بنویس.",
            "ReviewDeepSummary": (
                "۱. هر تست واحد از ساختار `AAA` (Arrange/Act/Assert) و اصول `FIRST` پیروی می‌کند و حالت بین تست‌ها مشترک نیست.\n"
                "۲. برای کنترل ساعت و تایمر به‌جای `DateTime.UtcNow`/`Task.Delay` از `TimeProvider` و `FakeTimeProvider` استفاده می‌شود.\n"
                "۳. تفاوت `Stub`/`Fake` (بررسی حالت) و `Mock`/`Spy` (بررسی تعامل)، سینتکس `Moq` vs `NSubstitute` و اجتناب از `Over-Mocking`."
            ),
            "RedFlags": [
                "نوشتن `Thread.Sleep` یا `await Task.Delay(2000)` درون تست واحد برای صبرکردن سرِ انقضای سبد خرید یا کش",
                "مچ‌کردن تک‌تک فراخوانی‌های داخلی با `Verify(..., Times.Exactly(1))` روی منطق غیر-I/O که Refactor را قفل می‌کند",
                "فرض اینکه ۸۰٪ Code Coverage یعنی نبود باگ در حالات مرزی، هم‌زمانی یا خطای I/O",
            ],
            "Interview": {
                "Id": "CSJ25-INT-01",
                "ScenarioTitle": "تست شکنندهٔ انقضای کوپن سفارش و وابستگی مخفی ساعت سیستم",
                "MainQuestion": "در سرویس `ShopCore` متد بررسی اعتبار کوپن از `DateTimeOffset.UtcNow` استفاده می‌کند و تست واحد آن گاهی روی سرور CI رد می‌شود (یا توسعه‌دهنده مجبور به گذاشتن `Task.Delay(1100)` شده است!). چگونه کد را تست‌پذیر می‌کنی، تفاوت `FakeTimeProvider` با Mock کردن `IClock` چیست و چه زمانی از `[Theory]` به‌جای چند `[Fact]` استفاده می‌کنی؟",
                "Code": "public bool IsCouponValid(DateTimeOffset expiresAt)\n    => DateTimeOffset.UtcNow < expiresAt; // وابستگی مخفی به ساعت سیستم!",
                "FollowUps": [
                    "چرا استفاده از `TimeProvider` استاندارد .NET به‌جای ساخت اینترفیس تکراری `IClock` در کل پروژه برتری دارد؟",
                    "در xUnit چه تفاوتی میان ساخت کلاس تست به ازای هر متد در برابر `IClassFixture<T>` برای اشتراک منابع وجود دارد؟",
                ],
                "ModelAnswer": (
                    "علت اصلی شکنندگی، خواندن مستقیم ساعت سراسری سیستم (`DateTimeOffset.UtcNow`) است که هم غیرقابل کنترل در تست است و هم سرعت اجرای تست را با `Delay` پایین می‌آورد.\n"
                    "۱. **تزریق `TimeProvider` و استفاده از `FakeTimeProvider`:** با دریافت `TimeProvider` در سازندهٔ سرویس، در محیط تولید `TimeProvider.System` تزریق می‌شود و در تست با `new FakeTimeProvider(start)` می‌توانیم تاریخ دقیق قبل و بعد از انقضا را با `clock.Advance(...)` در صفر میلی‌ثانیه بسنجیم.\n"
                    "۲. **استفاده از `[Theory]` برای تست‌های هم‌ریخت:** وقتی چند مرز عددی (مثلاً `-1` ثانیه مانده، لحظهٔ `0` انقضا و `+1` ثانیه پس از آن) منطق یکسانی دارند، به جای کپی سه `[Fact]` از یک `[Theory]` و چند `[InlineData]` استفاده می‌کنیم.\n\n"
                    "**پاسخ پیگیری ۱ (`TimeProvider` vs `IClock`):** `TimeProvider` نوع استاندارد خودِ کتابخانهٔ پایهٔ .NET 8+ است که علاوه‌بر `GetUtcNow()` تایمرهای (`CreateTimer`) قابل شبیه‌سازی را هم پشتیبانی می‌کند و بدون تعریف اینترفیس دستی در سراسر کتابخانه‌های شخص ثالث قابل ترکیب است.\n\n"
                    "**پاسخ پیگیری ۲ (`IClassFixture<T>`):** xUnit برای هر تست `[Fact]` یا هر ردیف `[Theory]` نمونهٔ تازهٔ کلاس تست می‌سازد تا تست‌ها کاملاً ایزوله باشند؛ اما اگر ساخت یک Fixture (مثل کانتینر دیتابیس یا `WebApplicationFactory`) گران باشد، `IClassFixture<T>` یک نمونه را در سطح تمام متدهای آن کلاس تست به اشتراک می‌گذارد."
                ),
                "Rubric": [
                    {"Criterion": "حذف وابستگی مخفی `UtcNow`/`Delay` با `TimeProvider` و `FakeTimeProvider.Advance`", "Weight": 40, "RedFlagHint": "پیشنهاد `Thread.Sleep` یا مقایسهٔ تقریبی زمان با تولرانس به‌جای کنترل دقیق ساعت"},
                    {"Criterion": "استفادهٔ درست از `[Theory]`/`[InlineData]` برای مرزهای ورودی", "Weight": 30, "RedFlagHint": "نوشتن حلقه یا شرط `if` درون متد تست به‌جای پارامترسازی ورودی"},
                    {"Criterion": "توضیح درست ایزوله‌سازی پیش‌فرض xUnit و کاربرد `IClassFixture<T>`", "Weight": 30, "RedFlagHint": "نگهداری حالت مشترک تست‌ها درون فیلدهای `static`"},
                ],
            },
            "AdditionalInterviews": [
                {
                    "Id": "CSJ25-INT-02",
                    "ScenarioTitle": "تفکیک Stub/Fake/Mock و تلهٔ Over-Mocking در سرویس ثبت سفارش",
                    "MainQuestion": "توسعه‌دهنده‌ای برای تست `CheckoutService` پنج کلاس داخلی از جمله Mapper، Validator و حتی یک Fake ساخته‌نشدهٔ `Mock<DbContext>` ساخته و برای تک‌تک متدهای داخلی `Verify(..., Times.Once)` گذاشته است. حالا با کوچک‌ترین تغییر در پیاده‌سازی داخلی، ۴۰ تست شکست می‌خورند! ریشهٔ مشکل چیست و میان `Fake`، `Stub`، `Mock` (`Moq`/`NSubstitute`) چگونه مرز می‌گذاری؟",
                    "Code": "// تست CheckoutService با Mockهای زیاد روی منطق خالص\nvar taxCalc = new Mock<ITaxCalculator>(); // منطق خالص بدون I/O\ntaxCalc.Setup(x => x.Compute(100m)).Returns(9m);\nvar dbMock = new Mock<StoreDbContext>(); // خطای کلاسیک EF Core",
                    "FollowUps": [
                        "تفاوت بررسی حالت (`State Verification` با `Fake`/`Stub`) و بررسی رفتار (`Behavior Verification` با `Mock`) کجاست و کدام یک با Refactor کمتر می‌شکند؟",
                        "چرا Mock کردن `DbContext` یا تکیه به `EF InMemory` نمی‌تواند جای `Testcontainers PostgreSQL` را در کوئری‌های حساس بگیرد؟",
                    ],
                    "ModelAnswer": (
                        "این دقیقاً ضدالگوی **Over-Mocking** و تستِ جزئیات پیاده‌سازی به جای رفتار عمومی است.\n"
                        "۱. **منطق خالص دامنه را Mock نکن:** کلاس‌هایی مثل محاسبهٔ مالیات (`TaxCalculator`) یا اعتبارسنج بدون I/O اند؛ خود نمونهٔ واقعی آن‌ها را در تست بساز تا واقعیت کد سنجیده شود.\n"
                        "۲. **مرز `Fake` در برابر `Mock`:** برای وابستگی‌های خارجیِ I/O (درگاه پرداخت یا پیام‌رسان)، برای خواندن داده یا حالت در حافظه از `Stub`/`Fake` (`State Verification`) استفاده کن و فقط زمانی با `Moq` یا `NSubstitute` متد را `Verify`/`Received` کن که «انجام یک اثر جانبی بیرونی مهم» (مثل شارژ کارت یا ارسال ایمیل) جزء قرارداد اصلی خروجی باشد.\n\n"
                        "**پاسخ پیگیری ۱ (`State` vs `Behavior`):** در بررسی حالت پس از اجرا، فقط خروجی یا وضعیت نهایی تغییر یافته را Assert می‌کنی و تا وقتی رفتار بیرونی درست باشد، تغییر الگوریتم داخلی تست را نمی‌شکند؛ درحالی‌که `Mock.Verify` ترتیب یا تعداد صدا زدن متدهای واسط را قفل می‌کند.\n\n"
                        "**پاسخ پیگیری ۲ (`InMemory` vs `PostgreSQL`):** `EF InMemory` قیود یکتایی SQL (`23505`)، قفل‌های هم‌زمانی، `ExecuteUpdateAsync` و نوع‌داده‌های خاص PostgreSQL را شبیه‌سازی نمی‌کند و ممکن است تست در حافظه پاس شود ولی در تولید خطا دهد."
                    ),
                    "Rubric": [
                        {"Criterion": "تشخیص `Over-Mocking` روی منطق خالص بدون I/O", "Weight": 35, "RedFlagHint": "دفاع از Mock کردن تمام اینترفیس‌های داخلی و DTOها به اسم ایزوله‌سازی"},
                        {"Criterion": "تفکیک دقیق `Stub`/`Fake` (State) در برابر `Mock` (`Moq`/`NSubstitute` Behavior)", "Weight": 35, "RedFlagHint": "یکسان فرض کردن `Fake` و `Mock` بدون اشاره به بررسی حالت vs رفتار"},
                        {"Criterion": "تشخیص محدودیت Mock `DbContext` / `InMemory` در برابر SQL واقعی", "Weight": 30, "RedFlagHint": "پیشنهاد تست کوئری‌های هم‌زمانی و `Unique Index` صرفاً با `InMemoryDatabase`"},
                    ],
                },
                {
                    "Id": "CSJ25-INT-03",
                    "ScenarioTitle": "پوشش تست بالا باگ می‌گیرد یا Assert دقیق؟ و چرخهٔ واقعی TDD",
                    "MainQuestion": "داشبورد CI عدد `Line Coverage = 94%` را نشان می‌دهد، اما بعد از انتشار، یک سفارش با مبلغ `0m` و کد تکراری وارد تولید می‌شود و سیستم می‌خوابد! چرا `Coverage` بالا فریبنده بوده است و چطور چرخهٔ `TDD` (Red → Green → Refactor) این حالات مرزی را از ابتدا می‌بندد؟",
                    "Code": "[Fact]\npublic void PlaceOrder_CoverageOnly()\n{\n    var service = new OrderCalculator();\n    _ = service.ComputeDiscount(100m, isVip: true); // هیچ Assert معناداری روی مرزها نیست!\n}",
                    "FollowUps": [
                        "چرا `Assert` نکردن خروجی یا غفلت از حالات مرزی مثل `0`، `null` و مقدار منفی باعث `Coverage` کاذب می‌شود و مفهوم Mutation Testing چه کمکی می‌کند؟",
                        "در مدل عملی `TDD` آیا اول کل معماری و تست‌های ۱۰ فصل را می‌نویسیم یا فقط یک قدم کوچک Red → Green → Refactor جلو می‌رویم؟",
                    ],
                    "ModelAnswer": (
                        "ابزار `Code Coverage` فقط «اجرا شدنِ یک خط کد» را می‌شمارد، نه «صحت رفتار یا Assert شدن حالات مرزی» را!\n"
                        "۱. **پوشش بدون Assert و غیبت مرزها:** تستی که فقط مقدار مثبت `100m` را رد کند یا هیچ Assert دقیقی روی حالات `0`، مقدار منفی و ورودی خالی نداشته باشد، خط را سبز رنگ می‌کند اما هیچ باگ منطقی را نمی‌گیرد.\n"
                        "۲. **TDD گام‌به‌گام (Baby Steps):** در TDD ابتدا تست دقیق یک قانون (مثلاً خطا دادن مبلغ نامعتبر `<= 0`) را می‌نویسی (**Red**)، سپس کمترین پیاده‌سازی صحیح را اضافه می‌کنی (**Green**) و در نهایت تکرار و خوانایی را بهینه می‌سازی (**Refactor**).\n\n"
                        "**پاسخ پیگیری ۱ (`Assertion Quality & Mutation Testing`):** در Mutation Testing (مثل Stryker.NET) علامت‌های `<` یا `==` یا بازگشت‌ها در کد عمداً تغییر (`Mutant`) داده می‌شوند؛ اگر تست‌ها شکست نخورند، معلوم می‌شود آن شرط هرگز واقعاً تست نشده بود.\n\n"
                        "**پاسخ پیگیری ۲ (`Incremental TDD`):** نباید پیش از کدنویسی ده‌ها تست بزرگ بنویسی؛ حلقهٔ TDD در چرخه‌های چنددقیقه‌ای روی یک رفتار اتمیک (یک سناریوی `Red` سپس `Green` سپس `Refactor`) اجرا می‌شود."
                    ),
                    "Rubric": [
                        {"Criterion": "تحلیل خطای تکیهٔ صرف بر درصد `Code Coverage` در نبود `Assert` و تست مرزی", "Weight": 40, "RedFlagHint": "ادعای اینکه پوشش بالای ۹۰ درصد به معنای نبود باگ منطقی است"},
                        {"Criterion": "توضیح دقیق سه مرحلهٔ `Red -> Green -> Refactor` در `TDD`", "Weight": 35, "RedFlagHint": "نوشتن کل کد پروژه و سپس اضافه‌کردن تست بعد از اتمام کار به اسم TDD"},
                        {"Criterion": "طراحی تست برای مرزهای منفی/صفر/تکراری و ذکر مفهوم کیفیت Assert", "Weight": 25, "RedFlagHint": "تست‌کردن فقط مسیر خوش‌بینانه (`Happy Path`)"},
                    ],
                },
            ],
        },
    }

    csj25_spec = {
        "briefing_minutes": 6,
        "interview_minutes": 20,
        "session_minutes": [15, 15],
        "core_question": "چگونه تست‌هایی بنویسیم که بدون شکنندگیِ `Over-Mocking` و وابستگی به زمان واقعی، در هر Refactor قابل اعتماد بمانند؟",
        "big_picture": "در سرویس‌های `ShopCore` تست خوب مثل کمربند ایمنی است؛ اما تست وابسته به `DateTime.UtcNow` یا `Mock` کردن تمام کلاس‌های داخلی با کوچک‌ترین تغییر می‌شکند یا سرعت تیم را می‌کُشد.",
        "labs": LABS_CSJ25_26["CSJ25"],
        "rubric_links": {
            0: [(0, "CSJ25-LAB-01"), (0, "CSJ25-LAB-01"), (0, "CSJ25-LAB-01")],
            1: [(1, "CSJ25-LAB-02"), (1, "CSJ25-LAB-02"), (1, "CSJ25-LAB-03")],
            2: [(0, "CSJ25-LAB-01"), (1, "CSJ25-LAB-03"), (0, "CSJ25-LAB-01")],
        },
    }

    csj26 = {
        "Id": "CSJ26",
        "Title": "کدنویسی زنده (Live Coding) و الگوهای طراحی بک‌اند (Decorator، Factory، CQRS و MediatR)",
        "Phase": 4,
        "PhaseTitle": PHASE_4_TITLE,
        "CourseId": "csharp-core",
        "Prerequisites": ["CSJ12", "CSJ24", "CSJ25"],
        "Topics": (
            "الگوی حل Live Coding مصاحبه (`TwoSum` `O(n)` با `Dictionary`، بالانس براکت‌ها با `Stack<char>`)؛ "
            "ساختمان‌داده‌های `Stack<T>`، `PriorityQueue<TElement, TPriority>` و `LinkedList<T>` در برابر آرایه (`Cache Locality`)؛ "
            "الگوهای طراحی پرکاربرد بک‌اند (`Decorator`، `Factory`/`Keyed DI`، `Observer`) و `CQRS` + `MediatR` در برابر سرویس مستقیم"
        ),
        "Objective": (
            "تسلط بر پیاده‌سازی زندهٔ مسائل الگوریتمی رایج با انتخاب ساختمان‌دادهٔ بهینه و به‌کارگیری الگوهای `Decorator`، `Factory` و `CQRS`/`MediatR` فقط در جای درست بدون پیچیدگی بی‌مورد."
        ),
        "Summary": (
            "در پایان مسیر C# Core دو مهارت تعیین‌کنندهٔ مصاحبهٔ فنی را جمع‌بندی می‌کنی: تفکر ساختاریافته در کدنویسی زنده (Live Coding) با انتخاب ساختمان‌دادهٔ دقیق، "
            "و پیاده‌سازی تمیز الگوهای Decorator، Factory و CQRS/MediatR در سرویس‌های .NET."
        ),
        "Example": (
            "using System;\n"
            "using System.Collections.Generic;\n"
            "\n"
            "int[] nums = [2, 7, 11, 15];\n"
            "var seen = new Dictionary<int, int>();\n"
            "for (int i = 0; i < nums.Length; i++)\n"
            "{\n"
            "    int need = 9 - nums[i];\n"
            "    if (seen.TryGetValue(need, out int j))\n"
            "    {\n"
            "        Console.WriteLine($\"Pair=({j},{i})\");\n"
            "        break;\n"
            "    }\n"
            "    seen[nums[i]] = i;\n"
            "}"
        ),
        "ExampleOutput": "Pair=(0,1)",
        "Activities": [],
        "Sessions": [
            {
                "Title": "کدنویسی زنده (Live Coding): Stack، PriorityQueue، LinkedList، Cache Locality و TwoSum",
                "Goal": "تقسیم مسئله در Live Coding، انتخاب دقیق بین Stack/PriorityQueue/LinkedList/Dictionary و نوشتن کد بدون باگ‌های مرزی.",
                "Text": (
                    "### رویکرد چهارمرحله‌ای در کدنویسی زندهٔ مصاحبه (`Live Coding`)\n\n"
                    "در مصاحبهٔ کدنویسی زنده فقط رسیدن به جواب مهم نیست؛ مصاحبه‌کننده نحوهٔ تفکر، کشف حالات مرزی (`null`، آرایهٔ خالی، عدد منفی، تکراری) و تحلیل زمان/حافظه را می‌سنجد.\n\n"
                    "- **گام ۱ (تثبیت قرارداد):** پیش از کدزدن ورودی خالی، ترتیب اندیس یا چندجوابی بودن (مثل `TwoSum` با دو عضو برابر `[3, 3]`) را بپرس.\n"
                    "- **گام ۲ (راه‌حل پایه سپس بهینه):** ابتدا پیچیدگی `O(n^2)` را با صدای بلند رد کن و به `O(n)` با `Dictionary` یا `O(n log k)` با `PriorityQueue` برس.\n\n"
                    "### مقایسهٔ ساختمان‌داده‌ها و راز واقعی `Cache Locality`\n\n"
                    "| ساختمان‌داده | پیچیدگی کلیدی | کاربرد و نکتهٔ حافظه در .NET |\n"
                    "| :--- | :--- | :--- |\n"
                    "| `Stack<T>` | `Push`/`Pop` برابر `O(1)` | پارس پرانتزها، بازگردانی Undo و پیمایش LIFO |\n"
                    "| `PriorityQueue<T, P>` | `Enqueue`/`Dequeue` برابر `O(log n)` | Min-Heap بومی برای صف سفارش‌های فوری با اولویت |\n"
                    "| `LinkedList<T>` | درج با Node برابر `O(1)` | دارای گرهٔ مجزا روی Heap؛ `Cache Locality` ضعیف! |\n"
                    "| `List<T>` / آرایه | خواندن اندیس `O(1)` | کنار هم در RAM؛ در CPU مدرن اغلب سریع‌تر از `LinkedList` |\n\n"
                    "چرا در مصاحبه می‌گویند `LinkedList<T>` با وجود درجِ وسط `O(1)` در عمل کندتر از `List<T>` است؟ زیرا هر گرهٔ `LinkedListNode<T>` جداگانه روی Heap تخصیص می‌یابد و پردازنده مدام دچار **Cache Miss** می‌شود! همچنین در جریان‌های پیاپی ورودی، `PriorityQueue<T, P>` با `O(log n)` بسیار سریع‌تر از مرتب‌سازی تکراری لیست با `OrderBy` در هر گام است.\n\n"
                    "### سه الگوی پرتکرار Live Coding با کد قابل اجرا\n\n"
                    "```csharp\n"
                    "using System;\n"
                    "using System.Collections.Generic;\n"
                    "\n"
                    "Console.WriteLine($\"TwoSum={FindPair([3, 3, 7], 6)}\");\n"
                    "Console.WriteLine($\"Brackets={IsBalanced(\"({[]})\")}\");\n"
                    "\n"
                    "var pq = new PriorityQueue<string, int>();\n"
                    "pq.Enqueue(\"ORD-Normal\", 3);\n"
                    "pq.Enqueue(\"ORD-Vip\", 1);\n"
                    "Console.WriteLine($\"NextUrgent={pq.Dequeue()}\");\n"
                    "\n"
                    "static string FindPair(int[] values, int target)\n"
                    "{\n"
                    "    var indexByVal = new Dictionary<int, int>();\n"
                    "    for (int i = 0; i < values.Length; i++)\n"
                    "    {\n"
                    "        if (indexByVal.TryGetValue(target - values[i], out int prev))\n"
                    "            return $\"{prev},{i}\";\n"
                    "        indexByVal.TryAdd(values[i], i);\n"
                    "    }\n"
                    "    return \"none\";\n"
                    "}\n"
                    "\n"
                    "static bool IsBalanced(string text)\n"
                    "{\n"
                    "    var stack = new Stack<char>();\n"
                    "    foreach (char ch in text)\n"
                    "    {\n"
                    "        if (ch is '(' or '[' or '{') stack.Push(ch);\n"
                    "        else if (stack.Count == 0) return false;\n"
                    "        else\n"
                    "        {\n"
                    "            char open = stack.Pop();\n"
                    "            if ((open, ch) is not (('(', ')') or ('[', ']') or ('{', '}'))) return false;\n"
                    "        }\n"
                    "    }\n"
                    "    return stack.Count == 0;\n"
                    "}\n"
                    "```\n"
                    "```output\n"
                    "TwoSum=0,1\n"
                    "Brackets=True\n"
                    "NextUrgent=ORD-Vip\n"
                    "```"
                ),
                "CommonMistake": "در `TwoSum` پرکردن کل `Dictionary` پیش از حلقه و بازنویسی اندیسِ مقدار تکراری، یا برنگرداندن `stack.Count == 0` در انتهای کنترل پرانتزها که رشتهٔ `\"((\"` را اشتباهاً `true` می‌گیرد.",
                "ResumeIndex": 0,
                "SessionType": "Lesson",
                "EstimatedMinutes": 16,
                "ActivityIds": [],
            },
            {
                "Title": "الگوهای طراحی بک‌اند بدون Over-Engineering: Decorator، Factory و CQRS/MediatR",
                "Goal": "پیاده‌سازی کاربردی الگوهای Decorator و Factory و شناخت مرز دقیق سودمندی CQRS و MediatR.",
                "Text": (
                    "### الگوهای طراحی (Design Patterns) واقعاً کاربردی در بک‌اند .NET\n\n"
                    "به جای حفظ کردن ۲۳ الگوی کتاب GoF، مصاحبه‌کننده می‌خواهد ببیند کدام الگوها واقعاً کد بک‌اند را از شرط‌های `if/else` تودرتو نجات می‌دهند.\n\n"
                    "| الگوی طراحی | مسئلهٔ واقعی که حل می‌کند | جایگزین مدرن در .NET 10 |\n"
                    "| :--- | :--- | :--- |\n"
                    "| `Decorator` | افزودن کش، لاگ یا Retry بدون دست‌زدن به کد اصلی سرویس | Wrapper روی Interface (یا `Scrutor`) |\n"
                    "| `Factory` / `Strategy` | انتخاب الگوریتم پرداخت/تخفیف هنگام اجرا بدون `switch` پخش‌شده | متد کارخانه یا `Keyed DI` (`[FromKeyedServices]`) |\n"
                    "| `CQRS` + `MediatR` | جداسازی مسیر خواندن سریع از مسیر نوشتن با Pipeline مشترک | وقتی `PipelineBehavior` مشترک (اعتبارسنجی/تراکنش) داری |\n"
                    "| `Proxy` در برابر `Decorator` | هر دو واسط اصلی را می‌پوشانند: `Decorator` رفتار تازه می‌افزاید (`Log`/`Cache`) اما `Proxy` دسترسی/ساختِ شئ اصلی را کنترل یا به تاخیر می‌اندازد (`Lazy`/Rate Limit) | تفکیک در نام‌گذاری و لایهٔ کنترل دسترس (و در DI برای بستن چرخهٔ `Circular Dependency`، هسته را با کلید `Keyed`، `Func` یا `Scrutor Decorate<,>()` پاس بده) |\n\n"
                    "### معماری تمیز (`Clean` / `Vertical Slice`) در برابر `Generic Repository` و چک‌لیست روز اول در تیم (`Git`/`PR`)\n\n"
                    "- **چرا `Vertical Slice` بر `IGenericRepository` پیروز است؟** تقسیم پروژه بر اساس **قابلیت (`Features/Orders/...`)** به‌جای پوشه‌های مصنوعیِ پیاده‌سازی‌محور، تغییر یک فیچر را درون یک پوشه نگه می‌دارد؛ ضمن آنکه با استفادهٔ مستقیم از `DbContext` به‌جای رپوزیتوری عمومیِ دست‌وپاگیر، بهینه‌سازی‌های EF مانند `AsNoTracking` و `Select` از دست نمی‌روند.\n"
                    "- **شاخه‌بندی، PR تمیز و Self-Review (`Git`):** پیش از شروع روی شاخهٔ تازه (`git switch -c fix/order-discount`) کار کن، تغییر را کوچک و متمرکز با پیام واضح (`feat:` / `fix:`) نگه دار، و قبل از Pull Request حتماً `dotnet test` را بزن و diff را خط‌به‌خط بررسی کن.\n"
                    "- **تفاوت `rebase` با `merge` و `revert` با `reset`:** برای مرتب‌سازی تاریخچهٔ شاخهٔ محلیِ خودت پیش از PR از `git rebase` بهره ببر اما روی شاخهٔ مشترک `main` تاریخچه را بازنویسی نکن؛ برای برگرداندن تغییر منتشرشده از `git revert` (ساخت کامیت خنثی‌کنندهٔ امن) و تنها برای اصلاح محلی پیش از Push از `git reset` استفاده کن.\n"
                    "- **تضاد ادغام و حادثهٔ لو رفتن راز (Secret):** هنگام `Merge Conflict` کد هر دو طرف را مقایسه کن و پس از ادغام دوباره کل تست‌ها را اجرا کن؛ اگر تصادفاً کلید API یا رمز در Git کامیت و Push شد، هیچ کامیت دومی آن را پاک نمی‌کند — فوراً کلید را در سرویس مقصد **Rotate / Revoke** کن.\n\n"
                    "### کی `CQRS` و `MediatR` عالی است و کی `Over-Engineering`؟\n\n"
                    "- **نکتهٔ حیاتی:** `CQRS` لزوماً به معنای داشتن دو دیتابیس مجزا نیست! در سطح کد، یعنی جداکردن کوئری‌های خواندنی (`AsNoTracking` + Projection) از فرمان‌های نوشتن (Domain Logic).\n"
                    "- **هشدار دربارهٔ `MediatR`:** اضافه کردن `MediatR` فقط برای یک CRUD ساده بدون `IPipelineBehavior` مشترک، صرفاً ردیابی کد (`Go to Definition`) را سخت می‌کند؛ زمانی از آن بهره ببر که ده‌ها Command دارای Validation، Logging یا Idempotency یکسان داری.\n\n"
                    "```csharp\n"
                    "using System;\n"
                    "using System.Threading;\n"
                    "using System.Threading.Tasks;\n"
                    "using MediatR;\n"
                    "using Microsoft.Extensions.DependencyInjection;\n"
                    "\n"
                    "var services = new ServiceCollection();\n"
                    "services.AddMediatR(cfg => cfg.RegisterServicesFromAssemblyContaining<ApplyCouponHandler>());\n"
                    "services.AddSingleton<ICouponPricer>(sp => new LoggingPricerDecorator(new VipCouponPricer()));\n"
                    "await using var sp = services.BuildServiceProvider();\n"
                    "\n"
                    "var mediator = sp.GetRequiredService<IMediator>();\n"
                    "decimal finalAmount = await mediator.Send(new ApplyCouponCommand(200m, \"VIP\"));\n"
                    "Console.WriteLine($\"FinalAmount={finalAmount}\");\n"
                    "\n"
                    "public interface ICouponPricer { decimal Apply(decimal price, string tier); }\n"
                    "public sealed class VipCouponPricer : ICouponPricer { public decimal Apply(decimal price, string tier) => tier == \"VIP\" ? price * 0.8m : price; }\n"
                    "public sealed class LoggingPricerDecorator(ICouponPricer inner) : ICouponPricer\n"
                    "{\n"
                    "    public decimal Apply(decimal price, string tier) { Console.WriteLine($\"Decorating:{tier}\"); return inner.Apply(price, tier); }\n"
                    "}\n"
                    "public sealed record ApplyCouponCommand(decimal Price, string Tier) : IRequest<decimal>;\n"
                    "public sealed class ApplyCouponHandler(ICouponPricer pricer) : IRequestHandler<ApplyCouponCommand, decimal>\n"
                    "{\n"
                    "    public Task<decimal> Handle(ApplyCouponCommand req, CancellationToken ct) => Task.FromResult(pricer.Apply(req.Price, req.Tier));\n"
                    "}\n"
                    "```\n"
                    "```output\n"
                    "Decorating:VIP\n"
                    "FinalAmount=160.0\n"
                    "```"
                ),
                "CommonMistake": "ارث‌بری عمیق برای افزودن لاگینگ به سرویس‌ها به‌جای ترکیب (`Decorator`)، یا تحمیل `MediatR` و پوشه‌های سنگین `CQRS` روی اندپوینت سادهٔ خواندن تنظیمات.",
                "ResumeIndex": 1,
                "SessionType": "Lesson",
                "EstimatedMinutes": 16,
                "ActivityIds": [],
            },
        ],
        "JobReady": {
            "IsFoundationPrimer": False,
            "EssentialPrerequisitesNote": "پیش‌نیاز اصلی: تسلط بر کالکشن‌ها و پیچیدگی زمانی (`CSJ12`)، طراحی قرارداد و DI (`CSJ07`) و تست‌نویسی (`CSJ25`).",
            "ProblemSolved": "آمادگی کامل برای چالش‌های زندهٔ الگوریتمی (`Live Coding`) و طراحی معماری تمیز بک‌اند بدون چرخاندن کل کد زیر چرخ‌دنده‌های انتزاع بی‌مورد.",
            "WhenNotToUse": "تحمیل `MediatR` یا الگوی `Factory` چندلایه برای یک سرویس که تنها یک پیاده‌سازی و یک مسیر تغییر دارد.",
            "ReviewDeepSummary": (
                "۱. در Live Coding ابتدا حالات مرزی (`empty`, `null`, duplicate) را روشن کن و سپس پیچیدگی `O(n^2)` را با `Dictionary`/`Stack`/`PriorityQueue` به `O(n)` یا `O(n log n)` برسان.\n"
                "۲. آرایه و `List<T>` به‌خاطر پیوستگی حافظه (`Cache Locality`) اغلب سریع‌تر از `LinkedList<T>` عمل می‌کنند.\n"
                "۳. `Decorator` رفتار متقاطع را بدون دست‌زدن به هسته اضافه می‌کند، `Factory`/`Keyed DI` انتخاب استراتژی را متمرکز می‌سازد و `CQRS` با `MediatR` وقتی ارزشمند است که Pipelineهای مشترک واقعی وجود داشته باشد."
            ),
            "RedFlags": [
                "پریدن مستقیم روی نوشتن `for` تو در تو در Live Coding بدون پرسیدن شرایط دادهٔ خالی، تکراری یا محدودهٔ اعداد",
                "انتخاب `LinkedList<T>` با این تصور که در عمل همیشه از `List<T>` سریع‌تر است (بی‌توجه به CPU Cache Miss)",
                "استفاده از `MediatR` برای هر دو اندپوینت سادهٔ CRUD فقط به عنوان لایهٔ پاس‌دهنده بدون PipelineBehavior مشترک",
            ],
            "Interview": {
                "Id": "CSJ26-INT-01",
                "ScenarioTitle": "Live Coding روی ترافیک سفارش: TwoSum بدون تکرار شاخص، بالانس پرانتز و Cache Locality",
                "MainQuestion": "در مرحلهٔ Live Coding از تو می‌خواهند اندیس دو قلم سفارش که جمع مبلغشان دقیقاً مساوی `target` است برگردانی (`TwoSum`) و یک مفسر فیلتر متنی با پرانتزهای `({[]})` را اعتبارسنجی کنی. پس از حل، مصاحبه‌کننده می‌پرسد: چرا با وجود اینکه `LinkedList<T>` حذف وسط را با `O(1)` انجام می‌دهد، اغلب برای کارهای واقعی `List<T>` یا `PriorityQueue<T, P>` سریع‌تر است؟",
                "Code": "// چرا اینجا اگر [3, 3] باشد و کل Dictionary اول پر شود باگ می‌خورد؟\nfor (int i = 0; i < nums.Length; i++)\n    for (int j = i + 1; j < nums.Length; j++)\n        if (nums[i] + nums[j] == target) return (i, j);",
                "FollowUps": [
                    "چطور با یک بار پیمایش `Dictionary` در `TwoSum` مشکل `[3, 3]` (`target = 6`) را بدون باگ استفادهٔ دو بار از یک اندیس حل می‌کنی؟",
                    "چه زمانی در .NET از `PriorityQueue<TElement, TPriority>` (Min-Heap) به‌جای `OrderBy` تکراری روی `List<T>` استفاده می‌کنیم؟",
                ],
                "ModelAnswer": (
                    "حلقهٔ تودرتو زمان اجرای `O(n^2)` دارد و روی صد هزار ورودی سرویس را می‌خواباند.\n"
                    "۱. **`TwoSum` یک‌پاسه (`O(n)`):** به‌ازای هر عضو `x = nums[i]` ابتدا چک می‌کنیم آیا `target - x` **قبلاً** درون `Dictionary<int, int>` ثبت شده است یا نه؛ اگر نبود، تازه `nums[i] -> i` را اضافه می‌کنیم. به این ترتیب هر جفت اندیس مختلف دقیقاً یک‌بار و بدون اشتباه در `[3, 3]` کشف می‌شود.\n"
                    "۲. **بالانس پرانتزها (`Stack<char>`):** هر علامت باز را `Push` و هر علامت بسته را با `Pop` تطبیق می‌دهیم و در پایان باید `stack.Count == 0` را چک کنیم.\n"
                    "۳. **چرایی `List<T>` vs `LinkedList<T>` (`Cache Locality`):** هر گرهٔ `LinkedList<T>` در آدرس پراکنده روی Heap می‌نشیند و خواندن متوالی آن باعث پرش‌های پیاپی حافظه (`Cache Miss`) و فشار GC می‌شود؛ درحالی‌که بافر پیوستهٔ آرایه/لیست کامل در خط کش CPU جا می‌گیرد.\n\n"
                    "**پاسخ پیگیری ۱ (`Single-Pass Check`):** چون جست‌وجوی `target - nums[i]` **قبل** از درج `nums[i]` انجام می‌شود، عنصر فعلی با خودش جمع نمی‌شود و در آرایهٔ `[3, 3]` هنگام `i = 1` عنصر `i = 0` پیدا و `(0, 1)` برگردانده می‌شود.\n\n"
                    "**پاسخ پیگیری ۲ (`PriorityQueue`):** وقتی در جریان مداوم ورودی و خروجی فقط «کم‌ترین یا فوری‌ترین» عنصر بعدی را می‌خواهی (`K` تای اول یا صف زمان‌بندی)، درج و برداشت از Heap برابر `O(log n)` است درحالی‌که سورت دوباره با `OrderBy` هر بار `O(n log n)` هزینه می‌گذارد."
                ),
                "Rubric": [
                    {"Criterion": "بهینه‌سازی `TwoSum` از `O(n^2)` به `O(n)` با چک قبل از درج در `Dictionary`", "Weight": 40, "RedFlagHint": "پاسخ فقط با `for` تو در تو یا اشتباه بازنویسی اندیس تکراری پیش از چک"},
                    {"Criterion": "تحلیل درست `Cache Locality` و تخصیص گره‌ها در مقایسهٔ `LinkedList<T>` با `List<T>`", "Weight": 30, "RedFlagHint": "تجویز `LinkedList<T>` به‌عنوان انتخاب سریع‌تر کلی به‌خاطر تئوری `O(1)`"},
                    {"Criterion": "بررسی انتهای خالی/بازماندهٔ استک (`stack.Count == 0`) در اعتبارسنجی پرانتز و کاربرد `PriorityQueue`", "Weight": 30, "RedFlagHint": "فراموش‌کردن بررسی `stack.Count == 0` پیش از `Pop` یا در پایان حلقه"},
                ],
            },
            "AdditionalInterviews": [
                {
                    "Id": "CSJ26-INT-02",
                    "ScenarioTitle": "جایگزینی وراثت چندسطحی و switch تودرتو با Decorator و Factory / Keyed DI",
                    "MainQuestion": "در سرویس محاسبهٔ قیمت `ShopCore` برای هر ترکیب «لاگ + کش + پرداخت عادی/VIP» زیرکلاس‌هایی مثل `CachedLoggedVipPricer : LoggedVipPricer` ساخته‌اند و یک متد `switch` ۴۰ خطی در کنترلر وضعیت کاربر را بررسی می‌کند. چگونه این طراحی شکننده را با الگوهای `Decorator` و `Factory` (`Keyed Services`) تمیز می‌کنی؟",
                    "Code": "public class CachedLoggedVipPricer : LoggedVipPricer { /* انفجار زیرکلاس‌ها! */ }",
                    "FollowUps": [
                        "تفاوت اصلی `Decorator` با `Proxy` چیست و در DI دات‌نت چطور یک Decorator را بدون چرخهٔ بی‌نهایت (`Circular Dependency`) ثبت می‌کنیم؟",
                        "چه زمانی به‌جای نوشتن یک کلاس `Factory` دستی، قابلیت بومی `Keyed Services` در `.NET 8+` کار را ساده‌تر می‌کند؟",
                    ],
                    "ModelAnswer": (
                        "انفجار زیرکلاس‌ها نتیجهٔ استفاده از **وراثت برای ترکیب قابلیت‌های مستقل (Cross-Cutting)** است.\n"
                        "۱. **الگوی `Decorator`:** یک رابط مثل `IPricer` تعریف می‌کنیم؛ `BasePricer` منطق پایه را دارد و `CachingPricerDecorator(IPricer inner)` و `LoggingPricerDecorator(IPricer inner)` رفتار کش و لاگ را دور هم می‌پیچند. حالا ترتیب و ترکیب آن‌ها هنگام استارت اپ قابل تنظیم است بی‌آنکه به هسته دست بزنیم.\n"
                        "۲. **الگوی `Factory` / `Keyed DI`:** انتخاب بین استراتژی عادی، همکار تجاری یا VIP به جای پخش `switch` در کنترلرها، در یک متد/سرویس Factory یا حل‌کنندهٔ `IKeyedServiceProvider` متمرکز می‌شود.\n\n"
                        "**پاسخ پیگیری ۱ (`Circular DI & Proxy`):** هدف `Proxy` کنترل دسترسی یا ارتباط دوردست روی یک شیء مشابه است، اما `Decorator` برای اضافه‌کردن رفتارهای لایه‌لایه به یک قرارداد طراحی می‌شود. در DI برای جلوگیری از چرخه، سرویس درونی را با `Keyed` یا `Func` و صریح به سازندهٔ Decorator پاس می‌دهیم (یا با `Scrutor` متد `Decorate<,>()` می‌نویسیم).\n\n"
                        "**پاسخ پیگیری ۲ (`Keyed DI` vs `Factory`):** اگر کلید انتخاب استراتژی هنگام اجرای همان درخواست مشخص می‌شود (`tier = request.Tier`) و چندین پیاده‌سازی مستقل روی یک اینترفیس داری، `AddKeyedScoped<IPricer, VipPricer>(\"VIP\")` جایگزین کامل کلاس Factory تکراری است."
                    ),
                    "Rubric": [
                        {"Criterion": "جایگزینی وراثت ترکیبی با `Decorator` و ترکیب `IPricer inner`", "Weight": 40, "RedFlagHint": "نگه‌داشتن زیرکلاس‌ها یا قراردادن لاگ/کش مستقیم درون سرویس دامنه"},
                        {"Criterion": "متمرکزکردن انتخاب استراتژی در `Factory` یا `Keyed Services`", "Weight": 35, "RedFlagHint": "تکرار `if/switch` بر اساس نوع مشتری درون چندین کنترلر"},
                        {"Criterion": "آگاهی از نحوهٔ جلوگیری از چرخهٔ ثبت DI هنگام رپ‌کردن سرویس", "Weight": 25, "RedFlagHint": "ثبت مستقیم خود Decorator روی همان Interface بدون رجوع به پیاده‌سازی پایه"},
                    ],
                },
                {
                    "Id": "CSJ26-INT-03",
                    "ScenarioTitle": "مرز واقعی CQRS + MediatR در برابر سرویس مستقیم و کنترل پیچیدگی",
                    "MainQuestion": "تیم برای یک میکروسرویس ۵ اندپوینتی، اجبار کرده تمام درخواست‌ها حتی `GET /api/health` و خواندن یک خط از جدول تنظیمات هم از طریق `MediatR` با پوشه‌های جداگانهٔ `Command`/`Handler`/`Validator` عبور کنند. در جلسهٔ بازبینی معماری چه استدلال فنی دربارهٔ مزایای واقعی `CQRS`/`MediatR` در برابر هزینهٔ ناوبری و `Over-Engineering` ارائه می‌دهی؟",
                    "Code": "// برای یک خواندن ساده بدون منطق متقاطع، لایهٔ اجباری:\nawait _mediator.Send(new GetAppVersionQuery(), ct);",
                    "FollowUps": [
                        "الگوی `CQRS` دقیقاً چیست و آیا برای اجرای آن حتماً به دو دیتابیس مجزا یا ابزار `MediatR` نیاز داریم؟",
                        "اینترفیس `IPipelineBehavior<TRequest, TResponse>` در `MediatR` چه ارزش منحصربه‌فردی می‌آورد که برای سرویس‌های بزرگ و پیچیده توجیه‌پذیر است؟",
                    ],
                    "ModelAnswer": (
                        "`MediatR` یک ابزارِ میانه برای اجرای الگوی Mediator است؛ خود `CQRS` نیست و نبودِ آن هم نشانهٔ ضعف معماری نیست.\n"
                        "۱. **هزینهٔ استفادهٔ بی‌مورد:** وقتی در یک اندپوینت ساده فقط داده می‌خوانی و هیچ Pipeline مشترکی نداری، پنهان‌کردن مسیر اجرا پشت `IMediator.Send(...)` باعث می‌شود با `Go to Definition` به متد هدف نرسی و فایل‌های تکراری زیاد شوند.\n"
                        "۲. **جایگاه طلایی `CQRS` + `MediatR`:** زمانی ارزش دارد که ده‌ها دستور نوشتن پیچیده با نیازهای متقاطع تکراری (مثل اعتبارسنجی یکپارچه، لاگ ممیزی، کنترل Idempotency و ثبت Outbox در تراکنش) داری.\n\n"
                        "**پاسخ پیگیری ۱ (`Core CQRS`):** CQRS یعنی تفکیک مدل نوشتن (`Command` با اعتبارسنجی و تغییر وضعیت) از مدل خواندن (`Query` سبک با `.AsNoTracking().Select(...)`). در ۹۰٪ سیستم‌ها روی یک دیتابیس واحد هم این تفکیک انجام می‌شود و نیازی به ابزار خاص ندارد.\n\n"
                        "**پاسخ پیگیری ۲ (`IPipelineBehavior`):** شبیه Middleware درون لایهٔ Application عمل می‌کند؛ تمام Commandها قبل و بعد از اجرا یکدست از Validation، Measure/Metrics و مدیریت تراکنش عبور می‌کنند بی‌آنکه درون تک‌تک هندلرها کد تکراری بنویسیم."
                    ),
                    "Rubric": [
                        {"Criterion": "تفکیک صحیح مفهوم معماری `CQRS` از کتابخانهٔ `MediatR`", "Weight": 35, "RedFlagHint": "یکی دانستن `CQRS` با اجبار به نصب `MediatR` یا استفاده از دو دیتابیس مجزا"},
                        {"Criterion": "تشخیص `Over-Engineering` در CRUD ساده در برابر ارزش `IPipelineBehavior` در دامین بزرگ", "Weight": 40, "RedFlagHint": "اجبار همهٔ اندپوینت‌ها به `MediatR` حتی وقتی هیچ Pipeline مشترکی نیست"},
                        {"Criterion": "ارائهٔ الگوی جایگزین مستقیم (Slice / Query Service سبک با Projection)", "Weight": 25, "RedFlagHint": "نبود جایگزین عملی برای مسیر خواندن سبک"},
                    ],
                },
            ],
        },
    }

    csj26_spec = {
        "briefing_minutes": 6,
        "interview_minutes": 22,
        "session_minutes": [16, 16],
        "core_question": "چگونه مسائل Live Coding را از `O(n^2)` به `O(n)` کاهش دهیم و کجا `Decorator`، `Factory` و `CQRS`/`MediatR` واقعاً ارزشمندند؟",
        "big_picture": "در کدنویسی زندهٔ `ShopCore` انتخاب ساختمان‌دادهٔ دقیق (`Dictionary`، `Stack`، `PriorityQueue`) سرعت الگوریتم را دگرگون می‌کند و الگوهای `Decorator` و `CQRS` کد را بدون وراثت شکننده منعطف می‌سازند.",
        "labs": LABS_CSJ25_26["CSJ26"],
        "rubric_links": {
            0: [(0, "CSJ26-LAB-01"), (0, "CSJ26-LAB-01"), (0, "CSJ26-LAB-02")],
            1: [(1, "CSJ26-LAB-04"), (1, "CSJ26-LAB-04"), (1, "CSJ26-LAB-04")],
            2: [(1, "CSJ26-LAB-05"), (1, "CSJ26-LAB-05"), (1, "CSJ26-LAB-05")],
        },
    }

    apply_modular_v4_to_lesson(csj25, assess_map, csj25_spec)
    apply_modular_v4_to_lesson(csj26, assess_map, csj26_spec)

    by_id["CSJ25"] = csj25
    by_id["CSJ26"] = csj26


def _enrich_existing_csharp(by_id: dict[str, dict]) -> None:
    # 1. CSJ02 S1: [Flags] enum + MemberwiseClone (Shallow vs Deep copy)
    csj02 = by_id["CSJ02"]
    if "[Flags]" not in csj02["Topics"]:
        csj02["Topics"] += "؛ کاربرد `[Flags] enum` و تفاوت کپی کم‌عمق (`MemberwiseClone`) با عمیق"
    s1_02 = csj02["Sessions"][1]["Text"]
    if "### `[Flags] enum` و دام کپی کم‌عمق (`MemberwiseClone`)" not in s1_02:
        csj02["Sessions"][1]["Text"] = s1_02 + (
            "\n\n### `[Flags] enum` و دام کپی کم‌عمق (`MemberwiseClone`)\n\n"
            "برای ترکیب چند مجوز هم‌زمان به‌جای ساخت ده‌ها `bool`، روی `enum` صفت **`[Flags]`** بگذار و مقادیر آن را با توان‌های `2` (`1, 2, 4`) تعریف کن؛ عملگر تک‌خط `|` (OR بیتی) به زبان ساده مثل روشن کردن هم‌زمان دو کلید چراغ در یک متغیر عمل می‌کند (`Read | Export`). "
            "همچنین دقت کن `MemberwiseClone()` یک کپی **کم‌عمق (Shallow Copy)** می‌سازد: فیلدهای `int` کپی می‌شوند اما رفرنسِ لیست‌ها و آرایه‌های درونی همچنان مشترک می‌ماند!\n\n"
            "```csharp\n"
            "using System;\n"
            "using System.Collections.Generic;\n"
            "\n"
            "var perms = OrderAccess.Read | OrderAccess.Export;\n"
            "var a = new ShallowBox { Code = \"A\", Items = [\"Monitor\"] };\n"
            "var b = a.ShallowClone();\n"
            "b.Items.Add(\"Mouse\"); // باگ: به خاطر Shallow Clone روی a هم اضافه شد!\n"
            "Console.WriteLine($\"CanExport={perms.HasFlag(OrderAccess.Export)} | SharedCount={a.Items.Count}\");\n"
            "\n"
            "[Flags] public enum OrderAccess { None = 0, Read = 1, Write = 2, Export = 4 }\n"
            "public sealed class ShallowBox\n"
            "{\n"
            "    public string Code { get; set; } = \"\";\n"
            "    public List<string> Items { get; set; } = [];\n"
            "    public ShallowBox ShallowClone() => (ShallowBox)MemberwiseClone();\n"
            "}\n"
            "```\n"
            "```output\n"
            "CanExport=True | SharedCount=2\n"
            "```"
        )

    # 2. CSJ03 S1: ReDoS, Timeout & [GeneratedRegex]
    csj03 = by_id["CSJ03"]
    if "GeneratedRegex" not in csj03["Topics"]:
        csj03["Topics"] += "؛ جلوگیری از حملهٔ `ReDoS` با `RegexOptions.NonBacktracking` و `[GeneratedRegex]`"
    s1_03 = csj03["Sessions"][1]["Text"]
    if "### امنیت عبارت منظم: خطر `ReDoS` و قدرت `[GeneratedRegex]`" not in s1_03:
        csj03["Sessions"][1]["Text"] = s1_03 + (
            "\n\n### امنیت عبارت منظم: خطر `ReDoS` و قدرت `[GeneratedRegex]`\n\n"
            "پترن‌های تودرتوی برگشتی (`(a+)+`) با یک ورودی مخرب می‌توانند CPU سرور را دقیقه‌ها در حلقهٔ Backtracking قفل کنند (**ReDoS**). "
            "برای جلوگیری، یا **`RegexOptions.NonBacktracking`** + **`matchTimeout`** بگذار، یا در .NET مدرن با Source Generator از **`[GeneratedRegex(...)]`** کمک بگیر تا الگوی کامپایل‌شده و بدون تخصیص اضافه داشته باشی (کلیدواژهٔ `partial` روی کلاس و متد به کامپایلر می‌گوید نیمهٔ دوم کدِ بهینه‌شده را موقع ساخت خودکار تولید کند).\n\n"
            "```csharp\n"
            "using System;\n"
            "using System.Text.RegularExpressions;\n"
            "\n"
            "var safeRx = new Regex(\"^ORD-[0-9]{4}$\", RegexOptions.NonBacktracking, TimeSpan.FromMilliseconds(50));\n"
            "Console.WriteLine($\"Match={safeRx.IsMatch(\"ORD-2026\")} | Gen={OrderCodeRegex.Pattern().IsMatch(\"ORD-9001\")}\");\n"
            "\n"
            "static partial class OrderCodeRegex\n"
            "{\n"
            "    [GeneratedRegex(\"^ORD-[0-9]{4}$\", RegexOptions.None, matchTimeoutMilliseconds: 50)]\n"
            "    public static partial Regex Pattern();\n"
            "}\n"
            "```\n"
            "```output\n"
            "Match=True | Gen=True\n"
            "```"
        )

    # 3. CSJ04 S0: checked vs unchecked overflow protection
    csj04 = by_id["CSJ04"]
    if "checked" not in csj04["Topics"]:
        csj04["Topics"] += "؛ کنترل سرریز عددی با `checked` در برابر `unchecked`"
    s0_04 = csj04["Sessions"][0]["Text"]
    if "### کنترل سرریز خاموش با `checked` در برابر `unchecked`" not in s0_04:
        csj04["Sessions"][0]["Text"] = s0_04 + (
            "\n\n### کنترل سرریز خاموش با `checked` در برابر `unchecked`\n\n"
            "در C# به‌طور پیش‌فرض محاسبات `int` در حالت `unchecked` اجرا می‌شوند؛ یعنی سرریز `int.MaxValue + 1` بی‌صدا عدد را به `int.MinValue` برمی‌گرداند! "
            "در محاسبات ظرفیت یا تعداد مالی، بلوک **`checked`** خطای صریح **`OverflowException`** پرتاب می‌کند.\n\n"
            "```csharp\n"
            "int top = int.MaxValue;\n"
            "int wrapped = unchecked(top + 1);\n"
            "bool threw = false;\n"
            "try { _ = checked(top + 1); }\n"
            "catch (OverflowException) { threw = true; }\n"
            "Console.WriteLine($\"WrappedNegative={wrapped < 0} | CheckedThrew={threw}\");\n"
            "```\n"
            "```output\n"
            "WrappedNegative=True | CheckedThrew=True\n"
            "```"
        )

    # 4. CSJ06 S2: Indexer (this[...]) and pointer to CSJ26 Design Patterns
    csj06 = by_id["CSJ06"]
    if "Indexer" not in csj06["Topics"]:
        csj06["Topics"] += "؛ تعریف `Indexer` (`this[...]`) و آمادگی برای الگوهای `Decorator`/`Factory`"
    s2_06 = csj06["Sessions"][2]["Text"]
    if "### تعریف `Indexer` (`this[...]`) در قرارداد کلاس‌ها" not in s2_06:
        csj06["Sessions"][2]["Text"] = s2_06 + (
            "\n\n### تعریف `Indexer` (`this[...]`) در قرارداد کلاس‌ها\n\n"
            "با **Indexer (`public string this[string key]`)** می‌توانی به کلاس یا مجموعه‌های سفارشی مثل آرایه یا `Dictionary` با `[...]` دسترسی مستقیم و کپسوله‌شده بدهی (و همین چندریختیِ اینترفیس پایهٔ الگوهای `Decorator` و `Factory` در فصل ۲۶ است).\n\n"
            "```csharp\n"
            "using System;\n"
            "using System.Collections.Generic;\n"
            "\n"
            "var bag = new OrderMetaBag();\n"
            "bag[\"channel\"] = \"Mobile\";\n"
            "Console.WriteLine($\"Channel={bag[\"channel\"]} | Missing={bag[\"coupon\"]}\");\n"
            "\n"
            "public sealed class OrderMetaBag\n"
            "{\n"
            "    private readonly Dictionary<string, string> _data = new(StringComparer.OrdinalIgnoreCase);\n"
            "    public string this[string key]\n"
            "    {\n"
            "        get => _data.GetValueOrDefault(key, \"N/A\");\n"
            "        set => _data[key] = value.Trim();\n"
            "    }\n"
            "}\n"
            "```\n"
            "```output\n"
            "Channel=Mobile | Missing=N/A\n"
            "```"
        )

    # 5. CSJ07 S2: IOptions<T> vs IOptionsSnapshot<T> vs IOptionsMonitor<T>
    csj07 = by_id["CSJ07"]
    if "IOptionsMonitor" not in csj07["Topics"]:
        csj07["Topics"] += "؛ الگوی پیکربندی **`IOptions<T>`**، **`IOptionsSnapshot<T>`** و **`IOptionsMonitor<T>`**"
    s2_07 = csj07["Sessions"][2]["Text"]
    if "### پیکربندی تایپ‌شده با `IOptions`، `IOptionsSnapshot` و `IOptionsMonitor`" not in s2_07:
        csj07["Sessions"][2]["Text"] = s2_07 + (
            "\n\n### پیکربندی تایپ‌شده با `IOptions`، `IOptionsSnapshot` و `IOptionsMonitor`\n\n"
            "تزریق مستقیم `IConfiguration[\"Shipping:Tax\"]` درون سرویس‌ها کد را شکننده و غیرقابل‌پایش می‌کند. با الگوی **Options Pattern**، "
            "هم ساختار تنظیمات تایپ‌شده است و هم بر اساس نیاز چرخهٔ عمر (`Singleton` vs Reload per request در فصل ۸ REST API) نسخهٔ دقیق را انتخاب می‌کنی:\n\n"
            "- **`IOptions<T>` (Singleton):** یک‌بار هنگام شروع خوانده می‌شود و تغییر `appsettings` بعد از اجرا را نمی‌بیند.\n"
            "- **`IOptionsSnapshot<T>` (Scoped):** در هر درخواست HTTP مقدار تازه می‌گیرد؛ هرگز درون سرویس `Singleton` تزریق نکن (`Captive Dependency`!).\n"
            "- **`IOptionsMonitor<T>` (Singleton):** با `.CurrentValue` همیشه آخرین مقدار را می‌خواند و از `.OnChange(...)` پشتیبانی می‌کند.\n\n"
            "```csharp\n"
            "using Microsoft.Extensions.DependencyInjection;\n"
            "using Microsoft.Extensions.Options;\n"
            "\n"
            "var sc = new ServiceCollection();\n"
            "sc.Configure<CheckoutLimits>(o => o.MaxItems = 25);\n"
            "using var sp = sc.BuildServiceProvider();\n"
            "var snap = sp.CreateScope().ServiceProvider.GetRequiredService<IOptionsSnapshot<CheckoutLimits>>();\n"
            "Console.WriteLine($\"MaxItems={snap.Value.MaxItems}\");\n"
            "\n"
            "public sealed class CheckoutLimits { public int MaxItems { get; set; } }\n"
            "```\n"
            "```output\n"
            "MaxItems=25\n"
            "```"
        )

    # 6. CSJ11 S1: Predicate<T> vs Func<T, bool>
    csj11 = by_id["CSJ11"]
    if "Predicate" not in csj11["Topics"]:
        csj11["Topics"] += "؛ فرق `Predicate<T>` با `Func<T, bool>`"
    s1_11 = csj11["Sessions"][1]["Text"]
    if "### مرز تاریخی `Predicate<T>` در برابر `Func<T, bool>`" not in s1_11:
        csj11["Sessions"][1]["Text"] = s1_11 + (
            "\n\n### مرز تاریخی `Predicate<T>` در برابر `Func<T, bool>`\n\n"
            "از نظر فنی هر دو یک متد با ورودی `T` و خروجی `bool` را نمایندگی می‌کنند، اما در کد جدید برای LINQ و APIها همیشه **`Func<T, bool>`** بنویس؛ "
            "`Predicate<T>` از .NET 2.0 آمده و بیشتر در متدهای خود `List<T>.FindAll` یا `Array.Exists` دیده می‌شود (نوع‌ها مستقیم به هم تبدیل نمی‌شوند مگر اینکه متد هدف یا لامبدا بازنویسی شود).\n\n"
            "```csharp\n"
            "using System;\n"
            "using System.Collections.Generic;\n"
            "\n"
            "var amounts = new List<decimal> { 50m, 120m, 300m };\n"
            "Predicate<decimal> isLargePred = x => x >= 100m;\n"
            "Func<decimal, bool> isLargeFunc = x => isLargePred(x);\n"
            "Console.WriteLine($\"FindAll={amounts.FindAll(isLargePred).Count} | FuncCheck={isLargeFunc(300m)}\");\n"
            "```\n"
            "```output\n"
            "FindAll=2 | FuncCheck=True\n"
            "```"
        )

    # 7. CSJ12 S1: Stack<T>, PriorityQueue<T, P>, LinkedList<T>
    csj12 = by_id["CSJ12"]
    if "PriorityQueue" not in csj12["Topics"]:
        csj12["Topics"] += "؛ کارکرد `Stack<T>`، `PriorityQueue<T, P>` و `LinkedList<T>` (`Cache Locality` پیش از فصل ۲۶)"
    s1_12 = csj12["Sessions"][1]["Text"]
    if "### `Stack<T>`، `PriorityQueue<TElement, TPriority>` و حقیقت `LinkedList<T>`" not in s1_12:
        csj12["Sessions"][1]["Text"] = s1_12 + (
            "\n\n### `Stack<T>`، `PriorityQueue<TElement, TPriority>` و حقیقت `LinkedList<T>`\n\n"
            "علاوه بر `Queue<T>` (صف FIFO)، برای پردازش آخرین-ورودی-اولین-خروجی از **`Stack<T>`** (LIFO) و برای صف‌های اولویت‌دار در .NET از **`PriorityQueue<TElement, TPriority>`** (مبتنی بر Min-Heap با `O(log n)`) استفاده کن. "
            "هرچند `LinkedList<T>` وقتی ارجاع `LinkedListNode<T>` را داری با `O(1)` حذف می‌کند، در عمل به‌دلیل پخش‌شدن گره‌ها در RAM و **Cache Miss** پردازنده اغلب از `List<T>` کندتر است (تمرین کامل در فصل ۲۶).\n\n"
            "```csharp\n"
            "using System.Collections.Generic;\n"
            "\n"
            "var stack = new Stack<string>();\n"
            "stack.Push(\"Step1\");\n"
            "stack.Push(\"Step2\");\n"
            "var queue = new PriorityQueue<string, int>();\n"
            "queue.Enqueue(\"Standard\", 5);\n"
            "queue.Enqueue(\"Critical\", 1);\n"
            "Console.WriteLine($\"Lifo={stack.Pop()} | TopPriority={queue.Dequeue()}\");\n"
            "```\n"
            "```output\n"
            "Lifo=Step2 | TopPriority=Critical\n"
            "```"
        )

    # 8. CSJ16 S1: Custom IEnumerable, Query Syntax, ToLookup, Aggregate, Chunk, Set operators & PLINQ
    csj16 = by_id["CSJ16"]
    if "ToLookup" not in csj16["Topics"]:
        csj16["Topics"] += "؛ سینتکس کوئری (`from/where/select`)، `ToLookup`، `Aggregate`، `Chunk`، عملگرهای مجموعه و `PLINQ`"
    s1_16 = csj16["Sessions"][1]["Text"]
    if "### Query Syntax، عملگرهای پیشرفته‌تر LINQ (`ToLookup`/`Aggregate`/`Chunk`) و `PLINQ`" not in s1_16:
        csj16["Sessions"][1]["Text"] = s1_16 + (
            "\n\n### Query Syntax، عملگرهای پیشرفته‌تر LINQ (`ToLookup`/`Aggregate`/`Chunk`) و `PLINQ`\n\n"
            "کامپایلر **Query Syntax (`from x in items where ... select ...`)** را در زمان کامپایل دقیقاً به Method Syntax تبدیل می‌کند؛ هر دو یک کار می‌کنند ولی Method Syntax برای `Chunk`، `DistinctBy`، `Aggregate` و `EF Core` رایج‌تر است.\n\n"
            "- **`ToLookup` vs `GroupBy`:** `GroupBy` تنبل است ولی `ToLookup` بلافاصله جدول ۱-به-چند را می‌سازد و برای کلیدهای ناموجود به‌جای خطا یک مجموعهٔ خالی می‌دهد.\n"
            "- **عملگرهای مجموعه و `PLINQ`:** متدهای `Union`، `Intersect` و `Except` با پیچیدگی `O(n)` روی مجموعه کار می‌کنند؛ **`AsParallel()` (`PLINQ`)** نیز فقط برای پردازش CPU-Bound سنگین (و هرگز نه برای I/O یا `EF Core`) مفید است.\n\n"
            "```csharp\n"
            "using System;\n"
            "using System.Globalization;\n"
            "using System.Linq;\n"
            "\n"
            "var orders = new[] { (Id: 1, Tier: \"VIP\", Amt: 100m), (Id: 2, Tier: \"Pro\", Amt: 50m), (Id: 3, Tier: \"VIP\", Amt: 150m) };\n"
            "var vipIdsQuery = from o in orders where o.Tier == \"VIP\" select o.Id;\n"
            "var lookup = orders.ToLookup(o => o.Tier, o => o.Amt);\n"
            "int chunks = orders.Chunk(2).Count();\n"
            "decimal folded = orders.Aggregate(0m, (sum, o) => sum + o.Amt);\n"
            "var commonTags = new[] { \"fast\", \"paid\" }.Intersect([\"paid\", \"vip\"]);\n"
            "Console.WriteLine($\"Q={string.Join(',', vipIdsQuery)} | LookupMissing={lookup[\"Free\"].Count()} | Chunks={chunks} | Fold={folded.ToString(\"0\", CultureInfo.InvariantCulture)} | Intersect={string.Join(',', commonTags)}\");\n"
            "```\n"
            "```output\n"
            "Q=1,3 | LookupMissing=0 | Chunks=2 | Fold=300 | Intersect=paid\n"
            "```"
        )

    # 9. CSJ19 S1: ExecutionContext vs SynchronizationContext & AsyncLocal<T>
    csj19 = by_id["CSJ19"]
    if "AsyncLocal" not in csj19["Topics"]:
        csj19["Topics"] += "؛ انتقال امن زمینه با `ExecutionContext` / `AsyncLocal<T>` در برابر `SynchronizationContext`"
    s1_19 = csj19["Sessions"][1]["Text"]
    if "### تفاوت `ExecutionContext` (`AsyncLocal<T>`) و `SynchronizationContext`" not in s1_19:
        csj19["Sessions"][1]["Text"] = s1_19 + (
            "\n\n### تفاوت `ExecutionContext` (`AsyncLocal<T>`) و `SynchronizationContext`\n\n"
            "`SynchronizationContext` تصمیم می‌گیرد ادامهٔ کد بعد از `await` روی چه تردی (مثل UI Thread در کلاینت یا ThreadPool بدون زمینه در ASP.NET Core) برگردد؛ اما **`ExecutionContext`** اطلاعات محیطی مثل `CorrelationId` درون **`AsyncLocal<T>`** را بین تمام `await`ها به‌صورت ایمن عبور می‌دهد حتی وقتی ترد عوض شود.\n\n"
            "```csharp\n"
            "using System;\n"
            "using System.Threading;\n"
            "using System.Threading.Tasks;\n"
            "\n"
            "var corr = new AsyncLocal<string>();\n"
            "corr.Value = \"REQ-778\";\n"
            "await Task.Yield();\n"
            "Console.WriteLine($\"PreservedAfterAwait={corr.Value}\");\n"
            "```\n"
            "```output\n"
            "PreservedAfterAwait=REQ-778\n"
            "```"
        )

    # 10. CSJ20 S1: TaskCompletionSource<T>(RunContinuationsAsynchronously)
    csj20 = by_id["CSJ20"]
    if "TaskCompletionSource" not in csj20["Topics"]:
        csj20["Topics"] += "؛ پل‌زدن رویدادهای قدیمی به async با `TaskCompletionSource` ایمن"
    s1_20 = csj20["Sessions"][1]["Text"]
    if "### پل‌زدن رویداد و کالبک با `TaskCompletionSource` (`RunContinuationsAsynchronously`)" not in s1_20:
        csj20["Sessions"][1]["Text"] = s1_20 + (
            "\n\n### پل‌زدن رویداد و کالبک با `TaskCompletionSource` (`RunContinuationsAsynchronously`)\n\n"
            "هرگاه می‌خواهی یک کالبک یا رویداد قدیمی را به `Task<T>` قابل `await` تبدیل کنی، از `TaskCompletionSource<T>` کمک بگیر؛ "
            "اما همیشه **`TaskCreationOptions.RunContinuationsAsynchronously`** را بفرست تا فراخوانندهٔ `TrySetResult` روی همان پشتهٔ خطا/قفل خود ادامهٔ کدِ `await`کننده را همگام اجرا و بن‌بست ایجاد نکند.\n\n"
            "```csharp\n"
            "using System.Threading.Tasks;\n"
            "\n"
            "var tcs = new TaskCompletionSource<string>(TaskCreationOptions.RunContinuationsAsynchronously);\n"
            "tcs.TrySetResult(\"CallbackReady\");\n"
            "Console.WriteLine(await tcs.Task);\n"
            "```\n"
            "```output\n"
            "CallbackReady\n"
            "```"
        )

    # 11. CSJ18 S1 & CSJ18-LAB-02: PostgreSQL Heap vs SQL Server Clustered Index, EF Core Modeling & Migrations
    csj18 = by_id["CSJ18"]
    if "Clustered Index" not in csj18["Topics"]:
        csj18["Topics"] += "؛ تفاوت PostgreSQL Heap و SQL Server Clustered Index، مدل‌سازی و Migrations در EF Core 10"
    s0_18 = csj18["Sessions"][0]["Text"]
    if "ObjectDisposedException" not in s0_18:
        csj18["Sessions"][0]["Text"] = (
            "> **به زبان ساده:** `IQueryable` مثل یک رسید آماده برای رفتن به دیتابیس است؛ تا وقتی با `ToListAsync()` اجرا نشود سراغ دیتابیس نمی‌رود. اگر این رسید را بعد از بسته شدن `using var db` برگردانی، برنامه با خطای **`ObjectDisposedException`** متوقف می‌شود.\n\n"
            + s0_18
        )
    s1_18 = csj18["Sessions"][1]["Text"]
    if "### ساختار `Clustered` در برابر `Non-Clustered Index` و متدهای مدرن EF Core 10" not in s1_18:
        csj18["Sessions"][1]["Text"] = s1_18 + (
            "\n\n### ساختار `Clustered`، تفاوت موتور PostgreSQL/SQL Server و Migrations در EF Core\n\n"
            "- **Clustered در SQL Server در برابر Heap در PostgreSQL:** در **SQL Server** ایندکس `Clustered` ترتیب فیزیکی سطرها را معمولاً روی Primary Key نگه می‌دارد (کلید تصادفی `Guid.NewGuid()` صفحه را تکه‌تکه می‌کند اما `long` ترتیبی یا `Guid.CreateVersion7()` مرتب است). در **PostgreSQL** سطرها پیش‌فرض به‌صورت بدون‌ترتیب (`Heap`) ذخیره می‌شوند و همهٔ ایندکس‌ها (`B-Tree`) با اشاره‌گر `CTID` غیرخوشه‌ای هستند (اگر ستون خواندنی در بخش `INCLUDE` باشد، `Key Lookup` هم حذف و **Covering Index** می‌شود).\n"
            "- **مدل‌سازی و Migration ایمن (`EF Core`):** تغییرات جداول را درون `OnModelCreating` با Fluent API بنویس و با دستورهای **`dotnet ef migrations add AddOrderIndex`** سپس **`dotnet ef database update`** اعمال کن (در انتشار بدون قطعی سرور، ستون جدید را اول Nullable بساز تا نسخهٔ در حال اجرای قبلی کرش نکند).\n"
            "- **EF Core 10 (`LeftJoin`/`RightJoin` و `Named Query Filters`):** دیگر لازم نیست برای `LEFT JOIN` یا `RIGHT JOIN` کوئری ناخوانای `SelectMany` + `DefaultIfEmpty` بنویسی؛ EF Core 10 متدهای مستقیم **`.LeftJoin(...)`** و **`.RightJoin(...)`** و **فیلترهای نام‌گذاری‌شده** (`.HasQueryFilter(\"SoftDelete\", ...)` و `.IgnoreQueryFilters([\"SoftDelete\"])`) را پشتیبانی می‌کند.\n"
        )

    # 12. CSJ00 Zero-Beginner Cleanup, Analogies, and VS Code + xUnit Onboarding Bridge
    cs00 = by_id["CSJ00"]
    cs00["Summary"] = "ساخت و اجرای اولین برنامهٔ C# از صفر مطلق؛ سپس با متغیر، شرط، متد، جست‌وجوی ایمن و اولین کلاس منطق سادهٔ فروشگاه را می‌نویسی."
    cs00["Topics"] = (
        "نصب .NET 10 و اولین برنامه در VS Code؛ متغیر، نوع دقیق پول (`decimal`)، شرط و `enum`؛ "
        "کامپایل و ساخت متد و حلقه؛ ایمنی `null` (`??`/`?.`)، جدول کلید-مقدار، اولین `class` و تست خودکار `xUnit`"
    )
    cs00["JobReady"]["WhenNotToUse"] = (
        "این فصل برای شروع از صفر است؛ تنها اگر می‌توانی برنامهٔ کنسول بسازی و با شرط، متد، حلقه، List، Dictionary و کلاس راحتی، می‌توانی مستقیم سراغ فصل ۱ (CSJ01) بروی."
    )
    cs00["JobReady"]["ProblemSolved"] = (
        "آماده‌سازی کامل کاربر صفرِ مطلق با مبانی واقعی C# (ساخت پروژه در ترمینال، نوع دقیق پول، شرط، حلقه، متد، لیست/دیکشنری، ایمنی `null`، اولین `class` و اجرای اولین تست `xUnit`) پیش از ورود به مباحث مصاحبه‌ای."
    )
    cs00["JobReady"]["ReviewDeepSummary"] = (
        "در مسیر معمول Roslyn کد را به IL و JIT هنگام اجرا به کد ماشین می‌برد. "
        "`var` نوع را در زمان کامپایل قفل می‌کند و `decimal` با پسوند `m` خطای اعشاری دودویی ندارد. "
        "`while`/`for`/`foreach` ابزارهای حلقه هستند، `??` و `?.` برای کنترل `null` به کار می‌روند، "
        "`Dictionary.TryGetValue` کلید غایب را بی‌خطا می‌خواند و `class` نقشهٔ ساخت شیء در برنامه است."
    )
    s0_00 = cs00["Sessions"][0]["Text"]
    s0_00 = (
        s0_00
        .replace("FirstTicket", "FirstOrder")
        .replace("تیکت ", "سفارش ")
        .replace("و برخلاف جاوااسکریپت پویا و بی‌نوع نیست", "و تا پایان برنامه روی همان نوع قفل می‌ماند (برای شروع اگر نوع را صریح مثل `int` بنویسی خواناتر است)")
        .replace("OrderState.Open", "OrderState.Pending")
        .replace("enum OrderState { Unknown = 0, Open = 1, Closed = 2 }", "enum OrderState { Unknown = 0, Pending = 1, Paid = 2 }")
        .replace(
            "فایل `Program.cs` را در ویرایشگر (مثل `VS Code`، `Visual Studio` یا `Rider`) باز کن، متن پیش‌فرض `Hello, World!` را با کد خودت جایگزین و ذخیره کن و سپس `dotnet run` را بزن تا برنامه ساخته و اجرا شود.",
            "ویرایشگر **`VS Code`** (همراه افزونهٔ رسمی **`C# Dev Kit`**) را باز کن، فایل `Program.cs` را انتخاب نما، متن پیش‌فرض را با کد خودت جایگزین و ذخیره (`Ctrl + S`) کن؛ سپس در ترمینال داخلی (`Ctrl + ~` زیر `Esc`) فرمان `dotnet run` را بزن تا اجرا شود.",
        )
        .replace(
            "\n- **`DateTimeOffset`:** نوع ثبت زمان با **آفست (Offset: اختلاف ساعتی با زمان مرجع جهانی مثل `+03:30`)** دقیق؛ برای زمان لحظه‌ای سرور از `DateTimeOffset.UtcNow` (زمان جهانی UTC مستقل از ساعت محلی سرور یا سرور دیگر) استفاده کن.",
            "",
        )
    )
    if "علامت نقطه" not in s0_00:
        s0_00 += (
            "\n\n> **به زبان ساده برای تازه‌کارها:** علامت نقطهٔ `.` در `Console.WriteLine` مثل باز کردن کشوی ابزارهای یک شیء است؛ و علت وجود `decimal` کنار `double` این است که کامپیوتر `double` را در مبنای ۲ نگه می‌دارد و ممکن است برای پول جمع `0.1 + 0.2` دقیقاً `0.3` نشود، ولی `decimal` در مبنای ۱۰ برای حساب مالی دقیق طراحی شده است."
        )
    if "خواندن اولین خطای کامپایل" not in s0_00:
        s0_00 += (
            "\n\n### خواندن اولین خطای کامپایل در ۳ ثانیه\n\n"
            "اگر سمی‌کالن `;` جا بیفتد یا نام متغیری اشتباه تایپ شود، برنامه اجرا نمی‌شود و پیغامی شبیه `Program.cs(12,5): error CS1002: ; expected` می‌بینی: دو عدد داخل پرانتز یعنی **فایل `Program.cs` خط `12` ستون `5`** و متن انتهایی علت خطا (نبود `;`) را می‌گوید."
        )
    cs00["Sessions"][0]["Text"] = s0_00

    s1_00 = cs00["Sessions"][1]["Text"]
    s1_00 = (
        s1_00
        .replace("TKT-{id}", "ORD-{id}")
        .replace("TKT-405", "ORD-405")
        .replace(
            "### از فایل C# تا اجرای ماشین (`Roslyn` → `IL` → `CLR` / `JIT`)\n\n"
            "در مسیر استاندارد .NET، هنگام ساخت برنامه کامپایلر C# یعنی **Roslyn** قواعد و نوع‌ها را چک می‌کند و کد را به زبان میانی **IL** (در فایل `.dll`) تبدیل می‌نماید. هنگام اجرا، محیط **CLR** حافظه را مدیریت می‌کند و **JIT** متدهای لازم را به کد ماشین پردازنده ترجمه می‌کند.\n\n"
            "اگر یک `;` را فراموش کنی، **خطای کامپایل** می‌گیری و برنامه اصلاً ساخته نمی‌شود؛ اما در روش اختیاری **`Native AOT`** به‌جای کامپایل لحظه‌ای JIT، کل برنامه پیش از اجرا به کد بومی دستگاه تبدیل می‌شود.",
            "### پشت صحنهٔ یک `dotnet run` در ۲۰ ثانیه\n\n"
            "وقتی `dotnet run` را می‌زنی، کامپایلر **Roslyn** ابتدا خطاهای نگارشی را می‌گیرد و کد را به زبان میانی (**IL**) می‌برد؛ سپس محیط **CLR / JIT** آن را به کد ماشین تبدیل و اجرا می‌کند (روش پیشرفتهٔ `Native AOT` که در فصل ۲۶ می‌بینیم کل ترجمه را پیش از اجرا تمام می‌کند).",
        )
    )
    if "آشنایی با ویرایشگر `VS Code` و تست خودکار `xUnit`" not in s1_00:
        s1_00 += (
            "\n\n### آشنایی با `ShopCore`، ویرایشگر `VS Code`، دیباگ و تست خودکار `xUnit`\n\n"
            "از پایان همین جلسه وارد اولین آزمایشگاه واقعی در مخزن `samples/ShopCore` می‌شوی (با `git clone` مخزن را بگیر یا اگر Git نداری فایل ZIP آن را دانلود و باز کن):\n\n"
            "- **ساختار پروژه (`.csproj` و `.slnx`) و ترمینال:** پوشهٔ `samples/ShopCore` را در `VS Code` (با افزونهٔ `C# Dev Kit`) باز کن و با `Ctrl + ~` ترمینال داخلی را بیاور؛ فایل `.csproj` فهرست پکیج‌های آماده (**NuGet**) هر پروژه و فایل `.slnx` فهرست پروژه‌های کنار هم است.\n"
            "- **دیباگ ۵ ثانیه‌ای (`F9` / `F5` / `F10`) و خواندن Stack Trace:** کنار هر خط با **`F9`** نقطهٔ توقف بگذار، با **`F5`** اجرا کن و با **`F10`** خط‌به‌خط مقدار متغیرها را ببین؛ اگر برنامه در اجرا خطا داد، **Stack Trace** ردپای متدها را چاپ می‌کند — همیشه از **بالاترین خط مربوط به کد خودت** شروع کن.\n"
            "- **`xUnit` و فرمان `dotnet test --filter ...`:** `[Fact]` سناریوی تست خودکار است و `Assert.Equal(expected, actual)` درستی خروجی را می‌سنجد؛ در پوشهٔ `samples/ShopCore` با فرمانی مثل `dotnet test tests/ShopCore.Tests --filter CSJ00Lab01InitialTests` تست‌ها در چند ثانیه اجرا می‌شوند."
        )
    cs00["Sessions"][1]["Text"] = s1_00

    s2_00 = cs00["Sessions"][2]["Text"]
    s2_00 = s2_00.replace(
        "(نه عدد صفر!) تا برای آرایهٔ همه‌منفی مثل `[-5, -2]` هم نتیجه درست بماند.",
        "(نه عدد صفر یا `int.MinValue` یعنی کمترین عدد صحیح حدود `-۲ میلیارد`) تا برای آرایهٔ همه‌منفی مثل `[-5, -2]` هم نتیجه درست بماند.\n\nهمچنین دقت کن برای ساخت آرایه سه شکل `int[] a = { 1, 2 }`، `new int[] { 1, 2 }` و شکل جدید `[1, 2]` همگی یک معنا دارند.",
    )
    cs00["Sessions"][2]["Text"] = s2_00

    # Deduplicate repetitive opening recaps in CSJ01..CSJ08 & add concise bridges
    s0_01 = by_id["CSJ01"]["Sessions"][0]["Text"]
    s0_01 = s0_01.replace(
        "متغیر نوع مرجعی مثل `OrderPoint` راه دسترسی به نمونه را نگه می‌دارد. انتساب آن راه دسترسی را کپی می‌کند و هر دو متغیر به همان نمونه می‌رسند. انتساب متغیر نوع مقداری مثل `PointValue` فیلدها را کپی می‌کند. اگر فیلد خودش مرجع باشد، همان مرجع کپی می‌شود. Stack فضای اجرای فراخوانی‌ها و Managed Heap فضای معمول اشیای مدیریت‌شده است. برای پیش‌بینی کد اول رفتار انتساب را دنبال کن. محل دقیق نگهداری به جایگاه داده و بهینه‌سازی‌های زمان اجرا وابسته است.\n\n",
        "در خروجی بالا می‌بینی که تغییر `classCopy.X` روی `classOriginal` اثر گذاشت، اما تغییر `structCopy.X` شیء اول را دست‌نخورده نگه داشت؛ جدول زیر دلیل اصلی آن را روشن می‌کند.\n\n",
    )
    by_id["CSJ01"]["Sessions"][0]["Text"] = s0_01

    s1_01 = by_id["CSJ01"]["Sessions"][1]["Text"]
    s1_01 = s1_01.replace(
        "### از نوع مشخص به object\n\n"
        "`object` نوع پایهٔ رایج در .NET است. وقتی `int` را در متغیر `object` می‌گذاری، یک شیء حاوی کپی عدد می‌سازی. به این تبدیل boxing می‌گویند. `(int)boxed` برای مقدار جعبه‌شدهٔ نوع `int` آن را باز می‌کند. نوع درخواست‌شده باید همان نوع داخل جعبه باشد. برای نمونه، `(long)boxed` روی `int` جعبه‌شده استثنا می‌دهد.\n\n"
        "`interface` قراردادی برای کاری است که نوع انجام می‌دهد. تبدیل struct به متغیری با نوع یک interface هم معمولاً کپی جعبه‌شده می‌سازد. در `IEquatable<T>`، `T` نوع طرف دیگر مقایسه است. اینترفیس و ژنریک‌ها در CSJ06 و CSJ10 کامل‌تر می‌آیند.\n\n",
        "### از نوع مشخص به `object` (`interface` در فصل ۶ و ژنریک `<T>` در فصل ۱۰)\n\n"
        "پیش از کد، همین یک قاعده را در ذهن داشته باش که `object` ریشهٔ همهٔ نوع‌هاست و در `IEquatable<T>` حرف `T` نوع طرف مقابل مقایسه را مشخص می‌کند؛ حالا ببین کپی‌شدن `int` درون `object` چه رفتار مستقلی می‌سازد:\n\n",
    )
    by_id["CSJ01"]["Sessions"][1]["Text"] = s1_01

    s0_03 = by_id["CSJ03"]["Sessions"][0]["Text"]
    s0_03 = s0_03.replace(
        "### تغییر متن و تغییر متغیر\n\n"
        "`string` متن را نگه می‌دارد. پس از ساخته‌شدن یک شیء رشته، کاراکترهای آن تغییر نمی‌کنند. برای مثال `var a = \"vip\"; var b = a; a = a.ToUpperInvariant();` مقدار جدیدی به `a` می‌دهد و `b` هنوز `\"vip\"` است. برای افزودن قطعه‌های فراوان، `StringBuilder` یک ظرف قابل‌تغییر می‌دهد. `Append` متن را اضافه می‌کند و `ToString()` رشتهٔ نهایی را تحویل می‌دهد. ظرفیت اولیه تنها یک تخمین است.\n\n",
        "",
    )
    by_id["CSJ03"]["Sessions"][0]["Text"] = s0_03

    # 13. CSJ02 Symbol Gaps (CS0111, CS8872, ReferenceEquals, ComplexProperty, OwnsOne)
    cs02 = by_id["CSJ02"]
    s1_02 = cs02["Sessions"][1]["Text"]
    if "ComplexProperty" not in s1_02:
        cs02["Sessions"][1]["Text"] = s1_02 + (
            "\n\n### تلهٔ برابری کالکشن درون `record` (`CS0111` / `CS8872`) و مدل در EF Core\n\n"
            "- **قانون `ReferenceEquals` و خطاهای کامپایل `record`:** اعضای `record` با مقایسه‌گر پیش‌فرض نوعشان سنجیده می‌شوند؛ پس دو `List<string>` حتی با مقدار یکسان از نظر `ReferenceEquals` یکی نیستند. اگر خودت برابری سفارشی می‌نویسی، مراقب باش کامپایلر از قبل `Equals(object?)` را می‌سازد و بازنویسی‌اش خطای **`CS0111`** می‌دهد؛ راه درست نوشتن `public virtual bool Equals(MyRecord? other)` (بدون `virtual` روی رکورد غیر-`sealed` خطای **`CS8872`** می‌دهد) در کنار `GetHashCode()` است.\n"
            "- **Value Object در EF Core:** برای نگاشت یک مدل مقداری تغییرناپذیر داخل همان جدول در EF Core 8/10 از **`ComplexProperty`** به‌جای الگوی قدیمی‌تر **`OwnsOne`** (که گاهی شکنندگی کلید پنهان دارد) کمک بگیر."
        )

    # 14. CSJ03 Deduplicate S1 + CryptographicOperations.FixedTimeEquals + MemoryExtensions.Split
    s1_03 = by_id["CSJ03"]["Sessions"][1]["Text"]
    s1_03 = s1_03.replace(
        "### املای داده و نبود داده\n\n"
        "فرهنگ (Culture) مجموعه‌ای از قواعد زبانی مانند مرتب‌سازی و تبدیل بزرگی یا کوچکی حروف است. برای شناسهٔ ماشینی با قرارداد بدون حساسیت به بزرگی و کوچکی، `OrdinalIgnoreCase` انتخاب قابل پیش‌بینی است. برای متن نمایشی قواعد زبان کاربر ممکن است مهم باشند. `string?` اجازهٔ بیان مقدار غایب را به تحلیل کامپایلر می‌دهد. `!` فقط هشدار را خاموش می‌کند. `if (text is null)` مقدار را در زمان اجرا بررسی می‌کند.\n\n",
        "",
    )
    if "CryptographicOperations.FixedTimeEquals" not in s1_03:
        s1_03 += (
            "\n\n> **مقایسهٔ امن و برش بدون حافظه:** برای مقایسهٔ کلید یا امضای محرمانه به‌جای `==` از **`CryptographicOperations.FixedTimeEquals`** استفاده کن تا حملهٔ زمانی بسته شود؛ همچنین برای برش رشته‌های پرترافیک بدون آرایه‌سازی با `MemoryExtensions.Split` روی `ReadOnlySpan<char>` آشنا می‌شویم (تکمیل در فصل ۲۴)."
        )
    by_id["CSJ03"]["Sessions"][1]["Text"] = s1_03

    # 15. CSJ04 Deduplicate S0/S1 + DateTime.UtcNow & DST IsAmbiguousTime / IsInvalidTime typo fix
    s0_04 = by_id["CSJ04"]["Sessions"][0]["Text"]
    s0_04 = s0_04.replace(
        "### مقدار، نمایش، گرد کردن\n\n"
        "`decimal total = 19.95m;` مقدار عددی را می‌سازد. وقتی همان مقدار در فایل یا صفحه دیده می‌شود، ممکن است با `19.95` یا `19,95` نمایش داده شود. قواعد نمایش با `CultureInfo` مشخص می‌شوند. Parse تبدیل متن به مقدار است، Format تبدیل مقدار به متن. برای دادهٔ ماشین، فرهنگ ثابت را با قرارداد ورودی یکی کن. برای متن کاربر، فرهنگ مورد توافق با رابط کاربری را به کار ببر. تعداد رقم و زمان گرد کردن مبلغ هم باید از قانون محصول بیاید.\n\n",
        "پیش از شروع: **`Parse`** یعنی تبدیل متن به عدد و **`Format`** یعنی تبدیل عدد به متن با قواعد **`CultureInfo`**؛ حالا ببین چرا برای پول فقط `decimal` درست است.\n\n",
    )
    by_id["CSJ04"]["Sessions"][0]["Text"] = s0_04

    s1_04 = by_id["CSJ04"]["Sessions"][1]["Text"]
    s1_04 = s1_04.replace(
        "### زمان محلی و ساعت قابل‌آزمایش\n\n"
        "ساعت ۹ برلین و ساعت ۹ تهران ساعت محلی‌اند. Offset فاصلهٔ ساعت محلی از UTC در یک لحظه است، مثل `+02:00`. برای یک رویداد ثبت‌شده، `DateTimeOffset` لحظه و Offset را نگه می‌دارد. برای قرار تکراری آینده، روز و ساعت محلی و شناسهٔ منطقه را نگه دار تا قواعد متغیر منطقه اعمال شوند. زمان مبهم یا نامعتبرِ حوالی تغییر ساعت رسمی به سیاست مشخص نیاز دارد. `TimeProvider` ساعت را به وابستگی ورودی تبدیل می‌کند تا بتوانی زمان را در آزمون ثابت بگذاری.\n\n",
        "",
    )
    if "IsAmbiguousTime" not in s1_04:
        s1_04 += (
            "\n\n- **مقایسهٔ `DateTime.UtcNow` با `DateTimeOffset.UtcNow`:** همیشه `DateTimeOffset.UtcNow` را ترجیح بده چون Offset صریح را نگه می‌دارد و در سریال‌سازی مبهم نمی‌شود.\n"
            "- **ساعت مبهم یا ناموجود در DST:** حین تبدیل ساعت محلی آینده با `TimeZoneInfo` قبل از تبدیل حتماً دو متد **`TimeZoneInfo.IsAmbiguousTime`** (ساعت تکراری بازگشت پاییزی) و **`TimeZoneInfo.IsInvalidTime`** (ساعت حذف‌شده در جهش بهاری) را بررسی کن تا خطای تبدیل رخ ندهد."
        )
    by_id["CSJ04"]["Sessions"][1]["Text"] = s1_04

    # 16. CSJ05 Deduplicate S0/S1 + beforefieldinit & required/init FAQ
    cs05 = by_id["CSJ05"]
    cs05["Sessions"][0]["Text"] = cs05["Sessions"][0]["Text"].replace(
        "### عضو نمونه و عضو مشترک نوع\n\n"
        "اگر `order1.Priority` و `order2.Priority` جداگانه عوض می‌شوند، `Priority` عضو هر نمونه است. `OrderLimits.BuiltInLimit` می‌تواند یک عضو `static` متعلق به خود نوع باشد. `const` مقدار ثابت زمان کامپایل را تعریف می‌کند. `static readonly` هنگام راه‌اندازی نوع مقدار می‌گیرد و پس از آن دوباره به فیلد مقدار نمی‌دهی.\n\n"
        "اسمبلی فایل یا واحد ساخته‌شده‌ای است که پروژهٔ دیگر می‌تواند به آن ارجاع بدهد. در دو اسمبلی جداگانه، جابه‌جایی DLL می‌تواند یک فیلد static readonly را عوض کند ولی مصرف‌کنندهٔ const مقدار قدیمی جاساز‌شده در خودش را دارد.\n\n",
        "نکتهٔ پایه: اگر `Priority` مال هر شیء جداگانه باشد عضو نمونه است، و اگر متعلق به کل نوع باشد با `static` تعریف می‌شود؛ همچنین **اسمبلی (`.dll`)** فایل کامپایل‌شدهٔ یک پروژه است که پروژه‌های دیگر به آن ارجاع می‌دهند.\n\n",
    )
    if "beforefieldinit" in cs05["Sessions"][0]["Text"] and "بهینه‌سازی رانتایم" not in cs05["Sessions"][0]["Text"]:
        cs05["Sessions"][0]["Text"] = cs05["Sessions"][0]["Text"].replace(
            "نوشتن صریح `static Constructor` ویژگی `beforefieldinit` را هم غیرفعال می‌کند",
            "\n\nنوشتن صریح `static Constructor` قانون `beforefieldinit` (بهینه‌سازی رانتایم که اجازه می‌دهد مقدار فیلدهای `static` زودتر از اولین خط کد آماده شوند) را هم غیرفعال می‌کند",
        )
    s1_05 = cs05["Sessions"][1]["Text"]
    s1_05 = s1_05.replace(
        "### ساختن شیء با ویژگی‌های مشخص\n\n"
        "در `new OrderPolicy { Name = \"VIP\" }`، بخش آکولاد ویژگی‌های نمونه را هنگام ایجاد مقداردهی می‌کند. `init` اجازهٔ مقداردهی در مرحلهٔ ساخت می‌دهد. `required` در استفادهٔ عادی از سازنده، مشخص‌کردن مقدار را از فراخواننده می‌خواهد. هیچ‌کدام محتوای شیئی را که در ویژگی قرار گرفته کنترل نمی‌کنند. `required string Name` برای رشتهٔ خالی همچنان باید با قانون برنامه بررسی شود.\n\n",
        "",
    ).replace(
        "required همراه init در ساخت معمولی، مشخص‌کردن ویژگی را اجباری می‌کند. اعتبار مقدار را جدا بررسی کن. ",
        "دقت کن `required` فقط زمان کامپایل پرشدن هنگام `new` را تضمین می‌کند و محتوای رشتهٔ خالی را نمی‌سنجد؛ ",
    )
    cs05["Sessions"][1]["Text"] = s1_05

    # 17. CSJ07 Deduplicate S0/S2 + IServiceScopeFactory bridge + ChangeTracker/ExecuteDeleteAsync/Select + Scenario Align
    cs07 = by_id["CSJ07"]
    cs07["Sessions"][0]["Text"] = (
        cs07["Sessions"][0]["Text"]
        .replace(
            "Transient هنگام دریافت دوباره نمونهٔ تازه می‌دهد. Scoped در هر محدوده یک نمونه دارد؛ در وب معمولاً محدوده یک درخواست است. Singleton در ظرف ثبت‌کننده یک نمونهٔ مشترک دارد و باید برای دسترسی هم‌زمان مناسب باشد. Singleton نباید نمونهٔ Scoped را در خودش نگه دارد. «کلید» در Keyed Services برای انتخاب یک پیاده‌سازی است و عمر آن را ثبت Scoped، Singleton یا Transient مشخص می‌کند.\n\n",
            "خلاصهٔ سه طول عمر DI پیش از ادامه: **`Transient`** در هر بار درخواست یک نمونهٔ تازه می‌سازد، **`Scoped`** در طول یک درخواست HTTP همان یک نمونه را مشترک نگه می‌دارد، و **`Singleton`** در کل عمر برنامه یک نمونهٔ واحد برای همه دارد (پس هرگز سرویس `Scoped` مثل `DbContext` را درون `Singleton` نگذار).\n\n",
        )
        .replace(
            "اگر کارگر پس‌زمینه به سرویس Scoped نیاز دارد، برای هر عملیات محدوده‌ای بساز و سرویس را از همان محدوده بگیر.",
            "اگر کارگر پس‌زمینه (`Singleton`) به سرویس `Scoped` نیاز دارد، به‌جای تزریق مستقیمِ سرویس، **`IServiceScopeFactory`** را تزریق کن و برای هر کار یک Scope بساز: `await using var scope = scopeFactory.CreateAsyncScope();` تا سرویس را امن از `scope.ServiceProvider` بگیری.",
        )
    )
    cs07["Sessions"][2]["Text"] = (
        cs07["Sessions"][2]["Text"]
        .replace(
            "### یک سؤال دربارهٔ مرز\n\n"
            "اگر رابطی فقط نام متدهای همان کتابخانه را با یک لایهٔ انتقال تکرار می‌کند، دنبال مسئولیت عملی آن بگرد. عملی مثل «سفارش‌های باز را برای داشبورد بخوان» می‌تواند مرز کوچکی برای برنامه باشد. `DbContext` شیئی از EF Core برای ساخت پرس‌وجو و ثبت تغییرات پایگاه داده است. `IQueryable<T>` پرس‌وجو را قبل از اجرا توصیف می‌کند؛ `ToListAsync` آن را اجرا و نتیجه را در لیست نگه می‌دارد.\n\n",
            "",
        )
        .replace(
            "- امکانات حیاتی مثل `.AsNoTracking()` (خواندن سریع بدون ردیابی — فصل ۱۸)، `.ExecuteUpdateAsync()` یا `Include` را از دسترس مخفی می‌کند.",
            "- امکانات حیاتی مثل `.AsNoTracking()` (خواندن سریع بدون ردیابی **`ChangeTracker`** — فصل ۱۸)، انتخاب سبک ستون‌ها با **`.Select(...)`** و حذف یا ویرایش مستقیم در SQL با **`.ExecuteDeleteAsync(...)`** / **`.ExecuteUpdateAsync(...)`** را مخفی می‌کند.",
        )
    )
    if cs07["JobReady"].get("AdditionalInterviews"):
        iv7_1 = cs07["JobReady"]["AdditionalInterviews"][0]
        iv7_1["MainQuestion"] = iv7_1["MainQuestion"].replace("کلاس `PaymentProcessor`", "کلاس پردازشگر پرداخت")

    # 18. CSJ08, CSJ10, CSJ13, CSJ19, CSJ23, CSJ24 Simple Beginner Analogies + CSJ08 ExpandoObject bridge & dedup
    cs08 = by_id["CSJ08"]
    cs08["Sessions"][0]["Text"] = (
        cs08["Sessions"][0]["Text"]
        .replace(
            "### ردگیری مقدار از محل فراخوانی\n\n"
            "در انتقال معمولی، متد یک کپی از مقدار پارامتر می‌گیرد. برای نوع مرجعی، این کپی همان شیء را قابل دسترسی می‌کند. `ref` به متد اجازهٔ خواندن و نوشتن متغیر موجود فراخواننده را می‌دهد. `out` خروجی است و متد باید قبل از بازگشت آن را مقداردهی کند. `in` دریافت‌کنندهٔ خواندنی برای پارامتر می‌دهد. اگر فراخوانی با یک عبارت موقت باشد، کامپایلر می‌تواند محل موقتی بسازد. نسخهٔ سادهٔ `int.TryParse` در CSJ00 نمونه‌ای از `out` بود.\n\n",
            "یادآوری: در حالت عادی پارامتر کپی می‌شود (`int.TryParse` در `CSJ00` نمونهٔ آمادهٔ `out` بود)؛ جدول زیر نقش دقیق هر سه اصلاحگر را روشن می‌کند.\n\n",
        )
        .replace(
            "راه‌حل مدرن استفاده از DTO یا **`JsonElement`** و **`JsonNode`** (ساختارهای امن خواندن JSON در `System.Text.Json` — فصل ۱۵، مثل `payload.GetProperty(\"code\").GetString()`) است.",
            "در کدهای قدیمی گاهی **`ExpandoObject`** را برای افزودن پویای فیلدها درون `dynamic` می‌بینی، اما در `.NET 10` استفاده از DTO، `Dictionary<string, object?>` یا **`JsonElement`** و **`JsonNode`** (ساختارهای امن خواندن JSON در `System.Text.Json` — فصل ۱۵، مثل `payload.GetProperty(\"code\").GetString()`) امن و بدون خطای زمان اجراست.",
        )
    )
    analogies = [
        ("CSJ08", 0, "> **به زبان ساده (`ref`/`out`/`in`):** این سه کلیدواژه دربارهٔ چگونگی فرستادن متغیر به متد هستند: `ref` اجازهٔ خواندن و تغییر هم‌زمان می‌دهد، `out` یعنی متد باید حتماً قبل از خروج مقدار جدید تولید کند، و `in` یعنی «بخوان ولی تغییر نده».\n\n"),
        ("CSJ10", 1, "> **به زبان ساده (`Variance` با `out`/`in`):** اگر جعبه‌ای فقط برای **بیرون‌دادن** میوه باشد (`out`)، می‌توانی جعبهٔ سیب را جای جعبهٔ میوه تحویل بدهی؛ ولی اگر قرار است **توش چیزی اضافه شود** (`List<T>`)، اجازه ندارد تا اشتباهاً پرتقال داخل جعبهٔ سیب نیفتد.\n\n"),
        ("CSJ13", 0, "> **به زبان ساده (نسل‌های `GC`):** ابزار جمع‌آوری زباله (`GC`) اشیای موقت تازه‌ساخته‌شده را در سطل سریع `Gen0` مرتب و سریع پاک می‌کند تا مجبور نشود مدام کل حافظهٔ اشیای ماندگار (`Gen2` یا بافرهای بزرگ `LOH`) را بگردد.\n\n"),
        ("CSJ19", 0, "> **به زبان ساده («There Is No Thread»):** وقتی یک ترد منتظر جواب شبکه می‌ماند، دقیقاً مثل گارسونی است که سفارش را به آشپزخانه داده و به‌جای ایستادنِ بی‌کار جلوی در، به سراغ میز دیگری می‌رود تا غذا آماده شود.\n\n"),
        ("CSJ23", 0, "> **به زبان ساده (`Concurrency` و `lock`):** اگر دو کاربر هم‌زمان روی یک عدد `+1` بزنند ممکن است یک تغییر روی هم بیفتد؛ ابزارهایی مثل `Interlocked` و `lock` نوبت‌دهی می‌کنند تا دو ترد هم‌زمان یک داده را خراب نکنند.\n\n"),
        ("CSJ24", 0, "> **به زبان ساده (`ValueTask` و `Span`):** اگر جواب اکثر اوقات از پیش در کش آماده است، `ValueTask<T>` از ساخت یک شیء `Task` اضافه در حافظه جلوگیری می‌کند؛ و `Span<T>` مثل پنجرهٔ دید مستقیم روی بخشی از متن است بدون کپی کردن متن جدید.\n\n"),
    ]
    for lid, sidx, prefix in analogies:
        txt = by_id[lid]["Sessions"][sidx]["Text"]
        if not txt.startswith("> **به زبان ساده"):
            by_id[lid]["Sessions"][sidx]["Text"] = prefix + txt

    # 19. CSJ09 IDE Debugging & Async Stack Trace
    cs09 = by_id["CSJ09"]
    if "دیباگ عملی در IDE" not in cs09["Sessions"][0]["Text"]:
        cs09["Sessions"][0]["Text"] += (
            "\n\n### دیباگ عملی در IDE و خواندن Async Stack Trace\n\n"
            "خواندن پیام خطا تنها نیمی از کار است؛ برای شکار سریع باگ در `VS Code`، `Visual Studio` یا `Rider` این چهار ابزار روزمره را بلد باش:\n\n"
            "- **Breakpoint (`F9`) و گام‌به‌گام (`F10` / `F11`):** با `F9` روی سطر مشکوک نقطهٔ توقف بگذار، با `F10` (Step Over) خط فعلی را رد کن و با `F11` (Step Into) وارد متد صداشده برو.\n"
            "- **پنجرهٔ `Call Stack` و `Locals / Watch`:** هنگام توقف، `Locals` مقدار زندهٔ متغیرها را نشان می‌دهد و `Call Stack` مسیر فراخوانی متدها را تا این سطر نمایش می‌دهد (در کدهای `async` فریم‌های میانی مانند `MoveNext` بخشی از ماشین وضعیت کامپایلر هستند).\n"
            "- **Exception Settings (توقف در لحظهٔ پرتاب):** اگر شک داری جای کد خطا قورت داده شده، توقف روی CLR Exceptions را روشن کن تا پیش از رسیدن به بلوک `catch` دقیقاً روی سطرِ خراب بایستی."
        )

    # 20. CSJ11 IDisposable & WeakReference
    cs11 = by_id["CSJ11"]
    s1_11 = cs11["Sessions"][1]["Text"]
    if "WeakReference" not in s1_11:
        cs11["Sessions"][1]["Text"] = s1_11 + (
            "\n\n> **پیشگیری از نشت حافظه در Event:** برای اینکه ناشرِ طول‌عمر-بالا مشترک‌ها را زنده نگه ندارد، کلاس مشترک باید **`IDisposable`** را پیاده کرده و در `Dispose` با `-=` لغو اشتراک بزند (یا در طراحی‌های خاص از **`WeakReference`** / الگوی Weak Event بهره ببریم)."
        )

    # 21. CSJ17 EF.CompileAsyncQuery
    s1_17 = by_id["CSJ17"]["Sessions"][1]["Text"]
    if "EF.CompileAsyncQuery" not in s1_17:
        by_id["CSJ17"]["Sessions"][1]["Text"] = s1_17 + (
            "\n\n> **بهینه‌سازی کوئری پرتکرار:** اگر یک کوئری پارامتردار ساده در ثانیه هزاران بار اجرا می‌شود، با **`EF.CompileAsyncQuery`** درخت عبارت آن را یک‌بار کامپایل و ذخیره کن تا سربار ترجمهٔ مکرر LINQ به SQL حذف شود."
        )

    # 22. CSJ21 DbContext -> System.Text.Json Streaming note
    s2_21 = by_id["CSJ21"]["Sessions"][2]["Text"]
    if "System.Text.Json" not in s2_21:
        by_id["CSJ21"]["Sessions"][2]["Text"] = s2_21 + (
            "\n\n> **استریم از دیتابیس تا شبکه:** وقتی خروجی **`IAsyncEnumerable<T>`** را مستقیم از `EF Core DbContext` برمی‌گردانی، `System.Text.Json` در ASP.NET Core می‌تواند ردیف‌ها را تکه‌تکه بدون بافر کل لیست در RAM به سمت کلاینت استریم کند (نکات زمان‌بندی سمت HTTP را در `RAJ11 S2` می‌بینی)."
        )

    # 23. CSJ23 _lockA / _lockB concrete Deadlock trace + LoadFromDbExpensive align
    s0_23 = by_id["CSJ23"]["Sessions"][0]["Text"]
    if "_lockA" not in s0_23:
        by_id["CSJ23"]["Sessions"][0]["Text"] = s0_23 + (
            "\n\n> **قانون Lock Ordering در عمل:** اگر متد اول اول `_lockA` و بعد `_lockB` را قفل کند و متد دوم برعکس اول `_lockB` و بعد `_lockA` را بگیرد، دو ترد در میانهٔ راه تا ابد منتظر هم قفل (**Deadlock**) می‌شوند؛ پس همیشه ترتیب قفل‌ها را یکسان نگه دار."
        )
    cs23 = by_id["CSJ23"]
    if cs23["JobReady"].get("AdditionalInterviews"):
        cs23["JobReady"]["AdditionalInterviews"][0]["Code"] = cs23["JobReady"]["AdditionalInterviews"][0]["Code"].replace(
            "LoadHeavyConfig", "LoadFromDbExpensive"
        )

    # 24. CSJ24 ExtractTenantId align in Main Interview Code
    cs24 = by_id["CSJ24"]
    cs24["JobReady"]["Interview"]["Code"] = (
        "// نمونهٔ کند قبلی:\n// string tenant = ExtractTenantId(\"tenant:abc\");\n"
        + cs24["JobReady"]["Interview"]["Code"]
    )

    # 25. Align CSJ01/Add2, CSJ02/Add2, CSJ19/Add1 ModelAnswers with FollowUp[1]
    cs01_add2 = by_id["CSJ01"]["JobReady"]["AdditionalInterviews"][1]
    if "CollectionsMarshal.AsSpan" not in cs01_add2["ModelAnswer"]:
        cs01_add2["ModelAnswer"] += (
            "\n\n**پاسخ پیگیری ۲ (`CollectionsMarshal.AsSpan`):** با `CollectionsMarshal.AsSpan(points)` می‌توانی بدون کپی به بافر داخلی `List<T>` (`Span<Point>`) دست پیدا کرده و فیلدهای `struct` را درجا تغییر دهی؛ اما اگر هنگام نگهداری این `Span` عضوی به لیست `Add` یا حذف شود آرایهٔ داخلی جابه‌جا شده و `Span` به حافظهٔ نامعتبر یا قدیمی اشاره می‌کند!"
        )

    cs02_add2 = by_id["CSJ02"]["JobReady"]["AdditionalInterviews"][1]
    if "ComplexProperty" not in cs02_add2["ModelAnswer"]:
        cs02_add2["ModelAnswer"] += (
            "\n\n**پاسخ پیگیری ۲ (`ComplexProperty` vs `OwnsOne`):** در EF Core 8/10 برای Value Objectها (`Money`، `Address`) به جای `OwnsOne` که گاهی کلید سایه (`Shadow Key`) و محدودیت `null` دارد از **`ComplexProperty`** استفاده کن تا ستون‌ها با معنایی مقداری درون همان جدول ذخیره شوند، بی‌آنکه کل Entity را به `record` تبدیل کنی."
        )

    cs19_add1 = by_id["CSJ19"]["JobReady"]["AdditionalInterviews"][0]
    if "Thread Pool Starvation" not in cs19_add1["ModelAnswer"]:
        cs19_add1["ModelAnswer"] += (
            "\n\n**پاسخ پیگیری ۲ (`Thread Pool Starvation`):** فراخوانی `.Result` یا `.GetAwaiter().GetResult()` ترد فعلی ASP.NET Core را هنگام انتظار I/O مسدود نگه می‌دارد و به ترافیک بعدی اجازهٔ استفاده از آن ترد را نمی‌دهد؛ زیر بار هم‌زمان تمام تردهای استخر قفل می‌شوند (**Thread Pool Starvation**)، درحالی‌که `await` ترد را به استخر برمی‌گرداند."
        )


def apply(course: dict, by_id: dict[str, dict], assess_map: dict[str, list]) -> None:
    """Apply all Wave 5 additions (CSJ25, CSJ26) and existing chapter enrichments cleanly."""
    _enrich_existing_csharp(by_id)
    _add_csj25_csj26(by_id, assess_map)
    for lid in list(by_id):
        lesson = by_id[lid]
        lesson["Title"] = deticketize_text(lesson.get("Title", ""))
        lesson["Summary"] = deticketize_text(lesson.get("Summary", ""))
        lesson["Topics"] = deticketize_text(lesson.get("Topics", ""))
        lesson["Objective"] = deticketize_text(lesson.get("Objective", ""))
