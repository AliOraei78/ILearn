namespace ILearn.Infrastructure.AiTutor;

public sealed record NormalizedAiSettings(
    AiProviderKind Provider,
    string Endpoint,
    string Model,
    AiReasoningLevel Reasoning);

/// <summary>Validates, normalizes, and resolves AI provider settings and API keys.</summary>
public static class AiSettingsMapper
{
    public static bool IsRunningInContainer =>
        string.Equals(Environment.GetEnvironmentVariable("DOTNET_RUNNING_IN_CONTAINER"), "true", StringComparison.OrdinalIgnoreCase);

    public static NormalizedAiSettings ValidateAndNormalize(
        AiSettingsUpdate update,
        string defaultOpenRouterUrl = AiDefaults.OpenRouterEndpoint,
        bool runningInContainer = false,
        bool allowEmptyOllamaModel = false)
    {
        AiDefaults.ValidateAndResolveEndpoint(update.Provider, update.Endpoint, runningInContainer, defaultOpenRouterUrl);
        var displayEndpoint = AiDefaults.NormalizeEndpointForDisplay(update.Provider, update.Endpoint, defaultOpenRouterUrl);
        var model = update.Model?.Trim() ?? "";
        if (update.Provider == AiProviderKind.OpenRouter && model.Length == 0)
            model = AiDefaults.OpenRouterModel;
        else if (!allowEmptyOllamaModel && model.Length == 0)
            throw new ArgumentException("نام مدل هوش مصنوعی را وارد کن.");

        if (model.Length > 200 || model.Any(char.IsControl))
            throw new ArgumentException("نام مدل معتبر نیست.");
        if (displayEndpoint.Length > 500 || displayEndpoint.Any(char.IsControl))
            throw new ArgumentException("آدرس Endpoint معتبر نیست.");

        return new(update.Provider, displayEndpoint, model, update.Reasoning);
    }

    public static AiSettingsView BuildView(
        AiProviderKind provider,
        string? storedEndpoint,
        string? storedModel,
        AiReasoningLevel reasoning,
        bool hasCustomKey,
        bool hasServerDefaultKey,
        string defaultOpenRouterUrl = AiDefaults.OpenRouterEndpoint)
    {
        var defaultEndpoint = provider == AiProviderKind.Ollama ? AiDefaults.OllamaEndpoint : defaultOpenRouterUrl;
        var defaultModel = provider == AiProviderKind.OpenRouter ? AiDefaults.OpenRouterModel : "";

        var endpoint = string.IsNullOrWhiteSpace(storedEndpoint)
            ? defaultEndpoint
            : AiDefaults.NormalizeEndpointForDisplay(provider, storedEndpoint, defaultOpenRouterUrl);
        var model = string.IsNullOrWhiteSpace(storedModel) ? defaultModel : storedModel;
        var isLocal = Uri.TryCreate(endpoint, UriKind.Absolute, out var parsed) && AiDefaults.IsLoopbackOrDockerHost(parsed.Host);

        return new(
            provider,
            endpoint,
            model,
            reasoning,
            hasCustomKey,
            hasServerDefaultKey,
            defaultEndpoint,
            defaultModel,
            isLocal);
    }

    public static ResolvedAiProfile BuildProfile(
        AiSettingsView view,
        string? customKey,
        string? serverDefaultKey = null,
        string defaultOpenRouterUrl = AiDefaults.OpenRouterEndpoint,
        bool runningInContainer = false)
    {
        var endpoint = AiDefaults.ValidateAndResolveEndpoint(
            view.Provider,
            view.Endpoint,
            runningInContainer,
            defaultOpenRouterUrl);

        var defaultEndpoint = AiDefaults.ValidateAndResolveEndpoint(
            AiProviderKind.OpenRouter,
            defaultOpenRouterUrl,
            runningInContainer,
            defaultOpenRouterUrl);

        var hasCustomKey = !string.IsNullOrWhiteSpace(customKey);
        var usesDefaultEndpoint = view.Provider == AiProviderKind.OpenRouter && endpoint == defaultEndpoint;
        // Never send a server default key to a user-overridden endpoint.
        var apiKey = view.Provider == AiProviderKind.OpenRouter
            ? (hasCustomKey ? customKey : (usesDefaultEndpoint ? serverDefaultKey : null))
            : (hasCustomKey ? customKey : null);

        var isDefaultFree = usesDefaultEndpoint &&
                            !hasCustomKey &&
                            string.Equals(view.Model, AiDefaults.OpenRouterModel, StringComparison.OrdinalIgnoreCase);

        return new(view.Provider, endpoint, view.Model, view.Reasoning, apiKey, isDefaultFree);
    }
}
