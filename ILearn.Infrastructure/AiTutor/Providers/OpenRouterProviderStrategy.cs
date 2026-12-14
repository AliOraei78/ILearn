namespace ILearn.Infrastructure.AiTutor;

internal sealed class OpenRouterProviderStrategy : IAiProviderStrategy
{
    public AiProviderKind Kind => AiProviderKind.OpenRouter;

    public Task<string> CompleteAsync(AiHttpTransport transport, ResolvedAiProfile profile, object messages, object? schema, CancellationToken ct)
    {
        object? providerOptions = profile.IsDefaultFreeOpenRouter || profile.Model.EndsWith(":free", StringComparison.OrdinalIgnoreCase)
            ? new { allow_fallbacks = false, require_parameters = true, max_price = new { prompt = 0, completion = 0, request = 0 } }
            : null;
        object reasoningObj = profile.Reasoning == AiReasoningLevel.Off
            ? new { enabled = false }
            : new { enabled = true, effort = AiDefaults.ReasoningEffort(profile.Reasoning) };

        var payload = new
        {
            model = profile.Model,
            stream = false,
            temperature = 0,
            max_tokens = AiModelClient.MaxTokens(profile.Reasoning),
            reasoning = reasoningObj,
            provider = providerOptions,
            response_format = schema is null ? null : new { type = "json_schema", json_schema = new { name = "answer_review", strict = true, schema } },
            messages
        };
        return transport.SendJsonPostAsync(profile.Endpoint, profile.ApiKey, payload, AiHttpTransport.DefaultMaxResponseBytes, ct);
    }
}
