using System.Net;
using System.Text.Json;

namespace ILearn.Infrastructure.AiTutor;

internal sealed class OllamaProviderStrategy : IAiProviderStrategy
{
    public AiProviderKind Kind => AiProviderKind.Ollama;

    public async Task<string> CompleteAsync(AiHttpTransport transport, ResolvedAiProfile profile, object messages, object? schema, CancellationToken ct)
    {
        object? ThinkValue() => profile.Reasoning switch
        {
            AiReasoningLevel.Low => "low",
            AiReasoningLevel.Medium => "medium",
            AiReasoningLevel.High => "high",
            _ => false
        };

        object BuildPayload(object? thinkValue) => new
        {
            model = profile.Model,
            stream = false,
            think = thinkValue,
            format = schema,
            options = new
            {
                temperature = 0,
                num_predict = AiModelClient.MaxTokens(profile.Reasoning)
            },
            messages
        };

        try
        {
            return await transport.SendJsonPostAsync(profile.Endpoint, profile.ApiKey, BuildPayload(ThinkValue()), AiHttpTransport.OllamaMaxResponseBytes, ct);
        }
        catch (HttpRequestException ex) when (ex.StatusCode == HttpStatusCode.BadRequest)
        {
            if (profile.Reasoning != AiReasoningLevel.Off)
            {
                try
                {
                    return await transport.SendJsonPostAsync(profile.Endpoint, profile.ApiKey, BuildPayload(true), AiHttpTransport.OllamaMaxResponseBytes, ct);
                }
                catch (HttpRequestException inner) when (inner.StatusCode == HttpStatusCode.BadRequest)
                {
                    return await transport.SendJsonPostAsync(profile.Endpoint, profile.ApiKey, BuildPayload(null), AiHttpTransport.OllamaMaxResponseBytes, ct);
                }
            }
            return await transport.SendJsonPostAsync(profile.Endpoint, profile.ApiKey, BuildPayload(null), AiHttpTransport.OllamaMaxResponseBytes, ct);
        }
    }

    public static async Task<string[]> ListModelsAsync(AiHttpTransport transport, Uri ollamaEndpoint, string? apiKey, CancellationToken ct)
    {
        var resolvedChat = AiDefaults.ValidateAndResolveEndpoint(
            AiProviderKind.Ollama,
            ollamaEndpoint.ToString(),
            AiSettingsMapper.IsRunningInContainer);
        var tagsUri = AiDefaults.OllamaTagsUri(resolvedChat);

        var raw = await transport.SendGetAsync(tagsUri, apiKey, AiHttpTransport.OllamaMaxResponseBytes, ct);
        using var doc = JsonDocument.Parse(raw);
        if (!doc.RootElement.TryGetProperty("models", out var models) || models.ValueKind != JsonValueKind.Array)
            return [];

        var names = new SortedSet<string>(StringComparer.OrdinalIgnoreCase);
        foreach (var item in models.EnumerateArray())
        {
            if (item.TryGetProperty("name", out var nameProp) && nameProp.GetString() is { Length: > 0 } name)
                names.Add(name.Trim());
        }
        return [.. names];
    }
}
