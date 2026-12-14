using System.Net;
using System.Text;
using System.Text.Json;
using Microsoft.Extensions.Configuration;

namespace ILearn.Tests;

public sealed class LearningTests
{
    static readonly IConfiguration ReviewerConfig = new ConfigurationBuilder()
        .AddInMemoryCollection(new Dictionary<string, string?>
        {
            ["OpenRouter:ApiKey"] = "fixture-review-key",
            ["OpenRouter:Model"] = "unexpected-model"
        })
        .Build();

    static Activity SampleWorkshop => CurriculumFixture.Load().Lessons
        .First(l => l.Activities.Any(a => a.Id == "workshop"))
        .Activities.Single(a => a.Id == "workshop");

    [Theory]
    [InlineData(0, "غلط")]
    [InlineData(69, "غلط")]
    [InlineData(70, "تقریباً درست")]
    [InlineData(99, "تقریباً درست")]
    [InlineData(100, "درست")]
    public void GradeStartsFeedback(int score, string verdict)
    {
        var review = new Review(score, "خلاصه", [], "راهنما");
        Assert.Equal(verdict, review.Verdict);
        Assert.StartsWith(verdict + "؛ برآورد درستی پاسخ: " + score + "٪", review.Feedback);
    }

    [Fact]
    public async Task ReviewerSendsFullContext()
    {
        var activity = new Activity
        {
            Id = "sample",
            Title = "عنوان",
            Kind = "workshop",
            Prompt = "صورت کامل سؤال",
            Code = "int x = 0;",
            Explanation = "معیار دقیق"
        };
        var handler = new CaptureHandler();
        await new Reviewer(new HttpClient(handler), ReviewerConfig)
            .Get(activity, "پاسخ کامل", CancellationToken.None, new Lesson { Id = "CSJ00", Title = "مقدمات" });
        using var body = JsonDocument.Parse(handler.Body);
        using var context = JsonDocument.Parse(body.RootElement.GetProperty("messages")[1].GetProperty("content").GetString()!);
        Assert.Equal(activity.Prompt, context.RootElement.GetProperty("question").GetString());
        Assert.Equal(activity.Code, context.RootElement.GetProperty("code").GetString());
        Assert.Equal(activity.Explanation, context.RootElement.GetProperty("rubric").GetString());
        Assert.Equal("پاسخ کامل", context.RootElement.GetProperty("studentAnswer").GetString());
        Assert.Equal("CSJ00", context.RootElement.GetProperty("lessonId").GetString());
    }

    [Theory]
    [InlineData("REST API Core", "workshop")]
    [InlineData("C# Core", "explain")]
    public async Task ReviewerReceivesTechnologyTemplateAndReferenceWithoutImposingCSharp(string technology, string template)
    {
        var activity = new Activity
        {
            Prompt = "صورت مسئله",
            Explanation = "معیار",
            Solution = "پاسخ مرجع",
            SolutionCode = "reference"
        };
        var handler = new CaptureHandler();
        await new Reviewer(new HttpClient(handler), ReviewerConfig)
            .Get(activity, "پاسخ", CancellationToken.None, technology: technology, template: template);
        using var body = JsonDocument.Parse(handler.Body);
        var messages = body.RootElement.GetProperty("messages");
        Assert.DoesNotContain("تو مدرس دقیق C#", messages[0].GetProperty("content").GetString());
        using var context = JsonDocument.Parse(messages[1].GetProperty("content").GetString()!);
        Assert.Equal(technology, context.RootElement.GetProperty("technology").GetString());
        Assert.Equal(template, context.RootElement.GetProperty("template").GetString());
        Assert.Equal(activity.Solution, context.RootElement.GetProperty("referenceAnswer").GetString());
        Assert.Equal(activity.SolutionCode, context.RootElement.GetProperty("referenceCode").GetString());
    }

    [Theory]
    [InlineData("{}")]
    [InlineData("{\"score\":-1}")]
    [InlineData("{\"score\":101}")]
    [InlineData("{\"score\":70.5}")]
    public async Task InvalidGradeIsRetriedAndRejected(string content)
    {
        var handler = new CaptureHandler(content);
        await Assert.ThrowsAsync<InvalidDataException>(() =>
            new Reviewer(new HttpClient(handler), ReviewerConfig).Get(new Activity(), "text", CancellationToken.None));
        Assert.Equal(2, handler.Calls);
    }

    [Fact]
    public async Task ModelReviewUsesOnlyTheFixedFreeModel()
    {
        var handler = new CaptureHandler();
        var reviewer = new Reviewer(new HttpClient(handler), ReviewerConfig);
        var activity = new Activity
        {
            Prompt = "سؤال",
            Solution = "پاسخ مرجع",
            SolutionCode = "int x = 0;",
            ReferenceFiles = new() { ["Program.cs"] = "Console.WriteLine(3);" }
        };
        Assert.Equal(100, (await reviewer.Get(activity, "پاسخ", CancellationToken.None)).score);
        Assert.Equal(1, handler.Calls);
        Assert.Equal("https://openrouter.ai/api/v1/chat/completions", handler.Url?.ToString());
        Assert.Equal("Bearer fixture-review-key", handler.Authorization);
        Assert.DoesNotContain("fixture-review-key", handler.Body);
        using var body = JsonDocument.Parse(handler.Body);
        var payload = body.RootElement;
        Assert.Equal("nvidia/nemotron-3.5-super-vl:free", payload.GetProperty("model").GetString());
        Assert.False(payload.TryGetProperty("models", out _));
        Assert.False(payload.TryGetProperty("route", out _));
        Assert.False(payload.GetProperty("provider").GetProperty("allow_fallbacks").GetBoolean());
        foreach (var price in payload.GetProperty("provider").GetProperty("max_price").EnumerateObject())
            Assert.Equal(0, price.Value.GetInt32());
        Assert.False(payload.GetProperty("reasoning").GetProperty("enabled").GetBoolean());
        var format = payload.GetProperty("response_format");
        Assert.Equal("json_schema", format.GetProperty("type").GetString());
        Assert.True(format.GetProperty("json_schema").GetProperty("strict").GetBoolean());
        Assert.False(format.GetProperty("json_schema").GetProperty("schema").GetProperty("additionalProperties").GetBoolean());
    }

    [Fact]
    public async Task MissingApiKeyNeverSendsAModelRequest()
    {
        var handler = new CaptureHandler();
        var reviewer = new Reviewer(new HttpClient(handler), new ConfigurationBuilder().Build());
        await Assert.ThrowsAsync<InvalidOperationException>(() =>
            reviewer.Get(new Activity(), "پاسخ", CancellationToken.None));
        Assert.Equal(0, handler.Calls);
    }

    [Theory]
    [InlineData(false)]
    [InlineData(true)]
    public async Task ReviewerParsesResponseAndRetriesMalformedJson(bool retry)
    {
        var handler = new ReplyHandler(retry);
        var reviewer = new Reviewer(new HttpClient(handler), ReviewerConfig);
        var result = await reviewer.Get(SampleWorkshop, "answer", CancellationToken.None);
        Assert.True(result.sufficient);
        Assert.Equal(retry ? 2 : 1, handler.Calls);
    }

    [Fact]
    public async Task ReviewerHonorsCancellation()
    {
        using var cancellation = new CancellationTokenSource();
        cancellation.Cancel();
        await Assert.ThrowsAnyAsync<OperationCanceledException>(() =>
            new Reviewer(new HttpClient(new ReplyHandler(false)), ReviewerConfig).Get(SampleWorkshop, "text", cancellation.Token));
    }

    [Theory]
    [InlineData(null)]
    [InlineData("")]
    [InlineData("English only")]
    public async Task ReviewerRejectsMissingOrNonPersianSummary(string? summary)
    {
        var handler = new FixedReplyHandler(summary, HttpStatusCode.OK);
        var reviewer = new Reviewer(new HttpClient(handler), ReviewerConfig);
        await Assert.ThrowsAsync<InvalidDataException>(() =>
            reviewer.Get(SampleWorkshop, "text", CancellationToken.None));
        Assert.Equal(2, handler.Calls);
    }

    [Theory]
    [InlineData(HttpStatusCode.Unauthorized)]
    [InlineData(HttpStatusCode.PaymentRequired)]
    [InlineData(HttpStatusCode.TooManyRequests)]
    [InlineData(HttpStatusCode.ServiceUnavailable)]
    public async Task ReviewerSurfacesServiceFailureWithoutFallback(HttpStatusCode status)
    {
        var handler = new FixedReplyHandler("متن", status);
        var reviewer = new Reviewer(new HttpClient(handler), ReviewerConfig);
        await Assert.ThrowsAsync<HttpRequestException>(() =>
            reviewer.Get(SampleWorkshop, "text", CancellationToken.None));
        Assert.Equal(1, handler.Calls);
    }

    sealed class CaptureHandler(string? content = null) : HttpMessageHandler
    {
        public string Body = "";
        public int Calls;
        public Uri? Url;
        public string? Authorization;

        protected override async Task<HttpResponseMessage> SendAsync(HttpRequestMessage request, CancellationToken token)
        {
            Calls++;
            Body = await request.Content!.ReadAsStringAsync(token);
            Url = request.RequestUri;
            Authorization = request.Headers.Authorization?.ToString();
            return new(HttpStatusCode.OK)
            {
                Content = new StringContent(
                    JsonSerializer.Serialize(new { choices = new[] { new { message = new { content = content ?? JsonSerializer.Serialize(new Review(100, "درست است", [], "ادامه")) } } } }),
                    Encoding.UTF8,
                    "application/json")
            };
        }
    }

    sealed class ReplyHandler(bool malformedFirst) : HttpMessageHandler
    {
        public int Calls;

        protected override Task<HttpResponseMessage> SendAsync(HttpRequestMessage request, CancellationToken cancellationToken)
        {
            cancellationToken.ThrowIfCancellationRequested();
            Calls++;
            var content = malformedFirst && Calls == 1
                ? "broken"
                : JsonSerializer.Serialize(new Review(100, "خوب بود", [], "ادامه بده"));
            return Task.FromResult(new HttpResponseMessage(HttpStatusCode.OK)
            {
                Content = new StringContent(
                    JsonSerializer.Serialize(new { choices = new[] { new { message = new { content } } } }),
                    Encoding.UTF8,
                    "application/json")
            });
        }
    }

    sealed class FixedReplyHandler(string? summary, HttpStatusCode status) : HttpMessageHandler
    {
        public int Calls;

        protected override Task<HttpResponseMessage> SendAsync(HttpRequestMessage request, CancellationToken cancellationToken)
        {
            Calls++;
            var content = JsonSerializer.Serialize(new { score = 100, summary, issues = Array.Empty<string>(), nextHint = "ادامه" });
            return Task.FromResult(new HttpResponseMessage(status)
            {
                Content = new StringContent(
                    JsonSerializer.Serialize(new { choices = new[] { new { message = new { content } } } }),
                    Encoding.UTF8,
                    "application/json")
            });
        }
    }
}
