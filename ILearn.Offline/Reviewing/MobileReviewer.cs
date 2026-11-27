using ILearn.Application.Reviewing;
using ILearn.Infrastructure.Reviewing;

namespace ILearn.Offline.Reviewing;

public sealed class MobileReviewer(OfflineAiSettingsStore settings, HttpClient http) : IReviewer, ITutorModel
{
    async Task<Reviewer> Create(CancellationToken ct)
    {
        var profile = await settings.Resolve(ct);
        if (profile.Provider == AiProviderKind.OpenRouter && string.IsNullOrWhiteSpace(profile.ApiKey))
            throw new InvalidOperationException("کلید API را از تنظیمات هوش مصنوعی پروفایل وارد کن.");
        return new(http, profile);
    }

    public async Task<string> Answer(Activity activity, CancellationToken ct) => await (await Create(ct)).Answer(activity, ct);

    public async Task<string> Reply(TutorContext context, string question, IReadOnlyList<TutorTurn> recent, CancellationToken ct)
        => await (await Create(ct)).Reply(context, question, recent, ct);

    public async Task<Review> Get(Activity activity, string draft, CancellationToken ct, Lesson? lesson = null, string technology = "C#", string? template = null, string? templateDescription = null)
        => await (await Create(ct)).Get(activity, draft, ct, lesson, technology, template, templateDescription);

    public async Task<InterviewEvaluationResult> EvaluateInterview(Lesson lesson, string mainAnswer, string[] followUpAnswers, CancellationToken ct, int scenarioIndex = 0)
        => await (await Create(ct)).EvaluateInterview(lesson, mainAnswer, followUpAnswers, ct, scenarioIndex);
}
