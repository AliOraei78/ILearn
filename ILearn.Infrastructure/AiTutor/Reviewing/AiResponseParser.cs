using System.Text.Json;
using System.Text.RegularExpressions;

namespace ILearn.Infrastructure.AiTutor;

/// <summary>Parses raw OpenRouter/OpenAI/Ollama completions, strips &lt;think&gt; blocks, and validates Persian JSON payloads.</summary>
internal static partial class AiResponseParser
{
    static readonly JsonSerializerOptions CaseInsensitiveJson = new()
    {
        PropertyNameCaseInsensitive = true
    };

    public static string? ExtractReplyText(string rawBody)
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
        return ThinkBlockRegex().Replace(rawContent, "").Trim();
    }

    public static Review? TryParseReview(string rawBody)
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

    public static InterviewEvaluationResult? TryParseInterviewEvaluation(
        string rawBody,
        InterviewChallenge challenge,
        int passScore)
    {
        try
        {
            var content = ExtractReplyText(rawBody);
            if (string.IsNullOrWhiteSpace(content)) return null;
            var jsonPayload = ExtractJsonObject(content);
            var dto = JsonSerializer.Deserialize<InterviewEvaluationDto>(jsonPayload, CaseInsensitiveJson);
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
}
