# معماری ILearn

`ILearn` بر پایهٔ **Clean Architecture** و جداسازی ماژولار طراحی شده است تا قواعد دامنه و کاربرد هیچ وابستگی به میزبان (Blazor Server / WebAssembly / Android) یا جزئیات دیتابیس نداشته باشند. کل پلتفرم بر پایهٔ **مسیرهای هستهٔ مهندسی‌معکوس‌شده از مصاحبه‌ها** (`csharp-core` و `rest-api-core`) سازمان‌دهی شده است و هیچ محتوای بایگانی، کُد روم یا بانک مصاحبهٔ مجزا ندارد. آزمایشگاه‌های عملی فصل‌های ارتقایافته بر پایهٔ دامین عمومی فروشگاه آنلاین (`ShopCore` شامل `Product`، `Order`، `OrderItem`، `Payment` و `User` روی `.NET 10`) و الگوی PRIMM پیاده‌سازی می‌شوند.

```mermaid
flowchart TD
    Web[ILearn · Blazor Server] --> Presentation[ILearn.Presentation]
    Offline[ILearn.Offline · WASM / Android] --> Presentation
    Web --> Server[ILearn.Infrastructure.Server]
    Web --> Infrastructure[ILearn.Infrastructure]
    Offline --> Infrastructure
    Offline --> IndexedDB[(IndexedDB v5)]
    Server --> Infrastructure
    Server --> PostgreSQL[(PostgreSQL 18)]
    Presentation --> Application[ILearn.Application]
    Infrastructure --> Application
    Server --> Application
    Web --> Application
    Offline --> Application
    Application --> Domain[ILearn.Domain]
```

## ماژول‌ها و مرزهای لایه

- **`ILearn.Domain`**: شامل `Academy/` (`Course`، `Lesson`، `LessonSession`، `StudySessionType`، `PracticalLab`، `LabTier`، `LabArchetype`، `Activity`، `ActivityEvaluation`، `JobReadyModule`، `StudyQuestion`)، `Accounts/` (`Player`، `PlayerPolicies`، `EmailAddress`، `Levels`، `PasswordPolicy`، `SessionIdentity`)، `Progress/` (`Progress`، `StudyProgress`، `UserLabProgress`، `UserAssessmentAttempt`) و `Reviewing/` (`Review`، `InterviewEvaluation`). بدون وابستگی به فریم‌ورک یا دیتابیس.
- **`ILearn.Application`**:
  - کاتالوگ آموزشگاه (`IAcademyCatalog`)، ردیابی پیشرفت، گراف پیش‌نیازها، ماشین مرور تقویتی و بازیابی (`StudyCatalog`، `PrerequisiteGraph`، `StudyPlanner`، `StudyScheduleSettings`، `StudyTime`، `CoursePlacementService`، `InterviewSimulatorService`، `StudyTracker`، `StudySessionEngine`، `ProgressMigrator`، `GuidedResponseValidator`، `AssessmentGrader`، `StudyHintProvider`).
  - امتیاز تجربه: `Progression/LearningService` و `ExperienceCalculator`.
  - حساب، تنظیمات AI و چت مربی: `Accounts/`، `Reviewing/` (`AiSettings`، `IAiProfileResolver`، `IReviewer`، `InterviewRubricScorer`، `TutorChat`) و `Common/PersianDates`.
- **`ILearn.Infrastructure`**:
  - `Curriculum/CurriculumSnapshot` (نسخهٔ بسته ۵ بدون نگهداری داده‌های درسی درون سورس C#)، به‌همراه اعتبارسنج‌های `AcademyValidator` و `AssessmentValidator`.
  - `Reviewing/`: کلاینت `AiModelClient`، مپینگ `AiSettingsMapper`، ساخت پرامپت `ReviewPrompts` و هماهنگ‌کنندهٔ `Reviewer`.
- **`ILearn.Infrastructure.Server`**:
  - پیاده‌سازی PostgreSQL زیر `Modules/`: `Academy/` (`AcademySchema`، `AcademyReader`)، `Curriculum/` (`CurriculumSchema`، `PostgresCurriculum`، `CurriculumRuntime`، `SqlReaderHelpers`) و `Accounts/` (۱۴ جدول شامل پیشرفت کاربر، `user_lab_progress`، `user_assessment_attempts`، نشست، ایمیل، تنظیمات AI و چت مربی).
  - هیچ جدول محتوایی ستون `json` یا `jsonb` ندارد؛ همهٔ دوره‌ها، فازها، فصل‌ها، پیش‌نیازها، بخش‌های JobReady، سناریوهای مصاحبه، روبریک‌های لینک‌شده، جلسه‌ها و آزمایشگاه‌ها در ۱۱ جدول رابطه‌ای محتوا (`schema_version = 5`) نرمال شده‌اند.
- **`ILearn.Presentation`**:
  - بدون هیچ ارجاع به `IServiceProvider`، `Npgsql` یا لایه‌های Infrastructure.
  - زیر `Shared/`: `GameShell`، `WorkspaceNavigation`، `StarterRepoGuideModal`، `PlayerBar`، `Avatar`، `AvatarPicker`، `Brand`، `LearningText` و `PixelIcon`.
  - زیر `Features/`:
    - `Study/`: `Study` (بخش‌های `.Schedule.cs` و `.Session.cs` و `StudyLinks`) به‌همراه زیرپوشه‌های `Today/`، `Curriculum/`، `Session/` (`ChapterBriefingView`، `PracticalLabView` و...)، `Placement/` (`CoursePlacementView`)، `Interview/`، `Calendar/`، `Tracking/`، `Settings/` و `Exercises/`.
    - `Tutor/`: `TutorChatPanel`، `TutorThreadSidebar`، `TutorTranscript` و `TutorComposer`.
    - `Settings/`: `AiSettingsPanel`.

## ابزار تولید محتوای هسته (`tools/curriculum/`)

اسکریپت‌های پایتون تولید و صحت‌سنجی محتوای دو مسیر هسته (`csharp-core` و `rest-api-core`) در `tools/curriculum/` نگهداری می‌شوند و با اجرای `tools/curriculum/build_core_pack.py` بستهٔ `artifacts/curriculum-study.pack` (نسخهٔ ۵: ۲ دوره، ۵۲ فصل تمام‌ماژولار Modular v4، ۱۲۳ جلسه، ۱۳۴ آزمایشگاه عملی PRIMM تک‌مفهومی روی مخزن آمادهٔ `samples/ShopCore`، ۱۳۶ سناریوی مصاحبهٔ Rubric، بدون هیچ پرسش MCQ) را تولید می‌کنند. هم‌زمان `tools/curriculum/sync_shopcore_starter.py` مخزن آمادهٔ اجرای `samples/ShopCore/` (۱۳۴ ماژول اولیه + ۱۳۴ تست xUnit مرحلهٔ Run بدون نیاز به Docker) را همگام‌سازی و راستی‌آزمایی می‌کند.

## مدل دادهٔ Entity-محور PostgreSQL (۱۱ جدول محتوا + ۱۴ جدول کاربری)

```mermaid
erDiagram
    curriculum_courses ||--o{ curriculum_phases : "contains"
    curriculum_phases ||--o{ curriculum_chapters : "contains"
    curriculum_chapters ||--o{ curriculum_chapter_prerequisites : "requires"
    curriculum_chapters ||--o| curriculum_chapter_job_ready : "enriches"
    curriculum_chapter_job_ready ||--o{ curriculum_chapter_interview_scenarios : "scenarios"
    curriculum_chapter_job_ready ||--o{ curriculum_chapter_interview_rubric : "rubric"
    curriculum_chapters ||--o{ curriculum_sessions : "contains"
    curriculum_chapters ||--o{ curriculum_practical_labs : "has_labs"
    curriculum_practical_labs ||--o{ curriculum_practical_lab_lessons : "linked_lessons"
```

هر ۱۰ جدول موجودیتی محتوا (`CurriculumSchema.AllEntityTables`) دارای تریگر `curriculum_changed` با تابع `bump_curriculum_revision()` هستند تا جدول `curriculum_revision` (`schema_version = 5`) با هر تغییر به‌روزرسانی شود و `CurriculumRuntime` هر ۳۰ ثانیه نسخهٔ جدید را به‌صورت اتمیک بارگذاری کند. در کلاینت آفلاین، IndexedDB نسخهٔ ۵ (`ilearn`) نیز پیشرفت آزمایشگاه‌ها (`labProgress`) و تاریخچهٔ مصاحبه‌ها (`assessmentAttempts`) را همگام با وضعیت مطالعه (`state`) به‌صورت اتمیک نگهداری و پشتیبان‌گیری می‌کند.

- بستهٔ آفلاین PWA (`ILearn.Offline`) علاوه بر حالت کاملاً Offline-First، از تنظیمات OpenRouter / OpenAI-compatible / Ollama محلی نیز پشتیبانی می‌کند و بستهٔ Android در حالت FixedOpenRouter از مدل رایگان ازپیش‌تنظیم‌شده استفاده می‌کند.

## بررسی و تست

```powershell
python tools/curriculum/build_core_pack.py
dotnet build ILearn.slnx -p:UsingBrowserRuntimeWorkload=false -warnaserror -m:1
dotnet test ILearn.Tests/ILearn.Tests.csproj --no-build --verbosity normal
```

- `ArchitectureTests` وابستگی لایه‌ها، نبود `IServiceProvider` در `ILearn.Presentation`، نبود شناسه‌های حذف‌شدهٔ بایگانی/کُدروم/بانک مصاحبه در کد، نبود فایل‌های `.py` بیرون از `tools/curriculum/` و نبود داده‌های درسی درون سورس C# را کنترل می‌کند.
- `PostgresCurriculumIntegrationTests`، `PersistenceIntegrationTests` و `SecurityIntegrationTests` با کلاستر موقت PostgreSQL 18 کامل بودن ۱۱ جدول محتوا (`schema_version = 5`)، پاک‌سازی جداول منقضی‌شده، تریگرهای revision، یکتایی constraintها، هم‌زمانی ذخیرهٔ اتمیک (حساب + آزمایشگاه + تاریخچه)، امنیت OTP و نقش کم‌اختیار `ilearn_app` را می‌آزمایند.
- آزمون‌های مرورگر در `tests/e2e/` با Playwright اجرا می‌شوند:

```powershell
dotnet publish ILearn.Offline/ILearn.Offline.csproj -c Release -p:UsingBrowserRuntimeWorkload=false -o artifacts/offline
dotnet run --project deployment/ILearn.ContentTool -- export-offline artifacts/offline/wwwroot
$env:ILEARN_OFFLINE_ROOT = (Resolve-Path artifacts/offline/wwwroot).Path
node tests/e2e/curriculum-offline.cjs
node tests/e2e/academy-layout.cjs
node tests/e2e/night-workshop.cjs
node tests/e2e/job-ready-core-track.cjs
```
