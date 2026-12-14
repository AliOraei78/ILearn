using ILearn.Application.Reviewing;
using ILearn.Infrastructure.Reviewing;

namespace ILearn.Offline.Reviewing;

public sealed class MobileReviewer(IAiProfileResolver profileResolver, HttpClient http) : IReviewer, ITutorModel
{
    async Task<Reviewer> Create(CancellationToken ct)
    {
        var profile = await profileResolver.Resolve(Guid.Empty, ct);
        if (profile.Provider == AiProviderKind.OpenRouter && string.IsNullOrWhiteSpace(profile.ApiKey))
            throw new InvalidOperationException("کلید API را از تنظیمات هوش مصنوعی پروفایل وارد کن.");
        return new(http, profile);
    }

    public async Task<string> Reply(TutorContext context, string question, IReadOnlyList<TutorTurn> recent, CancellationToken ct)
        => await (await Create(ct)).Reply(context, question, recent, ct);

    public async Task<Review> Get(Activity activity, string draft, CancellationToken ct, Lesson? lesson = null, string technology = "C#", string? template = null)
        => await (await Create(ct)).Get(activity, draft, ct, lesson, technology, template);

    public async Task<InterviewEvaluationResult> EvaluateInterview(Lesson lesson, string mainAnswer, string[] followUpAnswers, CancellationToken ct, int scenarioIndex = 0, int passScore = InterviewEvaluationResult.DefaultPassScore)
        => await (await Create(ct)).EvaluateInterview(lesson, mainAnswer, followUpAnswers, ct, scenarioIndex, passScore);
}
