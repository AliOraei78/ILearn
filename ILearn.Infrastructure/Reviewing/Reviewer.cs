using System.Text.Json;
using System.Text.RegularExpressions;

namespace ILearn.Infrastructure.Reviewing;

public sealed partial class Reviewer : IReviewer, ITutorModel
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
        var text = ExtractReplyText(raw);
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
            if (TryParseReview(raw) is { } review)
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
            if (TryParseInterviewEvaluation(raw, challenge, effectivePass) is { } evaluation)
                return evaluation;
        }

        throw new InvalidDataException("پاسخ مدل در ارزیابی مصاحبه قالب معتبر نداشت؛ می‌توانی از چک‌لیست آفلاین Rubric استفاده کنی.");
    }

    internal static string? ExtractReplyText(string rawBody)
    {
        using var body = JsonDocument.Parse(rawBody);
        var root = body.RootElement;
        string? rawContent = null;

        if (root.TryGetProperty("choices", out var choices) && choices.ValueKind == JsonValueKind.Array && choices.GetArrayLength() > 0)
        {
            if (choices[0].TryGetProperty("message", out var message) && message.TryGetProperty("content", out var content))
                rawContent = content.GetString();
        }
        else if (root.TryGetProperty("message", out var ollamaMessage) && ollamaMessage.TryGetProperty("content", out var ollamaContent))
        {
            rawContent = ollamaContent.GetString();
        }

        if (rawContent is null) return null;
        var cleaned = ThinkBlockRegex().Replace(rawContent, "").Trim();
        return cleaned;
    }

    static Review? TryParseReview(string rawBody)
    {
        try
        {
            var content = ExtractReplyText(rawBody);
            if (string.IsNullOrWhiteSpace(content)) return null;
            var jsonPayload = ExtractJsonObject(content);
            using var parsed = JsonDocument.Parse(jsonPayload);
            if (!parsed.RootElement.TryGetProperty("score", out var score) ||
                !score.TryGetInt32(out var numericScore) || numericScore is < 0 or > 100)
                return null;

            var result = parsed.RootElement.Deserialize<Review>();
            if (result is not null && !string.IsNullOrWhiteSpace(result.summary) && result.summary.Length <= 500 &&
                HasPersianLetters(result.summary) &&
                result.issues is not null && result.issues.Length <= 3 &&
                result.issues.All(issue => issue is not null && issue.Length <= 250) &&
                result.nextHint is not null && result.nextHint.Length <= 300)
                return result;
        }
        catch (Exception ex) when (ex is JsonException or KeyNotFoundException or InvalidOperationException) { }
        return null;
    }

    internal static InterviewEvaluationResult? TryParseInterviewEvaluation(
        string rawBody,
        InterviewChallenge challenge,
        int passScore = InterviewEvaluationResult.DefaultPassScore)
    {
        try
        {
            var content = ExtractReplyText(rawBody);
            if (string.IsNullOrWhiteSpace(content)) return null;
            var jsonPayload = ExtractJsonObject(content);
            var dto = JsonSerializer.Deserialize<InterviewEvaluationDto>(jsonPayload, new JsonSerializerOptions
            {
                PropertyNameCaseInsensitive = true
            });
            if (dto is null || string.IsNullOrWhiteSpace(dto.Summary) || !HasPersianLetters(dto.Summary))
                return null;
            var hasExplicitScore = dto.Score is >= 0 and <= 100;
            var hasCriteria = dto.CriterionScores is { Length: > 0 };
            if (!hasExplicitScore && !hasCriteria)
                return null;

            var candidate = new InterviewEvaluationCandidate(
                dto.Score ?? 0,
                dto.Summary,
                dto.CriterionScores?
                    .Select(c => new InterviewCriterionCandidate(c.Criterion, c.EarnedPoints, c.Covered, c.Note))
                    .ToArray(),
                dto.MissingPoints,
                dto.DetectedRedFlags,
                dto.FollowUpFeedback,
                dto.NextHint);
            return InterviewRubricScorer.Evaluate(challenge, candidate, passScore);
        }
        catch (Exception ex) when (ex is JsonException or KeyNotFoundException or InvalidOperationException) { }
        return null;
    }

    sealed class InterviewCriterionDto
    {
        public string? Criterion { get; set; }
        public int EarnedPoints { get; set; }
        public bool Covered { get; set; }
        public string? Note { get; set; }
    }

    sealed class InterviewEvaluationDto
    {
        public int? Score { get; set; }
        public string? Summary { get; set; }
        public InterviewCriterionDto[]? CriterionScores { get; set; }
        public string[]? MissingPoints { get; set; }
        public string[]? DetectedRedFlags { get; set; }
        public string? FollowUpFeedback { get; set; }
        public string? NextHint { get; set; }
    }

    static string ExtractJsonObject(string text)
    {
        var trimmed = text.Trim();
        if (trimmed.StartsWith("```", StringComparison.Ordinal))
        {
            var firstLineEnd = trimmed.IndexOf('\n');
            if (firstLineEnd >= 0)
            {
                trimmed = trimmed[(firstLineEnd + 1)..];
                var closingFence = trimmed.LastIndexOf("```", StringComparison.Ordinal);
                if (closingFence >= 0)
                    trimmed = trimmed[..closingFence].Trim();
            }
        }
        if (trimmed.StartsWith('{') && trimmed.EndsWith('}'))
            return trimmed;

        var start = trimmed.IndexOf('{');
        var end = trimmed.LastIndexOf('}');
        return start >= 0 && end > start ? trimmed[start..(end + 1)] : trimmed;
    }

    static bool HasPersianLetters(string text) => text.Any(c => c is >= '\u0600' and <= '\u06ff');

    [GeneratedRegex(@"<think\b[^>]*>.*?</think>", RegexOptions.Singleline | RegexOptions.IgnoreCase)]
    private static partial Regex ThinkBlockRegex();
}
