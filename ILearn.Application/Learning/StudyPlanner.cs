namespace ILearn.Application.Learning;

public sealed record StudyTask(StudyTopic Topic, StudyStage Stage, int Minutes, int SuggestedMaximum, int LessonPosition = 0)
{
    public string Key => ProgressKey(Topic.Id, Stage, Stage == StudyStage.Lesson && Topic.Source is { } chapter
        ? chapter.GetSessionResumeIndex(LessonPosition) : LessonPosition);
    public static string ProgressKey(string id, StudyStage stage, int position) =>
        stage == StudyStage.Lesson && position > 0 ? $"{id}/{stage}/{position}" : $"{id}/{stage}";
}

public sealed class StudyPlanner(IReadOnlyList<StudyTopic> catalog, int pathLimit = 4, double suggestedMaximumMultiplier = 1.5)
{
    public int PathLimit { get; } = pathLimit;
    public IReadOnlyList<StudyTopic> Catalog { get; } = catalog;
    readonly IReadOnlyDictionary<string, StudyTopic> byId = catalog.ToDictionary(topic => topic.Id, StringComparer.Ordinal);

    public static int BaseBudget(StudySettings settings, DayOfWeek day)
        => settings.WeekdayMinutes.GetValueOrDefault(day, settings.DailyMinutes);

    public static int Budget(StudyProgress progress, DateOnly date) => progress.Settings is { } settings
        ? progress.Overrides.GetValueOrDefault(date, BaseBudget(settings, date.DayOfWeek)) : 0;

    public void Configure(StudyProgress progress, StudySettings settings)
    {
        if (settings.Paths.Length == 0 || settings.Paths.Length > PathLimit ||
            settings.Paths.Distinct().Count() != settings.Paths.Length ||
            settings.Paths.Any(path => !Catalog.Any(topic => topic.Path == path)))
            throw new ArgumentException("مسیرهای یادگیری معتبر را به‌ترتیب اولویت انتخاب کن.");
        ValidateMinutes(settings.DailyMinutes);
        if (settings.GrowthLimit is { } limit) ValidateMinutes(limit);
        foreach (var minutes in settings.WeekdayMinutes.Values) ValidateMinutes(minutes);
        if (settings.Goal.Length > 250 || settings.LongTermGoal.Length > 250)
            throw new ArgumentException("برای هر هدف حداکثر ۲۵۰ نویسه بنویس.");
        progress.Settings = settings;
    }

    public static void Override(StudyProgress progress, DateOnly date, int? minutes)
    {
        if (minutes is null) progress.Overrides.Remove(date);
        else
        {
            ValidateMinutes(minutes.Value);
            progress.Overrides[date] = minutes.Value;
        }
    }

    public bool Unlocked(StudyTopic topic, StudyProgress progress)
    {
        var visited = new HashSet<string>(StringComparer.Ordinal);
        bool Check(StudyTopic current) => current.Prerequisites.All(id => progress.Topics.GetValueOrDefault(id)?.Mastered == true &&
            byId.TryGetValue(id, out var parent) && (!visited.Add(id) || Check(parent)));
        return Check(topic);
    }

    public IReadOnlyList<StudyTask> Plan(StudyProgress progress, DateOnly date, DateTimeOffset now, StudyTask? selected = null)
    {
        if (progress.Settings is not { } settings) return [];
        var available = Budget(progress, date) - (int)Math.Ceiling(SecondsUsed(progress, date, now) / 60d);
        var candidates = settings.Paths.SelectMany(path => Catalog.Where(topic => topic.Path == path))
            .Where(topic => topic.Source?.Legacy != true || progress.Topics.ContainsKey(topic.Id))
            .Where(topic => Unlocked(topic, progress))
            .Select(topic => Next(topic, progress, date))
            .OfType<StudyTask>()
            .OrderBy(task => progress.Topics.GetValueOrDefault(task.Topic.Id)?.Open == true ? 0 :
                task.Stage is StudyStage.Review or StudyStage.Recovery ? 1 :
                progress.Topics.ContainsKey(task.Topic.Id) ? 2 : 3);
        var result = new List<StudyTask>();
        if (selected is not null)
        {
            if (selected.Minutes > available) return [];
            result.Add(selected);
            available -= selected.Minutes;
        }
        foreach (var task in candidates)
        {
            if (task.Topic.Id == selected?.Topic.Id || task.Minutes > available) continue;
            result.Add(task);
            available -= task.Minutes;
        }
        return result;
    }

    public StudyTask? Next(StudyTopic topic, StudyProgress progress, DateOnly date)
    {
        var state = progress.Topics.GetValueOrDefault(topic.Id);
        var availableAssessment = topic.CanAssess(state?.Attempts.Count ?? 0);
        if (topic.AssessmentVariants == 0) return null;
        if (state?.Mastered == true)
            return availableAssessment && state.ReviewOn is { } due && due <= date ? Task(topic, StudyStage.Review) : null;
        var stage = state?.Stage ?? StudyStage.Lesson;
        if (stage is StudyStage.Assessment or StudyStage.Placement && !availableAssessment) return null;
        var position = topic.Source is { } source && state?.LessonResumeIndex is { } resumeIndex
            ? source.GetSessionPosition(resumeIndex) : state?.LessonPosition ?? 0;
        return Task(topic, stage, position);
    }

    public StudyTask Task(StudyTopic topic, StudyStage stage, int lessonPosition = 0)
    {
        if (stage == StudyStage.Lesson && topic.Source is { } chapter)
            lessonPosition = Math.Clamp(lessonPosition, 0, chapter.Sessions.Length - 1);
        var minutes = stage switch
        {
            StudyStage.Lesson when topic.Source is { } source =>
                Math.Clamp((source.Sessions[lessonPosition].Text.Length + 349) / 350, 3, 12),
            StudyStage.Lesson => 4,
            StudyStage.Practice or StudyStage.Recovery => 3,
            _ => 2
        };
        return new(topic, stage, minutes, (int)Math.Ceiling(minutes * suggestedMaximumMultiplier),
            stage == StudyStage.Lesson ? lessonPosition : 0);
    }

    public static void RememberPlan(StudyProgress progress, DateOnly date, IEnumerable<StudyTask> tasks)
    {
        var day = Day(progress, date);
        var completed = progress.Topics.SelectMany(pair => pair.Value.Sessions
                .Where(session => session.Date == date && session.Completed)
                .Select(session => StudyTask.ProgressKey(pair.Key, session.Stage, session.LessonResumeIndex ?? session.LessonPosition)))
            .ToHashSet();
        day.Planned = [.. day.Planned.Where(completed.Contains).Concat(tasks.Select(task => task.Key)).Distinct()];
        day.PlannedMinutes = Budget(progress, date);
    }

    public static StudyDay Day(StudyProgress progress, DateOnly date)
    {
        if (!progress.Days.TryGetValue(date, out var day)) progress.Days[date] = day = new();
        return day;
    }

    public static int SecondsUsed(StudyProgress progress, DateOnly date, DateTimeOffset now)
        => progress.Topics.Values.Sum(state => state.Sessions.Where(s => s.Date == date).Sum(s => s.Seconds) +
            (state.ActiveOn == date ? StudySessionEngine.Elapsed(state, now) : 0));

    public static void ValidateMinutes(int minutes)
    {
        if (minutes is < 0 or > 24 * 60) throw new ArgumentException("بودجه باید بین صفر و ۱۴۴۰ دقیقه باشد.");
    }
}
