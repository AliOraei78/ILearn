using System.Text.Json;

namespace ILearn.Tests;

public class AcademyStudyTests
{
    static readonly DateOnly Date = new(2026, 11, 20);
    static readonly DateTimeOffset Now = new(2026, 11, 20, 8, 0, 0, TimeSpan.Zero);
    static readonly CurriculumSnapshot Content = CurriculumFixture.Load();
    static readonly StudyPlanner Planner = new(StudyCatalog.FromCurriculum(Content));
    static readonly StudySessionEngine Sessions = new(Planner);

    [Fact]
    public void EveryChapterHasOneStableEntryInTheAcademy()
    {
        Assert.Equal(Content.Lessons.Select(lesson => lesson.Id), Planner.Catalog.Select(topic => topic.Id));
        foreach (var lesson in Content.Lessons)
        {
            var topic = Planner.Catalog.Single(item => item.Id == lesson.Id);
            Assert.Same(lesson, topic.Source);
            Assert.Equal(lesson.Subject, topic.Path);
            Assert.Equal(lesson.Prerequisites, topic.Prerequisites);
        }
        Assert.Equal(Content.Lessons.Select(lesson => lesson.Id).Order(), Content.StudyAssessments.Keys.Order());
        Assert.All(Planner.Catalog, topic => Assert.True(topic.CanAssess(0), topic.Id));
    }

    [Fact]
    public void EveryTeachingSessionHasAPracticeAndEquivalentSavedPosition()
    {
        Assert.All(Content.Lessons, lesson =>
        {
            for (var index = 0; index < lesson.Sessions.Length; index++)
            {
                var part = lesson.Sessions[index];
                var resumeIndex = lesson.GetSessionResumeIndex(index);
                Assert.Equal(index, lesson.GetSessionPosition(resumeIndex));
                Assert.True(part.Practice is { Prompt.Length: > 0, Criteria.Length: > 0 } || part.ActivityIds.Length > 0,
                    $"{lesson.Id}/{resumeIndex} needs a practice.");
            }
        });
    }

    [Fact]
    public void SessionPracticeVisibilityRespectsAuthorConfiguration()
    {
        var chapter = Topic("R001").Source;
        Assert.False(chapter.Sessions[chapter.GetSessionPosition(0)].Practice!.ShowWithActivity);
        Assert.False(chapter.Sessions[chapter.GetSessionPosition(1)].Practice!.ShowWithActivity);
        Assert.True(chapter.Sessions[chapter.GetSessionPosition(2)].Practice!.ShowWithActivity);
    }

    [Fact]
    public void SectionExerciseSavesAnAttemptUnderItsResumeIndex()
    {
        var topic = Topic("SQL001");
        var chapter = topic.Source;
        var data = new StudyProgress();
        Planner.Configure(data, new() { Paths = [topic.Path], DailyMinutes = 60 });
        var state = Sessions.Start(data, topic, Date, Now);
        var first = chapter.Sessions[0].Practice!.AsExercise(chapter.GetSessionResumeIndex(0));
        var next = chapter.Sessions[1].Practice!.AsExercise(chapter.GetSessionResumeIndex(1));
        var response = new StudyGuidedResponse("SELECT id FROM copies WHERE title_id = 3;", [], true);

        Assert.Throws<InvalidOperationException>(() => GuidedResponseValidator.Record(topic, state, next.Id, response));
        GuidedResponseValidator.Record(topic, state, first.Id, response);
        var restored = JsonSerializer.Deserialize<StudyProgress>(JsonSerializer.Serialize(data))!.Topics[topic.Id];
        var attempt = restored.GuidedResponses[first.Id];
        Assert.Equal(response.Draft, attempt.Draft);
        Assert.True(attempt.Checked);
        Assert.Empty(attempt.Choices);
        Assert.False(restored.Mastered);
        Assert.Empty(restored.Attempts);
    }

    [Fact]
    public void MultiPartChapterPlansEachPartAndResumesWithoutWritingLegacyProgress()
    {
        var topic = Topic("SQL001");
        var save = new Progress { Lesson = "SQL002" };
        save.Entries["prior"] = new() { Complete = true };
        Planner.Configure(save.Study, new() { DailyMinutes = 60, Paths = [Lesson.SqlSubject] });
        var state = Sessions.Start(save.Study, topic, Date, Now);
        Assert.Equal(0, state.LessonPosition);
        Assert.Null(Sessions.Submit(topic, save.Study, Date, Now));
        Assert.Equal(StudyStage.Lesson, state.Stage);
        Assert.Equal(1, state.LessonPosition);
        Assert.Contains(Planner.Plan(save.Study, Date, Now), task => task.Key == "SQL001/Lesson/2");

        save = JsonSerializer.Deserialize<Progress>(JsonSerializer.Serialize(save))!;
        var restored = Sessions.Start(save.Study, topic, Date, Now);
        Assert.Equal(1, restored.LessonPosition);
        Assert.Null(Sessions.Submit(topic, save.Study, Date, Now));
        Assert.Equal(StudyStage.Practice, restored.Stage);
        Assert.Equal([0, 1], restored.Sessions.Select(session => session.LessonPosition));
        Assert.Contains("SQL001/Lesson", save.Study.Days[Date].Planned);
        Assert.Contains("SQL001/Lesson/2", save.Study.Days[Date].Planned);
        Assert.Equal("SQL002", save.Lesson);
        Assert.True(save.Entries["prior"].Complete);
    }

    [Fact]
    public void MasteryRequiresFreshEvidenceAfterDistinctPracticeAndRecovery()
    {
        var sql = Topic("SQL001");
        var next = Topic("SQL002");
        var study = new StudyProgress();
        Planner.Configure(study, new() { DailyMinutes = 60, Paths = [sql.Path] });
        foreach (var _ in sql.Source.Sessions)
        {
            Sessions.Start(study, sql, Date, Now);
            Assert.Null(Sessions.Submit(sql, study, Date, Now));
        }
        var status = Sessions.Start(study, sql, Date, Now);
        var practice = StudySessionEngine.Questions(sql, status);
        StudySessionEngine.Help(sql, status);
        StudySessionEngine.Draft(sql, status, practice.Select(question => question.Answer).ToArray());
        Assert.True(Sessions.Submit(sql, study, Date, Now)!.Passed);
        Assert.False(Planner.Unlocked(next, study));

        Sessions.Start(study, sql, Date, Now);
        var first = StudySessionEngine.Questions(sql, status);
        Assert.Equal(Content.StudyAssessments[sql.Id][2], first);
        Assert.Throws<InvalidOperationException>(() => StudySessionEngine.Help(sql, status));
        StudySessionEngine.Draft(sql, status, [first[0].Answer, "9999"]);
        Assert.False(Sessions.Submit(sql, study, Date, Now)!.Passed);

        Sessions.Start(study, sql, Date, Now);
        var recovery = Assert.Single(StudySessionEngine.Questions(sql, status));
        Assert.Same(Content.StudyAssessments[sql.Id][1][1], recovery);
        Assert.NotEqual(practice[1].Prompt, recovery.Prompt);
        StudySessionEngine.Draft(sql, status, [recovery.Answer]);
        Assert.True(Sessions.Submit(sql, study, Date, Now)!.Passed);

        Sessions.Start(study, sql, Date, Now);
        var second = StudySessionEngine.Questions(sql, status);
        Assert.Equal(Content.StudyAssessments[sql.Id][3], second);
        StudySessionEngine.Draft(sql, status, second.Select(question => question.Answer).ToArray());
        Assert.True(Sessions.Submit(sql, study, Date, Now)!.Passed);
        Assert.True(Planner.Unlocked(next, study));
    }

    [Fact]
    public void IndependentAssessmentsAvoidRepetitionFirstAndCycleAfterRecoveryWithoutDeadlocking()
    {
        var topic = Topic("SQL001");
        var study = new StudyProgress();
        Planner.Configure(study, new() { DailyMinutes = 60, Paths = [topic.Path] });
        var state = study.Topics[topic.Id] = new() { Stage = StudyStage.Assessment };

        var seenPrompts = new HashSet<string>(StringComparer.Ordinal);
        for (var attempt = 0; attempt < topic.AssessmentVariants; attempt++)
        {
            Assert.True(topic.HasFreshAssessment(state.Attempts.Count));
            Assert.Equal(0, topic.AssessmentCycle(state.Attempts.Count));
            var questions = StudySessionEngine.Questions(topic, state);
            Assert.All(questions, q => Assert.True(seenPrompts.Add(q.Prompt)));
            state.Attempts.Add(new(StudyStage.Assessment, Date, ["bad", "bad"], 0, [questions[0].Skill]));
        }

        Assert.False(topic.HasFreshAssessment(state.Attempts.Count));
        Assert.Equal(1, topic.AssessmentCycle(state.Attempts.Count));
        Assert.True(topic.CanAssess(state.Attempts.Count));

        // After exhausting fresh variants, the learner is never permanently locked out: cycling continues cleanly.
        var nextTask = Planner.Next(topic, study, Date);
        Assert.NotNull(nextTask);
        Assert.Equal(StudyStage.Assessment, nextTask!.Stage);
        var started = Sessions.Start(study, topic, Date, Now);
        var recycled = StudySessionEngine.Questions(topic, started);
        Assert.NotEmpty(recycled);
        StudySessionEngine.Draft(topic, started, recycled.Select(q => q.Answer).ToArray());
        var passed = Sessions.Submit(topic, study, Date, Now)!;
        Assert.True(passed.Passed);
        Assert.True(started.Mastered);
    }

    [Fact]
    public void CourseReadinessReportsExternalPrerequisitesForAllTwelveCourses()
    {
        var packPath = Path.GetFullPath(Path.Combine(AppContext.BaseDirectory, "../../../../artifacts/curriculum-study.pack"));
        var pack = CurriculumSnapshot.ReadPack(File.ReadAllBytes(packPath));
        var realPlanner = new StudyPlanner(StudyCatalog.FromCurriculum(pack));

        var study = new StudyProgress();
        Assert.True(realPlanner.CourseReadiness(Lesson.CSharpSubject, study).AvailableChapters > 0);
        Assert.True(realPlanner.CourseReadiness(Lesson.GitSubject, study).AvailableChapters > 0);
        Assert.True(realPlanner.CourseReadiness(Lesson.SqlSubject, study).AvailableChapters > 0);
        Assert.True(realPlanner.CourseReadiness(Lesson.RestApiSubject, study).AvailableChapters > 0);

        var pg = realPlanner.CourseReadiness(Lesson.PostgreSqlSubject, study);
        Assert.Equal(0, pg.AvailableChapters);
        Assert.Equal("PG01", pg.FirstBlockedChapter?.Id);
        Assert.Equal([Lesson.SqlSubject], pg.RequiredCourseIds);
        Assert.Contains(pg.RootPrerequisites, t => t.Id == "SQL001");

        var tsql = realPlanner.CourseReadiness(Lesson.SqlServerSubject, study);
        Assert.Equal(0, tsql.AvailableChapters);
        Assert.Equal([Lesson.SqlSubject], tsql.RequiredCourseIds);

        var ef = realPlanner.CourseReadiness(Lesson.EfCoreSubject, study);
        Assert.Equal(0, ef.AvailableChapters);
        Assert.Contains(Lesson.RestApiSubject, ef.RequiredCourseIds);
        Assert.Contains(Lesson.SqlSubject, ef.RequiredCourseIds);

        var dapper = realPlanner.CourseReadiness(Lesson.DapperSubject, study);
        Assert.Equal(0, dapper.AvailableChapters);
        Assert.Equal("DAP01", dapper.FirstBlockedChapter?.Id);
        Assert.Contains(Lesson.SqlSubject, dapper.RequiredCourseIds);
        Assert.Contains(Lesson.RestApiSubject, dapper.RequiredCourseIds);

        var auth = realPlanner.CourseReadiness(Lesson.AuthSecuritySubject, study);
        Assert.Equal(0, auth.AvailableChapters);
        Assert.Equal("AUTH01", auth.FirstBlockedChapter?.Id);
        Assert.Contains(Lesson.RestApiSubject, auth.RequiredCourseIds);
        Assert.Contains(Lesson.EfCoreSubject, auth.RequiredCourseIds);

        var docker = realPlanner.CourseReadiness(Lesson.DockerSubject, study);
        Assert.Equal(0, docker.AvailableChapters);
        Assert.Equal("DOC01", docker.FirstBlockedChapter?.Id);
        Assert.Contains(Lesson.RestApiSubject, docker.RequiredCourseIds);
        Assert.Contains(Lesson.EfCoreSubject, docker.RequiredCourseIds);

        var testing = realPlanner.CourseReadiness(Lesson.DiTestingTddSubject, study);
        Assert.Equal(0, testing.AvailableChapters);
        Assert.Equal("TST01", testing.FirstBlockedChapter?.Id);
        Assert.Contains(Lesson.EfCoreSubject, testing.RequiredCourseIds);
        Assert.Contains(Lesson.DockerSubject, testing.RequiredCourseIds);

        var arch = realPlanner.CourseReadiness(Lesson.ArchitecturePatternsSubject, study);
        Assert.Equal(0, arch.AvailableChapters);
        Assert.Equal("ARC01", arch.FirstBlockedChapter?.Id);
        Assert.Contains(Lesson.DiTestingTddSubject, arch.RequiredCourseIds);

        // Mastering API001..API005 reaches API006 which requires R020 from C#.
        foreach (var id in new[] { "API001", "API002", "API003", "API004", "API005" })
            study.Topics[id] = new() { Mastered = true };
        var api = realPlanner.CourseReadiness(Lesson.RestApiSubject, study);
        Assert.Equal(0, api.AvailableChapters);
        Assert.Equal("API006", api.FirstBlockedChapter?.Id);
        Assert.Equal([Lesson.CSharpSubject], api.RequiredCourseIds);
    }

    [Fact]
    public void FreePracticeAndSelfTestWorkForAllChaptersWithoutMutatingProgressOrLeakingUnseenExams()
    {
        var locked = Topic("EF01");
        var snapshotBefore = JsonSerializer.Serialize(new StudyProgress());
        var study = new StudyProgress();

        // Free practice and free self-test work even on locked chapters with zero configuration.
        Assert.Equal(2, StudySessionEngine.FreeVariantCount(locked, null, StudyFreeMode.Practice));
        Assert.Equal(2, StudySessionEngine.FreeVariantCount(locked, null, StudyFreeMode.SelfTest));

        var freePractice = StudySessionEngine.FreeQuestions(locked, null, StudyFreeMode.Practice, 0);
        Assert.Equal(5, StudyHintProvider.HintsFor(freePractice).Length);

        var freeSelfUnmastered = StudySessionEngine.FreeQuestions(locked, null, StudyFreeMode.SelfTest, 1);
        var officialUnseen = Content.StudyAssessments[locked.Id][2];
        Assert.NotEqual(officialUnseen[0].Prompt, freeSelfUnmastered[0].Prompt);

        var graded = StudySessionEngine.GradeFree(locked, freeSelfUnmastered,
            freeSelfUnmastered.Select(q => q.Answer).ToArray(), StudyFreeMode.SelfTest, Date);
        Assert.True(graded.Passed);
        Assert.Equal(100, graded.Score);
        Assert.NotNull(graded.Rubric);
        Assert.Equal(snapshotBefore, JsonSerializer.Serialize(study));

        // Once mastered, free self-test unlocks all independent exam variants for review without altering mastery.
        var masteredState = new StudyTopicProgress { Mastered = true };
        Assert.Equal(locked.AssessmentVariants, StudySessionEngine.FreeVariantCount(locked, masteredState, StudyFreeMode.SelfTest));
        var masteredFreeExam = StudySessionEngine.FreeQuestions(locked, masteredState, StudyFreeMode.SelfTest, 0);
        Assert.Equal(officialUnseen[0].Prompt, masteredFreeExam[0].Prompt);
    }

    [Fact]
    public void GuidedPracticeRevealsAnswersLastAndRetriesWithAlternateVariant()
    {
        var topic = Topic("SQL001");
        var study = new StudyProgress();
        Planner.Configure(study, new() { DailyMinutes = 60, Paths = [topic.Path] });
        study.Topics[topic.Id] = new() { Stage = StudyStage.Practice };
        var state = Sessions.Start(study, topic, Date, Now);
        var question = StudySessionEngine.Questions(topic, state)[0];
        var answer = question.Options![int.Parse(question.Answer)];
        var hints = StudyHintProvider.Hints(topic, state);
        Assert.Equal(5, hints.Length);
        Assert.All(hints.Take(4), hint => Assert.DoesNotContain(answer, hint));
        Assert.Contains(answer, hints[4]);
        foreach (var _ in hints) StudySessionEngine.Help(topic, state);

        StudySessionEngine.Draft(topic, state, ["1", "99"]);
        Assert.False(Sessions.Submit(topic, study, Date, Now)!.Passed);
        Assert.Equal(0, state.HintLevel);
        Assert.Equal(5, state.Help);
        study = JsonSerializer.Deserialize<StudyProgress>(JsonSerializer.Serialize(study))!;
        state = Sessions.Start(study, topic, Date, Now);
        Assert.Equal(Content.StudyAssessments[topic.Id][1], StudySessionEngine.Questions(topic, state));
        StudySessionEngine.Draft(topic, state, StudySessionEngine.Questions(topic, state).Select(q => q.Answer).ToArray());
        Assert.True(Sessions.Submit(topic, study, Date, Now)!.Passed);
        Assert.False(StudyHintProvider.AllowsHelp(state.Stage));
        Assert.Empty(StudyHintProvider.Hints(topic, state));
        Assert.Equal(Content.StudyAssessments[topic.Id][2], StudySessionEngine.Questions(topic, state));
    }

    [Fact]
    public void ChoiceOrderVariesAcrossQuestionsButKeepsTheOriginalAnswerKey()
    {
        var player = Guid.Parse("6dbfc1c2-3173-4eb2-9ca5-6a170a2f7dcd");
        var questions = Enumerable.Range(0, 12).Select(i =>
            new StudyQuestion("مهارت", $"سؤال شماره {i}", "0", "توضیح", ["گزینه الف", "گزینه ب", "گزینه ج"]) { Kind = "choice" });
        var correctPositions = questions.Select(question =>
        {
            var order = question.OptionOrder(player).ToArray();
            Assert.Equal(Enumerable.Range(0, question.Options!.Length), order.Order());
            Assert.Equal(order, question.OptionOrder(player));
            return Array.IndexOf(order, int.Parse(question.Answer));
        });
        Assert.True(correctPositions.Distinct().Count() >= 2);
    }

    static StudyTopic Topic(string id) => Planner.Catalog.Single(topic => topic.Id == id);
}
