using System.Net;
using System.Text;
using System.Text.Json;
using ILearn.Application.AiTutor;
using ILearn.Application.Identity;
using ILearn.Infrastructure.AiTutor;
using ILearn.Infrastructure.Server.AiTutor;
using ILearn.Infrastructure.Server.Shared;
using Microsoft.AspNetCore.DataProtection;
using Microsoft.Extensions.Configuration;
using Npgsql;

namespace ILearn.Tests;

[Collection("Postgres")]
public sealed class AiSettingsTests(PostgresTestCluster cluster)
{
    static readonly IConfiguration EmptyConfig = new ConfigurationBuilder().Build();

    [Fact]
    public async Task CustomOpenRouterModelSupportsReasoningAndSkipsFreePriceLockWhileDefaultKeepsFreeLock()
    {
        var handler = new CaptureHandler();
        var defaultProfile = AiModelClient.ProfileFromConfig(new ConfigurationBuilder()
            .AddInMemoryCollection(new Dictionary<string, string?> { ["OpenRouter:ApiKey"] = "sk-or-default" })
            .Build());
        Assert.True(defaultProfile.IsDefaultFreeOpenRouter);

        await new Reviewer(new(handler), defaultProfile).Reply(new("C#"), "سؤال", [], default);
        using (var body = JsonDocument.Parse(handler.LastBody))
        {
            var root = body.RootElement;
            Assert.Equal("nvidia/nemotron-3.5-super-vl:free", root.GetProperty("model").GetString());
            Assert.False(root.GetProperty("reasoning").GetProperty("enabled").GetBoolean());
            Assert.True(root.TryGetProperty("provider", out _));
            Assert.Equal(900, root.GetProperty("max_tokens").GetInt32());
        }

        // Paid / non-free OpenRouter model with Medium reasoning
        var customOr = new ResolvedAiProfile(
            AiProviderKind.OpenRouter,
            new Uri(AiDefaults.OpenRouterEndpoint),
            "openai/gpt-4o-mini",
            AiReasoningLevel.Medium,
            "sk-or-custom-user-key",
            IsDefaultFreeOpenRouter: false);

        await new Reviewer(new(handler), customOr).Reply(new("C#"), "سؤال", [], default);
        Assert.Equal("Bearer sk-or-custom-user-key", handler.LastAuth);
        using (var body = JsonDocument.Parse(handler.LastBody))
        {
            var root = body.RootElement;
            Assert.Equal("openai/gpt-4o-mini", root.GetProperty("model").GetString());
            Assert.True(root.GetProperty("reasoning").GetProperty("enabled").GetBoolean());
            Assert.Equal("medium", root.GetProperty("reasoning").GetProperty("effort").GetString());
            Assert.False(root.TryGetProperty("provider", out _));
            Assert.Equal(2400, root.GetProperty("max_tokens").GetInt32());
        }
    }

    [Fact]
    public async Task CustomOpenAiNormalizesPathStripsThinkAndMarkdownAndFallsBackWithoutStrictSchema()
    {
        var endpoint = AiDefaults.ValidateAndResolveEndpoint(AiProviderKind.CustomOpenAi, "https://api.example.com/v1");
        Assert.Equal("https://api.example.com/v1/chat/completions", endpoint.ToString());

        var profile = new ResolvedAiProfile(
            AiProviderKind.CustomOpenAi,
            endpoint,
            "custom-reasoner",
            AiReasoningLevel.High,
            "my-secret-token",
            IsDefaultFreeOpenRouter: false);

        var reviewJson = JsonSerializer.Serialize(new Review(100, "پاسخ کاملاً درست است.", [], "ادامه بده"));
        var handler = new CaptureHandler(req =>
        {
            if (req.CallCount == 1)
                return new(HttpStatusCode.BadRequest) { Content = new StringContent("{\"error\":\"json_schema unsupported\"}") };
            return OpenAiReply($"<think>\nchecking steps...\n</think>\n```json\n{reviewJson}\n```");
        });

        var result = await new Reviewer(new(handler), profile).Get(new() { Prompt = "سؤال", Solution = "جواب" }, "پاسخ کاربر", default);
        Assert.Equal(100, result.score);
        Assert.Equal("پاسخ کاملاً درست است.", result.summary);
        Assert.Equal(2, handler.Calls);
        Assert.Equal("Bearer my-secret-token", handler.LastAuth);

        // First call had response_format; fallback call omitted response_format while keeping reasoning_effort.
        using var first = JsonDocument.Parse(handler.Bodies[0]);
        Assert.True(first.RootElement.TryGetProperty("response_format", out _));
        Assert.Equal("high", first.RootElement.GetProperty("reasoning_effort").GetString());

        using var fallback = JsonDocument.Parse(handler.Bodies[1]);
        Assert.False(fallback.RootElement.TryGetProperty("response_format", out _));
        Assert.Equal("high", fallback.RootElement.GetProperty("reasoning_effort").GetString());
    }

    [Fact]
    public async Task OllamaUsesNativeChatAndTagsRewritesContainerHostAndSupportsThinkWithFallback()
    {
        var containerUri = AiDefaults.ValidateAndResolveEndpoint(AiProviderKind.Ollama, "http://localhost:11434/", runningInContainer: true);
        Assert.Equal("http://host.docker.internal:11434/api/chat", containerUri.ToString());
        Assert.Equal("http://host.docker.internal:11434/api/tags", AiDefaults.OllamaTagsUri(containerUri).ToString());

        var localUri = AiDefaults.ValidateAndResolveEndpoint(AiProviderKind.Ollama, "http://localhost:11434/api/chat", runningInContainer: false);
        Assert.Equal("http://localhost:11434/api/chat", localUri.ToString());

        var handler = new CaptureHandler(req =>
        {
            if (req.Url!.AbsolutePath == "/api/tags")
            {
                return JsonResponse(new
                {
                    models = new[] { new { name = "qwen2.5-coder:7b" }, new { name = "deepseek-r1:8b" } }
                });
            }
            if (req.CallCount == 2)
                return new(HttpStatusCode.BadRequest) { Content = new StringContent("{\"error\":\"cannot unmarshal string into think of type bool\"}") };
            return JsonResponse(new
            {
                message = new { role = "assistant", content = "پاسخ فارسی از مدل محلی اولاما", thinking = "internal trace" }
            });
        });

        var models = await AiModelClient.ListOllamaModels(new(handler), localUri, null, default);
        Assert.Equal(["deepseek-r1:8b", "qwen2.5-coder:7b"], models);

        var profile = new ResolvedAiProfile(AiProviderKind.Ollama, localUri, "deepseek-r1:8b", AiReasoningLevel.High, null, false);
        var reply = await new Reviewer(new(handler), profile).Reply(new("SQL"), "سؤال", [], default);
        Assert.Equal("پاسخ فارسی از مدل محلی اولاما", reply);

        // Call 1 was GET /api/tags (no body); POST Bodies[0] sent think="high", POST Bodies[1] fell back cleanly to think=true.
        using (var attempt1 = JsonDocument.Parse(handler.Bodies[0]))
            Assert.Equal("high", attempt1.RootElement.GetProperty("think").GetString());
        using (var attempt2 = JsonDocument.Parse(handler.Bodies[1]))
            Assert.True(attempt2.RootElement.GetProperty("think").GetBoolean());
    }

    [Theory]
    [InlineData(AiProviderKind.CustomOpenAi, "http://example.com/v1/chat/completions")]
    [InlineData(AiProviderKind.CustomOpenAi, "https://169.254.169.254/latest/meta-data")]
    [InlineData(AiProviderKind.Ollama, "http://0.0.0.0:11434")]
    [InlineData(AiProviderKind.Ollama, "http://metadata.google.internal:11434")]
    [InlineData(AiProviderKind.OpenRouter, "https://user:pass@openrouter.ai/api/v1/chat/completions")]
    public void BlocksInsecureRemoteHttpAndSsrfTargets(AiProviderKind provider, string url)
    {
        Assert.Throws<ArgumentException>(() => AiDefaults.ValidateAndResolveEndpoint(provider, url));
    }

    [Fact]
    public async Task ServerAiSettingsStoreEncryptsKeysInPostgresFallsBackToServerDefaultAndNeverExposesRawKey()
    {
        await using var source = NpgsqlDataSource.Create(cluster.PersistenceConnection);
        var schema = new SchemaInitializer(source);
        await schema.Initialize();

        var playerId = Guid.NewGuid();
        await using (var cmd = source.CreateCommand(
            "INSERT INTO profiles(id, name, normalized_name, password_hash, avatar, email, email_confirmed) VALUES($1, $1::text, $1::text, 'hash', 'avatar-01', $1::text || '@example.test', true)"))
        {
            cmd.Parameters.AddWithValue(playerId);
            await cmd.ExecuteNonQueryAsync();
        }

        var config = new ConfigurationBuilder()
            .AddInMemoryCollection(new Dictionary<string, string?> { ["OpenRouter:ApiKey"] = "sk-or-server-default-secret" })
            .Build();
        var protector = new EphemeralDataProtectionProvider();
        var store = new ServerAiSettingsStore(source, new FixedPlayer(playerId), protector, config, schema, new DummyHttpFactory());

        // 1. Default OpenRouter uses server key & default model without custom key.
        var initialView = await store.Load();
        Assert.Equal(AiProviderKind.OpenRouter, initialView.Provider);
        Assert.Equal(AiDefaults.OpenRouterModel, initialView.Model);
        Assert.False(initialView.HasCustomApiKey);
        Assert.True(initialView.HasServerDefaultKey);
        var initialResolved = await store.ResolveForPlayer(playerId);
        Assert.Equal("sk-or-server-default-secret", initialResolved.ApiKey);
        Assert.True(initialResolved.IsDefaultFreeOpenRouter);

        // 2. Save Custom API + key -> encrypted in DB, view shows HasCustomApiKey without raw secret, editing model preserves stored key.
        var saved = await store.Save(new(AiProviderKind.CustomOpenAi, "https://custom.example.com/v1", "gpt-4o", AiReasoningLevel.Medium, "user-secret-12345", ClearApiKey: false));
        Assert.True(saved.HasCustomApiKey);
        Assert.Equal("https://custom.example.com/v1/chat/completions", saved.Endpoint);
        Assert.Equal(AiReasoningLevel.Medium, saved.Reasoning);

        await using (var inspectCmd = source.CreateCommand("SELECT api_key_protected FROM player_ai_settings WHERE profile_id = $1"))
        {
            inspectCmd.Parameters.AddWithValue(playerId);
            var cipher = (string)(await inspectCmd.ExecuteScalarAsync())!;
            Assert.NotEqual("user-secret-12345", cipher);
            Assert.DoesNotContain("user-secret-12345", cipher);
        }

        // Updating model with empty ApiKey keeps saved encrypted secret intact!
        await store.Save(new(AiProviderKind.CustomOpenAi, "https://custom.example.com/v1", "gpt-4.1", AiReasoningLevel.High, "", ClearApiKey: false));
        var resolvedCustom = await store.ResolveForPlayer(playerId);
        Assert.Equal("gpt-4.1", resolvedCustom.Model);
        Assert.Equal(AiReasoningLevel.High, resolvedCustom.Reasoning);
        Assert.Equal("user-secret-12345", resolvedCustom.ApiKey);

        // 3. Switching to Ollama saves local model + High reasoning and never leaks server OpenRouter key.
        await store.Save(new(AiProviderKind.Ollama, "http://localhost:11434", "qwen3:8b", AiReasoningLevel.Low, null, ClearApiKey: true));
        var resolvedOllama = await store.ResolveForPlayer(playerId);
        Assert.Equal(AiProviderKind.Ollama, resolvedOllama.Provider);
        Assert.Null(resolvedOllama.ApiKey);
        Assert.Equal("qwen3:8b", resolvedOllama.Model);
        Assert.Equal(AiReasoningLevel.Low, resolvedOllama.Reasoning);

        // 4. Reset restores factory OpenRouter defaults cleanly.
        var reset = await store.Reset();
        Assert.Equal(AiProviderKind.OpenRouter, reset.Provider);
        Assert.Equal(AiDefaults.OpenRouterModel, reset.Model);
        Assert.False(reset.HasCustomApiKey);
    }

    sealed class FixedPlayer(Guid id) : ICurrentPlayer
    {
        public Task<SessionIdentity> Get() => Task.FromResult(new SessionIdentity(id, id, "stamp"));
    }

    sealed class DummyHttpFactory : IHttpClientFactory
    {
        public HttpClient CreateClient(string name) => new();
    }

    sealed class CaptureHandler(Func<(int CallCount, Uri? Url), HttpResponseMessage>? respond = null) : HttpMessageHandler
    {
        public int Calls;
        public string LastBody = "";
        public string? LastAuth;
        public List<string> Bodies = [];

        protected override async Task<HttpResponseMessage> SendAsync(HttpRequestMessage request, CancellationToken ct)
        {
            Calls++;
            LastUrl = request.RequestUri;
            LastAuth = request.Headers.Authorization?.ToString();
            if (request.Content is not null)
            {
                LastBody = await request.Content.ReadAsStringAsync(ct);
                Bodies.Add(LastBody);
            }
            if (respond is not null)
                return respond((Calls, request.RequestUri));
            return OpenAiReply("پاسخ فارسی آماده است.");
        }

        public Uri? LastUrl { get; private set; }
    }

    static HttpResponseMessage OpenAiReply(string content) =>
        JsonResponse(new { choices = new[] { new { message = new { content } } } });

    static HttpResponseMessage JsonResponse(object payload) =>
        new(HttpStatusCode.OK)
        {
            Content = new StringContent(JsonSerializer.Serialize(payload), Encoding.UTF8, "application/json")
        };
}
