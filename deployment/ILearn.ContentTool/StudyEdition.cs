using ILearn.Domain.Learning;
using ILearn.Infrastructure.Learning;

namespace ILearn.ContentTool;

public static class StudyEdition
{
    public static CurriculumSnapshot FromLegacy(CurriculumSnapshot previous)
    {
        var chapters = previous.Lessons.Where(chapter => !chapter.Legacy).Select(AdaptChapter).ToArray();
        var ids = chapters.Select(chapter => chapter.Id).ToHashSet(StringComparer.Ordinal);
        var next = new CurriculumSnapshot(previous.Courses, Array.AsReadOnly(chapters), previous.CodeRoomSamples,
            previous.Interviews, Array.AsReadOnly(chapters.Select(chapter => $"{chapter.Id} {chapter.Title}").ToArray()), [],
            previous.StudyAssessments.Where(entry => ids.Contains(entry.Key)).ToDictionary(entry => entry.Key, entry => entry.Value),
            new Dictionary<string, int>(), UsesStudyRoutine: true) { CodeTemplates = previous.CodeTemplates };

        return KeepEarnedRewards(next, previous).Validate();
    }

    public static CurriculumSnapshot KeepEarnedRewards(CurriculumSnapshot next, CurriculumSnapshot previous)
    {
        var retired = new Dictionary<string, int>(previous.RetiredActivityXp, StringComparer.Ordinal);
        foreach (var (key, value) in previous.ActivityRewards().Concat(next.RetiredActivityXp)) retired.TryAdd(key, value);
        foreach (var (key, _) in next.ActivityRewards()) retired.Remove(key);
        return next with { RetiredActivityXp = retired };
    }

    static Lesson AdaptChapter(Lesson chapter)
    {
        var exercises = chapter.Activities.ToDictionary(activity => activity.Id, GuidedExercise.Adapt, StringComparer.Ordinal);
        return new Lesson
        {
            Id = chapter.Id, CourseId = chapter.Subject, Archived = false, Title = chapter.Title, Summary = chapter.Summary,
            Phase = chapter.Phase, PhaseTitle = chapter.PhaseTitle, Topics = chapter.Topics, Objective = chapter.Objective,
            Example = chapter.Example, ExampleOutput = chapter.ExampleOutput, Prerequisites = [.. chapter.Prerequisites],
            Activities = chapter.Activities.Select(activity => exercises[activity.Id]).ToList(),
            Sessions = chapter.Sessions.Select((session, index) => new LessonSession
            {
                ResumeIndex = chapter.GetSessionResumeIndex(index), Title = session.Title, Goal = session.Goal,
                Text = session.Text, CommonMistake = session.CommonMistake, Practice = session.Practice,
                ActivityIds = session.ActivityIds.Select(id => exercises[id].Id).ToArray()
            }).ToArray()
        };
    }
}
