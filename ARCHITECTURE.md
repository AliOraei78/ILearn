# معماری ILearn

قواعد یادگیری و قراردادها در لایه‌های داخلی قرار دارند. میزبان‌ها سرویس‌های زیرساخت را به این قراردادها متصل می‌کنند. نام namespace مؤلفه‌های منتقل‌شده حفظ شده تا مصرف‌کنندگان موجود همان نوع‌ها را استفاده کنند.

```mermaid
flowchart TD
    Web[ILearn · Blazor Server] --> Presentation[ILearn.Presentation]
    Offline[ILearn.Offline · WebAssembly / Android] --> Presentation
    Web --> Server[ILearn.Infrastructure.Server]
    Web --> Infrastructure[ILearn.Infrastructure]
    Offline --> Infrastructure
    Offline --> IndexedDB[(IndexedDB)]
    Server --> Infrastructure
    Server --> PostgreSQL[(PostgreSQL)]
    Presentation --> Application[ILearn.Application]
    Infrastructure --> Application
    Server --> Application
    Web --> Application
    Offline --> Application
    Application --> Domain[ILearn.Domain]
```

## مسئولیت‌ها

فایل‌های رابط مشترک در `ILearn.Presentation/wwwroot` از مسیر `_content/ILearn.Presentation/` منتشر می‌شوند. CSS پایه توکن‌ها و کنترل‌های بومی را تعریف می‌کند. پوسته، آموزشگاه، تمرین و حساب هرکدام سبک محلی قابلیت خود را دارند. فونت، نشان و اسکریپت‌های ویرایشگر و مربی از همین لایه می‌آیند. میزبان‌ها فقط نقطهٔ ورود، ثبت سرویس، صفحه‌ها و سبک‌های مختص خود را فراهم می‌کنند. مؤلفهٔ `WorkspaceNavigation` مسیرهای فضای کار و رفتار منوی موبایل را اداره می‌کند. `GameShell` پوسته و زمینهٔ مربی را به هم وصل می‌کند.

- **Domain:** مدل‌های یادگیری، امتیاز، تطبیق پاسخ مرجع و هویت. وابستگی این لایه به کتابخانه‌های استاندارد .NET محدود است.
- **Application:** قراردادهای حساب، ذخیره، محتوای آموزشی و داوری؛ عملیات `PlayerStore` و قواعد `LearningService`. این لایه از روش ذخیره و قالب JSON محتوا خبر ندارد.
- **Infrastructure:** `CurriculumSnapshot` و اعتبارسنج‌های جداگانهٔ درس‌ها، ارزیابی‌ها، کُد روم و مصاحبه. `Reviewer` اتصال HTTP به OpenRouter را برقرار می‌کند.
- **Infrastructure.Server:** `CurriculumSchema` جدول‌ها را ایجاد می‌کند، `PostgresCurriculum` محتوای هر نسخه را در یک تراکنش می‌خواند و `CurriculumRuntime` نسخهٔ معتبر را در اختیار دامنهٔ DI درخواست یا مدار Blazor می‌گذارد. ذخیرهٔ حساب، پیشرفت، SMTP و پاکسازی اعتبارنامه‌ها آداپتورهای جداگانه‌اند.
- **Presentation:** صفحه‌ها و مؤلفه‌های یادگیری در یک اسمبلی Razor؛ فقط به قراردادهای Application و مدل‌های Domain دسترسی دارند. `LearningUiOptions` رفتار رابط محلی و تأخیر ذخیرهٔ خودکار را تعیین می‌کند؛ این تنظیم بخشی از قرارداد داوری نیست.
- **میزبان وب:** احراز هویت، کوکی، endpointهای HTTP، محدودسازی درخواست، صفحه‌های حساب و اتصال آداپتورها.
- **میزبان آفلاین:** هویت، سیو، تاریخچهٔ مربی و کپی محتوا در IndexedDB. Android بستهٔ خروجی PostgreSQL را برای ورود اولیه به همین دیتابیس محلی همراه دارد.
- **ابزار محتوا:** `ILearn.ContentTool` دادهٔ قدیمی را یک‌بار وارد می‌کند، دادهٔ منتقل‌شده را تطبیق می‌دهد و بستهٔ آفلاین می‌سازد. میزبان‌ها به این ابزار وابسته نیستند.

## قواعد تغییر

کامپوننت‌ها محتوای هر نسخه را از `ICurriculum` می‌گیرند. `StudyPlanner` با محتوای آموزشی و `StudyProgress` برنامهٔ شخصی را محاسبه می‌کند. PostgreSQL درس، جلسه و تمرین را با شناسهٔ پایدار و ترتیب نمایش نگه می‌دارد. قالب‌ها و نمونه‌های کُد روم هم از دیتابیس می‌آیند. کُد روم علاوه بر نمونه‌های مستقل، کارگاه‌های فصل را از تمرین‌های همان فصل می‌گیرد. شناسهٔ فصل، تمرین و ادامهٔ جلسه برای سیوهای قبلی حفظ شده است.

```mermaid
erDiagram
    curriculum_courses ||--o{ curriculum_phases : contains
    curriculum_phases ||--o{ curriculum_chapters : contains
    curriculum_chapters ||--o{ curriculum_sessions : contains
    curriculum_chapters ||--o{ curriculum_activities : contains
    curriculum_sessions ||--o{ curriculum_session_activities : assigns
    curriculum_activities ||--|| curriculum_session_activities : assigned
    curriculum_chapters ||--o{ curriculum_assessment_questions : assesses
    curriculum_chapters ||--o{ curriculum_chapter_prerequisites : requires
```

`StudyLessonPart` یک جلسه را رندر می‌کند. `StudyGuidedExercise` پاسخ تمرین همان جلسه را می‌گیرد و بازخورد را نشان می‌دهد. `StudyAssessmentQuestions` ورودی سؤال‌های تمرین و آزمون را با قالب مشترک می‌سازد. نماهای امروز، پیش‌نمایش فصل، تقویم و فرم تنظیمات در `Components/Learning/StudyViews` قرار دارند. فرم تنظیمات پیش‌نویس و اعتبارسنجی ورودی را نگه می‌دارد. نماها درخواست کاربر را با callback به `Study` می‌فرستند. صفحهٔ `Study` مسیریابی، بارگذاری، اتصال مراحل و نمایش وضعیت پس از تأیید ذخیره را مدیریت می‌کند. `StudyFolio` نمونهٔ کوتاه را از متن همان بخش می‌گیرد و از قالب‌خوان `LearningText` استفاده می‌کند. `StudySessionEngine` ترتیب مراحل، پیش‌نویس و شرایط ارزیابی مستقل را کنترل می‌کند. دادهٔ شخصی با revision در رکورد پیشرفت حساب ذخیره می‌شود.

`AnswerWorkspace` در Presentation چرخهٔ ذخیره و داوری پیش‌نویس را برای کُد روم و مصاحبه یک‌جا نگه می‌دارد. صفحه‌ها تمرین یا سؤال، فیلترها و پارامترهای داوری را تعیین می‌کنند. هر ذخیره نسخهٔ ویرایش خود را ثبت می‌کند و تغییر مسیر منتظر ذخیرهٔ آخرین نسخه می‌ماند. پاسخ داوری فقط به همان پیش‌نویس جاری اعمال می‌شود.

مسیر قدیمی `/lobby` لینک‌ها را به آموزشگاه جدید می‌فرستد. قواعد لازم برای مهاجرت داده و آزمون سازگاری در ابزار محتوا، مدل ذخیره و تست‌ها باقی مانده‌اند. [راهنمای معماری .NET مایکروسافت](https://learn.microsoft.com/en-us/dotnet/standard/modern-web-apps-azure-architecture/common-web-application-architectures)

برای اشتراک کد اجرایی و Razor از `ProjectReference` استفاده می‌شود. کامپایل فایل منبع از پروژهٔ دیگر مجاز نیست. مراحل آماده‌سازی دیتابیس و بستهٔ آفلاین در [POSTGRES.md](POSTGRES.md) آمده‌اند.

مسیرهای مشترک در `ILearn.Presentation` تعریف شده‌اند. Router هر دو میزبان باید اسمبلی آن را در `AdditionalAssemblies` داشته باشد. وب همین اسمبلی را در `MapRazorComponents().AddAdditionalAssemblies(...)` نیز ثبت می‌کند تا مسیرهای اولیهٔ HTTP پیدا شوند. مجوزهای وب و `AuthorizeRouteView` حفظ شده‌اند؛ آفلاین از `RouteView` و هویت محلی استفاده می‌کند.

## بررسی

```powershell
dotnet build ILearn.slnx -m:1
dotnet test ILearn.Tests/ILearn.Tests.csproj --no-build
```

اجرای تست‌ها به runtime حداقل .NET 10.0.14 نیاز دارد. `ArchitectureTests` جهت وابستگی لایه‌ها را بررسی می‌کند. `ServiceRegistrationTests` ثبت آداپتورها و طول عمر سرویس محتوا را بررسی می‌کند. `AnswerWorkspaceTests` ویرایش هم‌زمان با ذخیره، خطای ذخیره و داوری منقضی‌شده بر اثر ویرایش تازه را پوشش می‌دهد. تست‌های محتوای قدیمی از `artifacts/curriculum-legacy` یا مسیر تعیین‌شده در `ILEARN_LEGACY_CURRICULUM` نمونه می‌خوانند.

آزمون مرورگر آفلاین می‌تواند خروجی publish جداگانه را بخواند:

```powershell
dotnet publish ILearn.Offline/ILearn.Offline.csproj -c Release -o artifacts/architecture-offline
dotnet run --project deployment/ILearn.ContentTool -- export-offline artifacts/architecture-offline/wwwroot
$env:ILEARN_OFFLINE_ROOT = (Resolve-Path artifacts/architecture-offline/wwwroot).Path
node verification/curriculum-offline.cjs
node verification/academy-layout.cjs
node verification/night-workshop.cjs
```

آزمون `verification/curriculum-web.cjs` از پایگاه PostgreSQL مجزا و SMTP محلی استفاده می‌کند. عنوان یک جلسه و یک قالب کُد روم را در پایگاه آزمایشی تغییر می‌دهد و بازخوانی هر دو را در مرورگر بررسی می‌کند. نام پایگاه باید با `curriculum_qa_` شروع شود.
