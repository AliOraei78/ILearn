namespace ILearn.Domain.Academy;

internal static class LessonNavigation
{
    public static PracticalLab? FindLab(Lesson lesson, string? labId) =>
        string.IsNullOrWhiteSpace(labId) || lesson.PracticalLabs is not { Length: > 0 }
            ? null
            : lesson.PracticalLabs.FirstOrDefault(l => string.Equals(l.Id, labId, StringComparison.Ordinal));

    public static PracticalLab[] OrderedPracticalLabs(Lesson lesson)
    {
        if (lesson.PracticalLabs is not { Length: > 0 })
            return [];

        var fallbackOrder = lesson.PracticalLabs.OrderBy(l => l.SortOrder).ThenBy(l => l.Id, StringComparer.Ordinal);
        if (lesson.Sessions is not { Length: > 0 })
            return [.. fallbackOrder];

        var activeSessions = ActiveSessionIndices(lesson);
        if (activeSessions.Length == 0)
            return [.. fallbackOrder];

        var ordered = new List<PracticalLab>(lesson.PracticalLabs.Length);
        var seen = new HashSet<string>(StringComparer.Ordinal);
        foreach (var session in activeSessions)
        {
            foreach (var lab in LabsAfterLesson(lesson, session.Resume))
            {
                if (seen.Add(lab.Id))
                    ordered.Add(lab);
            }
        }

        foreach (var lab in fallbackOrder)
        {
            if (seen.Add(lab.Id))
                ordered.Add(lab);
        }

        return [.. ordered];
    }

    public static int GetLabSequenceNumber(Lesson lesson, string? labId)
    {
        if (string.IsNullOrWhiteSpace(labId))
            return 0;

        var ordered = OrderedPracticalLabs(lesson);
        for (var i = 0; i < ordered.Length; i++)
        {
            if (string.Equals(ordered[i].Id, labId, StringComparison.Ordinal))
                return i + 1;
        }
        return 0;
    }

    public static int? PrimaryLinkedLessonNumber(Lesson lesson, PracticalLab lab)
    {
        if (lesson.Sessions is not { Length: > 0 })
            return null;

        var activeSessions = ActiveSessionIndices(lesson);
        if (activeSessions.Length == 0)
            return null;

        var activeResumeSet = activeSessions.Select(x => x.Resume).ToHashSet();
        var activeLinked = lab.LinkedLessonResumeIndices?.Where(activeResumeSet.Contains).ToArray();
        var anchorResume = activeLinked is { Length: > 0 }
            ? activeLinked.MaxBy(r => GetSessionPosition(lesson, r))
            : activeSessions[^1].Resume;

        return ActiveSessionNumber(lesson, GetSessionPosition(lesson, anchorResume));
    }

    public static PracticalLab[] LabsAfterLesson(Lesson lesson, int lessonResumeIndex)
    {
        if (lesson.PracticalLabs is not { Length: > 0 } || lesson.Sessions is not { Length: > 0 })
            return [];

        var activeSessions = ActiveSessionIndices(lesson);
        if (activeSessions.Length == 0)
            return [];

        var activeResumeSet = activeSessions.Select(x => x.Resume).ToHashSet();
        var lastResumeIndex = activeSessions[^1].Resume;
        return lesson.PracticalLabs
            .Where(lab =>
            {
                var activeLinked = lab.LinkedLessonResumeIndices?.Where(activeResumeSet.Contains).ToArray();
                return activeLinked is { Length: > 0 }
                    ? activeLinked.Contains(lessonResumeIndex) &&
                      lessonResumeIndex == activeLinked.MaxBy(r => GetSessionPosition(lesson, r))
                    : lessonResumeIndex == lastResumeIndex;
            })
            .OrderBy(lab => lab.SortOrder)
            .ThenBy(lab => lab.Id, StringComparer.Ordinal)
            .ToArray();
    }

    public static int GetSessionResumeIndex(Lesson lesson, int position) =>
        lesson.Sessions is { Length: > 0 } && position >= 0 && position < lesson.Sessions.Length
            ? lesson.Sessions[position].ResumeIndex ?? position
            : Math.Max(0, position);

    public static int ActiveSessionCount(Lesson lesson) =>
        lesson.Sessions is { Length: > 0 } ? lesson.Sessions.Count(s => !s.IsDeprecated) : 0;

    public static int ActiveSessionNumber(Lesson lesson, int position)
    {
        if (lesson.Sessions is not { Length: > 0 })
            return 1;

        var clamped = Math.Clamp(position, 0, lesson.Sessions.Length - 1);
        var number = 0;
        for (var i = 0; i <= clamped; i++)
        {
            if (!lesson.Sessions[i].IsDeprecated)
                number++;
        }
        return Math.Max(1, number);
    }

    public static int? StepActiveSessionPosition(Lesson lesson, int start, int delta)
    {
        if (lesson.Sessions is not { Length: > 0 })
            return null;

        for (var i = start; i >= 0 && i < lesson.Sessions.Length; i += delta)
        {
            if (!lesson.Sessions[i].IsDeprecated)
                return i;
        }
        return null;
    }

    public static int GetSessionPosition(Lesson lesson, int resumeIndex)
    {
        if (lesson.Sessions is not { Length: > 0 })
            return 0;

        for (var position = 0; position < lesson.Sessions.Length; position++)
        {
            if (GetSessionResumeIndex(lesson, position) == resumeIndex)
                return position;
        }
        return Math.Clamp(resumeIndex, 0, lesson.Sessions.Length - 1);
    }

    static (int Pos, int Resume)[] ActiveSessionIndices(Lesson lesson) =>
        lesson.Sessions
            .Select((s, pos) => (Session: s, Pos: pos, Resume: GetSessionResumeIndex(lesson, pos)))
            .Where(x => !x.Session.IsDeprecated)
            .Select(x => (x.Pos, x.Resume))
            .ToArray();
}
