# اجرای نسخهٔ حساب‌دار

ثبت‌نام با تأیید ایمیل انجام می‌شود. صفحهٔ معرفی در `/` و آموزشگاه در `/study` است. [راهنمای SMTP و آزمون‌های ایمیل](EMAIL-SETUP.md)

`.env.example` را به `.env` کپی کن. برای `ILEARN_DB_PASSWORD` و `ILEARN_APP_DB_PASSWORD` دو رمز تصادفی متفاوت تعیین کن. Docker Desktop باید روی Linux containers اجرا باشد.

برای آماده‌سازی اولیه، PostgreSQL و نقش برنامه را بالا بیاور.

```powershell
docker compose up -d --build postgres database-setup
```

سپس `artifacts/curriculum.dump` را با نقش `ilearn_app` به دیتابیسی که جدول‌های محتوا در آن ساخته نشده‌اند بازیابی کن. این dump فقط محتوای آموزشی و schema مربوط به آن را دارد. برای پورت سفارشی مقدار `-p` را مطابق `.env` بگذار.

```powershell
pg_restore -h 127.0.0.1 -p 5441 -U ilearn_app -d ilearn --single-transaction --no-owner --no-privileges artifacts/curriculum.dump
docker compose up -d --build ilearn
```

برای ورود بسته به دیتابیس خالی، `ConnectionStrings__ILearn` را برای نقش برنامه تنظیم کن و این فرمان‌ها را اجرا کن.

```powershell
dotnet run --project deployment/ILearn.ContentTool -- import-pack artifacts/curriculum-study.pack
dotnet run --project deployment/ILearn.ContentTool -- verify-pack artifacts/curriculum-study.pack
docker compose up -d --build ilearn
```

برای دیتابیس دارای محتوای قبلی، اول `pg_dump` بگیر و سپس `publish-pack` را اجرا کن. این فرمان نسخهٔ فعال محتوا را در یک تراکنش عوض می‌کند. دادهٔ حساب‌ها و سیوها جداست و امتیاز تمرین‌های بازنشسته از روی شناسهٔ قبلی محاسبه می‌شود. فایل‌های پشتیبان در `artifacts` خارج از گیت نگهداری می‌شوند. پیش از بالا آوردن نسخهٔ جدید وب، بستهٔ جاری را وارد یا منتشر کن تا قالب‌های کُد روم هم در دیتابیس موجود باشند.

```powershell
dotnet run --project deployment/ILearn.ContentTool -- publish-pack artifacts/curriculum-study.pack
```

برنامه روی http://127.0.0.1:5081 باز می‌شود. حساب تازه از صفر شروع می‌کند. فایل progress.json قدیمی و پشتیبانش وارد حساب‌ها نمی‌شوند و حفظ می‌شوند.

سرویس یک‌بارهٔ `database-setup` نقش `ilearn_app` را بدون مجوز مدیریت سرور می‌سازد و مالکیت جدول‌های ILearn را با حفظ داده به آن می‌دهد. این مرحله برای volume تازه و volume محلی قبلی قابل اجرا است. رمز مدیر فقط به PostgreSQL و همین مرحله داده می‌شود؛ برنامه فقط رمز نقش `ilearn_app` را دریافت می‌کند.

برای اجرای مستقیم، `ConnectionStrings__ILearn` را با `Host=localhost;Port=5441;Database=ilearn;Username=ilearn_app` و Password مطابق `ILEARN_APP_DB_PASSWORD` تنظیم کن. ابتدا نقش را با `deployment/init-database.sql` و دسترسی مدیر ایجاد کن.

حالت تولید HTTPS را الزامی می‌کند؛ استثنای `Security:AllowLocalHttp=true` در Compose فقط همراه پورت متصل به `127.0.0.1` برای اجرای محلی است. راهنمای استقرار و پراکسی در [SECURITY.md](SECURITY.md) آمده است.

حساب، سیو، برنامهٔ مطالعه و محتوای آموزشی در volume اختصاصی `ilearn-postgres-v2` قرار دارند. image کمینهٔ PostgreSQL 18 روی Alpine، پس از اعمال وصله‌های بسته‌ها، با کاربر سیستم‌عامل postgres اجرا می‌شود؛ helper بلااستفادهٔ gosu حذف شده است.

اگر volume قدیمی `ilearn-postgres` وجود دارد، پیش از `docker compose up`، در PowerShell اسکریپت `./deployment/Migrate-Postgres.ps1` را اجرا کن. این اسکریپت برنامه را موقتاً متوقف می‌کند، dump کامل با دسترسی محدود می‌گیرد، داده را به volume تازه انتقال می‌دهد و شمار و هش محتوای همهٔ جدول‌ها را مقایسه می‌کند. volume قبلی و dump برای بازگشت حفظ می‌شوند؛ فایل‌های خام کلاستر Debian نباید مستقیم به Alpine داده شوند.

پشتیبان بعدی را با pg_dump بگیر؛ کپی App_Data تنها برای فایل‌های قدیمی و کلیدهای کوکی کافی است.

هر ۱۰ امتیاز تجربه یک Level می‌دهد. نوار بالای بازی پیشرفت تا لقب بعدی را در هر ۲۰ Level نشان می‌دهد. پاسخ کامل، پیش‌نویس یا XP را تغییر نمی‌دهد. مدل می‌تواند اشتباه کند؛ پاسخ مرجع درس بدون مدل هم نمایش داده می‌شود.

## تغییر محتوا

- `curriculum_courses` دوره و `curriculum_phases` فازهای آن را نگه می‌دارند. `curriculum_chapters` هر فصل را به فازش متصل می‌کند. `curriculum_chapter_prerequisites` پیش‌نیازها را به‌صورت رابطهٔ بین فصل‌ها ثبت می‌کند.
- `curriculum_sessions` قالب دادهٔ جلسه را دارد. `curriculum_activities` تمرین‌های فصل و `curriculum_session_activities` تعلق هر تمرین به جلسهٔ همان فصل را با کلید خارجی ثبت می‌کنند.
- `curriculum_assessment_questions` هر سؤال را با ترتیب سؤال و نمونهٔ آزمون نگه می‌دارد. `curriculum_code_templates` عنوان، توضیح و شیوهٔ پاسخ هر قالب را نگه می‌دارد. نمونه‌های کُد روم و بانک مصاحبه جدول جدا دارند. دادهٔ ساختاری متغیر مانند فایل‌های مرجع یک تمرین در رکورد همان تمرین ذخیره می‌شود.

ترتیب نمایش با `sort_order` مشخص است. برای سازگاری سیوها، `id` فصل، `id` تمرین و `resume_index` جلسه را هنگام ویرایش ثابت نگه دار. نسخهٔ تازهٔ آموزشگاه، مرور تمرین، ثبت پیش‌نویس و بازخورد را در همان جلسهٔ `/study` نشان می‌دهد. درخواست‌های قدیمی `/lobby` به فصل و جلسهٔ متناظر در `/study` می‌روند.

تغییرهای مرتبط را در یک تراکنش ثبت کن. وب هر ۳۰ ثانیه شمارهٔ نسخه را بررسی می‌کند و نسخهٔ معتبر بعدی در درخواست‌ها و مدارهای تازه استفاده می‌شود. اگر اعتبارسنجی رد شود، وب نسخهٔ معتبر قبلی را نگه می‌دارد و خطا را ثبت می‌کند. برای انتشار آفلاین، `export-offline` محتوای معتبر را برای ورود به IndexedDB دستگاه آماده می‌کند. [راهنمای ساخت Android](ILearn.Android/README.md)

## بازسازی نسخهٔ انتقالی

آرشیو `artifacts/curriculum-legacy.zip` ورودی ابزار مهاجرت و آزمون‌های سازگاری را نگه می‌دارد. فایل‌های تألیف قبلی و ویرایش نثر فارسی در زیرپوشهٔ `authoring` همان آرشیو قرار دارند. `prepare-study` همهٔ فصل‌های فعال را با روتین مطالعه آماده می‌کند و بانک جداگانهٔ آزمون مستقل را نگه می‌دارد. بعد از انتقال اولیه، مرجع ویرایش محتوا PostgreSQL است. دستورهای زیر بستهٔ همین انتقال را بازسازی می‌کنند.

```powershell
dotnet run --project deployment/ILearn.ContentTool -- prepare-study artifacts/curriculum-legacy artifacts/curriculum-study-base.pack
python artifacts/curriculum-legacy/authoring/edit_study_prose.py artifacts/curriculum-study-base.pack artifacts/curriculum-study-edited.pack
python artifacts/curriculum-legacy/authoring/polish_study.py artifacts/curriculum-study-edited.pack artifacts/curriculum-study-polished.pack
python verification/revise_study_content.py artifacts/curriculum-study-polished.pack artifacts/curriculum-study-transfer.pack
python verification/refine_learning_content.py artifacts/curriculum-study-transfer.pack artifacts/curriculum-study.pack
```

مرحلهٔ نخست ویرایش، نمونه‌های حل‌شده و تمرین‌های کاربردی را می‌سازد. مرحلهٔ دوم مثال‌های درس، تمرین‌های هدایت‌شده، بانک سؤال و آمادگی کُد روم و مصاحبه را بازبینی می‌کند. برای اعتبارسنجی نسخه، ابتدا پروژهٔ ILearn.ContentTool را در حالت Debug بساز. آزمون انتشار، بسته را روی PostgreSQL موقت می‌خواند و خروجی آفلاین را با همان داده تطبیق می‌دهد. [معیارهای آموزشی و شواهد بازبینی](verification/learning-design.md)

```powershell
dotnet build deployment/ILearn.ContentTool
python verification/verify_study_revision.py artifacts/curriculum-study-polished.pack artifacts/curriculum-study-transfer.pack
python verification/verify_learning_examples.py artifacts/curriculum-study.pack
python verification/audit-study-assessments.py artifacts/curriculum-study.pack
python verification/verify_learning_release.py artifacts/curriculum-study-transfer.pack artifacts/curriculum-study.pack artifacts/learning-quality/export
```
