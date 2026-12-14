namespace ILearn.Application.AiTutor;

public sealed record AiSettingsView(
    AiProviderKind Provider,
    string Endpoint,
    string Model,
    AiReasoningLevel Reasoning,
    bool HasCustomApiKey,
    bool HasServerDefaultKey,
    string DefaultEndpoint,
    string DefaultModel,
    bool IsLocalHost);

public sealed record AiSettingsUpdate(
    AiProviderKind Provider,
    string Endpoint,
    string Model,
    AiReasoningLevel Reasoning,
    string? ApiKey,
    bool ClearApiKey);

public sealed record ResolvedAiProfile(
    AiProviderKind Provider,
    Uri Endpoint,
    string Model,
    AiReasoningLevel Reasoning,
    string? ApiKey,
    bool IsDefaultFreeOpenRouter);

public sealed record AiConnectionTestResult(
    bool Ok,
    string Message,
    string[] Models);

public sealed record AiPolicyOptions(bool FixedOpenRouter = false);

public interface IAiSettingsStore
{
    Task<AiSettingsView> Load(CancellationToken ct = default);
    Task<AiSettingsView> Save(AiSettingsUpdate update, CancellationToken ct = default);
    Task<AiSettingsView> Reset(CancellationToken ct = default);
    Task<AiConnectionTestResult> TestConnection(AiSettingsUpdate candidate, CancellationToken ct = default);
    Task<string[]> ListOllamaModels(string? endpoint, string? apiKey = null, CancellationToken ct = default);
}

public interface IAiProfileResolver
{
    Task<ResolvedAiProfile> Resolve(Guid playerId, CancellationToken ct = default);
}
