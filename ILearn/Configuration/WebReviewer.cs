using System.Threading.RateLimiting;
using ILearn.Infrastructure.Accounts;
using ILearn.Infrastructure.Reviewing;
using Microsoft.Extensions.DependencyInjection;

namespace ILearn.Configuration;

public sealed class WebReviewer : IReviewer, ITutorModel
{
    readonly ICurrentPlayer current;
    readonly ServerAiSettingsStore? aiSettings;
    readonly IHttpClientFactory? httpFactory;
    readonly Reviewer? fixedReviewer;
    readonly PartitionedRateLimiter<Guid> limits;

    [ActivatorUtilitiesConstructor]
    public WebReviewer(
        ICurrentPlayer current,
        ServerAiSettingsStore aiSettings,
        IHttpClientFactory httpFactory,
        PartitionedRateLimiter<Guid> limits)
    {
        this.current = current;
        this.aiSettings = aiSettings;
        this.httpFactory = httpFactory;
        this.limits = limits;
    }

    public WebReviewer(ICurrentPlayer current, Reviewer fixedReviewer, PartitionedRateLimiter<Guid> limits)
    {
        this.current = current;
        this.fixedReviewer = fixedReviewer;
        this.limits = limits;
    }

    async Task<T> Run<T>(Func<Reviewer, Task<T>> action, CancellationToken ct)
    {
        var session = await current.Get();
        using var lease = await limits.AcquireAsync(session.PlayerId, 1, ct);
        if (!lease.IsAcquired) throw new InvalidOperationException("سقف بررسی AI رسیده؛ یک دقیقه صبر کن و دوباره امتحان کن.");
        if (fixedReviewer is not null)
            return await action(fixedReviewer);
        var profile = await aiSettings!.ResolveForPlayer(session.PlayerId, ct);
        var reviewer = new Reviewer(httpFactory!.CreateClient("AiModel"), profile);
        return await action(reviewer);
    }

    public Task<string> Answer(Activity activity, CancellationToken ct) => Run(reviewer => reviewer.Answer(activity, ct), ct);
    public Task<string> Reply(TutorContext context, string question, IReadOnlyList<TutorTurn> recent, CancellationToken ct)
        => Run(reviewer => reviewer.Reply(context, question, recent, ct), ct);
    public Task<Review> Get(Activity activity, string draft, CancellationToken ct, Lesson? lesson = null, string technology = "C#", string? template = null, string? templateDescription = null)
        => Run(reviewer => reviewer.Get(activity, draft, ct, lesson, technology, template, templateDescription), ct);

    public Task<InterviewEvaluationResult> EvaluateInterview(Lesson lesson, string mainAnswer, string[] followUpAnswers, CancellationToken ct, int scenarioIndex = 0)
        => Run(reviewer => reviewer.EvaluateInterview(lesson, mainAnswer, followUpAnswers, ct, scenarioIndex), ct);
}
