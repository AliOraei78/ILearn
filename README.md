# ILearn

پلتفرم آموزش برنامه‌نویسی با معماری تمیز (**Clean Architecture**) بر پایهٔ یادگیری مهندسی‌معکوس‌شده از سؤالات مصاحبه و ذخیرهٔ متمرکز محتوای آموزشی در **PostgreSQL 18** به‌صورت کاملاً رابطه‌ای و Entity-محور (بدون نگهداری داده‌های درسی درون کد منبع C#).

آموزشگاه و شبیه‌ساز مصاحبه در `/study` (شامل برنامهٔ امروز، دروس و فصل‌ها، مصاحبهٔ آزمایشی Blind Mock، تقویم شمسی، حالت تایم اضطراری، پیشرفت و تنظیمات)، و پروفایل کاربری به‌همراه تنظیمات هوش مصنوعی در `/profile` ارائه می‌شوند. هیچ بخش بایگانی قدیمی، کُد روم یا بانک مصاحبهٔ جداگانه وجود ندارد.

نسخهٔ آفلاین PWA (`ILearn.Offline`) علاوه بر ارزیابی آفلاین Rubric، می‌تواند به کلید OpenRouter، آدرس مدل اختصاصی یا Ollama محلی متصل شود؛ نسخهٔ Android در حالت `FixedOpenRouter` فقط به نقطهٔ پایانی ثابت OpenRouter و کلید کاربر محدود می‌شود. جزئیات ساخت و نصب اندروید در [راهنمای Android](ILearn.Android/README.md) آمده است.

## مستندات

- [معماری ماژولار و نمودار لایه‌ها](ARCHITECTURE.md)
- [مدل دادهٔ PostgreSQL و ابزار ContentTool](POSTGRES.md)
- [طراحی رابط کاربری](docs/DESIGN.md)
- [امنیت وب، دیتابیس و Android](docs/SECURITY.md)
- [تنظیم ایمیل و SMTP](docs/EMAIL-SETUP.md)
- [آزمون‌های مرورگر و E2E](docs/BROWSER-TESTS.md)
- [نقشهٔ راه تسلط C#](docs/csharp-mastery-roadmap.md)

## ساختار پروژه‌ها

- **`ILearn.Domain`**: موجودیت‌های خالص دامنه در `Academy/`، `Accounts/`، `Progress/` و `Reviewing/`؛ بدون وابستگی به فریم‌ورک یا دیتابیس.
- **`ILearn.Application`**: کاتالوگ `IAcademyCatalog`، موتور مطالعه، تعیین سطح، شبیه‌ساز مصاحبه، تقویم شمسی و حالت اضطراری (`Academy/`)، محاسبه‌گر XP (`Progression/`)، قراردادهای حساب و مربی (`Accounts/`، `Reviewing/`) و تاریخ شمسی (`Common/`).
- **`ILearn.Infrastructure`**: انتقال‌دهندهٔ بستهٔ محتوا و اعتبارسنج‌ها (`Curriculum/`) و کلاینت چندارائه‌دهندهٔ مدل هوش مصنوعی (`Reviewing/`).
- **`ILearn.Infrastructure.Server`**: پیاده‌سازی PostgreSQL زیر `Modules/{Academy,Accounts,Curriculum}/` با ۱۱ جدول محتوای آموزشی کاملاً Entity-محور (شامل `curriculum_revision` با `schema_version = 5` و ۱۰ جدول موجودیتی دارای تریگر) و ۱۴ جدول حساب، امنیت، ایمیل، چت مربی و پیشرفت عملی/ارزیابی.
- **`ILearn.Presentation`**: کتابخانهٔ رابط مشترک در دو بخش `Shared/` (پوسته، ناوبری، نوار بازیکن، متون دوزبانه) و `Features/` (`Study/{Today,Curriculum,Session,Placement,Interview,Calendar,Tracking,Settings,Exercises}`، `Tutor/` و `Settings/`).
- **`ILearn`**: میزبان Blazor Server، احراز هویت کوکی، endpointهای حساب (`Accounts/`) و Composition Root (`Configuration/`).
- **`ILearn.Offline`**: میزبان Blazor WebAssembly و پایهٔ بستهٔ Android با ذخیره‌سازی محلی در IndexedDB.
- **`deployment/ILearn.ContentTool`**: ابزار CLI مدیریت محتوای PostgreSQL (`import-pack`، `publish-pack`، `migrate-schema`، `verify-db`، `verify-pack`، `export-pack`، `export-offline`).
- **`tools/curriculum/`**: اسکریپت‌های تولید و اعتبارسنجی محتوای هسته برای `csharp-core` و `rest-api-core` (`build_core_pack.py`).
- **`ILearn.Tests`**: تست‌های واحد، معماری (`ArchitectureTests`)، کیفیت محتوا (`QuestionQualityTests`)، و یکپارچه‌سازی PostgreSQL 18 (`PostgresCurriculumIntegrationTests`، `PersistenceIntegrationTests`، `SecurityIntegrationTests`).
- **`tests/e2e`**: اسکریپت‌های Playwright/Node برای آزمون‌های مرورگر وب، آفلاین و امنیت.

## اجرا و بررسی

قبل از اولین اجرا، دیتابیس محتوا را مطابق [راهنمای PostgreSQL](POSTGRES.md) آماده کن.

```powershell
python tools/curriculum/build_core_pack.py
dotnet build ILearn.slnx -p:UsingBrowserRuntimeWorkload=false -warnaserror -m:1
dotnet test ILearn.Tests/ILearn.Tests.csproj --no-build --verbosity normal
dotnet run --project ILearn --urls http://127.0.0.1:5080
docker compose up -d --build
```

Docker روی پورت `5081` اجرا می‌شود. بررسی پاسخ و مربی در پیش‌فرض از OpenRouter (`nvidia/nemotron-3.5-super-vl:free` با کلید `OPENROUTER_API_KEY` در `.env`) پشتیبانی می‌کند و کاربر در پروفایل می‌تواند ارائه‌دهندهٔ OpenAI-سازگار یا Ollama محلی را نیز برگزیند (کلیدها رمزنگاری‌شده نگهداری می‌شوند و وارد Git یا image نمی‌شوند).
