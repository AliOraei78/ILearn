namespace ILearn.Infrastructure.Curriculum;

/// <summary>Validates core lesson metadata, teaching sessions, resume indices, and guided activities.</summary>
internal static class LessonValidator
{
    public static int[] Validate(Lesson lesson, HashSet<string> lessonIds, HashSet<string> courseIds)
    {
        if (string.IsNullOrWhiteSpace(lesson.Id) || !AcademyValidator.ChapterIdRegex().IsMatch(lesson.Id) ||
            string.IsNullOrWhiteSpace(lesson.Title) || lesson.Phase < 0 || string.IsNullOrWhiteSpace(lesson.PhaseTitle) ||
            lesson.Summary is null || lesson.Topics is null || lesson.Objective is null ||
            lesson.Example is null || lesson.ExampleOutput is null ||
            !courseIds.Contains(lesson.Subject) ||
            lesson.Prerequisites is null || lesson.Activities is null || lesson.Sessions is null ||
            lesson.Activities.Any(a => a is null) ||
            (!lesson.IsModularV4 && lesson.Activities.Count == 0) ||
            lesson.Prerequisites.Any(id => string.IsNullOrWhiteSpace(id) || id == lesson.Id || !lessonIds.Contains(id)) ||
            lesson.Activities.Select(activity => activity.Id).Distinct().Count() != lesson.Activities.Count)
            throw new InvalidDataException("Invalid lesson: " + lesson.Id);

        foreach (var activity in lesson.Activities)
        {
            if (lesson.IsModularV4 && activity.Kind is "choice" or "match")
                throw new InvalidDataException($"Modular chapter {lesson.Id} forbids MCQ/choice activity '{activity.Id}'.");
            ValidateActivity(lesson, activity);
        }

        var sessions = lesson.Sessions;
        if (sessions.Length == 0 || !sessions.Any(s => s is { IsDeprecated: false }))
            throw new InvalidDataException("Invalid teaching sessions for " + lesson.Id);

        if (sessions.Any(s => s is null || string.IsNullOrWhiteSpace(s.Title) || string.IsNullOrWhiteSpace(s.Goal) ||
            string.IsNullOrWhiteSpace(s.Text) || string.IsNullOrWhiteSpace(s.CommonMistake) || s.ActivityIds is null ||
            !Enum.IsDefined(s.SessionType) || s.EstimatedMinutes is < 1 or > 120))
            throw new InvalidDataException("Incomplete teaching session in " + lesson.Id);

        if (!sessions.SelectMany(s => s.ActivityIds).Order().SequenceEqual(lesson.Activities.Select(a => a.Id).Order()))
            throw new InvalidDataException("Teaching sessions must cover each activity once in " + lesson.Id);

        var resumeIndices = Enumerable.Range(0, sessions.Length).Select(lesson.GetSessionResumeIndex).ToArray();
        if (resumeIndices.Any(index => index is < 0 or int.MaxValue) || resumeIndices.Distinct().Count() != sessions.Length)
            throw new InvalidDataException("Teaching session resume indices must be valid and unique in " + lesson.Id);

        if (sessions.Any(s => s.Practice is { } practice &&
            (string.IsNullOrWhiteSpace(practice.Prompt) || string.IsNullOrWhiteSpace(practice.Criteria))))
            throw new InvalidDataException("Incomplete practice prompt/criteria in " + lesson.Id);

        if (!lesson.IsModularV4 && sessions.Any(s => !s.IsDeprecated && s.Practice is null && s.ActivityIds.Length == 0))
            throw new InvalidDataException("Incomplete independent practice in " + lesson.Id);

        return sessions
            .Select((s, pos) => (s.IsDeprecated, idx: lesson.GetSessionResumeIndex(pos)))
            .Where(x => !x.IsDeprecated)
            .Select(x => x.idx)
            .ToArray();
    }

    static void ValidateActivity(Lesson lesson, Activity activity)
    {
        if (string.IsNullOrWhiteSpace(activity.Id) ||
            string.IsNullOrWhiteSpace(activity.Title) ||
            string.IsNullOrWhiteSpace(activity.Prompt) ||
            string.IsNullOrWhiteSpace(activity.Solution) ||
            string.IsNullOrWhiteSpace(activity.Hint) ||
            string.IsNullOrWhiteSpace(activity.Explanation) ||
            !ActivityEvaluation.StudyGuidedKinds.Contains(activity.Kind) ||
            !ValidStudyActivity(activity))
            throw new InvalidDataException("Invalid or incomplete study activity: " + lesson.ActivityKey(activity.Id));

        if (activity.OptionHints.Length != 0 &&
            (activity.Kind != "choice" || activity.OptionHints.Length != activity.Options.Length ||
             activity.Answers.Length == 0 ||
             activity.Answers.Any(key => !int.TryParse(key, out var idx) || idx < 0 || idx >= activity.Options.Length) ||
             activity.OptionHints.Where((_, index) => !activity.Answers.Contains(index.ToString())).Any(string.IsNullOrWhiteSpace)))
            throw new InvalidDataException("Invalid option hints in " + lesson.Id);
    }

    static bool ValidStudyActivity(Activity activity) => activity.Kind switch
    {
        "choice" => activity.Options.Length >= 2 && activity.Answers.Length > 0 &&
            (!activity.Multiple && activity.Answers.Length == 1 || activity.Multiple) &&
            activity.Answers.Distinct().Count() == activity.Answers.Length &&
            activity.Answers.All(answer => int.TryParse(answer, out var index) && index >= 0 && index < activity.Options.Length),
        "bug-line" => !string.IsNullOrWhiteSpace(activity.Code) && activity.Answers is [var lineText] &&
            int.TryParse(lineText, out var line) && line >= 1 && line <= activity.Code.Replace("\r\n", "\n").Split('\n').Length,
        "fill-blank" => !string.IsNullOrWhiteSpace(activity.Solution) &&
            activity.AcceptedAnswers.All(alt => !string.IsNullOrWhiteSpace(alt)),
        "order" => activity.Options.Length >= 2 && activity.Options.Distinct().Count() == activity.Options.Length &&
            IsValidPermutation(activity.Answers, activity.Options.Length) &&
            activity.AcceptedAnswers.All(alt => IsValidPermutation(alt.Split(',', StringSplitOptions.TrimEntries), activity.Options.Length)),
        "match" => activity.Rows.Length >= 2 && activity.Options.Length >= 2 &&
            activity.Rows.Distinct().Count() == activity.Rows.Length &&
            activity.Options.Distinct().Count() == activity.Options.Length &&
            activity.Answers.Length == activity.Rows.Length &&
            IsValidMatchPairs(activity.Answers, activity.Rows.Length, activity.Options.Length),
        "repair" => !string.IsNullOrWhiteSpace(activity.Code) && !string.IsNullOrWhiteSpace(activity.SolutionCode) &&
            activity.AnswerFormat is "code" or "sql" or "http",
        _ => true
    };

    static bool IsValidPermutation(string[] values, int count) =>
        values.Length == count &&
        values.Select(v => int.TryParse(v, out var idx) ? idx : -1).Order().SequenceEqual(Enumerable.Range(0, count));

    static bool IsValidMatchPairs(string[] pairs, int rows, int options)
    {
        var seenRows = new HashSet<int>();
        foreach (var pair in pairs)
        {
            if (pair.Split(':') is not [var rText, var oText] ||
                !int.TryParse(rText, out var r) || !int.TryParse(oText, out var o) ||
                r < 0 || r >= rows || o < 0 || o >= options || !seenRows.Add(r))
                return false;
        }
        return seenRows.Count == rows;
    }
}
