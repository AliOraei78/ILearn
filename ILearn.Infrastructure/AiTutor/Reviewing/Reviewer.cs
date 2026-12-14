namespace ILearn.Infrastructure.AiTutor;

/// <summary>Implements AI tutor replies, code/activity reviews, and structured interview rubric evaluations.</summary>
public sealed class Reviewer : IReviewer, ITutorModel
{
    readonly AiModelClient client;
    readonly ResolvedAiProfile profile;

    public Reviewer(HttpClient http, IConfiguration config)
    {
        client = new(http);
        profile = AiModelClient.ProfileFromConfig(config);
    }

    public Reviewer(HttpClient http, ResolvedAiProfile profile)
    {
        client = new(http);
        this.profile = profile;
    }

    public async Task<string> Reply(TutorContext context, string question, IReadOnlyList<TutorTurn> recent, CancellationToken ct)
    {
        var raw = await client.Complete(profile, ReviewPrompts.BuildTutorMessages(context, question, recent), null, ct);
        var text = AiResponseParser.ExtractReplyText(raw);
        if (string.IsNullOrWhiteSpace(text) || text.Length > 8000 || text.Contains('\0'))
            throw new InvalidDataException("The tutor returned an invalid reply.");
        return text;
    }

    public async Task<Review> Get(
        Activity activity,
        string draft,
        CancellationToken ct,
        Lesson? lesson = null,
        string technology = "C#",
        string? template = null)
    {
        if (draft.Length > 16000) throw new ArgumentException("پاسخ باید حداکثر ۱۶۰۰۰ نویسه باشد.");
        ct.ThrowIfCancellationRequested();

        if (activity.MatchesReference(draft))
            return new Review(100, "پاسخ با نمونهٔ مرجع همین مرحله یکسان است.", [], "می‌توانی مرحلهٔ بعد را شروع کنی.") { ReferenceMatch = true };

        var messages = ReviewPrompts.BuildReviewMessages(activity, draft, lesson, technology, template);
        for (int attempt = 0; attempt < 2; attempt++)
        {
            var raw = await client.Complete(profile, messages, ReviewPrompts.ReviewSchema, ct);
            if (AiResponseParser.TryParseReview(raw) is { } review)
                return review;
        }

        throw new InvalidDataException("پاسخ مدل قالب معتبر نداشت؛ دوباره تلاش کن یا ثبت شخصی را بزن.");
    }

    public async Task<InterviewEvaluationResult> EvaluateInterview(
        Lesson lesson,
        string mainAnswer,
        string[] followUpAnswers,
        CancellationToken ct,
        int scenarioIndex = 0,
        int passScore = InterviewEvaluationResult.DefaultPassScore)
    {
        var challenges = lesson.JobReady?.AllInterviews ?? [];
        if (challenges.Count == 0 || scenarioIndex < 0 || scenarioIndex >= challenges.Count)
            throw new InvalidOperationException("شبیه‌ساز مصاحبه برای این درس تعریف نشده است.");
        var challenge = challenges[scenarioIndex];
        var effectivePass = Math.Clamp(passScore, 50, 100);

        var followTotal = followUpAnswers.Sum(a => a?.Length ?? 0);
        if ((mainAnswer?.Length ?? 0) + followTotal > 16000)
            throw new ArgumentException("مجموع طول پاسخ‌ها نباید از ۱۶۰۰۰ نویسه بیشتر شود.");

        ct.ThrowIfCancellationRequested();

        if (string.IsNullOrWhiteSpace(mainAnswer))
        {
            var zeroCriteria = challenge.Rubric
                .Select(item => new InterviewCriterionScore(item.Criterion, item.Weight, 0, false, "پاسخی ثبت نشده است."))
                .ToArray();
            return new InterviewEvaluationResult(
                0,
                "نیازمند مرور تقویتی",
                "هنوز پاسخی برای سناریوی اصلی مصاحبه نوشته نشده است.",
                zeroCriteria,
                challenge.Rubric.Select(r => r.Criterion).ToArray(),
                [],
                "پاسخ‌های پیگیری پس از تکمیل پاسخ اصلی ارزیابی می‌شوند.",
                "ابتدا پاسخ سناریوی اصلی و چراییِ فنی آن را بنویس.",
                effectivePass);
        }

        var messages = ReviewPrompts.BuildInterviewEvaluationMessages(lesson, lesson.JobReady!, mainAnswer, followUpAnswers, scenarioIndex, effectivePass);
        for (int attempt = 0; attempt < 2; attempt++)
        {
            var raw = await client.Complete(profile, messages, ReviewPrompts.InterviewEvaluationSchema, ct);
            if (AiResponseParser.TryParseInterviewEvaluation(raw, challenge, effectivePass) is { } evaluation)
                return evaluation;
        }

        throw new InvalidDataException("پاسخ مدل در ارزیابی مصاحبه قالب معتبر نداشت؛ می‌توانی از چک‌لیست آفلاین Rubric استفاده کنی.");
    }

    internal static string? ExtractReplyText(string rawBody) =>
        AiResponseParser.ExtractReplyText(rawBody);

    internal static InterviewEvaluationResult? TryParseInterviewEvaluation(
        string rawBody,
        InterviewChallenge challenge,
        int passScore = InterviewEvaluationResult.DefaultPassScore) =>
        AiResponseParser.TryParseInterviewEvaluation(rawBody, challenge, passScore);
}
