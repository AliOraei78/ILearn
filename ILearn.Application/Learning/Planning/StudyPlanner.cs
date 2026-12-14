using ILearn.Application.Curriculum;

namespace ILearn.Application.Learning;

/// <summary>Application facade coordinating prerequisite checks, daily plan construction, and next-step sequencing.</summary>
public sealed class StudyPlanner(IReadOnlyList<StudyTopic> catalog, int pathLimit = 4, double suggestedMaximumMultiplier = 1.5)
{
    readonly PrerequisiteGraph graph = new(catalog);
    internal IReadOnlyDictionary<string, int> CatalogOrder { get; } = catalog
        .Select((topic, index) => (topic.Id, index))
        .ToDictionary(item => item.Id, item => item.index, StringComparer.Ordinal);

    public int PathLimit { get; } = pathLimit;
    public IReadOnlyList<StudyTopic> Catalog => graph.Catalog;
    public PrerequisiteGraph Graph => graph;

    public StudyTopic? Find(string id) => graph.Find(id);

    public void Configure(StudyProgress progress, StudySettings settings) =>
        StudyScheduleSettings.Configure(progress, settings, Catalog, PathLimit);

    public bool Unlocked(StudyTopic topic, StudyProgress progress) =>
        graph.Unlocked(topic, progress);

    public IReadOnlyList<StudyTopic> BlockingPrerequisites(StudyTopic topic, StudyProgress progress) =>
        graph.BlockingPrerequisites(topic, progress);

    public IReadOnlyList<StudyTopic> RootPrerequisites(StudyTopic topic, StudyProgress progress) =>
        graph.RootPrerequisites(topic, progress);

    public CourseReadinessInfo CourseReadiness(string courseId, StudyProgress progress) =>
        graph.CourseReadiness(courseId, progress);

    public StudyDailyPlan BuildDailyPlan(StudyProgress progress, DateOnly date, int maxSteps = 24) =>
        DailyPlanBuilder.BuildDailyPlan(Catalog, CatalogOrder, graph, progress, date, maxSteps, suggestedMaximumMultiplier);

    public StudyDailyPlan SyncDayPlan(StudyProgress progress, DateOnly date) =>
        DailyPlanBuilder.SyncDayPlan(Catalog, CatalogOrder, graph, progress, date, suggestedMaximumMultiplier);

    public IReadOnlyList<StudyTask> Plan(StudyProgress progress, DateOnly date, DateTimeOffset now, StudyTask? selected = null) =>
        DailyPlanBuilder.Plan(Catalog, CatalogOrder, graph, progress, date, suggestedMaximumMultiplier, selected);

    public StudyDayDiagnosis DiagnoseEmptyPlan(StudyProgress progress, DateOnly date, DateTimeOffset now) =>
        EmptyPlanDiagnoser.Diagnose(this, progress, date, suggestedMaximumMultiplier);

    public IReadOnlyList<StudyTopic> ChaptersNear(StudyProgress progress, StudyTopic? focus = null, int count = 4) =>
        EmptyPlanDiagnoser.ChaptersNear(this, progress, focus, count);

    public StudyTask? Next(StudyTopic topic, StudyProgress progress, DateOnly date) =>
        ModularStepSequencer.Next(topic, progress, date, suggestedMaximumMultiplier);

    public StudyTask Task(
        StudyTopic topic,
        StudyStage stage,
        int lessonPosition = 0,
        string? labId = null,
        StudyProgress? progress = null) =>
        ModularStepSequencer.Task(topic, stage, suggestedMaximumMultiplier, lessonPosition, labId, progress);

    public static bool HasMeaningfulLabProgress(StudyTopic topic, string? labId, StudyProgress progress) =>
        ModularStepSequencer.HasMeaningfulLabProgress(topic, labId, progress);

    internal StudyTask? NextPendingRemedialStep(StudyTopic topic, StudyProgress progress, StudyTopicProgress state) =>
        ModularStepSequencer.NextPendingRemedialStep(topic, progress, state, suggestedMaximumMultiplier);
}
