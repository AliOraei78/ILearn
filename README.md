# ILearn

پلتفرم آموزش برنامه‌نویسی به‌صورت **Modular Monolith** بر پایهٔ **Clean Architecture** و یادگیری مهندسی‌معکوس‌شده از سؤالات مصاحبه، با ذخیرهٔ متمرکز محتوای آموزشی در **PostgreSQL 18** به‌صورت کاملاً رابطه‌ای و Entity-محور.

> **دامنهٔ فعال:** فعلاً فقط **نسخهٔ وب (`ILearn` + PostgreSQL 18)** فعال است (`ACTIVE_PLATFORM=web` و `ANDROID_FROZEN=true` در `.ilearn-scope.json`، `Directory.Build.props` و `AGENTS.md`). نسخهٔ Android تا اطلاع ثانوی فریز و خارج از دستور کار است. از `ILearn.Web.slnx` به‌عنوان راه‌حل پیش‌فرض وب استفاده کنید.

آموزشگاه و شبیه‌ساز مصاحبه در `/study` (برنامهٔ امروز، دروس و فصل‌ها، مصاحبهٔ آزمایشی Blind Mock، تقویم شمسی، حالت تایم اضطراری، پیشرفت و تنظیمات) و پروفایل کاربری به‌همراه تنظیمات هوش مصنوعی در `/profile` ارائه می‌شوند.

## مستندات

- [معماری Modular Monolith و نمودار لایه‌ها](ARCHITECTURE.md)
- [مدل دادهٔ PostgreSQL و ابزار ContentTool](POSTGRES.md)
- [طراحی رابط کاربری](docs/DESIGN.md)
- [امنیت وب و دیتابیس](docs/SECURITY.md)
- [تنظیم ایمیل و SMTP](docs/EMAIL-SETUP.md)
- [آزمون‌های مرورگر و E2E](docs/BROWSER-TESTS.md)
- [نقشهٔ راه تسلط C#](docs/csharp-mastery-roadmap.md)

## ساختار پروژه‌ها

- **`ILearn.Domain`**: موجودیت‌های خالص دامنه در `Academy/`، `Accounts/`، `Progress/` و `Reviewing/`؛ بدون وابستگی به فریم‌ورک یا دیتابیس.
- **`ILearn.Application`**: ماژول‌های خالص `Identity/`، `Curriculum/`، `AiTutor/`، `Assessment/{Classic,Interview}/`، `Learning/{Storage,Scheduling,Migration,Placement,Planning,Tracking,Execution,Workflows}/` و `Common/`.
- **`ILearn.Infrastructure`**: اعتبارسنج‌ها و بستهٔ محتوا (`Curriculum/`) و استراتژی‌ها/پارسر ارائه‌دهندگان هوش مصنوعی (`AiTutor/{Providers,Reviewing}/`).
- **`ILearn.Infrastructure.Server`**: زیرساخت مشترک (`Shared/`) و ۴ ماژول PostgreSQL در `Modules/{Identity,Curriculum,Learning,AiTutor}/` با ۱۱ جدول محتوای رابطه‌ای (`schema_version = 5`) و ۱۴ جدول حساب، امنیت، ایمیل، چت مربی و پیشرفت.
- **`ILearn.Presentation`**: کتابخانهٔ رابط مشترک در `Shared/`، `Features/{Study,Tutor,Settings}/` و استایل ماژولار `wwwroot/styles/academy.css` (۷ فایل زیر `wwwroot/styles/academy/`).
- **`ILearn`**: میزبان Blazor Server، احراز هویت کوکی و endpointها (`Accounts/`) و ترکیب ماژولار (`Configuration/`).
- **`ILearn.Offline`**: نگه‌داری‌شده فقط برای سازگاری کامپایل (`frozen-compile-compat-only` در `ILearn.slnx`).
- **`deployment/ILearn.ContentTool`**: ابزار CLI مدیریت محتوای PostgreSQL (`import-pack`، `publish-pack`، `migrate-schema`، `verify-db`، `verify-pack`، `export-pack`، `export-offline`).
- **`tools/curriculum/`**: اسکریپت‌های تولید و اعتبارسنجی محتوای هسته برای ۳ دوره (`dev-foundations`، `csharp-core`، `rest-api-core`) با `build_core_pack.py`.
- **`ILearn.Tests`**: تست‌های واحد، معماری و یکپارچه‌سازی در ۸ پوشه (`Architecture/`، `Identity/`، `Curriculum/`، `Learning/`، `Assessment/`، `AiTutor/`، `Presentation/`، `Infrastructure/`).
- **`tests/e2e`**: اسکریپت‌های Playwright/Node برای آزمون‌های مرورگر وب.

## اجرا و بررسی

```powershell
python tools/curriculum/build_core_pack.py
dotnet build ILearn.Web.slnx --no-restore -warnaserror -m:1
dotnet test ILearn.Web.slnx --no-build -m:1
docker compose up -d --build
```

کانتینر Docker وب روی `http://127.0.0.1:5081` و PostgreSQL 18 روی `127.0.0.1:5441` اجرا می‌شوند. کلیدها و تنظیمات حساس از `.env` خوانده می‌شوند و هرگز وارد Git یا image نمی‌شوند.
