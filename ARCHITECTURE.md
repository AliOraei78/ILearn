# معماری ILearn

`ILearn` بر پایهٔ **Clean Architecture** و جداسازی ماژولار طراحی شده است تا قواعد دامنه و کاربرد هیچ وابستگی به میزبان (Blazor Server / WebAssembly / Android) یا جزئیات دیتابیس نداشته باشند. کل پلتفرم بر پایهٔ **مسیرهای هستهٔ مهندسی‌معکوس‌شده از مصاحبه‌ها** (`csharp-core` و `rest-api-core`) سازمان‌دهی شده است و هیچ محتوای بایگانی، کُد روم یا بانک مصاحبهٔ مجزا ندارد.

```mermaid
flowchart TD
    Web[ILearn · Blazor Server] --> Presentation[ILearn.Presentation]
    Offline[ILearn.Offline · WASM / Android] --> Presentation
    Web --> Server[ILearn.Infrastructure.Server]
    Web --> Infrastructure[ILearn.Infrastructure]
    Offline --> Infrastructure
    Offline --> IndexedDB[(IndexedDB)]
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

- **`ILearn.Domain`**: شامل `Academy/` (`Course`، `CoursePlacementQuestion`، `Lesson`، `LessonSession`، `Activity`، `ActivityEvaluation`، `JobReadyModule`، `StudyQuestion`)، `Accounts/` (`Player`، `PlayerPolicies`، `EmailAddress`، `Levels`، `PasswordPolicy`، `SessionIdentity`)، `Progress/` (`Progress`، `StudyProgress`) و `Reviewing/` (`Review`، `InterviewEvaluation`). بدون وابستگی به فریم‌ورک یا دیتابیس.
- **`ILearn.Application`**:
  - کاتالوگ آموزشگاه (`IAcademyCatalog`)، ردیابی پیشرفت و نقشهٔ پیش‌نیازها (`StudyCatalog`، `PrerequisiteGraph`، `StudyPlanner`، `StudyScheduleSettings`، `StudyTime`، `CoursePlacementService`، `InterviewSimulatorService`، `StudyTracker`، `StudySessionEngine`، `GuidedResponseValidator`، `AssessmentGrader`، `StudyHintProvider`).
  - امتیاز تجربه: `Progression/LearningService` و `ExperienceCalculator`.
  - حساب، تنظیمات AI و چت مربی: `Accounts/`، `Reviewing/` (`AiSettings`، `IAiProfileResolver`، `IReviewer`، `InterviewRubricScorer`، `TutorChat`) و `Common/PersianDates`.
- **`ILearn.Infrastructure`**:
  - `Curriculum/CurriculumSnapshot` (بدون نگهداری داده‌های درسی درون سورس C#)، به‌همراه اعتبارسنج‌های `AcademyValidator` و `AssessmentValidator`.
  - `Reviewing/`: کلاینت `AiModelClient`، مپینگ `AiSettingsMapper`، ساخت پرامپت `ReviewPrompts` و هماهنگ‌کنندهٔ `Reviewer`.
- **`ILearn.Infrastructure.Server`**:
  - پیاده‌سازی PostgreSQL زیر `Modules/`: `Academy/` (`AcademySchema`، `AcademyReader`)، `Curriculum/` (`CurriculumSchema`، `PostgresCurriculum`، `CurriculumRuntime`، `SqlReaderHelpers`) و `Accounts/` (۱۲ جدول حساب، نشست، ایمیل، تنظیمات AI و چت مربی).
  - هیچ جدول محتوایی ستون `json` یا `jsonb` ندارد؛ همهٔ دوره‌ها، پرسش‌های تعیین سطح، فصل‌ها، سناریوهای مصاحبه و روبریک‌ها، جلسه‌ها، فعالیت‌ها و آزمون‌ها در ۱۴ جدول رابطه‌ای نرمال شده‌اند.
- **`ILearn.Presentation`**:
  - بدون هیچ ارجاع به `IServiceProvider`، `Npgsql` یا لایه‌های Infrastructure.
  - زیر `Shared/`: `GameShell`، `WorkspaceNavigation`، `PlayerBar`، `Avatar`، `AvatarPicker`، `Brand`، `LearningText` و `PixelIcon`.
  - زیر `Features/`:
    - `Study/`: `Study` (بخش‌های `.Schedule.cs` و `.Session.cs` و `StudyLinks`) به‌همراه زیرپوشه‌های `Today/`، `Curriculum/`، `Session/`، `Placement/`، `Interview/`، `Calendar/`، `Tracking/`، `Settings/` و `Exercises/`.
    - `Tutor/`: `TutorChatPanel`، `TutorThreadSidebar`، `TutorTranscript` و `TutorComposer`.
    - `Settings/`: `AiSettingsPanel`.

## ابزار تولید محتوای هسته (`tools/curriculum/`)

اسکریپت‌های پایتون تولید و صحت‌سنجی محتوای دو مسیر هسته (`csharp-core` و `rest-api-core`) در `tools/curriculum/` نگهداری می‌شوند و با اجرای `tools/curriculum/build_core_pack.py` بستهٔ `artifacts/curriculum-study.pack` (نسخهٔ ۴: ۲ دوره، ۵۰ فصل، ۱۱۹ جلسه، ۱۳۰ سناریوی مصاحبه، ۲۴ پرسش تعیین سطح و ۵۰۰ پرسش ارزیابی) را تولید می‌کنند.

## مدل دادهٔ Entity-محور PostgreSQL (۱۴ جدول محتوا)

```mermaid
erDiagram
    curriculum_courses ||--o{ curriculum_phases : "contains"
    curriculum_courses ||--o{ curriculum_course_placements : "places"
    curriculum_phases ||--o{ curriculum_chapters : "contains"
    curriculum_chapters ||--o{ curriculum_chapter_prerequisites : "requires"
    curriculum_chapters ||--o| curriculum_chapter_job_ready : "enriches"
    curriculum_chapter_job_ready ||--o{ curriculum_chapter_interview_scenarios : "scenarios"
    curriculum_chapter_job_ready ||--o{ curriculum_chapter_interview_rubric : "rubric"
    curriculum_chapters ||--o{ curriculum_sessions : "contains"
    curriculum_chapters ||--o{ curriculum_activities : "contains"
    curriculum_activities ||--o{ curriculum_activity_files : "includes"
    curriculum_sessions ||--o{ curriculum_session_activities : "assigns"
    curriculum_activities ||--|| curriculum_session_activities : "mapped"
    curriculum_chapters ||--o{ curriculum_assessment_questions : "assesses"
```

هر ۱۳ جدول موجودیتی محتوا (`CurriculumSchema.AllEntityTables`) دارای تریگر `curriculum_changed` با تابع `bump_curriculum_revision()` هستند تا جدول `curriculum_revision` (`schema_version = 3`) با هر تغییر به‌روزرسانی شود و `CurriculumRuntime` هر ۳۰ ثانیه نسخهٔ جدید را به‌صورت اتمیک بارگذاری کند.

## بررسی و تست

```powershell
dotnet build ILearn.slnx -p:UsingBrowserRuntimeWorkload=false -m:1
dotnet test ILearn.Tests/ILearn.Tests.csproj --no-build --verbosity normal
```

- `ArchitectureTests` وابستگی لایه‌ها، نبود `IServiceProvider` در `ILearn.Presentation`، نبود شناسه‌های حذف‌شدهٔ بایگانی/کُدروم/بانک مصاحبه در کد، نبود فایل‌های `.py` بیرون از `tools/curriculum/` و نبود داده‌های درسی درون سورس C# را کنترل می‌کند.
- `PostgresCurriculumIntegrationTests`، `PersistenceIntegrationTests` و `SecurityIntegrationTests` با کلاستر موقت PostgreSQL 18 کامل بودن ۱۴ جدول محتوا، تریگرهای revision، محدودیت‌های FK/CHECK، هم‌زمانی ذخیره، امنیت OTP و نقش کم‌اختیار `ilearn_app` را می‌آزمایند.
- آزمون‌های مرورگر در `tests/e2e/` با Playwright اجرا می‌شوند:

```powershell
dotnet publish ILearn.Offline/ILearn.Offline.csproj -c Release -p:UsingBrowserRuntimeWorkload=false -o artifacts/offline
dotnet run --project deployment/ILearn.ContentTool -- export-offline artifacts/offline/wwwroot
$env:ILEARN_OFFLINE_ROOT = (Resolve-Path artifacts/offline/wwwroot).Path
node tests/e2e/curriculum-offline.cjs
node tests/e2e/academy-layout.cjs
node tests/e2e/night-workshop.cjs
```
