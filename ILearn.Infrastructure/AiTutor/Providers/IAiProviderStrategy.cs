namespace ILearn.Infrastructure.AiTutor;

/// <summary>Provider-specific completion formatting and retry strategy for LLM endpoints.</summary>
internal interface IAiProviderStrategy
{
    AiProviderKind Kind { get; }
    Task<string> CompleteAsync(AiHttpTransport transport, ResolvedAiProfile profile, object messages, object? schema, CancellationToken ct);
}
