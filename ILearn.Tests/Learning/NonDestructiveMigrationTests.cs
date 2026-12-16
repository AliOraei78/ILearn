using System.Text.Json;

namespace ILearn.Tests;

public sealed class NonDestructiveMigrationTests
{
    static readonly CurriculumSnapshot Pack = CurriculumSnapshot.ReadPack(
        File.ReadAllBytes(Path.GetFullPath(Path.Combine(AppContext.BaseDirectory, "../../../../artifacts/curriculum-study.pack"))));
    static readonly StudyPlanner Planner = new(StudyCatalog.FromCurriculum(Pack));
    static readonly DateOnly Date = new(2026, 12, 6);

    [Fact]
    public void LegacyV2ProgressMigratesToV3WithoutLosingHistoryOrXp()
    {
        var v2 = new Progress
        {
            Version = 2,
            Study = new StudyProgress
            {
                Settings = new StudySettings { Paths = [Lesson.CSharpCoreSubject], DailyMinutes = 30 },
                Topics =
                {
                    ["CSJ01"] = new StudyTopicProgress { Mastered = true, Stage = StudyStage.Review, ReviewOn = Date.AddDays(4) },
                    ["CSJ18"] = new StudyTopicProgress
                    {
                        Mastered = true,
                        Stage = StudyStage.Practice,
                        Sessions = [new StudySession(StudyStage.Lesson, Date.AddDays(-2), true, 480, 0, 0, 0)],
                        Attempts = [new StudyAttempt(StudyStage.Assessment, Date.AddDays(-2), ["ans"], 85, [])]
                    }
                }
            }
        };

        var json = JsonSerializer.Serialize(v2);
        var loaded = ProgressMigrator.NormalizeOnLoad(JsonSerializer.Deserialize<Progress>(json)!);

        Assert.Equal(Progress.CurrentVersion, loaded.Version);
        Assert.Equal(70, loaded.Study.Settings!.PassThresholdPercent);
        Assert.True(loaded.Study.Topics["CSJ01"].EverMastered);
        Assert.True(loaded.Study.Topics["CSJ18"].EverMastered);
        Assert.Single(loaded.Study.Topics["CSJ18"].Attempts);
        Assert.Single(loaded.Study.Topics["CSJ18"].Sessions);

        var calc = new ExperienceCalculator();
        var xpBefore = calc.Calculate(loaded);
        Assert.True(xpBefore >= 50);

        // Losing active Mastery during later weak review must never subtract earned Mastery XP
        loaded.Study.Topics["CSJ01"].Mastered = false;
        loaded.Study.Topics["CSJ01"].WeakReviewPending = true;
        Assert.Equal(xpBefore, calc.Calculate(loaded));
    }

    [Fact]
    public void MasteredChapterWithNewlyAddedLabsRemainsUnlockedAndMarksLabsOptional()
    {
        var progress = new StudyProgress { Settings = new() { Paths = [Lesson.CSharpCoreSubject], DailyMinutes = 30 } };
        for (var i = 0; i <= 18; i++)
        {
            progress.Topics[$"CSJ{i:00}"] = new StudyTopicProgress
            {
                Mastered = true,
                EverMastered = true,
                Stage = StudyStage.Review,
                ReviewOn = Date.AddDays(10)
            };
        }

        var csj18 = Pack.Lessons.Single(l => l.Id == "CSJ18");
        var csj19 = Planner.Find("CSJ19")!;
        ProgressMigrator.ReconcileModularChapterState(csj18, progress);

        Assert.True(Planner.Unlocked(csj19, progress));
        Assert.Null(Planner.Next(Planner.Find("CSJ18")!, progress, Date));
        Assert.True(ProgressMigrator.IsLabSuggestedOptional(csj18, progress, "CSJ18-LAB-01"));
        Assert.True(ProgressMigrator.IsLabSuggestedOptional(csj18, progress, "CSJ18-LAB-02"));
    }

    [Fact]
    public void LegacyPracticeStageOnUnmasteredModularChapterReconcilesToPracticalLab()
    {
        var progress = new StudyProgress();
        progress.Topics["CSJ18"] = new StudyTopicProgress
        {
            Mastered = false,
            Stage = StudyStage.Practice,
            Sessions = [new StudySession(StudyStage.Lesson, Date.AddDays(-1), true, 400, 0, 0, 0)]
        };

        var csj18 = Pack.Lessons.Single(l => l.Id == "CSJ18");
        ProgressMigrator.ReconcileModularChapterState(csj18, progress);

        Assert.Equal(StudyStage.PracticalLab, progress.Topics["CSJ18"].Stage);
        Assert.Equal("CSJ18-LAB-01", progress.Topics["CSJ18"].ActiveLabId);
    }

    [Fact]
    public void LegacyWeakReviewWithPassedPrimaryAttemptBackfillsEverMasteredAndHandlesNullCollections()
    {
        var raw = new Progress
        {
            Version = 3,
            Study = new StudyProgress
            {
                Topics =
                {
                    ["CSJ18"] = new StudyTopicProgress { Mastered = false, EverMastered = false, WeakReviewPending = true }
                },
                AssessmentAttempts =
                [
                    new UserAssessmentAttempt(
                        Guid.Empty, "CSJ18", 0, AssessmentAttemptMode.Official, "offline-rubric",
                        "pass", ["f"], [0], [], 88, 70, true, [], [], [], DateTimeOffset.UtcNow)
                ]
            }
        };
        for (var i = 0; i < 18; i++)
            raw.Study.Topics[$"CSJ{i:00}"] = new StudyTopicProgress { Mastered = true, EverMastered = true };

        var loaded = ProgressMigrator.NormalizeOnLoad(raw);
        Assert.True(loaded.Study.Topics["CSJ18"].EverMastered);
        Assert.NotEqual(Guid.Empty, loaded.Study.AssessmentAttempts[0].Id);
        Assert.True(Planner.Unlocked(Planner.Find("CSJ19")!, loaded.Study));
    }

    [Fact]
    public void LegacySplitAndShiftedLabsMigrateExactEquivalentsWithoutFalsePositives()
    {
        var completedAt = new DateTimeOffset(2026, 12, 8, 8, 0, 0, TimeSpan.Zero);
        var raw = new Progress
        {
            Version = Progress.CurrentVersion,
            Study = new StudyProgress
            {
                LabProgress =
                {
                    ["CSJ04-LAB-01"] = new UserLabProgress
                    {
                        ChapterId = "CSJ04",
                        LabId = "CSJ04-LAB-01",
                        Status = LabProgressStatus.Completed,
                        CompletedOnce = true,
                        SpentSeconds = 2259,
                        StartedAt = completedAt,
                        CompletedAt = completedAt,
                        ReadmeLogDraft = "src/ShopCore.Api/Features/Orders/Precision/MoneyInvoiceParser.cs"
                    },
                    ["CSJ08-LAB-01"] = new UserLabProgress
                    {
                        ChapterId = "CSJ08",
                        LabId = "CSJ08-LAB-01",
                        Status = LabProgressStatus.Completed,
                        CompletedOnce = true,
                        SpentSeconds = 3290,
                        ReadmeLogDraft = "src/ShopCore.Api/Features/Orders/Syntax/ReadOnlyStructParamLab.cs"
                    },
                    ["CSJ08-LAB-02"] = new UserLabProgress
                    {
                        ChapterId = "CSJ08",
                        LabId = "CSJ08-LAB-02",
                        Status = LabProgressStatus.Completed,
                        CompletedOnce = true,
                        SpentSeconds = 1286,
                        ReadmeLogDraft = "src/ShopCore.Api/Features/Orders/Syntax/OrderEventPatternRouter.cs"
                    },
                    ["CSJ11-LAB-01"] = new UserLabProgress
                    {
                        ChapterId = "CSJ11",
                        LabId = "CSJ11-LAB-01",
                        Status = LabProgressStatus.Completed,
                        CompletedOnce = true,
                        SpentSeconds = 1048,
                        ReadmeLogDraft = "src/ShopCore.Api/Features/Orders/Delegates/ClosureAndStaticLambdaLab.cs"
                    },
                    ["CSJ11-LAB-02"] = new UserLabProgress
                    {
                        ChapterId = "CSJ11",
                        LabId = "CSJ11-LAB-02",
                        Status = LabProgressStatus.Completed,
                        CompletedOnce = true,
                        SpentSeconds = 1907,
                        ReadmeLogDraft = "src/ShopCore.Api/Features/Orders/Delegates/ResilientOrderEventBus.cs"
                    },
                    ["CSJ12-LAB-01"] = new UserLabProgress
                    {
                        ChapterId = "CSJ12",
                        LabId = "CSJ12-LAB-01",
                        Status = LabProgressStatus.Completed,
                        CompletedOnce = true,
                        SpentSeconds = 96,
                        ReadmeLogDraft = "src/ShopCore.Api/Features/Orders/Collections/FastSkuMatcher.cs"
                    },
                    ["CSJ12-LAB-02"] = new UserLabProgress
                    {
                        ChapterId = "CSJ12",
                        LabId = "CSJ12-LAB-02",
                        Status = LabProgressStatus.Completed,
                        CompletedOnce = true,
                        SpentSeconds = 3443,
                        ReadmeLogDraft = "src/ShopCore.Api/Features/Orders/Collections/FrozenTariffLookup.cs"
                    }
                }
            }
        };

        var loaded = ProgressMigrator.NormalizeOnLoad(raw);
        foreach (var expected in new[] { "CSJ04-LAB-02", "CSJ08-LAB-03", "CSJ11-LAB-03", "CSJ12-LAB-03" })
        {
            Assert.True(loaded.Study.LabProgress.TryGetValue(expected, out var lp));
            Assert.Equal(LabProgressStatus.Completed, lp!.Status);
            Assert.True(lp.CompletedOnce);
            Assert.Equal(0, lp.SpentSeconds);
        }
        Assert.Equal(completedAt, loaded.Study.LabProgress["CSJ04-LAB-02"].CompletedAt);
        Assert.False(loaded.Study.LabProgress.ContainsKey("CSJ04-LAB-03"));
        Assert.False(loaded.Study.LabProgress.ContainsKey("CSJ04-LAB-04"));

        // Running migration again must remain idempotent and never mutate migrated rows.
        var countBefore = loaded.Study.LabProgress.Count;
        ProgressMigrator.NormalizeOnLoad(loaded);
        Assert.Equal(countBefore, loaded.Study.LabProgress.Count);

        // New v4 CSJ04-LAB-01 must NOT falsely complete CSJ04-LAB-02.
        var v4 = new Progress
        {
            Study = new StudyProgress
            {
                LabProgress =
                {
                    ["CSJ04-LAB-01"] = new UserLabProgress
                    {
                        ChapterId = "CSJ04",
                        LabId = "CSJ04-LAB-01",
                        Status = LabProgressStatus.Completed,
                        CompletedOnce = true,
                        ReadmeLogDraft = "src/ShopCore.Api/Features/Orders/MoneyPrecision/OrderInvoiceCalculator.cs"
                    }
                }
            }
        };
        ProgressMigrator.NormalizeOnLoad(v4);
        Assert.False(v4.Study.LabProgress.ContainsKey("CSJ04-LAB-02"));

        // Existing in-progress target lab must NOT be overwritten.
        var withTarget = new Progress
        {
            Study = new StudyProgress
            {
                LabProgress =
                {
                    ["CSJ04-LAB-01"] = new UserLabProgress
                    {
                        ChapterId = "CSJ04",
                        LabId = "CSJ04-LAB-01",
                        Status = LabProgressStatus.Completed,
                        CompletedOnce = true,
                        ReadmeLogDraft = "src/ShopCore.Api/Features/Orders/Precision/MoneyInvoiceParser.cs"
                    },
                    ["CSJ04-LAB-02"] = new UserLabProgress
                    {
                        ChapterId = "CSJ04",
                        LabId = "CSJ04-LAB-02",
                        Status = LabProgressStatus.InProgress,
                        PredictAnswer = "in-progress draft"
                    }
                }
            }
        };
        ProgressMigrator.NormalizeOnLoad(withTarget);
        Assert.Equal(LabProgressStatus.InProgress, withTarget.Study.LabProgress["CSJ04-LAB-02"].Status);
        Assert.Equal("in-progress draft", withTarget.Study.LabProgress["CSJ04-LAB-02"].PredictAnswer);

        // Split-sibling CSJ08-LAB-01 alone migrates CSJ08-LAB-02 without chaining into CSJ08-LAB-03.
        var splitOnly = new Progress
        {
            Study = new StudyProgress
            {
                LabProgress =
                {
                    ["CSJ08-LAB-01"] = new UserLabProgress
                    {
                        ChapterId = "CSJ08",
                        LabId = "CSJ08-LAB-01",
                        Status = LabProgressStatus.Completed,
                        CompletedOnce = true,
                        ReadmeLogDraft = "src/ShopCore.Api/Features/Orders/Syntax/ReadOnlyStructParamLab.cs"
                    }
                }
            }
        };
        ProgressMigrator.NormalizeOnLoad(splitOnly);
        Assert.True(splitOnly.Study.LabProgress.ContainsKey("CSJ08-LAB-02"));
        Assert.False(splitOnly.Study.LabProgress.ContainsKey("CSJ08-LAB-03"));
    }

    [Fact]
    public void PruneUnknownContentPreservesCompletedOnceAndEmptyChapterLabs()
    {
        var study = new StudyProgress
        {
            Settings = new StudySettings { Paths = [Lesson.CSharpCoreSubject], DailyMinutes = 30 },
            LabProgress =
            {
                ["OLD-DONE"] = new UserLabProgress { ChapterId = "REMOVED", LabId = "OLD-DONE", Status = LabProgressStatus.InProgress, CompletedOnce = true },
                ["EMPTY-CH"] = new UserLabProgress { ChapterId = "", LabId = "EMPTY-CH", Status = LabProgressStatus.InProgress },
                ["OLD-NO-COMP"] = new UserLabProgress { ChapterId = "REMOVED", LabId = "OLD-NO-COMP", Status = LabProgressStatus.InProgress }
            }
        };

        var pruned = StudyScheduleSettings.PruneUnknownContent(study, [Lesson.CSharpCoreSubject], Planner.Catalog.Select(t => t.Id).ToHashSet(StringComparer.Ordinal));
        Assert.True(pruned);
        Assert.True(study.LabProgress.ContainsKey("OLD-DONE"));
        Assert.True(study.LabProgress.ContainsKey("EMPTY-CH"));
        Assert.False(study.LabProgress.ContainsKey("OLD-NO-COMP"));
    }

    [Fact]
    public void ReopenedLabPreservesOriginalCompletedAtAndCompletedOnce()
    {
        var csj10 = Planner.Find("CSJ10")!;
        var originalDoneAt = new DateTimeOffset(2026, 12, 10, 12, 0, 0, TimeSpan.Zero);
        var reopenedAt = new DateTimeOffset(2026, 12, 12, 12, 0, 0, TimeSpan.Zero);
        var recompletedAt = new DateTimeOffset(2026, 12, 14, 12, 0, 0, TimeSpan.Zero);

        var progress = new StudyProgress
        {
            Settings = new StudySettings { Paths = [Lesson.CSharpCoreSubject], DailyMinutes = 30 },
            LabProgress =
            {
                ["CSJ10-LAB-02"] = new UserLabProgress
                {
                    ChapterId = "CSJ10",
                    LabId = "CSJ10-LAB-02",
                    Status = LabProgressStatus.Completed,
                    CompletedOnce = true,
                    StartedAt = originalDoneAt,
                    CompletedAt = originalDoneAt,
                    SpentSeconds = 100
                }
            }
        };
        for (var i = 0; i < 10; i++)
            progress.Topics[$"CSJ{i:00}"] = new StudyTopicProgress { Mastered = true, EverMastered = true };

        var engine = new StudySessionEngine(Planner);
        progress.Topics["CSJ10"] = new StudyTopicProgress
        {
            Stage = StudyStage.PracticalLab,
            RemedialLabIds = ["CSJ10-LAB-02"]
        };

        // Real Start() with RemedialLabIds triggers ReopenLabProgress internally.
        engine.Start(progress, csj10, DateOnly.FromDateTime(reopenedAt.UtcDateTime), reopenedAt,
            new StudyStartOptions(AllowOutsideBudget: true, LabId: "CSJ10-LAB-02"));
        Assert.True(progress.LabProgress["CSJ10-LAB-02"].CompletedOnce);
        Assert.Equal(LabProgressStatus.InProgress, progress.LabProgress["CSJ10-LAB-02"].Status);
        Assert.Equal(originalDoneAt, progress.LabProgress["CSJ10-LAB-02"].CompletedAt);

        engine.Submit(csj10, progress, DateOnly.FromDateTime(recompletedAt.UtcDateTime), recompletedAt);
        Assert.Equal(originalDoneAt, progress.LabProgress["CSJ10-LAB-02"].CompletedAt);
        Assert.True(progress.LabProgress["CSJ10-LAB-02"].CompletedOnce);
        Assert.Equal(LabProgressStatus.Completed, progress.LabProgress["CSJ10-LAB-02"].Status);
    }

    [Fact]
    public void LegacyReviewStepsBackfillReviewIntervalDaysWithoutChangingExistingReviewDates()
    {
        var review0 = Date.AddDays(2);
        var review1 = Date.AddDays(8);
        var review2 = Date.AddDays(20);
        var review3 = Date.AddDays(45);

        var raw = new Progress
        {
            Version = 3,
            Study = new StudyProgress
            {
                Settings = new StudySettings
                {
                    Paths = [Lesson.CSharpCoreSubject],
                    DailyMinutes = 30,
                    ReviewMultiplier = 0,
                    ReviewMaxIntervalDays = 0
                },
                Topics =
                {
                    ["CSJ00"] = new StudyTopicProgress { Mastered = true, ReviewStep = 0, ReviewOn = review0 },
                    ["CSJ01"] = new StudyTopicProgress { Mastered = true, ReviewStep = 1, ReviewOn = review1 },
                    ["CSJ02"] = new StudyTopicProgress { Mastered = true, ReviewStep = 2, ReviewOn = review2 },
                    ["CSJ03"] = new StudyTopicProgress { Mastered = true, ReviewStep = 3, ReviewOn = review3 }
                }
            }
        };

        var migrated = ProgressMigrator.NormalizeOnLoad(raw);
        Assert.Equal(2.0, migrated.Study.Settings!.ReviewMultiplier);
        Assert.Equal(90, migrated.Study.Settings.ReviewMaxIntervalDays);
        Assert.Equal(3, migrated.Study.Topics["CSJ00"].ReviewIntervalDays);
        Assert.Equal(10, migrated.Study.Topics["CSJ01"].ReviewIntervalDays);
        Assert.Equal(25, migrated.Study.Topics["CSJ02"].ReviewIntervalDays);
        Assert.Equal(60, migrated.Study.Topics["CSJ03"].ReviewIntervalDays);
        Assert.Equal(review0, migrated.Study.Topics["CSJ00"].ReviewOn);
        Assert.Equal(review1, migrated.Study.Topics["CSJ01"].ReviewOn);
        Assert.Equal(review2, migrated.Study.Topics["CSJ02"].ReviewOn);
        Assert.Equal(review3, migrated.Study.Topics["CSJ03"].ReviewOn);

        // Idempotent re-normalization keeps intervals untouched
        ProgressMigrator.NormalizeOnLoad(migrated);
        Assert.Equal(25, migrated.Study.Topics["CSJ02"].ReviewIntervalDays);
    }
}
