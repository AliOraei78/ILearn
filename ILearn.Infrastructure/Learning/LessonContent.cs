namespace ILearn.Infrastructure.Learning;

static class LessonContent
{
    public static void Validate(IReadOnlyList<Course> courses, IReadOnlyList<Lesson> lessons)
    {
        var ids = lessons.Select(lesson => lesson.Id).ToHashSet(StringComparer.Ordinal);
        if (ids.Count == 0 || ids.Count != lessons.Count)
            throw new InvalidDataException("Curriculum lessons must be present and unique. Import the curriculum before starting ILearn.");

        var courseIds = courses.Select(course => course.Id).ToHashSet(StringComparer.Ordinal);
        var activeCourses = lessons.Where(lesson => !lesson.Legacy).Select(lesson => lesson.Subject);
        if (courseIds.Count != courses.Count || !courseIds.SetEquals(activeCourses) ||
            courses.Any(course => string.IsNullOrWhiteSpace(course.Id) || string.IsNullOrWhiteSpace(course.Title) ||
                string.IsNullOrWhiteSpace(course.DisplayTitle)))
            throw new InvalidDataException("Each curriculum course must have a title and at least one active chapter.");

        foreach (var lesson in lessons)
        {
            if (string.IsNullOrWhiteSpace(lesson.Id) || string.IsNullOrWhiteSpace(lesson.Title) || !courseIds.Contains(lesson.Subject) ||
                lesson.Activities.Count == 0 ||
                lesson.Prerequisites.Any(id => id == lesson.Id || !ids.Contains(id)) ||
                lesson.Activities.Select(activity => activity.Id).Distinct().Count() != lesson.Activities.Count)
                throw new InvalidDataException("Invalid lesson: " + lesson.Id);
            foreach (var activity in lesson.Activities)
            {
                if (string.IsNullOrWhiteSpace(activity.Id) || string.IsNullOrWhiteSpace(activity.Prompt) ||
                    string.IsNullOrWhiteSpace(activity.Solution))
                    throw new InvalidDataException("Incomplete activity: " + lesson.ActivityKey(activity.Id));
                if (activity.Puzzle is not null) Puzzles.Validate(activity);
            }
        }
        if (lessons.GroupBy(lesson => (lesson.Subject, lesson.Phase))
            .Any(phase => phase.Select(lesson => lesson.PhaseTitle).Distinct().Count() != 1))
            throw new InvalidDataException("Chapters in a course phase must share the phase title.");
        ValidatePrerequisites(lessons);

        foreach (var lesson in lessons)
        {
            if (lesson.Activities.Any(activity => activity.Kind == "experiment" && !MiniGames.ValidExperiment(activity)))
                throw new InvalidDataException("Invalid experiment in " + lesson.Id);
            if (lesson.Activities.Any(activity => activity.OptionHints.Length != 0 &&
                (activity.Kind != "choice" || activity.Multiple || activity.OptionHints.Length != activity.Options.Length ||
                    activity.Answers is not [var key] || !int.TryParse(key, out var correct) ||
                    correct < 0 || correct >= activity.Options.Length ||
                    activity.OptionHints.Where((_, index) => index != correct).Any(string.IsNullOrWhiteSpace))))
                throw new InvalidDataException("Invalid option hints in " + lesson.Id);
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
        }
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
