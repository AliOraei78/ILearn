namespace ILearn.Infrastructure.Curriculum;

static class AcademyValidator
{
    public static void Validate(IReadOnlyList<Course> courses, IReadOnlyList<Lesson> lessons)
    {
        var ids = lessons.Select(lesson => lesson.Id).ToHashSet(StringComparer.Ordinal);
        if (ids.Count == 0 || ids.Count != lessons.Count)
            throw new InvalidDataException("Curriculum lessons must be present and unique. Import the curriculum before starting ILearn.");

        var courseIds = courses.Select(course => course.Id).ToHashSet(StringComparer.Ordinal);
        var activeCourses = lessons.Select(lesson => lesson.Subject);
        if (courseIds.Count == 0 || courseIds.Count != courses.Count || !courseIds.SetEquals(activeCourses) ||
            courses.Any(course => string.IsNullOrWhiteSpace(course.Id) || string.IsNullOrWhiteSpace(course.Title) ||
                string.IsNullOrWhiteSpace(course.DisplayTitle) ||
                course.Track is not (Course.CoreTrack or Course.ReferenceTrack)))
            throw new InvalidDataException("Each curriculum course must have a title, valid track, and at least one active chapter.");

        foreach (var course in courses)
            ValidateCoursePlacement(course);

        foreach (var lesson in lessons)
            ValidateLesson(lesson, ids, courseIds);

        if (lessons.GroupBy(lesson => (lesson.Subject, lesson.Phase))
            .Any(phase => phase.Select(lesson => lesson.PhaseTitle).Distinct().Count() != 1))
            throw new InvalidDataException("Chapters in a course phase must share the phase title.");

        ValidatePrerequisites(lessons);
    }

    static void ValidateLesson(Lesson lesson, HashSet<string> lessonIds, HashSet<string> courseIds)
    {
        if (string.IsNullOrWhiteSpace(lesson.Id) || string.IsNullOrWhiteSpace(lesson.Title) ||
            !courseIds.Contains(lesson.Subject) || lesson.Activities.Count == 0 ||
            lesson.Prerequisites.Any(id => id == lesson.Id || !lessonIds.Contains(id)) ||
            lesson.Activities.Select(activity => activity.Id).Distinct().Count() != lesson.Activities.Count)
            throw new InvalidDataException("Invalid lesson: " + lesson.Id);

        foreach (var activity in lesson.Activities)
            ValidateActivity(lesson, activity);

        var sessions = lesson.Sessions;
        if (sessions.Length == 0)
            throw new InvalidDataException("Invalid teaching sessions for " + lesson.Id);

        if (sessions.Any(s => s is null || string.IsNullOrWhiteSpace(s.Title) || string.IsNullOrWhiteSpace(s.Goal) ||
            string.IsNullOrWhiteSpace(s.Text) || string.IsNullOrWhiteSpace(s.CommonMistake) || s.ActivityIds is null))
            throw new InvalidDataException("Incomplete teaching session in " + lesson.Id);

        if (!sessions.SelectMany(s => s.ActivityIds).Order().SequenceEqual(lesson.Activities.Select(a => a.Id).Order()))
            throw new InvalidDataException("Teaching sessions must cover each activity once in " + lesson.Id);

        var resumeIndices = Enumerable.Range(0, sessions.Length).Select(lesson.GetSessionResumeIndex).ToArray();
        if (resumeIndices.Any(index => index is < 0 or int.MaxValue) || resumeIndices.Distinct().Count() != sessions.Length)
            throw new InvalidDataException("Teaching session resume indices must be valid and unique in " + lesson.Id);

        if (sessions.Any(s => s.Practice is { } practice
            ? string.IsNullOrWhiteSpace(practice.Prompt) || string.IsNullOrWhiteSpace(practice.Criteria)
            : s.ActivityIds.Length == 0))
            throw new InvalidDataException("Incomplete independent practice in " + lesson.Id);

        ValidateJobReadyMetadata(lesson);
    }

    static void ValidateCoursePlacement(Course course)
    {
        if (course.PlacementQuestions is not { Length: > 0 } questions) return;
        foreach (var q in questions)
        {
            if (string.IsNullOrWhiteSpace(q.Skill) || string.IsNullOrWhiteSpace(q.Prompt) ||
                string.IsNullOrWhiteSpace(q.Feedback) || q.Options is not { Length: >= 2 } ||
                q.Options.Any(string.IsNullOrWhiteSpace) || q.OptionHints.Length != q.Options.Length ||
                q.AnswerIndex < 0 || q.AnswerIndex >= q.Options.Length)
                throw new InvalidDataException($"Invalid placement question in course {course.Id}: {q.Skill}");
        }
    }

    static void ValidateJobReadyMetadata(Lesson lesson)
    {
        if (lesson.JobReady is not { } meta) return;
        if (string.IsNullOrWhiteSpace(meta.ProblemSolved) ||
            string.IsNullOrWhiteSpace(meta.WhenNotToUse) ||
            string.IsNullOrWhiteSpace(meta.ReviewDeepSummary))
            throw new InvalidDataException($"Incomplete JobReady overview on chapter {lesson.Id}.");

        if (!meta.IsFoundationPrimer)
        {
            if (meta.RedFlags.Length == 0 || meta.RedFlags.Any(string.IsNullOrWhiteSpace))
                throw new InvalidDataException($"JobReady chapter {lesson.Id} must define at least one Red Flag.");
            if (meta.ProjectChecklist.Length < 2 || meta.ProjectChecklist.Any(string.IsNullOrWhiteSpace))
                throw new InvalidDataException($"JobReady chapter {lesson.Id} must define at least 2 project checklist items.");
        }

        if (meta.Interview is { } iv)
            ValidateInterviewChallenge(lesson.Id, iv);
        else if (!meta.IsFoundationPrimer)
            throw new InvalidDataException($"Non-primer JobReady chapter {lesson.Id} must include an interview challenge.");

        if (meta.AdditionalInterviews is { Length: > 0 } extra)
        {
            foreach (var bonus in extra)
                ValidateInterviewChallenge(lesson.Id, bonus);
        }
    }

    static void ValidateInterviewChallenge(string lessonId, InterviewChallenge iv)
    {
        if (string.IsNullOrWhiteSpace(iv.ScenarioTitle) ||
            string.IsNullOrWhiteSpace(iv.MainQuestion) ||
            string.IsNullOrWhiteSpace(iv.ModelAnswer) ||
            iv.FollowUps.Length is < 1 or > 2 ||
            iv.FollowUps.Any(string.IsNullOrWhiteSpace) ||
            iv.Rubric.Length == 0 ||
            iv.Rubric.Any(r => string.IsNullOrWhiteSpace(r.Criterion) || r.Weight <= 0) ||
            iv.Rubric.Sum(r => r.Weight) != 100)
            throw new InvalidDataException($"Invalid JobReady interview challenge/rubric on chapter {lessonId}.");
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

    static void ValidatePrerequisites(IReadOnlyList<Lesson> lessons)
    {
        var prerequisites = lessons.ToDictionary(lesson => lesson.Id, lesson => lesson.Prerequisites, StringComparer.Ordinal);
        var visiting = new HashSet<string>(StringComparer.Ordinal);
        var checkedIds = new HashSet<string>(StringComparer.Ordinal);
        foreach (var lesson in lessons) Visit(lesson.Id);

        void Visit(string id)
        {
            if (checkedIds.Contains(id)) return;
            if (!visiting.Add(id)) throw new InvalidDataException("Circular chapter prerequisite at " + id);
            foreach (var prerequisite in prerequisites[id]) Visit(prerequisite);
            visiting.Remove(id);
            checkedIds.Add(id);
        }
    }
}
