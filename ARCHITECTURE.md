# معماری ILearn

`ILearn` یک **Modular Monolith** بر پایهٔ **Clean Architecture** است تا قواعد دامنه و کاربرد هیچ وابستگی به میزبان یا جزئیات دیتابیس نداشته باشند. پلتفرم فعال **وب (`ILearn` + PostgreSQL 18)** است (`ACTIVE_PLATFORM=web` و `ANDROID_FROZEN=true` در `.ilearn-scope.json`، `Directory.Build.props` و `AGENTS.md`). پروژهٔ `ILearn.Offline` تنها برای سازگاری کامپایل (`frozen-compile-compat-only`) در `ILearn.slnx` نگه داشته می‌شود و `ILearn.Web.slnx` راه‌حل پیش‌فرض وب است.

```mermaid
flowchart TD
    Web["ILearn (Blazor Server)"] --> Presentation[ILearn.Presentation]
    Web --> Server[ILearn.Infrastructure.Server]
    Web --> Infrastructure[ILearn.Infrastructure]
    Server --> Infrastructure
    Server --> PostgreSQL[("PostgreSQL 18 (25 tables)")]
    Presentation --> Application[ILearn.Application]
    Infrastructure --> Application
    Server --> Application
    Web --> Application
    Application --> Domain[ILearn.Domain]
```

## ماژول‌ها و مرزهای لایه

- **`ILearn.Domain`**: هستهٔ خالص بدون هیچ وابستگی NuGet شامل `Academy/` (`CourseSubjects`، `LessonNavigation`، `LessonPractice`، `LessonSession`، `Lesson`، `PracticalLab`، `JobReadyModule`)، `Accounts/`، `Progress/` (`StudyStage`، `StudySettings`، `StudyDay`، `CoursePlacementResult`، `StudyTopicProgress`، `StudyAttempt`، `StudyProgress`، `LabProgress`) و `Reviewing/`.
- **`ILearn.Application`**: هستهٔ خالص (فقط وابسته به `System*` و `ILearn.Domain`)، بدون پکیج خارجی:
  - `Identity/`: `IAccounts`، `ICurrentPlayer`، `IEmailSender`، `IEmailVerification`، `VerificationLimit`، `AccountStorageException`.
  - `Curriculum/`: `IAcademyCatalog`، `StudyTopic`، `StudyCatalog`.
  - `AiTutor/`: `AiProviderKind`، `AiDefaults`، `AiSettingsContracts`، `AiErrorMessages`، `IReviewer`، `InterviewRubricScorer`، `TutorChatContracts`، `TutorChat`.
  - `Assessment/Classic/`: `StudyQuestionSelector`، `AssessmentGrader`، `GuidedResponseValidator`، `StudyHintProvider`.
  - `Assessment/Interview/`: `OfflineRubricGrader`، `RemedialTargetRouter`، `BlindMockInterviewService`، `TestOutService`، `InterviewSimulatorService`.
  - `Learning/`: `Storage/` (`IPlayerRepository`، `PlayerStore`)، `Scheduling/` (`StudyScheduleSettings`، `StudyTime`)، `Migration/` (`ProgressMigrator`)، `Placement/` (`CoursePlacementService`)، `Planning/` (`PrerequisiteGraph`، `ModularStepSequencer`، `CandidatePrioritizer`، `DailyPlanBuilder`، `EmptyPlanDiagnoser`، `StudyPlanner`)، `Tracking/` (`DayStatusCalculator`، `StreakAndBadgeCalculator`، `ExperienceCalculator`، `StudyTracker`)، `Execution/` (`StudyStartOptions`، `SpacedRepetitionScheduler`، `PracticalLabProgressService`، `ChapterSkipService`، `StudySessionEngine`) و `Workflows/` (`StudyWorkflowService`).
  - `Common/`: `PersianDates`.
- **`ILearn.Infrastructure`**:
  - `Curriculum/`: `CurriculumSnapshot` (نسخهٔ بستهٔ ۵ بدون نگهداری دادهٔ درسی درون سورس C#)، `AcademyValidator`، `LessonValidator`، `PracticalLabValidator`، `PrerequisiteCycleValidator`، `AssessmentValidator`.
  - `AiTutor/`: `Providers/` (`IAiProviderStrategy`، `AiHttpTransport`، `OpenRouterProviderStrategy`، `CustomOpenAiProviderStrategy`، `OllamaProviderStrategy`، `AiModelClient`) و `Reviewing/` (`AiSettingsMapper`، `ReviewPrompts`، `AiResponseParser`، `Reviewer`).
- **`ILearn.Infrastructure.Server`**:
  - `Shared/`: `StorageErrors`، `AccountTransaction`، `SqlReaderHelpers`، `SchemaInitializer`.
  - `Modules/Identity/`: `IdentitySchema`، `AccountPasswords`، `PostgresAccounts`، `Profiles`، `UserSessions`، `EmailSender`، `EmailVerification`، `CredentialCleanup`، `IdentityModuleRegistration`.
  - `Modules/Curriculum/`: `AcademyReader`، `AcademySchema`، `CurriculumSchema`، `CurriculumRuntime`، `PostgresCurriculum`، `CurriculumModuleRegistration`.
  - `Modules/Learning/`: `LearningProgressSchema`، `LabProgressBatchWriter`، `AssessmentAttemptBatchWriter`، `PlayerRepository`، `LearningModuleRegistration`.
  - `Modules/AiTutor/`: `AiTutorSchema`، `ServerAiSettingsStore`، `TutorChatStore`، `AiTutorModuleRegistration`.
  - `DependencyInjection.cs` فقط ۴ ماژول سرور (`AddIdentityModule`، `AddCurriculumModule`، `AddLearningModule`، `AddAiTutorModule`)، `NpgsqlDataSource` و `SchemaInitializer` را متصل می‌کند.
- **`ILearn.Presentation`**:
  - بدون هیچ ارجاع به `IServiceProvider`، `System.Text.Json`، `JsonSerializer`، `Npgsql` یا لایه‌های Infrastructure.
  - `Shared/`: `GameShell`، `WorkspaceNavigation`، `StarterRepoGuideModal` به‌همراه `StarterRepoTemplates.cs`، `LearningText` به‌همراه `LearningMarkdownParser.cs`، `PlayerBar`، `Avatar`، `AvatarPicker`، `Brand`، `PixelIcon`.
  - `Features/Study/`: `Study.razor` (`Study.razor.cs`، `Study.Schedule.cs`، `Study.Session.cs`، `StudyBannerSection.razor`، `StudyNoticeFormatter.cs`) به‌همراه `Today/` (`EmptyPlanDiagnosisCard`، `TodayPlanStepList`)، `Curriculum/` (`ChapterLabsPanel`، `StudyChapterPreview`، `StudyPathsView`، ...)، `Session/` (`ChapterBriefingView`، `PracticalLabView`، `PrimmContentParser.cs`، ...)، `Placement/`، `Interview/` (`InterviewEvalResultCard`، `MockInterviewReportCard`، ...)، `Calendar/`، `Tracking/` و `Settings/` (`StudySettingsForm`، `StudySettingsHelpers.cs`).
  - `Features/Tutor/`: `TutorChatPanel` (تفکیک‌شده به فایل‌های partial: `.razor.cs`، `.Threads.cs`، `.JsInterop.cs`)، `TutorThreadSidebar`، `TutorTranscript`، `TutorComposer`.
  - `Features/Settings/`: `AiSettingsPanel` به‌همراه `AiSettingsHelpers.cs`.
  - `wwwroot/styles/academy.css`: واردکنندهٔ ۷ فایل ماژولار در `wwwroot/styles/academy/{layout,settings,today,calendar,session,labs,interview}.css` به‌همراه media queryهای واکنش‌گرا و overrideهای نهایی.
- **`ILearn`**:
  - `Configuration/`: `Services.cs` (`AddServerInfrastructure`، `AddWebAuthAndSecurity`، `AddApplicationModules`، `AddWebAiTutor`) و `ApplicationModulesRegistration.cs`، `WebAuthConfiguration.cs`، `WebAiConfiguration.cs`.
  - `Accounts/`: `AccountEndpoints.cs` و `AccountAuthHandlers.cs`.

## محتوای هسته (`tools/curriculum/`)

`tools/curriculum/build_core_pack.py` بستهٔ `artifacts/curriculum-study.pack` (Pack v5) را می‌سازد و با `verify_labs_isolated.py` تمام آزمایشگاه‌ها را به‌صورت ایزوله کامپایل و تست می‌کند:
- **۳ دوره**: `dev-foundations` (`1ch / 4s / 2l / 1iv`)، `csharp-core` (`27ch / 65s / 79l / 71iv`)، `rest-api-core` (`25ch / 58s / 55l / 65iv`)
- **جمع**: `53` فصل تمام‌ماژولار (Modular v4)، `127` جلسه، `136` آزمایشگاه عملی PRIMM روی `samples/ShopCore`، `137` سناریوی مصاحبهٔ Rubric، بدون هیچ پرسش تستی MCQ.

## مدل دادهٔ Entity-محور PostgreSQL (۲۵ جدول رابطه‌ای)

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

۱۱ جدول محتوا (`curriculum_*`، `schema_version = 5`) با ۱۰ تریگر `curriculum_changed` (`bump_curriculum_revision()`) به‌علاوهٔ ۱۴ جدول کاربری، پیشرفت، آزمایشگاه، تاریخچهٔ مصاحبه، ایمیل، امنیت، تنظیمات AI و چت مربی.

## بررسی و تست

```powershell
python tools/curriculum/build_core_pack.py
dotnet build ILearn.Web.slnx --no-restore -warnaserror -m:1
dotnet test ILearn.Web.slnx --no-build -m:1
```

ساختار `ILearn.Tests` در ۸ پوشهٔ ماژولار (`Architecture/`، `Identity/`، `Curriculum/`، `Learning/`، `Assessment/`، `AiTutor/`، `Presentation/`، `Infrastructure/`) سازمان‌دهی شده است و `ArchitectureTests` قوانین وابستگی لایه‌ها، قفل فریز اندروید، نبود `IServiceProvider` و `System.Text.Json`/`JsonSerializer` در `ILearn.Presentation`، نبود کامپوننت Razor یتیم و مرزهای ثبت ماژولار در `DependencyInjection.cs` و `Services.cs` را به‌طور خودکار بررسی می‌کند.
