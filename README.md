# ILearn

پلتفرم آموزش برنامه‌نویسی با معماری تمیز (Clean Architecture) و ذخیرهٔ متمرکز همهٔ محتوای آموزشی در **PostgreSQL** به‌صورت کاملاً نرمال‌شده و Entity-محور (بدون نگهداری داده‌های درسی یا فایل‌های تولید محتوا داخل کد منبع).

«آموزشگاه و کارگاه» در `/study`، «کُد روم» در `/code-room`، «شبیه‌ساز مصاحبه» در `/interview` و پروفایل کاربری در `/profile` ارائه می‌شوند؛ نشانی قدیمی `/lobby` برای سازگاری با نشانک‌های قبلی به `/study` هدایت می‌شود. هر حساب سیو و پیشرفت مستقل در PostgreSQL دارد و امتیاز فعالیت‌های بازنشستهٔ قبلی (`curriculum_retired_xp`) نیز حفظ می‌شود.

نسخهٔ آفلاین و Android بر پایهٔ Blazor WebAssembly بستهٔ خروجی دیتابیس را هنگام ساخت دریافت کرده و در IndexedDB دستگاه ذخیره می‌کند؛ برای استفادهٔ کامل از هوش مصنوعی در نسخهٔ آفلاین می‌توان کلید شخصی OpenRouter را در دستگاه ثبت کرد. جزئیات ساخت و نصب اندروید در [راهنمای Android](ILearn.Android/README.md) آمده است.

## مستندات

- [معماری ماژولار و نمودار لایه‌ها](ARCHITECTURE.md)
- [مدل دادهٔ PostgreSQL و ابزار ContentTool](POSTGRES.md)
- [طراحی رابط کاربری](docs/DESIGN.md)
- [امنیت وب، دیتابیس و Android](docs/SECURITY.md)
- [تنظیم ایمیل و SMTP](docs/EMAIL-SETUP.md)
- [قالب‌های دوازده‌گانهٔ کُد روم](docs/CODE-ROOM-TEMPLATES.md)
- [آزمون‌های مرورگر و E2E](docs/BROWSER-TESTS.md)
- [نقشهٔ راه C#](docs/csharp-mastery-roadmap.md) و [نقشهٔ راه بک‌اند](docs/backend-roadmap.md)

## ساختار پروژه‌ها

- **`ILearn.Domain`**: موجودیت‌های مستقل از میزبان در کانتکست‌های `Academy/`، `Accounts/`، `CodeRoom/`، `Interviews/`، `Progress/` و `Reviewing/`؛ بدون وابستگی به فریم‌ورک یا دیتابیس.
- **`ILearn.Application`**: پورت‌های تفکیک‌شدهٔ کاتالوگ (`IAcademyCatalog`، `ICodeRoomCatalog`، `IInterviewCatalog`، `ICurriculum`)، موتور برنامهٔ مطالعه و ارزیابی (`Academy/`)، محاسبه‌گر امتیاز (`Progression/`)، حساب و مربی (`Accounts/`، `Reviewing/`).
- **`ILearn.Infrastructure`**: انتقال‌دهندهٔ بستهٔ محتوا و اعتبارسنج‌های ماژولار (`Curriculum/`) و کلاینت OpenRouter (`Reviewing/`).
- **`ILearn.Infrastructure.Server`**: پیاده‌سازی PostgreSQL در `Modules/{Academy,Accounts,CodeRoom,Curriculum,Interviews}/` با ۱۸ جدول محتوای کاملاً Entity-محور به‌همراه `curriculum_revision`، تریگرهای به‌روزرسانی خودکار نسخه و مهاجرت اتمیک اسکیما.
- **`ILearn.Presentation`**: کتابخانهٔ Razor مشترک در دو بخش `Shared/` (پوسته، ناوبری، چت مربی و ورک‌اسپیس مشترک) و `Features/{Study,CodeRoom,Interview,LegacyRedirect}/`.
- **`ILearn`**: میزبان Blazor Server، احراز هویت کوکی، endpointهای حساب (`Accounts/`، `AccountCookies.cs`) و Composition Root (`Configuration/`).
- **`ILearn.Offline`**: میزبان Blazor WebAssembly و مبنای بستهٔ Android با ذخیره‌سازی محلی در IndexedDB.
- **`deployment/ILearn.ContentTool`**: ابزار CLI مدیریت محتوای PostgreSQL (`import-pack`، `publish-pack`، `verify-pack`، `export-pack`، `export-offline`، `migrate-schema`، `verify-db`).
- **`ILearn.Tests`**: تست‌های واحد، تست‌های قوانین معماری و بهداشت کد (`ArchitectureTests`) و تست‌های یکپارچه‌سازی PostgreSQL 18 (`PostgresCurriculumIntegrationTests`، `PersistenceIntegrationTests`، `SecurityIntegrationTests`).
- **`tests/e2e`**: اسکریپت‌های Playwright/Node برای آزمون‌های مرورگر و بررسی امنیتی بسته‌ها.

## اجرا و بررسی

قبل از اولین اجرا، دیتابیس محتوا را مطابق [راهنمای PostgreSQL](POSTGRES.md) آماده کن.

```powershell
dotnet build ILearn.slnx -p:UsingBrowserRuntimeWorkload=false -m:1
dotnet test ILearn.Tests/ILearn.Tests.csproj --no-build --verbosity normal
dotnet run --project ILearn --urls http://127.0.0.1:5080
docker compose up -d --build
```

Docker روی پورت `5081` اجرا می‌شود. بررسی پاسخ و مربی با مدل ثابت رایگان `nvidia/nemotron-3.5-super-vl:free` روی OpenRouter انجام می‌شود (`OPENROUTER_API_KEY` در `.env` برای Compose یا `OpenRouter__ApiKey` در اجرای مستقیم؛ کلید هرگز وارد Git یا image نمی‌شود).
