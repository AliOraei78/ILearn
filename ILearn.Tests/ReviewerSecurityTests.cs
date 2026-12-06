using System.Net;
using System.Text.Json;
using System.Threading.RateLimiting;
using ILearn.Application.Accounts;
using ILearn.Application.Reviewing;
using ILearn.Configuration;
using Microsoft.Extensions.Configuration;

namespace ILearn.Tests;

public sealed class ReviewerSecurityTests
{
    static IConfiguration Config(string? url = null) => new ConfigurationBuilder().AddInMemoryCollection(new Dictionary<string, string?>
    { ["OpenRouter:ApiKey"] = "synthetic-test-key", ["OpenRouter:Url"] = url }).Build();

    sealed class Reply(Func<CancellationToken, Task<HttpResponseMessage>> action) : HttpMessageHandler
    {
        public int Calls;
        protected override Task<HttpResponseMessage> SendAsync(HttpRequestMessage request, CancellationToken ct) { Calls++; return action(ct); }
    }
    static HttpResponseMessage Response(string content) => new(HttpStatusCode.OK)
    { Content = new StringContent(JsonSerializer.Serialize(new { choices = new[] { new { message = new { content } } } })) };

    [Theory]
    [InlineData("http://openrouter.ai/api/v1/chat/completions")]
    [InlineData("https://example.test/api/v1/chat/completions")]
    [InlineData("https://openrouter.ai.evil.test/api/v1/chat/completions")]
    [InlineData("https://user@openrouter.ai/api/v1/chat/completions")]
    [InlineData("https://openrouter.ai:444/api/v1/chat/completions")]
    [InlineData("https://openrouter.ai/api/v1/chat/completions?next=evil")]
    public async Task NeverSendsCredentialsToOtherEndpoints(string url)
    {
        var handler = new Reply(_ => Task.FromResult(Response("متن")));
        await Assert.ThrowsAsync<InvalidOperationException>(() => new Reviewer(new(handler), Config(url)).Get(new(), "پاسخ", default));
        Assert.Equal(0, handler.Calls);
    }

    [Fact]
    public async Task RejectsHugeDraftBeforeSending()
    {
        var handler = new Reply(_ => Task.FromResult(Response("متن")));
        await Assert.ThrowsAsync<ArgumentException>(() => new Reviewer(new(handler), Config()).Get(new(), new string('x', 16001), default));
        Assert.Equal(0, handler.Calls);
    }

    [Theory]
    [InlineData("summary")]
    [InlineData("issues")]
    [InlineData("nextHint")]
    [InlineData("nullIssue")]
    public async Task RejectsMalformedOrOversizedFeedback(string field)
    {
        var content = JsonSerializer.Serialize(new { score = 100, summary = field == "summary" ? new string('ف', 501) : "درست", issues = field == "nullIssue" ? new string?[] { null } : new[] { new string('ف', field == "issues" ? 251 : 1) }, nextHint = new string('ف', field == "nextHint" ? 301 : 1) });
        var handler = new Reply(_ => Task.FromResult(Response(content)));
        await Assert.ThrowsAsync<InvalidDataException>(() => new Reviewer(new(handler), Config()).Get(new(), "test", default));
        Assert.Equal(2, handler.Calls);
    }

    [Theory]
    [InlineData(true)]
    [InlineData(false)]
    public async Task RejectsLargeResponsesWithOrWithoutContentLength(bool knownLength)
    {
        var handler = new Reply(_ =>
        {
            return Task.FromResult(new HttpResponseMessage(HttpStatusCode.OK) { Content = knownLength ? new ByteArrayContent(new byte[65537]) : new StreamContent(new Chunked(new byte[65537])) });
        });
        await Assert.ThrowsAsync<InvalidDataException>(() => new Reviewer(new(handler), Config()).Reply(new("آموزشگاه"), "سؤال", [], default));
    }

    sealed class Chunked(byte[] bytes) : MemoryStream(bytes) { public override bool CanSeek => false; }

    sealed class Identity(Guid id) : ICurrentPlayer
    {
        public bool Revoked;
        public Task<SessionIdentity> Get() => Revoked ? throw new UnauthorizedAccessException() : Task.FromResult(new SessionIdentity(id, id, "stamp"));
    }

    sealed class FixedProfileResolver(ResolvedAiProfile profile) : IAiProfileResolver
    {
        public Task<ResolvedAiProfile> Resolve(Guid playerId, CancellationToken ct) => Task.FromResult(profile);
    }

    sealed class HttpFactory(HttpMessageHandler handler) : IHttpClientFactory
    {
        public HttpClient CreateClient(string _) => new(handler, disposeHandler: false);
    }

    static WebReviewer CreateWebReviewer(ICurrentPlayer current, HttpMessageHandler handler, PartitionedRateLimiter<Guid> limiter) =>
        new(current, new FixedProfileResolver(new(AiProviderKind.OpenRouter, new(AiDefaults.OpenRouterEndpoint), AiDefaults.OpenRouterModel, AiReasoningLevel.Low, "synthetic-test-key", false)), new HttpFactory(handler), limiter);

    [Fact]
    public async Task RevokedSessionsNeverReachTheProvider()
    {
        var handler = new Reply(_ => Task.FromResult(Response("متن")));
        using var limiter = PartitionedRateLimiter.Create<Guid, Guid>(id => RateLimitPartition.GetNoLimiter(id));
        var reviewer = CreateWebReviewer(new Identity(Guid.NewGuid()) { Revoked = true }, handler, limiter);
        await Assert.ThrowsAsync<UnauthorizedAccessException>(() => reviewer.Reply(new("آموزشگاه"), "سؤال", [], default));
        Assert.Equal(0, handler.Calls);
    }

    [Fact]
    public async Task LimitsAreSharedAcrossCircuitsAndSeparateBetweenPlayers()
    {
        var release = new TaskCompletionSource();
        var handler = new Reply(async ct => { await release.Task.WaitAsync(ct); return Response("پاسخ فارسی"); });
        using var limiter = PartitionedRateLimiter.Create<Guid, Guid>(id => RateLimitPartition.GetConcurrencyLimiter(id, _ => new() { PermitLimit = 1, QueueLimit = 0 }));
        var identity = new Identity(Guid.NewGuid());
        var first = CreateWebReviewer(identity, handler, limiter);
        var second = CreateWebReviewer(identity, handler, limiter);
        var other = CreateWebReviewer(new Identity(Guid.NewGuid()), handler, limiter);
        var pending = first.Reply(new("آموزشگاه"), "سؤال", [], default);
        await Assert.ThrowsAsync<InvalidOperationException>(() => second.Reply(new("آموزشگاه"), "سؤال", [], default));
        var otherPending = other.Reply(new("آموزشگاه"), "سؤال", [], default);
        Assert.Equal(2, handler.Calls);
        release.SetResult();
        await Task.WhenAll(pending, otherPending);
        await second.Reply(new("آموزشگاه"), "سؤال", [], default);
    }

    [Fact]
    public async Task TutorUsesTheSameModelAndKeepsTheCurrentQuestionAfterRecentTurns()
    {
        using var handler = new InspectRequest();
        var reviewer = new Reviewer(new(handler), Config());
        var result = await reviewer.Reply(new("LINQ", "صورت تمرین", new string('x', 5000)), "مثال دیگری می‌زنی؟",
            [new(1, "آرایه‌ها", "مثال اول", "یک پاسخ")], default);

        Assert.Equal("پاسخ مربی", result);
        using var payload = JsonDocument.Parse(handler.Body);
        var root = payload.RootElement;
        Assert.Equal("nvidia/nemotron-3.5-super-vl:free", root.GetProperty("model").GetString());
        Assert.False(root.GetProperty("provider").GetProperty("allow_fallbacks").GetBoolean());
        Assert.False(root.TryGetProperty("response_format", out _));
        var messages = root.GetProperty("messages");
        Assert.Equal(new[] { "system", "user", "assistant", "user" }, messages.EnumerateArray().Select(m => m.GetProperty("role").GetString()));
        Assert.Equal("یک پاسخ", messages[2].GetProperty("content").GetString());
        using var context = JsonDocument.Parse(messages[3].GetProperty("content").GetString()!);
        Assert.Equal("LINQ", context.RootElement.GetProperty("topic").GetString());
        Assert.Equal("مثال دیگری می‌زنی؟", context.RootElement.GetProperty("question").GetString());
        Assert.Equal(3000, context.RootElement.GetProperty("starterCode").GetString()!.Length);
    }

    sealed class InspectRequest : HttpMessageHandler
    {
        public string Body { get; private set; } = "";
        protected override async Task<HttpResponseMessage> SendAsync(HttpRequestMessage request, CancellationToken ct)
        {
            Body = await request.Content!.ReadAsStringAsync(ct);
            return Response("پاسخ مربی");
        }
    }
}
