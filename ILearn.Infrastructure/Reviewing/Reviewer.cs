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

    public async Task<string> Answer(Activity activity, CancellationToken ct)
    {
        var raw = await client.Complete(profile, ReviewPrompts.BuildAnswerMessages(activity), null, ct);
        var text = ExtractReplyText(raw);
        if (string.IsNullOrWhiteSpace(text) || text.Length > 8000 || !HasPersianLetters(text))
            throw new InvalidDataException();
        return text;
    }

    public async Task<Review> Get(
        Activity activity,
        string draft,
        CancellationToken ct,
        Lesson? lesson = null,
        string technology = "C#",
        string? template = null,
        string? templateDescription = null)
    {
        if (draft.Length > 16000) throw new ArgumentException("پاسخ باید حداکثر ۱۶۰۰۰ نویسه باشد.");
        ct.ThrowIfCancellationRequested();

        if (activity.MatchesReference(draft))
            return new Review(100, "پاسخ با نمونهٔ مرجع همین مرحله یکسان است.", [], "می‌توانی مرحلهٔ بعد را شروع کنی.") { ReferenceMatch = true };

        var messages = ReviewPrompts.BuildReviewMessages(activity, draft, lesson, technology, template, templateDescription);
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
        int scenarioIndex = 0)
    {
        var challenges = lesson.JobReady?.AllInterviews ?? [];
        if (challenges.Count == 0 || scenarioIndex < 0 || scenarioIndex >= challenges.Count)
            throw new InvalidOperationException("شبیه‌ساز مصاحبه برای این درس تعریف نشده است.");
        var challenge = challenges[scenarioIndex];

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
                "ابتدا پاسخ سناریوی اصلی و چراییِ فنی آن را بنویس.");
        }

        var messages = ReviewPrompts.BuildInterviewEvaluationMessages(lesson, lesson.JobReady!, mainAnswer, followUpAnswers, scenarioIndex);
        for (int attempt = 0; attempt < 2; attempt++)
        {
            var raw = await client.Complete(profile, messages, ReviewPrompts.InterviewEvaluationSchema, ct);
            if (TryParseInterviewEvaluation(raw, challenge) is { } evaluation)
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

    internal static InterviewEvaluationResult? TryParseInterviewEvaluation(string rawBody, InterviewChallenge challenge)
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

            var modelCriteria = dto.CriterionScores ?? [];
            var mappedCriteria = new InterviewCriterionScore[challenge.Rubric.Length];
            var weightedTotal = 0;

            for (var i = 0; i < challenge.Rubric.Length; i++)
            {
                var expected = challenge.Rubric[i];
                var match = modelCriteria.FirstOrDefault(c =>
                                !string.IsNullOrWhiteSpace(c.Criterion) &&
                                string.Equals(c.Criterion.Trim(), expected.Criterion.Trim(), StringComparison.OrdinalIgnoreCase))
                            ?? modelCriteria.FirstOrDefault(c =>
                                !string.IsNullOrWhiteSpace(c.Criterion) &&
                                (c.Criterion.Contains(expected.Criterion, StringComparison.OrdinalIgnoreCase) ||
                                 expected.Criterion.Contains(c.Criterion, StringComparison.OrdinalIgnoreCase)))
                            ?? (i < modelCriteria.Length ? modelCriteria[i] : null);

                var earned = match is null
                    ? 0
                    : Math.Clamp(match.EarnedPoints, 0, expected.Weight);
                var covered = match is not null && (match.Covered || earned >= (int)Math.Ceiling(expected.Weight * 0.7));
                var note = string.IsNullOrWhiteSpace(match?.Note)
                    ? (covered ? "پوشش قابل قبول" : "نیازمند توضیح دقیق‌تر")
                    : match.Note.Trim();
                weightedTotal += earned;
                mappedCriteria[i] = new InterviewCriterionScore(expected.Criterion, expected.Weight, earned, covered, note);
            }

            var redFlags = (dto.DetectedRedFlags ?? [])
                .Where(s => !string.IsNullOrWhiteSpace(s))
                .Select(s => s.Trim())
                .Take(4)
                .ToArray();
            var missing = (dto.MissingPoints ?? [])
                .Where(s => !string.IsNullOrWhiteSpace(s))
                .Select(s => s.Trim())
                .Take(5)
                .ToArray();

            if (missing.Length == 0)
                missing = mappedCriteria.Where(c => !c.Covered).Select(c => c.Criterion).Take(5).ToArray();

            var rawScore = modelCriteria.Length > 0 ? weightedTotal : Math.Clamp(dto.Score, 0, 100);
            if (dto.Score >= 0 && dto.Score <= 100 && Math.Abs(rawScore - dto.Score) <= 10 && modelCriteria.Length > 0)
                rawScore = weightedTotal;
            if (redFlags.Length > 0)
                rawScore = Math.Min(rawScore, 74);

            var finalScore = Math.Clamp(rawScore, 0, 100);
            var passed = finalScore >= 80 && redFlags.Length == 0;
            var verdict = passed ? "قبول (تسلط مصاحبه‌ای)" : "نیازمند مرور تقویتی";

            return new InterviewEvaluationResult(
                finalScore,
                verdict,
                dto.Summary.Trim(),
                mappedCriteria,
                missing,
                redFlags,
                string.IsNullOrWhiteSpace(dto.FollowUpFeedback) ? "پاسخ پیگیری ثبت و بررسی شد." : dto.FollowUpFeedback.Trim(),
                string.IsNullOrWhiteSpace(dto.NextHint) ? "نکات جاافتاده در Rubric را با مثال واقعی تمرین کن." : dto.NextHint.Trim());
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
        public int Score { get; set; }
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
