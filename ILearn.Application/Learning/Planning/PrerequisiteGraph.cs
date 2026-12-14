using ILearn.Application.Curriculum;

namespace ILearn.Application.Learning;

/// <summary>Evaluates topic prerequisites, blocking chains, course readiness, and stable session keys.</summary>
public sealed class PrerequisiteGraph(IReadOnlyList<StudyTopic> catalog)
{
    readonly IReadOnlyDictionary<string, StudyTopic> byId =
        catalog.ToDictionary(topic => topic.Id, StringComparer.Ordinal);

    public IReadOnlyList<StudyTopic> Catalog { get; } = catalog;

    public StudyTopic? Find(string id) => byId.GetValueOrDefault(id);

    static bool IsMet(string topicId, StudyProgress progress, IReadOnlySet<string>? projectedMastered) =>
        progress.Topics.GetValueOrDefault(topicId) is { Mastered: true } or { Skipped: true } ||
        (progress.Topics.GetValueOrDefault(topicId) is { WeakReviewPending: true } st &&
         (st.EverMastered ||
          st.Attempts.Any(a => a.Passed) ||
          st.InterviewAttempts.Any(a => a.Passed && a.ScenarioIndex == 0) ||
          progress.AssessmentAttempts.Any(a => a.ChapterId == topicId && a.Passed && a.ScenarioOrder == 0 && a.AttemptMode is AssessmentAttemptMode.Official or AssessmentAttemptMode.Review or AssessmentAttemptMode.TestOut))) ||
        (projectedMastered is not null && projectedMastered.Contains(topicId));

    public bool Unlocked(StudyTopic topic, StudyProgress progress, IReadOnlySet<string>? projectedMastered = null)
    {
        var visited = new HashSet<string>(StringComparer.Ordinal);
        bool Check(StudyTopic current) => current.Prerequisites.All(id =>
            IsMet(id, progress, projectedMastered) &&
            byId.TryGetValue(id, out var parent) &&
            (!visited.Add(id) || Check(parent)));
        return Check(topic);
    }

    public IReadOnlyList<StudyTopic> BlockingPrerequisites(StudyTopic topic, StudyProgress progress) =>
        topic.Prerequisites
            .Where(id => !IsMet(id, progress, null) && byId.ContainsKey(id))
            .Select(id => byId[id])
            .ToArray();

    public IReadOnlyList<StudyTopic> AllUnmetPrerequisites(StudyTopic topic, StudyProgress progress)
    {
        var result = new List<StudyTopic>();
        var visited = new HashSet<string>(StringComparer.Ordinal);

        void Walk(StudyTopic current)
        {
            foreach (var id in current.Prerequisites)
            {
                if (IsMet(id, progress, null) || !byId.TryGetValue(id, out var parent))
                    continue;
                if (!visited.Add(id)) continue;
                Walk(parent);
                result.Add(parent);
            }
        }

        Walk(topic);
        return result;
    }

    public IReadOnlyList<StudyTopic> RootPrerequisites(StudyTopic topic, StudyProgress progress)
    {
        var roots = new List<StudyTopic>();
        var visited = new HashSet<string>(StringComparer.Ordinal);

        void Walk(StudyTopic current)
        {
            foreach (var id in current.Prerequisites)
            {
                if (IsMet(id, progress, null) || !byId.TryGetValue(id, out var parent))
                    continue;
                if (!visited.Add(id)) continue;
                var parentUnmet = parent.Prerequisites.Any(grandId => byId.ContainsKey(grandId) && !IsMet(grandId, progress, null));
                if (!parentUnmet)
                    roots.Add(parent);
                else
                    Walk(parent);
            }
        }

        Walk(topic);
        return roots;
    }

    public CourseReadinessInfo CourseReadiness(string courseId, StudyProgress progress)
    {
        var chapters = Catalog.Where(topic => topic.Path == courseId).ToArray();
        var mastered = chapters.Count(topic =>
            progress.Topics.GetValueOrDefault(topic.Id) is { Mastered: true } or { Skipped: true });
        var unlocked = chapters.Count(topic => Unlocked(topic, progress));
        var available = chapters.Count(topic =>
            progress.Topics.GetValueOrDefault(topic.Id) is not { Mastered: true } and not { Skipped: true } && Unlocked(topic, progress));

        var firstBlocked = available > 0
            ? null
            : chapters.FirstOrDefault(topic =>
                progress.Topics.GetValueOrDefault(topic.Id) is not { Mastered: true } and not { Skipped: true } && !Unlocked(topic, progress));

        var immediate = firstBlocked is null ? [] : BlockingPrerequisites(firstBlocked, progress);
        var roots = firstBlocked is null ? [] : RootPrerequisites(firstBlocked, progress);
        var requiredCourses = new List<string>();
        var visited = new HashSet<string>(StringComparer.Ordinal);

        void CollectExternalCourses(StudyTopic current)
        {
            foreach (var id in current.Prerequisites)
            {
                if (IsMet(id, progress, null) || !byId.TryGetValue(id, out var parent))
                    continue;
                if (!visited.Add(id)) continue;
                if (parent.Path != courseId && !requiredCourses.Contains(parent.Path, StringComparer.Ordinal))
                    requiredCourses.Add(parent.Path);
                CollectExternalCourses(parent);
            }
        }

        if (firstBlocked is not null)
            CollectExternalCourses(firstBlocked);

        return new(
            courseId,
            chapters.Length,
            mastered,
            unlocked,
            available,
            requiredCourses,
            firstBlocked,
            immediate,
            roots);
    }

    public static int SessionPosition(StudyTopic? topic, StudySession session)
    {
        if (session.Stage != StudyStage.Lesson) return 0;
        var pos = session.LessonResumeIndex is { } resumeIndex && topic is not null
            ? topic.Source.GetSessionPosition(resumeIndex)
            : session.LessonPosition;
        return topic is not null && topic.Source.Sessions.Length > 0
            ? Math.Clamp(pos, 0, topic.Source.Sessions.Length - 1)
            : pos;
    }

    public static int SessionResumeIndex(StudyTopic? topic, StudySession session)
    {
        if (session.Stage != StudyStage.Lesson) return 0;
        if (session.LessonResumeIndex is { } resumeIndex) return resumeIndex;
        if (topic is null || topic.Source.Sessions.Length == 0) return session.LessonPosition;
        return topic.Source.GetSessionResumeIndex(SessionPosition(topic, session));
    }

    public static string SessionProgressKey(string topicId, StudyTopic? topic, StudySession session) =>
        session.Stage == StudyStage.PracticalLab && !string.IsNullOrWhiteSpace(session.LabId)
            ? StudyTask.ProgressKey(topicId, session.Stage, 0, session.LabId)
            : StudyTask.ProgressKey(topicId, session.Stage, SessionResumeIndex(topic, session));
}
