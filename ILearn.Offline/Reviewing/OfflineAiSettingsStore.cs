using System.Text.Json;
using ILearn.Application.Reviewing;
using ILearn.Infrastructure.Reviewing;
using Microsoft.JSInterop;

namespace ILearn.Offline.Reviewing;

public sealed class OfflineAiSettingsStore(IJSRuntime js, HttpClient http) : IAiSettingsStore
{
    const string StorageKey = "aiSettings";

    public async Task<AiSettingsView> Load(CancellationToken ct = default)
    {
        var stored = await ReadStored(ct);
        var hasKey = await js.InvokeAsync<bool>("ilearnOffline.hasApiKey", ct);
        return BuildView(stored, hasKey);
    }

    public async Task<AiSettingsView> Save(AiSettingsUpdate update, CancellationToken ct = default)
    {
        var normalized = NormalizeUpdate(update);
        var json = JsonSerializer.Serialize(normalized);
        await js.InvokeVoidAsync("ilearnOffline.write", ct, StorageKey, json);

        if (update.ClearApiKey)
            await js.InvokeVoidAsync("ilearnOffline.setApiKey", ct, "");
        else if (!string.IsNullOrWhiteSpace(update.ApiKey))
            await js.InvokeVoidAsync("ilearnOffline.setApiKey", ct, update.ApiKey.Trim());

        var hasKey = await js.InvokeAsync<bool>("ilearnOffline.hasApiKey", ct);
        return BuildView(normalized, hasKey);
    }

    public async Task<AiSettingsView> Reset(CancellationToken ct = default)
    {
        var def = DefaultStored();
        await js.InvokeVoidAsync("ilearnOffline.write", ct, StorageKey, JsonSerializer.Serialize(def));
        await js.InvokeVoidAsync("ilearnOffline.setApiKey", ct, "");
        return BuildView(def, hasKey: false);
    }

    public async Task<AiConnectionTestResult> TestConnection(AiSettingsUpdate candidate, CancellationToken ct = default)
    {
        StoredSettings normalized;
        try
        {
            normalized = NormalizeUpdate(candidate, allowEmptyOllamaModel: true);
        }
        catch (ArgumentException ex)
        {
            return new(false, ex.Message, []);
        }

        var key = candidate.ClearApiKey
            ? ""
            : !string.IsNullOrWhiteSpace(candidate.ApiKey)
                ? candidate.ApiKey.Trim()
                : await js.InvokeAsync<string>("ilearnOffline.apiKey", ct);

        var view = BuildView(normalized, !string.IsNullOrWhiteSpace(key));
        var profile = BuildProfile(view, string.IsNullOrWhiteSpace(key) ? null : key);
        var client = new AiModelClient(http);
        return await client.TestConnection(profile, ct);
    }

    public async Task<string[]> ListOllamaModels(string? endpoint, string? apiKey = null, CancellationToken ct = default)
    {
        var resolved = AiDefaults.ValidateAndResolveEndpoint(AiProviderKind.Ollama, endpoint, runningInContainer: false);
        var key = string.IsNullOrWhiteSpace(apiKey)
            ? await js.InvokeAsync<string>("ilearnOffline.apiKey", ct)
            : apiKey.Trim();
        return await AiModelClient.ListOllamaModels(http, resolved, string.IsNullOrWhiteSpace(key) ? null : key, ct);
    }

    public async Task<ResolvedAiProfile> Resolve(CancellationToken ct = default)
    {
        var stored = await ReadStored(ct);
        var key = await js.InvokeAsync<string>("ilearnOffline.apiKey", ct);
        var cleanKey = string.IsNullOrWhiteSpace(key) ? null : key.Trim();
        var view = BuildView(stored, cleanKey is not null);
        return BuildProfile(view, cleanKey);
    }

    async Task<StoredSettings> ReadStored(CancellationToken ct)
    {
        try
        {
            var raw = await js.InvokeAsync<string?>("ilearnOffline.read", ct, StorageKey);
            if (string.IsNullOrWhiteSpace(raw)) return DefaultStored();
            var parsed = JsonSerializer.Deserialize<StoredSettings>(raw);
            return parsed ?? DefaultStored();
        }
        catch (JsonException)
        {
            return DefaultStored();
        }
    }

    static StoredSettings DefaultStored() => new(
        AiDefaults.FormatProvider(AiProviderKind.OpenRouter),
        AiDefaults.OpenRouterEndpoint,
        AiDefaults.OpenRouterModel,
        AiDefaults.FormatReasoning(AiReasoningLevel.Off));

    static StoredSettings NormalizeUpdate(AiSettingsUpdate update, bool allowEmptyOllamaModel = false)
    {
        AiDefaults.ValidateAndResolveEndpoint(update.Provider, update.Endpoint, runningInContainer: false);
        var displayEndpoint = AiDefaults.NormalizeEndpointForDisplay(update.Provider, update.Endpoint);
        var model = update.Model?.Trim() ?? "";
        if (update.Provider == AiProviderKind.OpenRouter && model.Length == 0)
            model = AiDefaults.OpenRouterModel;
        else if (!allowEmptyOllamaModel && model.Length == 0)
            throw new ArgumentException("نام مدل هوش مصنوعی را وارد کن.");

        if (model.Length > 200 || model.Any(char.IsControl))
            throw new ArgumentException("نام مدل معتبر نیست.");
        if (displayEndpoint.Length > 500 || displayEndpoint.Any(char.IsControl))
            throw new ArgumentException("آدرس Endpoint معتبر نیست.");
        if (!string.IsNullOrWhiteSpace(update.ApiKey) &&
            (update.ApiKey.Trim().Length > 512 || update.ApiKey.Any(char.IsControl)))
            throw new ArgumentException("کلید API معتبر نیست.");

        return new(
            AiDefaults.FormatProvider(update.Provider),
            displayEndpoint,
            model,
            AiDefaults.FormatReasoning(update.Reasoning));
    }

    static AiSettingsView BuildView(StoredSettings stored, bool hasKey)
    {
        var provider = AiDefaults.ParseProvider(stored.Provider);
        var defaultEndpoint = provider == AiProviderKind.Ollama ? AiDefaults.OllamaEndpoint : AiDefaults.OpenRouterEndpoint;
        var defaultModel = provider == AiProviderKind.OpenRouter ? AiDefaults.OpenRouterModel : "";
        var endpoint = string.IsNullOrWhiteSpace(stored.Endpoint)
            ? defaultEndpoint
            : AiDefaults.NormalizeEndpointForDisplay(provider, stored.Endpoint);
        var model = string.IsNullOrWhiteSpace(stored.Model) ? defaultModel : stored.Model;
        var reasoning = AiDefaults.ParseReasoning(stored.Reasoning);
        var isLocal = Uri.TryCreate(endpoint, UriKind.Absolute, out var parsed) && AiDefaults.IsLoopbackOrDockerHost(parsed.Host);

        return new(
            provider,
            endpoint,
            model,
            reasoning,
            hasKey,
            HasServerDefaultKey: false,
            defaultEndpoint,
            defaultModel,
            isLocal);
    }

    static ResolvedAiProfile BuildProfile(AiSettingsView view, string? key)
    {
        var endpoint = AiDefaults.ValidateAndResolveEndpoint(view.Provider, view.Endpoint, runningInContainer: false);
        var isDefaultFree = view.Provider == AiProviderKind.OpenRouter &&
                            string.Equals(view.Model, AiDefaults.OpenRouterModel, StringComparison.OrdinalIgnoreCase) &&
                            endpoint.ToString() == AiDefaults.OpenRouterEndpoint;
        return new(view.Provider, endpoint, view.Model, view.Reasoning, key, isDefaultFree);
    }

    sealed record StoredSettings(string Provider, string Endpoint, string Model, string Reasoning);
}
