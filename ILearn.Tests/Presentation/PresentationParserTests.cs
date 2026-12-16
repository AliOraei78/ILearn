using System.Net;
using System.Text.RegularExpressions;
using System.Xml.Linq;
using ILearn.Application.AiTutor;
using ILearn.Features.Study;
using ILearn.Features.Study.Calendar;
using ILearn.Features.Study.Curriculum;
using ILearn.Features.Study.Interview;
using ILearn.Features.Study.Placement;
using ILearn.Features.Study.Session;
using ILearn.Features.Study.Today;
using ILearn.Features.Tutor;
using ILearn.Shared;
using Microsoft.AspNetCore.Components;
using Microsoft.AspNetCore.Components.Web;
using Microsoft.Extensions.DependencyInjection;
using Microsoft.Extensions.Logging;
using Microsoft.JSInterop;

namespace ILearn.Tests;

public sealed class PresentationParserTests
{
    [Fact]
    public void PrimmContentParserSplitsStagesSpoilersAndMapsTestPaths()
    {
        const string stage3Text = """
            ### ۱. بررسی ریشه (Investigate)
            لاگ درخواست را بررسی کن.

            ### ۲. اصلاح هدفمند (Modify)
            کوئری را به AsNoTracking تغییر بده.

            ### ۳. ساخت و انتقال (Make)
            یک تست یکپارچگی بنویس.
            """;

        Assert.True(PrimmContentParser.TrySplitPrimmStage3(stage3Text, out var investigate, out var modify, out var make));
        Assert.Contains("لاگ درخواست", investigate);
        Assert.Contains("AsNoTracking", modify);
        Assert.Contains("تست یکپارچگی", make);

        const string spoiler = """
            راه‌حل پیشنهادی با تنظیم دقیق کش.
            ### تست پذیرش
            ```csharp
            public sealed class CatalogCacheTests { }
            ```
            """;
        Assert.True(PrimmContentParser.TrySplitSpoilerSolutionAndTests(spoiler, out var sol, out var tests, out var className));
        Assert.Contains("راه‌حل پیشنهادی", sol);
        Assert.Contains("CatalogCacheTests", tests);
        Assert.Equal("CatalogCacheTests", className);

        Assert.Equal(
            "tests/ShopCore.Tests/Features/Catalog/CatalogCacheTests.cs",
            PrimmContentParser.TargetTestPath("src/ShopCore.Api/Features/Catalog/CacheEndpoint.cs", "CatalogCacheTests"));
        Assert.Equal(
            "tests/ShopCore.Tests/Features/Catalog/CatalogCacheInitialTests.cs",
            PrimmContentParser.InitialTestPath("src/ShopCore.Api/Features/Catalog/CacheEndpoint.cs", "CatalogCacheTests"));
    }

    [Fact]
    public void LearningMarkdownParserExtractsHeadingsListsBlockquotesAndParagraphs()
    {
        const string markdown = """
            ## عنوان اصلی

            پاراگراف توضیحی درس.

            - نکته اول
            - نکته دوم

            1. گام یک
            2. گام دو

            > نقل‌قول معماری
            """;

        var blocks = LearningMarkdownParser.ParseMarkdownBlocks(markdown);
        Assert.Equal(5, blocks.Count);
        Assert.Equal((MarkdownBlockKind.Heading, 2), (blocks[0].Kind, blocks[0].Level));
        Assert.Equal(MarkdownBlockKind.Paragraph, blocks[1].Kind);
        Assert.Equal(MarkdownBlockKind.UnorderedList, blocks[2].Kind);
        Assert.Equal(2, blocks[2].Lines.Count);
        Assert.Equal(MarkdownBlockKind.OrderedList, blocks[3].Kind);
        Assert.Equal(MarkdownBlockKind.Blockquote, blocks[4].Kind);
    }

    [Fact]
    public void StarterRepoTemplatesStayInSyncWithShopCoreProjects()
    {
        var repoRoot = FindRepoRoot();
        var apiCsproj = XDocument.Load(Path.Combine(repoRoot, "samples", "ShopCore", "src", "ShopCore.Api", "ShopCore.Api.csproj"));
        var testsCsproj = XDocument.Load(Path.Combine(repoRoot, "samples", "ShopCore", "tests", "ShopCore.Tests", "ShopCore.Tests.csproj"));

        var apiPackages = apiCsproj.Descendants("PackageReference")
            .Select(e => e.Attribute("Include")?.Value)
            .Where(v => !string.IsNullOrWhiteSpace(v))
            .Cast<string>()
            .ToArray();
        var builtInXunit = new HashSet<string>(StringComparer.OrdinalIgnoreCase)
        {
            "xunit", "Microsoft.NET.Test.Sdk", "xunit.runner.visualstudio"
        };
        var testPackages = testsCsproj.Descendants("PackageReference")
            .Select(e => e.Attribute("Include")?.Value)
            .Where(v => !string.IsNullOrWhiteSpace(v) && !builtInXunit.Contains(v!))
            .Cast<string>()
            .ToArray();

        Assert.NotEmpty(apiPackages);
        Assert.NotEmpty(testPackages);

        foreach (var pkg in apiPackages)
            Assert.Contains($"dotnet add src/ShopCore.Api/ShopCore.Api.csproj package {pkg}", StarterRepoTemplates.AllPackageCommands, StringComparison.Ordinal);

        foreach (var pkg in testPackages)
            Assert.Contains($"dotnet add tests/ShopCore.Tests/ShopCore.Tests.csproj package {pkg}", StarterRepoTemplates.AllPackageCommands, StringComparison.Ordinal);

        Assert.DoesNotContain("Testcontainers.PostgreSql", StarterRepoTemplates.AllPackageCommands, StringComparison.Ordinal);
        Assert.Contains("--format slnx", StarterRepoTemplates.InitRepoAndSolutionCommands, StringComparison.Ordinal);
        Assert.Contains("git init -b main", StarterRepoTemplates.InitRepoAndSolutionCommands, StringComparison.Ordinal);
        Assert.Contains("dotnet new gitignore", StarterRepoTemplates.InitRepoAndSolutionCommands, StringComparison.Ordinal);
        Assert.Contains("OrderCalculatorTests", StarterRepoTemplates.FirstTestRunCommands, StringComparison.Ordinal);
        Assert.Contains("DEV00Lab01InitialTests", StarterRepoTemplates.EffectiveCliSetup(null), StringComparison.Ordinal);
    }

    [Fact]
    public async Task LearningMarkdownParserProtectsCliFlagsAndRtlPunctuation()
    {
        var flagHtml = await RenderAsync(LearningMarkdownParser.RenderRichInline("دستور `dotnet restore --force` را اجرا کن."));
        Assert.Contains("<span class=\"no-break\">--force</span>", flagHtml, StringComparison.Ordinal);
        Assert.DoesNotContain("\u2011", flagHtml, StringComparison.Ordinal);

        var rtlParensHtml = await RenderAsync(LearningMarkdownParser.RenderRichInline("از بخش Extensions (`Ctrl + Shift + X`) نصب کن."));
        Assert.Contains("(\u200F<code class=\"inline-code\" dir=\"ltr\">Ctrl + Shift + X</code>\u200F)", rtlParensHtml, StringComparison.Ordinal);

        var rtlCommaHtml = await RenderAsync(LearningMarkdownParser.RenderBidiContent("مثل Qwen3، DeepSeek-R1 و مدل‌های Reasoning"));
        Assert.Contains("</bdi>\u200F، \u200F<bdi dir=\"ltr\">DeepSeek-R1</bdi>", rtlCommaHtml, StringComparison.Ordinal);

        var pureLtrHtml = await RenderAsync(LearningMarkdownParser.RenderRichInline("Run (`dotnet restore --force`) now."));
        Assert.DoesNotContain("\u200F", pureLtrHtml, StringComparison.Ordinal);
        Assert.Contains("<span class=\"no-break\">--force</span>", pureLtrHtml, StringComparison.Ordinal);
    }

    [Fact]
    public void StudyDatesFormatsRelativeDueAndIntervals()
    {
        var today = new DateOnly(2026, 12, 15);
        Assert.Equal("امروز", StudyDates.FormatRelativeDue(today, today));
        Assert.Equal("فردا", StudyDates.FormatRelativeDue(today.AddDays(1), today));
        Assert.Equal("۳ روز دیگر", StudyDates.FormatRelativeDue(today.AddDays(3), today));
        Assert.Equal("۲ روز عقب‌افتاده", StudyDates.FormatRelativeDue(today.AddDays(-2), today));
        Assert.Equal("۱۲ روز", StudyDates.FormatInterval(12));
    }

    [Fact]
    public async Task ChapterStatusBadgeUsesProvidedOrCurrentTodayInsteadOfMinDate()
    {
        var today = DateOnly.FromDateTime(DateTime.Now);
        var state = new StudyTopicProgress { WeakReviewPending = true, ReviewOn = today.AddDays(1), ReviewIntervalDays = 6 };
        var htmlExplicit = await RenderComponentAsync<ILearn.Features.Study.Curriculum.ChapterStatusBadge>(
            new Dictionary<string, object?>
            {
                [nameof(ILearn.Features.Study.Curriculum.ChapterStatusBadge.State)] = state,
                [nameof(ILearn.Features.Study.Curriculum.ChapterStatusBadge.Unlocked)] = true,
                [nameof(ILearn.Features.Study.Curriculum.ChapterStatusBadge.Today)] = today
            });
        Assert.Contains("مرور تقویتی · فردا", htmlExplicit, StringComparison.Ordinal);

        var htmlDefaultToday = await RenderComponentAsync<ILearn.Features.Study.Curriculum.ChapterStatusBadge>(
            new Dictionary<string, object?>
            {
                [nameof(ILearn.Features.Study.Curriculum.ChapterStatusBadge.State)] = state,
                [nameof(ILearn.Features.Study.Curriculum.ChapterStatusBadge.Unlocked)] = true
            });
        Assert.Contains("مرور تقویتی · فردا", htmlDefaultToday, StringComparison.Ordinal);
        Assert.DoesNotContain("۷", htmlDefaultToday.Replace("مرور تقویتی · فردا", "", StringComparison.Ordinal), StringComparison.Ordinal);
    }

    [Fact]
    public async Task StudySessionViewHidesTestOutWhenEverMasteredOrWeakReviewPendingAndUnifiesSkipCopy()
    {
        var snapshot = CurriculumTestBuilder.BuildWithModularChapter();
        var planner = new StudyPlanner(StudyCatalog.FromCurriculum(snapshot));
        var topic = planner.Find("CSJ18")!;

        string RenderBriefing(bool everMastered, bool weakReviewPending) =>
            RenderComponentAsync<StudySessionView>(new Dictionary<string, object?>
            {
                [nameof(StudySessionView.Topic)] = topic,
                [nameof(StudySessionView.Planner)] = planner,
                [nameof(StudySessionView.Today)] = new DateOnly(2026, 12, 15),
                [nameof(StudySessionView.PlayerId)] = Guid.NewGuid(),
                [nameof(StudySessionView.Current)] = new StudyTopicProgress
                {
                    Stage = StudyStage.ChapterBriefing,
                    Open = true,
                    EverMastered = everMastered,
                    WeakReviewPending = weakReviewPending
                },
                [nameof(StudySessionView.Questions)] = Array.Empty<StudyQuestion>(),
                [nameof(StudySessionView.Answers)] = Array.Empty<string>(),
                [nameof(StudySessionView.OnStartTestOut)] = EventCallback.Factory.Create(this, () => { })
            }).GetAwaiter().GetResult();

        Assert.Contains("مصاحبه مستقیم (Test-Out)", RenderBriefing(false, false), StringComparison.Ordinal);
        Assert.DoesNotContain("مصاحبه مستقیم (Test-Out)", RenderBriefing(true, false), StringComparison.Ordinal);
        Assert.DoesNotContain("مصاحبه مستقیم (Test-Out)", RenderBriefing(false, true), StringComparison.Ordinal);

        var lessonHtml = await RenderComponentAsync<StudySessionView>(new Dictionary<string, object?>
        {
            [nameof(StudySessionView.Topic)] = topic,
            [nameof(StudySessionView.Planner)] = planner,
            [nameof(StudySessionView.Today)] = new DateOnly(2026, 12, 15),
            [nameof(StudySessionView.PlayerId)] = Guid.NewGuid(),
            [nameof(StudySessionView.Current)] = new StudyTopicProgress { Stage = StudyStage.Lesson, Open = true, LessonPosition = 0 },
            [nameof(StudySessionView.Questions)] = Array.Empty<StudyQuestion>(),
            [nameof(StudySessionView.Answers)] = Array.Empty<string>(),
            [nameof(StudySessionView.OnSkipLesson)] = EventCallback.Factory.Create<int>(this, _ => { })
        });
        Assert.Contains("رد کردن این درس (Skip)", lessonHtml, StringComparison.Ordinal);
    }

    [Fact]
    public async Task CoursePlacementViewForwardsExplicitTodayAndUsesSinglePrimaryCta()
    {
        var snapshot = CurriculumFixture.Load();
        var course = snapshot.Courses.First(c => c.Id == Lesson.CSharpCoreSubject);
        var today = new DateOnly(2026, 12, 15);
        var html = await RenderComponentAsync<CoursePlacementView>(
            new Dictionary<string, object?>
            {
                [nameof(CoursePlacementView.Course)] = course,
                [nameof(CoursePlacementView.ExistingResult)] = null,
                [nameof(CoursePlacementView.ExistingTopics)] = new Dictionary<string, StudyTopicProgress>(StringComparer.Ordinal)
                {
                    ["CSJ00"] = new() { WeakReviewPending = true, ReviewOn = today.AddDays(1), ReviewIntervalDays = 6 }
                },
                [nameof(CoursePlacementView.Today)] = today,
                [nameof(CoursePlacementView.PlayerId)] = Guid.NewGuid(),
                [nameof(CoursePlacementView.OnSkipAsBeginner)] = EventCallback.Factory.Create(this, () => { })
            },
            services => services.AddSingleton<IAcademyCatalog>(snapshot));

        Assert.Contains("مرور تقویتی · فردا", html, StringComparison.Ordinal);
        Assert.Single(Regex.Matches(html, @"class=""[^""]*\bprimary\b"));
    }

    [Fact]
    public async Task RenderCodeWithBidiCommentsIsolatesPersianWithoutBreakingAscii()
    {
        var pureAscii = await RenderAsync(LearningMarkdownParser.RenderCodeWithBidiComments("public sealed class Order { public string Url => \"https://example.com\"; }"));
        Assert.DoesNotContain("<bdi", pureAscii, StringComparison.Ordinal);

        const string mixedCode = """
            // پیشنهاد مهاجرت به HATEOAS روی تمام لیست‌های صفحه‌بندی‌شدهٔ سفارش:
            var url = "https://example.com/orders";
            var title = "خطا در محاسبهٔ مالیات";
            ~LeakyAuditWriter() => _fs.Close(); // کار همکار سابق!
            # نکتهٔ اجرایی
            var x = 1; /* انفجار زیرکلاس‌ها! */
            if (!allowedTags.Contains(tag)) // allowedTags یک List<string> است!
            // Action<T> متد بدون خروجی و o => ... یک تابع بی‌نام (لامبدا؛ جزئیات کامل در فصل ۱۱) است:
            Console.WriteLine($"سفارش {id}: {status}");
            """;
        var mixedHtml = await RenderAsync(LearningMarkdownParser.RenderCodeWithBidiComments(mixedCode));
        Assert.Contains("// <bdi dir=\"rtl\">پیشنهاد مهاجرت به <bdi dir=\"ltr\">HATEOAS</bdi> روی تمام لیست‌های صفحه‌بندی‌شدهٔ سفارش:</bdi>", mixedHtml, StringComparison.Ordinal);
        Assert.Contains("var url = \"https://example.com/orders\";", mixedHtml, StringComparison.Ordinal);
        Assert.Contains("var title = \"<bdi dir=\"rtl\">خطا در محاسبهٔ مالیات</bdi>\";", mixedHtml, StringComparison.Ordinal);
        Assert.Contains("~LeakyAuditWriter() => _fs.Close(); // <bdi dir=\"rtl\">کار همکار سابق!</bdi>", mixedHtml, StringComparison.Ordinal);
        Assert.Contains("# <bdi dir=\"rtl\">نکتهٔ اجرایی</bdi>", mixedHtml, StringComparison.Ordinal);
        Assert.Contains("var x = 1; /* <bdi dir=\"rtl\">انفجار زیرکلاس‌ها!</bdi> */", mixedHtml, StringComparison.Ordinal);
        Assert.Contains("<bdi dir=\"ltr\">List<string></bdi>", mixedHtml, StringComparison.Ordinal);
        Assert.Contains("<bdi dir=\"ltr\">Action<T></bdi>", mixedHtml, StringComparison.Ordinal);
        Assert.Contains("<bdi dir=\"ltr\">=>", mixedHtml.Replace("<bdi dir=\"ltr\">o =>", "<bdi dir=\"ltr\">=>", StringComparison.Ordinal), StringComparison.Ordinal);
        Assert.Contains("Console.WriteLine($\"<bdi dir=\"rtl\">سفارش ", mixedHtml, StringComparison.Ordinal);
        Assert.Contains("<bdi dir=\"ltr\">{id}", mixedHtml.Replace("<bdi dir=\"ltr\">id", "<bdi dir=\"ltr\">{id}", StringComparison.Ordinal), StringComparison.Ordinal);

        var outputHtml = await RenderAsync(LearningMarkdownParser.RenderCodeWithBidiComments(
            "  سفارش 101: باز\nASCII_OK\n#1 قطعی SSL (Comments=2)\n#2 خطای لاگین (Comments=1)",
            treatPlainPersianLinesAsRtl: true));
        Assert.Contains("  <bdi dir=\"rtl\">سفارش <bdi dir=\"ltr\">101</bdi>: باز</bdi>\nASCII_OK", outputHtml, StringComparison.Ordinal);
        Assert.Contains("<bdi dir=\"rtl\"><bdi dir=\"ltr\">#1</bdi> قطعی <bdi dir=\"ltr\">SSL (Comments=2)</bdi></bdi>", outputHtml, StringComparison.Ordinal);
        Assert.Contains("<bdi dir=\"rtl\"><bdi dir=\"ltr\">#2</bdi> خطای لاگین <bdi dir=\"ltr\">(Comments=1)</bdi></bdi>", outputHtml, StringComparison.Ordinal);

        const string xmlLine = "<!-- ShopCore.slnx (فرمت جدید .NET 10 بدون GUID) -->";
        const string rawLine = "ApplyMergePatch(\"\"\"{\"title\":\"عنوان فوری\",\"assignee\":null}\"\"\");";
        var xmlRawHtml = await RenderAsync(LearningMarkdownParser.RenderCodeWithBidiComments(xmlLine + "\n" + rawLine));
        Assert.Contains("<!-- <bdi dir=\"rtl\">", xmlRawHtml, StringComparison.Ordinal);
        Assert.Contains(" فرمت جدید ", xmlRawHtml.Replace("(فرمت جدید ", "( فرمت جدید ", StringComparison.Ordinal), StringComparison.Ordinal);
        Assert.Contains(" -->", xmlRawHtml, StringComparison.Ordinal);
        Assert.Contains("\"\"\"{\"title\":\"<bdi dir=\"rtl\">عنوان فوری</bdi>\",\"assignee\":null}\"\"\"", xmlRawHtml, StringComparison.Ordinal);

        var arrowHtml = await RenderAsync(LearningMarkdownParser.RenderCodeWithBidiComments(
            "1. UseExceptionHandler()      <-- بالاترین لایه تا خطاهای تمام لایه‌های بعدی را بگیرد\nGET    /api/orders?status=Open&pageSize=20        => لیست سفارش‌های باز با فیلتر در Query\n201 | سفارش ساخته شد => همراه با هدر Location به منبع تازه",
            treatPlainPersianLinesAsRtl: true));
        Assert.Contains("1. UseExceptionHandler()      <-- <bdi dir=\"rtl\">بالاترین لایه تا خطاهای تمام لایه‌های بعدی را بگیرد</bdi>", arrowHtml, StringComparison.Ordinal);
        Assert.Contains("GET    /api/orders?status=Open&pageSize=20        => <bdi dir=\"rtl\">لیست سفارش‌های باز با فیلتر در <bdi dir=\"ltr\">Query</bdi></bdi>", arrowHtml, StringComparison.Ordinal);
        Assert.StartsWith("<bdi dir=\"rtl\"><bdi dir=\"ltr\">201</bdi> | سفارش ساخته شد", arrowHtml.Split('\n')[2], StringComparison.Ordinal);

        const string curlLinux = "curl -X POST http://localhost:5050/api/orders -H \"Content-Type: application/json\" -d '{\"title\":\"سفارش مانیتور\"}'";
        const string curlWin = "curl.exe --% -X POST http://localhost:5050/api/orders -H \"Content-Type: application/json\" -d \"{\\\"title\\\":\\\"سفارش مانیتور\\\"}\"";
        const string psRest = "Invoke-RestMethod -Method Post -Uri http://localhost:5050/api/orders -ContentType \"application/json; charset=utf-8\" -Body '{\"title\":\"سفارش مانیتور\"}'";
        var bashHtml = await RenderAsync(LearningMarkdownParser.RenderCodeWithBidiComments(curlLinux + "\n" + curlWin + "\n" + psRest));
        Assert.Contains("curl -X POST http://localhost:5050/api/orders -H \"Content-Type: application/json\" -d '{\"title\":\"<bdi dir=\"rtl\">سفارش مانیتور</bdi>\"}'", bashHtml, StringComparison.Ordinal);
        Assert.Contains("curl.exe --% -X POST http://localhost:5050/api/orders -H \"Content-Type: application/json\" -d \"{\\\"title\\\":\\\"<bdi dir=\"rtl\">سفارش مانیتور</bdi>\\\"}\"", bashHtml, StringComparison.Ordinal);
        Assert.Contains("Invoke-RestMethod -Method Post -Uri http://localhost:5050/api/orders -ContentType \"application/json; charset=utf-8\" -Body '{\"title\":\"<bdi dir=\"rtl\">سفارش مانیتور</bdi>\"}'", bashHtml, StringComparison.Ordinal);

        var sqlCommentHtml = await RenderAsync(LearningMarkdownParser.RenderCodeWithBidiComments("SELECT 1; -- نکتهٔ کوئری\ndotnet build --no-build # ساخت سریع"));
        Assert.Contains("SELECT 1; -- <bdi dir=\"rtl\">نکتهٔ کوئری</bdi>", sqlCommentHtml, StringComparison.Ordinal);
        Assert.Contains("dotnet build --no-build # <bdi dir=\"rtl\">ساخت سریع</bdi>", sqlCommentHtml, StringComparison.Ordinal);
    }

    [Fact]
    public async Task PracticalLabViewUnifiesSkipCopyAndIsolatesPersianStarterCode()
    {
        var packPath = Path.Combine(FindRepoRoot(), "artifacts", "curriculum-study.pack");
        var snapshot = CurriculumSnapshot.ReadPack(File.ReadAllBytes(packPath));
        var lab = snapshot.Lessons.SelectMany(l => l.PracticalLabs).First(l => l.Id == "CSJ10-LAB-01");
        var html = await RenderComponentAsync<PracticalLabView>(
            new Dictionary<string, object?>
            {
                [nameof(PracticalLabView.Lab)] = lab,
                [nameof(PracticalLabView.OnSkip)] = EventCallback.Factory.Create(this, () => { })
            },
            services => services.AddSingleton<IJSRuntime, StubJsRuntime>());

        Assert.Contains("رد کردن آزمایشگاه (Skip)", html, StringComparison.Ordinal);
        Assert.Contains("<pre tabindex=\"0\" class=\"starter-code\" dir=\"ltr\"><code>", html, StringComparison.Ordinal);
        Assert.Contains("<bdi dir=\"rtl\">", html, StringComparison.Ordinal);
    }

    [Fact]
    public async Task InterviewSimulatorPanelUsesSinglePrimaryAfterPassingTestOutWithUnmetPrereqs()
    {
        var snapshot = CurriculumFixture.Load();
        var planner = new StudyPlanner(StudyCatalog.FromCurriculum(snapshot));
        var csj00 = planner.Find("CSJ00")!;
        var target = planner.Find("CSJ01")!;
        var html = await RenderComponentAsync<InterviewSimulatorPanel>(
            new Dictionary<string, object?>
            {
                [nameof(InterviewSimulatorPanel.Topic)] = target,
                [nameof(InterviewSimulatorPanel.Lesson)] = target.Source,
                [nameof(InterviewSimulatorPanel.Challenge)] = target.Source.JobReady!.AllInterviews[0],
                [nameof(InterviewSimulatorPanel.State)] = new StudyTopicProgress { Mastered = true },
                [nameof(InterviewSimulatorPanel.Today)] = new DateOnly(2026, 12, 15),
                [nameof(InterviewSimulatorPanel.IsTestOut)] = true,
                [nameof(InterviewSimulatorPanel.UnmetPrerequisites)] = new[] { csj00 },
                [nameof(InterviewSimulatorPanel.OnSkipUnmetPrerequisites)] = EventCallback.Factory.Create(this, () => { }),
                [nameof(InterviewSimulatorPanel.OnRecordResult)] = EventCallback.Factory.Create<InterviewSubmissionPayload>(this, _ => { })
            },
            services => services.AddSingleton<IReviewer, StubReviewer>());

        Assert.Contains("Skip خودکار پیش‌نیازها", html, StringComparison.Ordinal);
        Assert.Single(Regex.Matches(html, @"class=""[^""]*\bprimary\b"));
    }

    [Fact]
    public async Task StudyTodayPlacementBannerGetsPrimaryOnlyWhenDiagnosisHasNoPrimary()
    {
        var snapshot = CurriculumFixture.Load();
        var course = snapshot.Courses.First(c => c.Id == Lesson.CSharpCoreSubject);
        var planner = new StudyPlanner(StudyCatalog.FromCurriculum(snapshot));
        var csj00 = planner.Find("CSJ00")!;
        var today = new DateOnly(2026, 12, 15);

        Task<string> RenderToday(StudyDayDiagnosis diagnosis) => RenderComponentAsync<StudyToday>(
            new Dictionary<string, object?>
            {
                [nameof(StudyToday.Plan)] = Array.Empty<StudyTask>(),
                [nameof(StudyToday.Diagnosis)] = diagnosis,
                [nameof(StudyToday.Planner)] = planner,
                [nameof(StudyToday.Today)] = today,
                [nameof(StudyToday.PathChapters)] = Array.Empty<StudyTopic>(),
                [nameof(StudyToday.Progress)] = new StudyProgress(),
                [nameof(StudyToday.DateLabel)] = "۲۴ آذر ۱۴۰۵",
                [nameof(StudyToday.PendingPlacementCourse)] = course,
                [nameof(StudyToday.OnStartPlacement)] = EventCallback.Factory.Create<Course>(this, _ => { }),
                [nameof(StudyToday.OnSkipPlacement)] = EventCallback.Factory.Create<Course>(this, _ => { }),
                [nameof(StudyToday.Begin)] = EventCallback.Factory.Create<StudyTask>(this, _ => { }),
                [nameof(StudyToday.OpenCalendar)] = EventCallback.Factory.Create(this, () => { }),
                [nameof(StudyToday.Lighten)] = EventCallback.Factory.Create(this, () => { })
            },
            services => services.AddSingleton<IAcademyCatalog>(snapshot));

        var restHtml = await RenderToday(new StudyDayDiagnosis(EmptyPlanReason.RestDay, 0, 0));
        Assert.Single(Regex.Matches(restHtml, @"class=""[^""]*\bprimary\b"));
        Assert.Contains("class=\"primary\"", restHtml[..restHtml.IndexOf("تازه‌کارم · شروع مستقیم از ابتدا", StringComparison.Ordinal)], StringComparison.Ordinal);

        var blockedDiagnosis = new StudyDayDiagnosis(
            EmptyPlanReason.BlockedByPrerequisites,
            30,
            30,
            BlockedCourses: [new CourseReadinessInfo(course.Id, 1, 0, 0, 0, [course.Id], csj00, [csj00], [csj00])]);
        var blockedHtml = await RenderToday(blockedDiagnosis);
        Assert.Single(Regex.Matches(blockedHtml, @"class=""[^""]*\bprimary\b"));
        Assert.DoesNotContain("class=\"primary\"", blockedHtml[..blockedHtml.IndexOf("تازه‌کارم · شروع مستقیم از ابتدا", StringComparison.Ordinal)], StringComparison.Ordinal);

        var blockedEmptyCoursesHtml = await RenderToday(new StudyDayDiagnosis(EmptyPlanReason.BlockedByPrerequisites, 30, 30, BlockedCourses: []));
        Assert.Single(Regex.Matches(blockedEmptyCoursesHtml, @"class=""[^""]*\bprimary\b"));
        Assert.Contains("class=\"primary\"", blockedEmptyCoursesHtml[..blockedEmptyCoursesHtml.IndexOf("تازه‌کارم · شروع مستقیم از ابتدا", StringComparison.Ordinal)], StringComparison.Ordinal);
    }

    [Fact]
    public async Task TutorThreadSidebarDoesNotUsePrimaryOnNewChatButton()
    {
        var html = await RenderComponentAsync<TutorThreadSidebar>(
            new Dictionary<string, object?>
            {
                [nameof(TutorThreadSidebar.Threads)] = Array.Empty<TutorThread>(),
                [nameof(TutorThreadSidebar.ThreadsLoaded)] = true
            });

        Assert.Contains("گفت‌وگوی جدید", html, StringComparison.Ordinal);
        Assert.DoesNotContain("class=\"primary", html, StringComparison.Ordinal);
        Assert.DoesNotContain("primary tutor-new-btn", html, StringComparison.Ordinal);
    }

    [Fact]
    public async Task StudyBannerSectionDoesNotUsePrimaryOnBudgetBlockedRetry()
    {
        var snapshot = CurriculumFixture.Load();
        var planner = new StudyPlanner(StudyCatalog.FromCurriculum(snapshot));
        var csj00 = planner.Find("CSJ00")!;
        var html = await RenderComponentAsync<StudyBannerSection>(
            new Dictionary<string, object?>
            {
                [nameof(StudyBannerSection.Error)] = "بودجهٔ امروز کافی نیست.",
                [nameof(StudyBannerSection.Planner)] = planner,
                [nameof(StudyBannerSection.BudgetBlockedStart)] = ((StudyTopic, StudyStartOptions)?)(csj00, new StudyStartOptions())
            });

        Assert.Contains("ادامه خارج از سقف بودجهٔ امروز", html, StringComparison.Ordinal);
        Assert.DoesNotContain("class=\"primary\"", html, StringComparison.Ordinal);
    }

    [Fact]
    public async Task StudyFolioAndLearningTextOutputIsolatePersianCodeLines()
    {
        var packPath = Path.Combine(FindRepoRoot(), "artifacts", "curriculum-study.pack");
        var snapshot = CurriculumSnapshot.ReadPack(File.ReadAllBytes(packPath));
        var planner = new StudyPlanner(StudyCatalog.FromCurriculum(snapshot));
        var dev00 = planner.Find("DEV00")!;
        var folioHtml = await RenderComponentAsync<StudyFolio>(
            new Dictionary<string, object?>
            {
                [nameof(StudyFolio.Task)] = planner.Task(dev00, StudyStage.Lesson)
            });
        Assert.Contains("<pre dir=\"ltr\" tabindex=\"0\"><code>", folioHtml, StringComparison.Ordinal);
        Assert.Contains("<bdi dir=\"rtl\">", folioHtml, StringComparison.Ordinal);

        var outputMd = "```output\nسفارش 101: باز\n#1 قطعی SSL (Comments=2)\n```";
        var outputHtml = await RenderComponentAsync<LearningText>(
            new Dictionary<string, object?>
            {
                [nameof(LearningText.Text)] = outputMd,
                [nameof(LearningText.RichMarkdown)] = true
            });
        Assert.Contains("<bdi dir=\"rtl\">سفارش <bdi dir=\"ltr\">101</bdi>: باز</bdi>", outputHtml, StringComparison.Ordinal);
        Assert.Contains("<bdi dir=\"rtl\"><bdi dir=\"ltr\">#1</bdi> قطعی <bdi dir=\"ltr\">SSL (Comments=2)</bdi></bdi>", outputHtml, StringComparison.Ordinal);
    }

    [Fact]
    public async Task StudyPathsViewSelectsPrimaryRowWhenPlacementCallbackAbsent()
    {
        var snapshot = CurriculumFixture.Load();
        var planner = new StudyPlanner(StudyCatalog.FromCurriculum(snapshot));
        var html = await RenderComponentAsync<StudyPathsView>(
            new Dictionary<string, object?>
            {
                [nameof(StudyPathsView.Data)] = new StudyProgress(),
                [nameof(StudyPathsView.Planner)] = planner,
                [nameof(StudyPathsView.PathOptions)] = new[] { Lesson.CSharpCoreSubject },
                [nameof(StudyPathsView.BrowsePath)] = Lesson.CSharpCoreSubject,
                [nameof(StudyPathsView.Today)] = new DateOnly(2026, 12, 15)
            },
            services => services.AddSingleton<IAcademyCatalog>(snapshot));

        Assert.Single(Regex.Matches(html, @"class=""[^""]*\bprimary\b"));
    }

    sealed class StubJsRuntime : IJSRuntime
    {
        public ValueTask<TValue> InvokeAsync<TValue>(string identifier, object?[]? args) => ValueTask.FromResult(default(TValue)!);
        public ValueTask<TValue> InvokeAsync<TValue>(string identifier, CancellationToken cancellationToken, object?[]? args) => ValueTask.FromResult(default(TValue)!);
    }

    sealed class StubReviewer : IReviewer
    {
        public Task<Review> Get(Activity activity, string draft, CancellationToken ct, Lesson? lesson = null, string technology = "C#", string? template = null) =>
            throw new NotSupportedException();
        public Task<InterviewEvaluationResult> EvaluateInterview(Lesson lesson, string mainAnswer, string[] followUpAnswers, CancellationToken ct, int scenarioIndex = 0, int passScore = InterviewEvaluationResult.DefaultPassScore) =>
            throw new NotSupportedException();
    }

    static async Task<string> RenderComponentAsync<TComponent>(
        IDictionary<string, object?> parameters,
        Action<IServiceCollection>? configureServices = null) where TComponent : IComponent
    {
        var collection = new ServiceCollection().AddLogging();
        configureServices?.Invoke(collection);
        await using var services = collection.BuildServiceProvider();
        await using var renderer = new HtmlRenderer(services, services.GetRequiredService<ILoggerFactory>());
        return await renderer.Dispatcher.InvokeAsync(async () =>
        {
            var output = await renderer.RenderComponentAsync<TComponent>(ParameterView.FromDictionary(parameters));
            return WebUtility.HtmlDecode(output.ToHtmlString());
        });
    }

    static async Task<string> RenderAsync(RenderFragment fragment)
    {
        await using var services = new ServiceCollection().AddLogging().BuildServiceProvider();
        await using var renderer = new HtmlRenderer(services, services.GetRequiredService<ILoggerFactory>());
        return await renderer.Dispatcher.InvokeAsync(async () =>
        {
            var output = await renderer.RenderComponentAsync<FragmentHost>(
                ParameterView.FromDictionary(new Dictionary<string, object?> { [nameof(FragmentHost.Content)] = fragment }));
            return WebUtility.HtmlDecode(output.ToHtmlString());
        });
    }

    sealed class FragmentHost : IComponent
    {
        RenderHandle renderHandle;
        [Parameter] public RenderFragment? Content { get; set; }
        public void Attach(RenderHandle handle) => renderHandle = handle;
        public Task SetParametersAsync(ParameterView parameters)
        {
            parameters.SetParameterProperties(this);
            renderHandle.Render(Content ?? (_ => { }));
            return Task.CompletedTask;
        }
    }

    static string FindRepoRoot()
    {
        var dir = new DirectoryInfo(AppContext.BaseDirectory);
        while (dir is not null)
        {
            if (File.Exists(Path.Combine(dir.FullName, "ILearn.Web.slnx")))
                return dir.FullName;
            dir = dir.Parent;
        }
        throw new DirectoryNotFoundException("Could not locate ILearn.Web.slnx above test output directory.");
    }
}
