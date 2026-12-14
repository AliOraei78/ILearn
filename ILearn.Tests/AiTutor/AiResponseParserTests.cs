using System.Text.Json;

namespace ILearn.Tests;

public sealed class AiResponseParserTests
{
    static readonly InterviewChallenge SampleChallenge = new(
        "معماری سرویس",
        "تفاوت Scoped و Transient چیست؟",
        "",
        [],
        "پاسخ نمونه",
        [
            new("توضیح طول عمر", 60, RedFlagHint: "وابستگی Scoped درون Singleton"),
            new("مثال واقعی", 40)
        ]);

    [Fact]
    public void ExtractReplyTextSupportsOpenRouterAndOllamaAndStripsThinkTags()
    {
        var openRouterJson = JsonSerializer.Serialize(new
        {
            choices = new[]
            {
                new { message = new { content = "<think>تحلیل داخلی طولانی</think>\nپاسخ نهایی فارسی" } }
            }
        });
        Assert.Equal("پاسخ نهایی فارسی", AiResponseParser.ExtractReplyText(openRouterJson));

        var ollamaJson = JsonSerializer.Serialize(new
        {
            message = new { content = "<think>internal</think> خروجی مستقیم اولاما" }
        });
        Assert.Equal("خروجی مستقیم اولاما", AiResponseParser.ExtractReplyText(ollamaJson));
    }

    [Fact]
    public void TryParseReviewParsesFencedPersianJsonAndRejectsInvalidScores()
    {
        var fenced = """
            ```json
            {"score": 85, "summary": "پاسخ درست و دقیق است.", "issues": [], "nextHint": "مثال را گسترش بده."}
            ```
            """;
        var rawBody = JsonSerializer.Serialize(new { choices = new[] { new { message = new { content = fenced } } } });
        var parsed = AiResponseParser.TryParseReview(rawBody);
        Assert.NotNull(parsed);
        Assert.Equal(85, parsed!.score);

        var outOfRangeBody = JsonSerializer.Serialize(new
        {
            choices = new[]
            {
                new { message = new { content = """{"score": 140, "summary": "نمره نامعتبر فارسی", "issues": [], "nextHint": ""}""" } }
            }
        });
        Assert.Null(AiResponseParser.TryParseReview(outOfRangeBody));
    }

    [Fact]
    public void TryParseInterviewEvaluationScoresCriteriaAndRejectsNonPersianSummary()
    {
        var validPayload = """
            {
              "score": 80,
              "summary": "توضیح شفاف و دقیق از طول عمر سرویس‌ها ارائه شد.",
              "criterionScores": [
                { "criterion": "توضیح طول عمر", "earnedPoints": 55, "covered": true, "note": "خوب" },
                { "criterion": "مثال واقعی", "earnedPoints": 25, "covered": true, "note": "مثال مناسب" }
              ],
              "missingPoints": [],
              "detectedRedFlags": [],
              "followUpFeedback": "دقیق",
              "nextHint": "موردی نیست"
            }
            """;
        var rawBody = JsonSerializer.Serialize(new { choices = new[] { new { message = new { content = validPayload } } } });
        var evaluation = AiResponseParser.TryParseInterviewEvaluation(rawBody, SampleChallenge, passScore: 70);
        Assert.NotNull(evaluation);
        Assert.True(evaluation!.Passed);
        Assert.Equal(80, evaluation.Score);

        var englishOnly = JsonSerializer.Serialize(new
        {
            choices = new[]
            {
                new { message = new { content = """{"score": 80, "summary": "Good English answer only"}""" } }
            }
        });
        Assert.Null(AiResponseParser.TryParseInterviewEvaluation(englishOnly, SampleChallenge, passScore: 70));
    }
}
