using System.Text.Json;
using ILearn.Application.Common;

namespace ILearn.Infrastructure.AiTutor;

/// <summary>Executes LLM chat completions and connectivity diagnostics via pluggable provider strategies.</summary>
public sealed class AiModelClient(HttpClient http)
{
    readonly AiHttpTransport transport = new(http);

    static readonly IReadOnlyDictionary<AiProviderKind, IAiProviderStrategy> Strategies =
        new IAiProviderStrategy[]
        {
            new OpenRouterProviderStrategy(),
            new CustomOpenAiProviderStrategy(),
            new OllamaProviderStrategy()
        }.ToDictionary(s => s.Kind);

    internal static int MaxTokens(AiReasoningLevel level) => level == AiReasoningLevel.Off ? 900 : 2400;

    static Uri ValidateFixedOpenRouterUrl(Uri url)
    {
        var validHost = url.Scheme == "https" && url.Host == "openrouter.ai" && url.IsDefaultPort
            || url.Scheme == "http" && url.IsLoopback;
        if (!validHost || url.UserInfo.Length != 0 || url.Query.Length != 0 || url.Fragment.Length != 0 ||
            url.AbsolutePath != "/api/v1/chat/completions")
            throw new InvalidOperationException("Only the fixed HTTPS OpenRouter endpoint or a loopback test fixture is allowed.");
        return url;
    }

    public static ResolvedAiProfile ProfileFromConfig(IConfiguration config)
    {
        var url = ValidateFixedOpenRouterUrl(new Uri(config["OpenRouter:Url"] ?? AiDefaults.OpenRouterEndpoint));
        return new(
            AiProviderKind.OpenRouter,
            url,
            AiDefaults.OpenRouterModel,
            AiReasoningLevel.Off,
            config["OpenRouter:ApiKey"],
            IsDefaultFreeOpenRouter: true);
    }

    public Task<string> Complete(ResolvedAiProfile profile, object messages, object? schema, CancellationToken ct)
    {
        var validatedEndpoint = profile.IsDefaultFreeOpenRouter
            ? ValidateFixedOpenRouterUrl(profile.Endpoint)
            : AiDefaults.ValidateAndResolveEndpoint(
                profile.Provider,
                profile.Endpoint.ToString(),
                AiSettingsMapper.IsRunningInContainer);
        var normalized = profile with { Endpoint = validatedEndpoint, Model = profile.Model.Trim() };

        if (normalized.Provider == AiProviderKind.OpenRouter && string.IsNullOrWhiteSpace(normalized.ApiKey))
            throw new InvalidOperationException("کلید API برای OpenRouter تنظیم نشده است.");
        if (string.IsNullOrWhiteSpace(normalized.Model))
            throw new ArgumentException("نام مدل هوش مصنوعی را مشخص کن.");

        var strategy = Strategies.GetValueOrDefault(normalized.Provider) ?? Strategies[AiProviderKind.OpenRouter];
        return strategy.CompleteAsync(transport, normalized, messages, schema, ct);
    }

    public static Task<string[]> ListOllamaModels(HttpClient http, Uri ollamaEndpoint, string? apiKey, CancellationToken ct) =>
        OllamaProviderStrategy.ListModelsAsync(new(http), ollamaEndpoint, apiKey, ct);

    public async Task<AiConnectionTestResult> TestConnection(ResolvedAiProfile profile, CancellationToken ct)
    {
        try
        {
            if (profile.Provider == AiProviderKind.Ollama)
            {
                var models = await ListOllamaModels(http, profile.Endpoint, profile.ApiKey, ct);
                if (models.Length == 0)
                    return new(false, "اتصال به Ollama برقرار شد، اما هنوز هیچ مدلی روی سیستم نصب نشده است (با دستور ollama pull یک مدل نصب کن).", models);

                if (string.IsNullOrWhiteSpace(profile.Model))
                    return new(true, $"اتصال به Ollama برقرار شد؛ {PersianDates.ToPersianDigits(models.Length)} مدل برای انتخاب آماده است.", models);

                if (!models.Contains(profile.Model.Trim(), StringComparer.OrdinalIgnoreCase))
                    return new(false, $"اتصال به Ollama برقرار شد، اما مدل «{profile.Model}» در فهرست مدل‌های نصب‌شده نیست.", models);

                var ping = await Complete(profile, new[] { new { role = "user", content = "فقط بنویس: آماده" } }, null, ct);
                var reply = AiResponseParser.ExtractReplyText(ping);
                return string.IsNullOrWhiteSpace(reply)
                    ? new(false, "Ollama پاسخ خالی برگرداند.", models)
                    : new(true, $"اتصال به Ollama با مدل «{profile.Model}» با موفقیت انجام شد.", models);
            }

            if (string.IsNullOrWhiteSpace(profile.Model))
                return new(false, "نام مدل را وارد کن.", []);

            var raw = await Complete(profile, new[] { new { role = "user", content = "فقط بنویس: آماده" } }, null, ct);
            var text = AiResponseParser.ExtractReplyText(raw);
            return string.IsNullOrWhiteSpace(text)
                ? new(false, "مدل پاسخ خالی برگرداند.", [])
                : new(true, $"اتصال به مدل «{profile.Model}» با موفقیت برقرار شد.", []);
        }
        catch (Exception ex) when (ex is HttpRequestException or TaskCanceledException or ArgumentException or InvalidOperationException or InvalidDataException or JsonException)
        {
            return new(false, AiErrorMessages.DescribeNetworkError(ex), []);
        }
    }
}
