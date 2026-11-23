# راه‌اندازی و مدیریت دیتابیس PostgreSQL

تمام داده‌های آموزشی برنامه (دوره‌ها، فصل‌ها، جلسه‌های تدریس، تمرین‌های ۸گانهٔ هدایت‌شده، پرسش‌های ۸گانهٔ آزمون، تمرین‌ها و قالب‌های کُد روم و بانک سؤال‌ها و منابع مصاحبه) به‌عنوان Single Source of Truth داخل PostgreSQL ذخیره می‌شوند. هیچ فایل دادهٔ آموزشی یا اسکریپت تولید محتوای Python داخل سورس Git قرار ندارد؛ فایل‌های پشتیبان و بستهٔ قابل‌حمل در پوشهٔ نادیده‌گرفته‌شدهٔ `artifacts/` (بیرون از سورس) نگهداری می‌شوند.

جزئیات احراز هویت، ایمیل و امنیت در [راهنمای ایمیل](docs/EMAIL-SETUP.md) و [راهنمای امنیت](docs/SECURITY.md) آمده است.

## راه‌اندازی سریع با Docker Compose

1. فایل `.env.example` را به `.env` کپی کن و برای `ILEARN_DB_PASSWORD` و `ILEARN_APP_DB_PASSWORD` رمزهای متفاوت بگذار.
2. PostgreSQL 18 و نقش کم‌اختیار `ilearn_app` را راه‌اندازی کن:

```powershell
docker compose up -d --build postgres database-setup
```

3. محتوای آمادهٔ Entity-محور (`artifacts/curriculum.dump`) را بازیابی و سرور وب را اجرا کن:

```powershell
pg_restore -h 127.0.0.1 -p 5441 -U ilearn_app -d ilearn --single-transaction --no-owner --no-privileges artifacts/curriculum.dump
docker compose up -d --build ilearn
```

## مدیریت محتوا با `ILearn.ContentTool`

پیش از اجرای دستورات مستقیم، متغیر `ConnectionStrings__ILearn` را روی دیتابیس مقصد تنظیم کن.

```powershell
# ورود بستهٔ محتوا به دیتابیس خالی (همراه با ساخت خودکار ۱۸ جدول و تریگرها)
dotnet run --project deployment/ILearn.ContentTool -- import-pack artifacts/curriculum-study.pack

# انتشار نسخهٔ جدید روی دیتابیس موجود در یک تراکنش همراه با حفظ امتیاز فعالیت‌های قبلی در curriculum_retired_xp
dotnet run --project deployment/ILearn.ContentTool -- publish-pack artifacts/curriculum-study.pack

# ارتقای اسکیمای دیتابیس قدیمی (JSON دار) به اسکیمای نرمال‌شدهٔ v2 به‌صورت اتمیک
dotnet run --project deployment/ILearn.ContentTool -- migrate-schema

# بررسی کامل یکپارچگی جدول‌ها، نبود جدول قدیمی و نبود ستون JSON/JSONB در جدول‌های محتوا
dotnet run --project deployment/ILearn.ContentTool -- verify-db

# تطبیق کامل دادهٔ دیتابیس با بستهٔ مرجع
dotnet run --project deployment/ILearn.ContentTool -- verify-pack artifacts/curriculum-study.pack

# خروجی‌گرفتن بستهٔ نسخهٔ فعلی از دیتابیس یا آماده‌سازی دارایی آفلاین WebAssembly/Android
dotnet run --project deployment/ILearn.ContentTool -- export-pack artifacts/curriculum-export.pack
dotnet run --project deployment/ILearn.ContentTool -- export-offline artifacts/offline/wwwroot
```

## ساختار جدول‌های محتوا (Entity-محور)

- **هسته و آموزشگاه (Academy)**: `curriculum_revision`، `curriculum_courses`، `curriculum_phases`، `curriculum_chapters`، `curriculum_chapter_prerequisites`، `curriculum_sessions`، `curriculum_activities`، `curriculum_activity_files`، `curriculum_session_activities`، `curriculum_assessment_questions` و `curriculum_retired_xp`.
- **کُد روم (Code Room)**: `code_room_templates`، `code_room_subjects`، `code_room_exercises` و `code_room_exercise_files`.
- **مصاحبه (Interviews)**: `interview_subjects`، `interview_sources`، `interview_questions` و `interview_question_sources`.

همهٔ ۱۸ جدول محتوا دارای تریگر `bump_curriculum_revision` روی `INSERT / UPDATE / DELETE` هستند. هر زمان محتوا داخل PostgreSQL تغییر کند، `CurriculumRuntime` به‌طور خودکار در چرخهٔ ۳۰ثانیه‌ای نسخهٔ تازه را می‌خواند و بدون خطا یا از دست رفتن نشست‌ها در مدارهای بعدی اعمال می‌کند.

برای انتقال volume قدیمی PostgreSQL (پیش از ارتقای کلاستر)، اسکریپت `deployment/Migrate-Postgres.ps1` و برای ساخت نقش کم‌اختیار در محیط‌های مستقیم `deployment/init-database.sql` در دسترس‌اند.
