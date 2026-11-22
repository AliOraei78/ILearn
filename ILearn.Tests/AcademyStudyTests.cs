using System.Text.Json;
using ILearn.Application.Learning;

namespace ILearn.Tests;

public class AcademyStudyTests
{
    static readonly DateOnly Date = new(2026, 11, 20);
    static readonly DateTimeOffset Now = new(2026, 11, 20, 8, 0, 0, TimeSpan.Zero);
    static readonly ICurriculum Content = CurriculumFixture.Load();
    static readonly StudyPlanner Planner = new(StudyCatalog.FromCurriculum(Content));
    static readonly StudySessionEngine Sessions = new(Planner);

    [Fact]
    public void EveryChapterAndWorkshopHasOneStableEntryInTheAcademy()
    {
        Assert.Equal(Content.Lessons.Select(lesson => lesson.Id),
            Planner.Catalog.Where(topic => topic.Source is not null).Select(topic => topic.Id));
        foreach (var lesson in Content.Lessons)
        {
            var topic = Planner.Catalog.Single(topic => topic.Id == lesson.Id);
            Assert.Same(lesson, topic.Source);
            Assert.Equal(lesson.Subject, topic.Path);
            Assert.Equal(lesson.Prerequisites, topic.Prerequisites);
        }
        Assert.Equal(Content.Lessons.Select(lesson => lesson.Id).Order(),
            Content.StudyAssessments.Keys.Order());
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
    public void NewSectionPracticesStayInTheirOwnPartWhileExistingWorkshopExtrasRemain()
    {
        var chapter = Topic("R123").Source!;
        Assert.False(chapter.Sessions[chapter.GetSessionPosition(4)].Practice!.ShowWithActivity);
        Assert.False(chapter.Sessions[chapter.GetSessionPosition(5)].Practice!.ShowWithActivity);
        Assert.True(chapter.Sessions[chapter.GetSessionPosition(7)].Practice!.ShowWithActivity);
    }

    [Fact]
    public void SectionExerciseSavesAnAttemptUnderItsResumeIndex()
    {
        var topic = Topic("SQL001");
        var chapter = topic.Source!;
        var data = new StudyProgress();
        Planner.Configure(data, new() { Paths = [topic.Path], DailyMinutes = 60 });
        var state = Sessions.Start(data, topic, Date, Now);
        var first = chapter.Sessions[0].Practice!.AsExercise(chapter.GetSessionResumeIndex(0));
        var next = chapter.Sessions[1].Practice!.AsExercise(chapter.GetSessionResumeIndex(1));
        var response = new StudyGuidedResponse("SELECT id FROM copies WHERE title_id = 3;", [], true);

        Assert.Throws<InvalidOperationException>(() => StudySessionEngine.RecordGuidedResponse(topic, state, next.Id, response));
        StudySessionEngine.RecordGuidedResponse(topic, state, first.Id, response);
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
        var save = new Progress { Lesson = "SQL021" };
        save.Entries["prior"] = new() { Complete = true };
        Planner.Configure(save.Study, new() { DailyMinutes = 60, Paths = [Lesson.SqlSubject] });
        var state = Sessions.Start(save.Study, topic, Date, Now);
        Assert.Equal(0, state.LessonPosition);
        Assert.Null(Sessions.Submit(topic, save.Study, Date, Now));
        Assert.Equal(StudyStage.Lesson, state.Stage);
        Assert.Equal(1, state.LessonPosition);
        Assert.Contains(Planner.Plan(save.Study, Date, Now), task => task.Key == "SQL001/Lesson/1");

        save = JsonSerializer.Deserialize<Progress>(JsonSerializer.Serialize(save))!;
        var restored = Sessions.Start(save.Study, topic, Date, Now);
        Assert.Equal(1, restored.LessonPosition);
        Assert.Null(Sessions.Submit(topic, save.Study, Date, Now));
        Assert.Equal(StudyStage.Practice, restored.Stage);
        Assert.Equal([0, 1], restored.Sessions.Select(session => session.LessonPosition));
        Assert.Contains("SQL001/Lesson", save.Study.Days[Date].Planned);
        Assert.Contains("SQL001/Lesson/1", save.Study.Days[Date].Planned);
        Assert.Equal("SQL021", save.Lesson);
        Assert.True(save.Entries["prior"].Complete);
    }

    [Fact]
    public void ImportedMasteryUsesFreshEvidenceAfterDistinctPracticeAndRecovery()
    {
        var sql = Topic("SQL001");
        var next = Topic("SQL002");
        var study = new StudyProgress();
        Planner.Configure(study, new() { DailyMinutes = 60, Paths = [sql.Path] });
        foreach (var part in sql.Source!.Sessions)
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
        StudySessionEngine.Draft(sql, status, [first[0].Answer, "نامعتبر"]);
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
    public void ExhaustedQuestionBankNeverReusesAnIndependentQuestion()
    {
        var topic = Topic("SQL001");
        var study = new StudyProgress();
        Planner.Configure(study, new() { DailyMinutes = 60, Paths = [topic.Path] });
        var state = study.Topics[topic.Id] = new() { Stage = StudyStage.Assessment };
        for (var attempt = 0; attempt < topic.AssessmentVariants; attempt++)
        {
            state.Attempts.Add(new(StudyStage.Assessment, Date, ["bad", "bad"], 0, ["weak"]));
        }
        Assert.Null(Planner.Next(topic, study, Date));
        Assert.Throws<InvalidOperationException>(() => Sessions.Start(study, topic, Date, Now));
        Assert.Empty(StudySessionEngine.Questions(topic, state));
    }

    [Fact]
    public void AuthoredPracticeNeverDisplaysReservedAssessmentQuestions()
    {
        var topic = Topic("SQL001");
        var study = new StudyProgress();
        Planner.Configure(study, new() { DailyMinutes = 60, Paths = [topic.Path] });
        var state = study.Topics[topic.Id] = new() { Stage = StudyStage.Practice };
        Sessions.Start(study, topic, Date, Now);
        Assert.Throws<InvalidOperationException>(() => StudySessionEngine.SetPracticeVariation(topic, state, "2"));
        state.PracticeVariation = 20; // A restored backup must not repurpose an independent question.
        Assert.Equal(Content.StudyAssessments[topic.Id][0], StudySessionEngine.Questions(topic, state));
    }

    [Fact]
    public void GuidedPracticeRevealsAnswersLastAndRetriesWithAnotherSavedExample()
    {
        var topic = Topic("SQL001");
        var study = new StudyProgress();
        Planner.Configure(study, new() { DailyMinutes = 60, Paths = [topic.Path] });
        study.Topics[topic.Id] = new() { Stage = StudyStage.Practice };
        var state = Sessions.Start(study, topic, Date, Now);
        var question = StudySessionEngine.Questions(topic, state)[0];
        var answer = question.Options![int.Parse(question.Answer)];
        var hints = StudySessionEngine.Hints(topic, state);
        Assert.Equal(5, hints.Length);
        Assert.All(hints.Take(4), hint => Assert.DoesNotContain(answer, hint));
        Assert.Contains(answer, hints[4]);
        foreach (var _ in hints) StudySessionEngine.Help(topic, state);

        StudySessionEngine.Draft(topic, state, ["0", "0"]);
        Assert.False(Sessions.Submit(topic, study, Date, Now)!.Passed);
        Assert.Equal(0, state.HintLevel);
        Assert.Equal(5, state.Help);
        study = JsonSerializer.Deserialize<StudyProgress>(JsonSerializer.Serialize(study))!;
        state = Sessions.Start(study, topic, Date, Now);
        Assert.Equal(Content.StudyAssessments[topic.Id][1], StudySessionEngine.Questions(topic, state));
        StudySessionEngine.Draft(topic, state, StudySessionEngine.Questions(topic, state).Select(q => q.Answer).ToArray());
        Assert.True(Sessions.Submit(topic, study, Date, Now)!.Passed);
        Assert.Empty(StudySessionEngine.Hints(topic, state));
        Assert.Equal(Content.StudyAssessments[topic.Id][2], StudySessionEngine.Questions(topic, state));
    }

    [Fact]
    public void ChoiceOrderVariesAcrossQuestionsButKeepsTheOriginalAnswerKey()
    {
        var player = Guid.Parse("6dbfc1c2-3173-4eb2-9ca5-6a170a2f7dcd");
        var correctPositions = Content.StudyAssessments["R117"].SelectMany(variant => variant).Select(question =>
        {
            var order = question.OptionOrder(player).ToArray();
            Assert.Equal(Enumerable.Range(0, question.Options!.Length), order.Order());
            Assert.Equal(order, question.OptionOrder(player));
            return Array.IndexOf(order, int.Parse(question.Answer));
        });
        Assert.Equal(3, correctPositions.Distinct().Count());
    }

    static StudyTopic Topic(string id) => Planner.Catalog.Single(topic => topic.Id == id);
}
