using System.Text.Json;

namespace ILearn.Infrastructure.Reviewing;

public sealed class Reviewer(HttpClient http, IConfiguration config) : IReviewer, ITutorModel
{
    readonly OpenRouterClient client = new(http, config);

    public async Task<string> Reply(TutorContext context, string question, IReadOnlyList<TutorTurn> recent, CancellationToken ct)
    {
        var raw = await client.Complete(ReviewPrompts.BuildTutorMessages(context, question, recent), null, ct);
        var text = ExtractMessageContent(raw)?.Trim();
        if (string.IsNullOrWhiteSpace(text) || text.Length > 8000 || text.Contains('\0'))
            throw new InvalidDataException("The tutor returned an invalid reply.");
        return text;
    }

    public async Task<string> Answer(Activity activity, CancellationToken ct)
    {
        var raw = await client.Complete(ReviewPrompts.BuildAnswerMessages(activity), null, ct);
        var text = ExtractMessageContent(raw);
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
            var raw = await client.Complete(messages, ReviewPrompts.ReviewSchema, ct);
            if (TryParseReview(raw) is { } review)
                return review;
        }

        throw new InvalidDataException("پاسخ مدل قالب معتبر نداشت؛ دوباره تلاش کن یا ثبت شخصی را بزن.");
    }

    static string? ExtractMessageContent(string rawBody)
    {
        using var body = JsonDocument.Parse(rawBody);
        return body.RootElement.GetProperty("choices")[0].GetProperty("message").GetProperty("content").GetString();
    }

    static Review? TryParseReview(string rawBody)
    {
        try
        {
            var content = ExtractMessageContent(rawBody);
            if (content is null) return null;
            using var parsed = JsonDocument.Parse(content);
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

    static bool HasPersianLetters(string text) => text.Any(c => c is >= '\u0600' and <= '\u06ff');
}
