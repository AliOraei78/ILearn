using System.Text.RegularExpressions;

namespace ILearn.Infrastructure.Curriculum;

static partial class AcademyValidator
{
    [GeneratedRegex("^[a-z0-9][a-z0-9-]*$")]
    private static partial Regex CourseIdRegex();

    [GeneratedRegex("^[A-Z0-9][A-Z0-9-]*$")]
    private static partial Regex ChapterIdRegex();

    [GeneratedRegex("^[A-Z0-9][A-Z0-9_-]*$")]
    private static partial Regex PracticalLabIdRegex();

    public static void Validate(IReadOnlyList<Course> courses, IReadOnlyList<Lesson> lessons)
    {
        if (courses is null || lessons is null || courses.Any(c => c is null) || lessons.Any(l => l is null))
            throw new InvalidDataException("Curriculum courses and lessons must be non-null.");

        var ids = lessons.Select(lesson => lesson.Id).ToHashSet(StringComparer.Ordinal);
        if (ids.Count == 0 || ids.Count != lessons.Count)
            throw new InvalidDataException("Curriculum lessons must be present and unique. Import the curriculum before starting ILearn.");

        var courseIds = courses.Select(course => course.Id).ToHashSet(StringComparer.Ordinal);
        var activeCourses = lessons.Select(lesson => lesson.Subject);
        if (courseIds.Count == 0 || courseIds.Count != courses.Count || !courseIds.SetEquals(activeCourses) ||
            courses.Any(course => string.IsNullOrWhiteSpace(course.Id) || !CourseIdRegex().IsMatch(course.Id) ||
                string.IsNullOrWhiteSpace(course.Title) || string.IsNullOrWhiteSpace(course.DisplayTitle) ||
                course.Summary is null))
            throw new InvalidDataException("Each curriculum course must have a valid id, title, and at least one active chapter.");

        var globalLabIds = new HashSet<string>(StringComparer.Ordinal);
        foreach (var lesson in lessons)
            ValidateLesson(lesson, ids, courseIds, globalLabIds);

        if (lessons.GroupBy(lesson => (lesson.Subject, lesson.Phase))
            .Any(phase => phase.Select(lesson => lesson.PhaseTitle).Distinct().Count() != 1))
            throw new InvalidDataException("Chapters in a course phase must share the phase title.");

        ValidatePrerequisites(lessons);
    }

    static void ValidateLesson(Lesson lesson, HashSet<string> lessonIds, HashSet<string> courseIds, HashSet<string> globalLabIds)
    {
        if (string.IsNullOrWhiteSpace(lesson.Id) || !ChapterIdRegex().IsMatch(lesson.Id) ||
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

        var activeResumeIndices = sessions
            .Select((s, pos) => (s.IsDeprecated, idx: lesson.GetSessionResumeIndex(pos)))
            .Where(x => !x.IsDeprecated)
            .Select(x => x.idx)
            .ToArray();

        if (sessions.Any(s => s.Practice is { } practice &&
            (string.IsNullOrWhiteSpace(practice.Prompt) || string.IsNullOrWhiteSpace(practice.Criteria))))
            throw new InvalidDataException("Incomplete practice prompt/criteria in " + lesson.Id);

        if (!lesson.IsModularV4 && sessions.Any(s => !s.IsDeprecated && s.Practice is null && s.ActivityIds.Length == 0))
            throw new InvalidDataException("Incomplete independent practice in " + lesson.Id);

        ValidatePracticalLabs(lesson, activeResumeIndices, globalLabIds);
        ValidateJobReadyMetadata(lesson, activeResumeIndices);
    }

    static void ValidatePracticalLabs(Lesson lesson, int[] validResumeIndices, HashSet<string> globalLabIds)
    {
        if (lesson.PracticalLabs is not { Length: > 0 }) return;

        var seenOrders = new HashSet<int>();
        var resumeSet = validResumeIndices.ToHashSet();
        var activeCount = validResumeIndices.Length;

        foreach (var lab in lesson.PracticalLabs)
        {
            if (lab is null || string.IsNullOrWhiteSpace(lab.Id) ||
                !PracticalLabIdRegex().IsMatch(lab.Id) ||
                !globalLabIds.Add(lab.Id) ||
                lab.SortOrder < 0 || !seenOrders.Add(lab.SortOrder) ||
                !Enum.IsDefined(lab.LabTier) || !Enum.IsDefined(lab.LabArchetype) ||
                string.IsNullOrWhiteSpace(lab.Title) ||
                lab.EstimatedMinutes is < 5 or > 90 ||
                string.IsNullOrWhiteSpace(lab.IsolatedModulePath) ||
                string.IsNullOrWhiteSpace(lab.RequiredPackagesAndSetup) ||
                string.IsNullOrWhiteSpace(lab.PredictPrompt) ||
                string.IsNullOrWhiteSpace(lab.HowToRunAndObserve) ||
                string.IsNullOrWhiteSpace(lab.ExpectedInitialOutput) ||
                string.IsNullOrWhiteSpace(lab.FixOrNextMissionAndAcceptanceCriteria) ||
                string.IsNullOrWhiteSpace(lab.ReferenceSolutionSpoiler) ||
                string.IsNullOrWhiteSpace(lab.ReadmeLogTemplate))
                throw new InvalidDataException($"Invalid PracticalLab definition on chapter {lesson.Id}: {lab?.Id}");

            if (lab.LinkedLessonResumeIndices is not { } linked ||
                linked.Length > 2 ||
                linked.Distinct().Count() != linked.Length ||
                linked.Any(idx => !resumeSet.Contains(idx)))
                throw new InvalidDataException($"PracticalLab {lab.Id} references invalid or duplicate lesson resume indices on {lesson.Id}.");

            if (lab.LabTier == LabTier.MicroLab)
            {
                var filledOptionalCount = new[]
                {
                    lab.InterviewTrapHandsOnTest,
                    lab.AntiPatternAndWhenNotToUse,
                    lab.FailureModeAndEdgeCase,
                    lab.TradeoffAndTestabilityCheck
                }.Count(s => !string.IsNullOrWhiteSpace(s));
                if (filledOptionalCount > 2)
                    throw new InvalidDataException($"MicroLab {lab.Id} on {lesson.Id} exceeds anti-bloat limit (max 2 optional fields).");
            }
        }

        var prevAnchor = -1;
        foreach (var lab in lesson.PracticalLabs.OrderBy(l => l.SortOrder))
        {
            var anchor = lab.LinkedLessonResumeIndices is { Length: > 0 } linked
                ? linked.Max(lesson.GetSessionPosition)
                : Math.Max(0, activeCount - 1);
            if (anchor < prevAnchor)
                throw new InvalidDataException($"PracticalLab {lab.Id} on {lesson.Id} has non-monotonic SortOrder {lab.SortOrder} relative to linked lesson position {anchor} < {prevAnchor}.");
            prevAnchor = anchor;
        }
    }

    static void ValidateJobReadyMetadata(Lesson lesson, int[] validResumeIndices)
    {
        if (lesson.JobReady is not { } meta)
        {
            if (lesson.IsModularV4)
                throw new InvalidDataException($"Modular chapter {lesson.Id} requires JobReady metadata.");
            return;
        }
        if (string.IsNullOrWhiteSpace(meta.ProblemSolved) ||
            string.IsNullOrWhiteSpace(meta.WhenNotToUse) ||
            string.IsNullOrWhiteSpace(meta.ReviewDeepSummary))
            throw new InvalidDataException($"Incomplete JobReady overview on chapter {lesson.Id}.");

        if (lesson.IsModularV4 && lesson.Activities.Count > 0)
            throw new InvalidDataException($"Modular chapter {lesson.Id} must not contain legacy Activities.");

        if (meta.BriefingEstimatedMinutes is < 3 or > 20 || meta.InterviewEstimatedMinutes is < 10 or > 45)
            throw new InvalidDataException($"Chapter {lesson.Id} has invalid briefing/interview duration.");

        if (lesson.IsModularV4 && (string.IsNullOrWhiteSpace(meta.CoreQuestion) || string.IsNullOrWhiteSpace(meta.BigPicture)))
            throw new InvalidDataException($"Modular chapter {lesson.Id} requires CoreQuestion and BigPicture for ChapterBriefing.");

        if (!meta.IsFoundationPrimer)
        {
            if (meta.RedFlags is null || meta.RedFlags.Length == 0 || meta.RedFlags.Any(string.IsNullOrWhiteSpace))
                throw new InvalidDataException($"JobReady chapter {lesson.Id} must define at least one Red Flag.");
        }

        var resumeSet = validResumeIndices.ToHashSet();
        var labSet = (lesson.PracticalLabs ?? []).Select(l => l.Id).ToHashSet(StringComparer.Ordinal);

        if (meta.Interview is { } iv)
            ValidateInterviewChallenge(lesson.Id, iv, resumeSet, labSet);
        else if (!meta.IsFoundationPrimer || lesson.IsModularV4)
            throw new InvalidDataException($"Non-primer or modular JobReady chapter {lesson.Id} must include an interview challenge.");

        if (meta.AdditionalInterviews is { Length: > 0 } extra)
        {
            foreach (var bonus in extra)
            {
                if (bonus is null)
                    throw new InvalidDataException($"Null additional interview challenge on chapter {lessonIdForError(lesson.Id)}.");
                ValidateInterviewChallenge(lesson.Id, bonus, resumeSet, labSet);
            }
        }
    }

    static string lessonIdForError(string lessonId) => lessonId;

    static void ValidateInterviewChallenge(string lessonId, InterviewChallenge iv, HashSet<int> validResumes, HashSet<string> validLabs)
    {
        if (iv is null ||
            string.IsNullOrWhiteSpace(iv.ScenarioTitle) ||
            string.IsNullOrWhiteSpace(iv.MainQuestion) ||
            iv.Code is null ||
            string.IsNullOrWhiteSpace(iv.ModelAnswer) ||
            iv.FollowUps is null || iv.FollowUps.Length != 2 ||
            iv.FollowUps.Any(string.IsNullOrWhiteSpace) ||
            iv.Rubric is null || iv.Rubric.Length == 0 ||
            iv.Rubric.Any(r => r is null || string.IsNullOrWhiteSpace(r.Criterion) || r.Weight <= 0) ||
            iv.Rubric.Sum(r => r.Weight) != 100)
            throw new InvalidDataException($"Invalid JobReady interview challenge/rubric on chapter {lessonId}.");

        foreach (var item in iv.Rubric)
        {
            if (item.LinkedLessonResumeIndex is { } resumeIdx && !validResumes.Contains(resumeIdx))
                throw new InvalidDataException($"Rubric item on {lessonId} references unknown lesson resume index {resumeIdx}.");
            if (item.LinkedLabId is not null && (string.IsNullOrWhiteSpace(item.LinkedLabId) || !validLabs.Contains(item.LinkedLabId)))
                throw new InvalidDataException($"Rubric item on {lessonId} references unknown lab '{item.LinkedLabId}'.");
        }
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
