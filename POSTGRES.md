# راه‌اندازی و مدیریت دیتابیس PostgreSQL

تمام داده‌های آموزشی برنامه (**۳ دورهٔ هسته** شامل `dev-foundations`، `csharp-core` و `rest-api-core`، **۵۳ فصل تمام‌ماژولار v4**، **۱۲۷ جلسهٔ تدریس**، **۱۳۶ آزمایشگاه عملی PRIMM روی `samples/ShopCore`**، **۱۳۷ سناریوی مصاحبهٔ Rubric** و بدون هیچ پرسش MCQ) به‌عنوان Single Source of Truth داخل **PostgreSQL 18** ذخیره می‌شوند. هیچ فایل دادهٔ آموزشی داخل سورس C# قرار ندارد؛ بسته‌ها و دامپ آماده در پوشهٔ `artifacts/` نگهداری می‌شوند و اسکریپت‌های تولید محتوای پایتون در `tools/curriculum/` قرار دارند.

جزئیات احراز هویت، ایمیل و امنیت در [راهنمای ایمیل](docs/EMAIL-SETUP.md) و [راهنمای امنیت](docs/SECURITY.md) آمده است.

## راه‌اندازی سریع با Docker Compose

1. در صورت نیاز به بازسازی بستهٔ خام از اسکریپت‌های پایتون، ابتدا `python tools/curriculum/build_core_pack.py` را اجرا کن.
2. فایل `.env.example` را به `.env` کپی کن و برای `ILEARN_DB_PASSWORD` و `ILEARN_APP_DB_PASSWORD` رمزهای متفاوت بگذار.
3. PostgreSQL 18 و نقش کم‌اختیار `ilearn_app` را راه‌اندازی کن:

```powershell
docker compose up -d --build postgres database-setup
```

4. محتوای آمادهٔ Entity-محور (`artifacts/curriculum-study.dump`) را در دیتابیس تازه بازیابی کن و سرور وب را اجرا کن:

```powershell
pg_restore -h 127.0.0.1 -p 5441 -U ilearn_app -d ilearn --single-transaction --no-owner --no-privileges artifacts/curriculum-study.dump
docker compose up -d --build ilearn
```

## مدیریت محتوا با `ILearn.ContentTool`

پیش از اجرای دستورات مستقیم، متغیر `ConnectionStrings__ILearn` را روی دیتابیس مقصد تنظیم کن.

```powershell
# ورود بستهٔ محتوا به دیتابیس خالی (همراه با ساخت خودکار ۱۱ جدول و ۱۰ تریگر)
dotnet run --project deployment/ILearn.ContentTool -- import-pack artifacts/curriculum-study.pack

# انتشار نسخهٔ جدید روی دیتابیس موجود در یک تراکنش
dotnet run --project deployment/ILearn.ContentTool -- publish-pack artifacts/curriculum-study.pack

# تأیید و هم‌ترازی اسکیمای Core v4 (schema_version = 5)
dotnet run --project deployment/ILearn.ContentTool -- migrate-schema

# تطبیق کامل دادهٔ دیتابیس با بستهٔ مرجع و تأیید ۱۰ تریگر/۱۱ جدول
dotnet run --project deployment/ILearn.ContentTool -- verify-db
dotnet run --project deployment/ILearn.ContentTool -- verify-pack artifacts/curriculum-study.pack

# خروجی‌گرفتن بسته یا آماده‌سازی دارایی کلاینت آفلاین
dotnet run --project deployment/ILearn.ContentTool -- export-pack artifacts/curriculum-export.pack
dotnet run --project deployment/ILearn.ContentTool -- export-offline artifacts/offline/wwwroot
```

## ساختار جدول‌های دیتابیس (۲۵ جدول رابطه‌ای در `public`)

- **محتوای هسته (`curriculum_*` · ۱۱ جدول، `schema_version = 5` / Pack v5):**
  `curriculum_revision`، `curriculum_courses`، `curriculum_phases`، `curriculum_chapters`، `curriculum_chapter_prerequisites`، `curriculum_chapter_job_ready`، `curriculum_chapter_interview_scenarios`، `curriculum_chapter_interview_rubric`، `curriculum_sessions`، `curriculum_practical_labs` و `curriculum_practical_lab_lessons`.
- **حساب‌ها، پیشرفت، آزمایشگاه‌ها، تاریخچهٔ مصاحبه، ایمیل، تنظیمات AI و چت مربی (۱۴ جدول):**
  `profiles`، `progress`، `user_lab_progress`، `user_assessment_attempts`، `player_ai_settings`، `tutor_chat_threads`، `tutor_chat_turns`، `pending_signups`، `email_deliveries`، `password_resets`، `email_challenges`، `player_sessions`، `password_grants` و `login_failures`.

همهٔ ۱۰ جدول موجودیتی محتوا دارای تریگر `curriculum_changed` با `bump_curriculum_revision()` روی `INSERT / UPDATE / DELETE / TRUNCATE` هستند تا `CurriculumRuntime` در چرخهٔ ۳۰ثانیه‌ای نسخهٔ تازه را بدون اختلال بارگذاری کند.
