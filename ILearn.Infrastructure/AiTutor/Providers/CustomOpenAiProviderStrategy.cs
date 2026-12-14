using System.Net;

namespace ILearn.Infrastructure.AiTutor;

internal sealed class CustomOpenAiProviderStrategy : IAiProviderStrategy
{
    public AiProviderKind Kind => AiProviderKind.CustomOpenAi;

    public async Task<string> CompleteAsync(AiHttpTransport transport, ResolvedAiProfile profile, object messages, object? schema, CancellationToken ct)
    {
        object BuildPayload(bool includeSchema) => new
        {
            model = profile.Model,
            stream = false,
            temperature = 0,
            max_tokens = AiModelClient.MaxTokens(profile.Reasoning),
            reasoning_effort = AiDefaults.ReasoningEffort(profile.Reasoning),
            response_format = includeSchema && schema is not null
                ? new { type = "json_schema", json_schema = new { name = "answer_review", strict = true, schema } }
                : null,
            messages
        };

        try
        {
            return await transport.SendJsonPostAsync(profile.Endpoint, profile.ApiKey, BuildPayload(schema is not null), AiHttpTransport.DefaultMaxResponseBytes, ct);
        }
        catch (HttpRequestException ex) when (schema is not null && ex.StatusCode is HttpStatusCode.BadRequest or (HttpStatusCode)422)
        {
            return await transport.SendJsonPostAsync(profile.Endpoint, profile.ApiKey, BuildPayload(false), AiHttpTransport.DefaultMaxResponseBytes, ct);
        }
    }
}
