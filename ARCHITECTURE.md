# معماری ILearn

`ILearn` بر پایهٔ **Clean Architecture** و جداسازی ماژولار (Modular Clean Architecture) طراحی شده است تا قواعد دامنه و کاربرد هیچ وابستگی به میزبان (Blazor Server / WebAssembly / Android) یا جزئیات دیتابیس نداشته باشند و هر ویژگی رابط کاربری فقط به پورت کاتالوگ مورد نیاز خودش دسترسی داشته باشد.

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

- **`ILearn.Domain`**: شامل `Academy/` (`Course`، `Lesson`، `LessonSession`، `Activity`، `ActivityEvaluation`)، `CodeRoom/` (`CodeSubject`، `CodeTemplate`، `CodeExercise`)، `Interviews/` (`InterviewSubject`، `InterviewQuestion`، `InterviewSource`)، `Accounts/`، `Progress/` و `Reviewing/`.
- **`ILearn.Application`**:
  - تفکیک رابط‌ها (ISP): `IAcademyCatalog`، `ICodeRoomCatalog` و `IInterviewCatalog` هرکدام بخشی مجزا از `ICurriculum` را ارائه می‌دهند؛ صفحهٔ کُد روم فقط `ICodeRoomCatalog` و `IAcademyCatalog` را می‌بیند (بدون دسترسی به مصاحبه) و صفحهٔ مصاحبه فقط `IInterviewCatalog` را دریافت می‌کند.
  - قواعد یادگیری: `StudyCatalog`، `StudyPlanner`، `StudyTime`، `GuidedResponseValidator`، `AssessmentGrader`، `StudyHintProvider` و `StudySessionEngine`.
  - امتیاز تجربه: `Progression/LearningService` و سرویس تزریق‌شوندهٔ `ExperienceCalculator`.
- **`ILearn.Infrastructure`**:
  - `Curriculum/CurriculumSnapshot` (بدون هیچ وابستگی به داده‌های درسی درون سورس)، به‌همراه اعتبارسنج‌های ماژولار `AcademyValidator`، `AssessmentValidator`، `CodeRoomValidator` و `InterviewValidator`.
  - `Reviewing/`: کلاینت `OpenRouterClient`، ساخت پرامپت `ReviewPrompts` و هماهنگ‌کنندهٔ `Reviewer`.
- **`ILearn.Infrastructure.Server`**:
  - سازمان‌یافته زیر `Modules/`: `Academy/` (`AcademySchema`، `AcademyReader`)، `CodeRoom/` (`CodeRoomSchema`، `CodeRoomReader`)، `Interviews/` (`InterviewSchema`، `InterviewReader`)، `Curriculum/` (`CurriculumSchema`، `CurriculumMigration`، `PostgresCurriculum`، `CurriculumRuntime`) و `Accounts/`.
  - هیچ جدول محتوایی ستون `json` یا `jsonb` ندارد؛ همهٔ داده‌های درسی، جلسه‌ها، فایل‌های مرجع، گزینه‌ها، معیارها، تمرین‌های کُد روم و سؤال‌های مصاحبه در ستون‌ها و جدول‌های رابطه‌ای نرمال شده‌اند.
- **`ILearn.Presentation`**:
  - بدون هیچ ارجاع به `IServiceProvider`، `Npgsql` یا لایهٔ Infrastructure.
  - زیر `Shared/`: مؤلفه‌های مشترک `GameShell`، `WorkspaceNavigation`، `PlayerBar`، `TutorChatPanel`، `LearningText`، `SearchPicker`، `CodeAnswerEditor` و کلاس پایهٔ `AnswerWorkspace`.
  - زیر `Features/`: `Study/` (شامل `Exercises/` برای ۸ نوع تمرین هدایت‌شده و `Views/` شامل `StudyToday`، `StudyPathsView`، `StudyCalendar`، `StudyProgressView`، `StudySessionView` و `StudyReviewPanel`)، `CodeRoom/`، `Interview/` و `LegacyRedirect/Home.razor` (مسیر `/lobby`).

## مدل دادهٔ Entity-محور PostgreSQL (۱۸ جدول محتوا + `curriculum_revision`)

```mermaid
erDiagram
    curriculum_courses ||--o{ curriculum_phases : "contains"
    curriculum_phases ||--o{ curriculum_chapters : "contains"
    curriculum_chapters ||--o{ curriculum_chapter_prerequisites : "requires"
    curriculum_chapters ||--o{ curriculum_sessions : "contains"
    curriculum_chapters ||--o{ curriculum_activities : "contains"
    curriculum_activities ||--o{ curriculum_activity_files : "includes"
    curriculum_sessions ||--o{ curriculum_session_activities : "assigns"
    curriculum_activities ||--|| curriculum_session_activities : "mapped"
    curriculum_chapters ||--o{ curriculum_assessment_questions : "assesses"
    curriculum_courses ||--o{ code_room_subjects : "optional"
    code_room_subjects ||--o{ code_room_exercises : "groups"
    code_room_templates ||--o{ code_room_exercises : "formats"
    curriculum_chapters ||--o{ code_room_exercises : "optional_source"
    code_room_exercises ||--o{ code_room_exercise_files : "includes"
    curriculum_courses ||--o{ interview_subjects : "maps"
    interview_subjects ||--o{ interview_sources : "lists"
    interview_subjects ||--o{ interview_questions : "asks"
    curriculum_sessions ||--o{ interview_questions : "prepares"
    interview_questions ||--o{ interview_question_sources : "cites"
    interview_sources ||--o{ interview_question_sources : "cited"
```

هر ۱۸ جدول محتوا دارای تریگر `bump_curriculum_revision` روی `INSERT / UPDATE / DELETE` هستند تا وب هر ۳۰ ثانیه با خواندن `curriculum_revision` نسخهٔ جدید را به‌صورت اتمیک و بدون وقفه بارگذاری کند. جدول `curriculum_retired_xp` امتیاز فعالیت‌های بازنشسته را برای سازگاری سیوهای قدیمی نگه می‌دارد.

## بررسی و تست

```powershell
dotnet build ILearn.slnx -p:UsingBrowserRuntimeWorkload=false -m:1
dotnet test ILearn.Tests/ILearn.Tests.csproj --no-build --verbosity normal
```

- `ArchitectureTests` جهت وابستگی پروژه‌ها، ممنوعیت `IServiceProvider` در `ILearn.Presentation`، ایزوله‌بودن کُد روم و مصاحبه، و نبود فایل‌های `.py` یا داده‌های درسی درون سورس را به‌صورت خودکار کنترل می‌کند.
- `PostgresCurriculumIntegrationTests`، `PersistenceIntegrationTests` و `SecurityIntegrationTests` به‌طور خودکار یک کلاستر موقت PostgreSQL 18 محلی راه‌اندازی کرده و کامل بودن ۱۸ جدول، تریگرهای revision، محدودیت‌های FK/CHECK، هم‌زمانی ذخیره، امنیت OTP و نقش کم‌اختیار را می‌آزمایند.
- آزمون‌های مرورگر در `tests/e2e/` با Playwright اجرا می‌شوند:

```powershell
dotnet publish ILearn.Offline/ILearn.Offline.csproj -c Release -p:UsingBrowserRuntimeWorkload=false -o artifacts/architecture-offline
dotnet run --project deployment/ILearn.ContentTool -- export-offline artifacts/architecture-offline/wwwroot
$env:ILEARN_OFFLINE_ROOT = (Resolve-Path artifacts/architecture-offline/wwwroot).Path
node tests/e2e/curriculum-offline.cjs
node tests/e2e/academy-layout.cjs
node tests/e2e/night-workshop.cjs
```
