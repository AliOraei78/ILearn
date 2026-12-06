using System.Text.Json;
using System.Text.RegularExpressions;
using ILearn.Application.Reviewing;
using ILearn.Infrastructure.Reviewing;
using Microsoft.JSInterop;

namespace ILearn.Offline.Reviewing;

public sealed class OfflineAiSettingsStore(IJSRuntime js, HttpClient http, AiPolicyOptions policy) : IAiSettingsStore, IAiProfileResolver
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
        var normalized = policy.FixedOpenRouter ? DefaultStored() : NormalizeUpdate(update);

        if (update.ClearApiKey)
            await js.InvokeVoidAsync("ilearnOffline.setApiKey", ct, "");
        else if (!string.IsNullOrWhiteSpace(update.ApiKey))
            await js.InvokeVoidAsync("ilearnOffline.setApiKey", ct, ValidateKey(update.ApiKey));

        if (!policy.FixedOpenRouter)
            await js.InvokeVoidAsync("ilearnOffline.write", ct, StorageKey, JsonSerializer.Serialize(normalized));

        var hasKey = await js.InvokeAsync<bool>("ilearnOffline.hasApiKey", ct);
        return BuildView(normalized, hasKey);
    }

    public async Task<AiSettingsView> Reset(CancellationToken ct = default)
    {
        var def = DefaultStored();
        await js.InvokeVoidAsync("ilearnOffline.setApiKey", ct, "");
        if (!policy.FixedOpenRouter)
            await js.InvokeVoidAsync("ilearnOffline.write", ct, StorageKey, JsonSerializer.Serialize(def));
        return BuildView(def, hasKey: false);
    }

    public async Task<AiConnectionTestResult> TestConnection(AiSettingsUpdate candidate, CancellationToken ct = default)
    {
        StoredSettings normalized;
        string key;
        try
        {
            normalized = policy.FixedOpenRouter ? DefaultStored() : NormalizeUpdate(candidate, allowEmptyOllamaModel: true);
            key = candidate.ClearApiKey
                ? ""
                : !string.IsNullOrWhiteSpace(candidate.ApiKey)
                    ? ValidateKey(candidate.ApiKey)
                    : await js.InvokeAsync<string>("ilearnOffline.apiKey", ct);
        }
        catch (ArgumentException ex)
        {
            return new(false, ex.Message, []);
        }

        if (policy.FixedOpenRouter && string.IsNullOrWhiteSpace(key))
            return new(false, "ابتدا کلید OpenRouter را وارد کن.", []);

        var view = BuildView(normalized, !string.IsNullOrWhiteSpace(key));
        var profile = BuildProfile(view, string.IsNullOrWhiteSpace(key) ? null : key);
        var client = new AiModelClient(http);
        return await client.TestConnection(profile, ct);
    }

    public async Task<string[]> ListOllamaModels(string? endpoint, string? apiKey = null, CancellationToken ct = default)
    {
        if (policy.FixedOpenRouter) return [];
        var resolved = AiDefaults.ValidateAndResolveEndpoint(AiProviderKind.Ollama, endpoint, runningInContainer: false);
        var key = string.IsNullOrWhiteSpace(apiKey)
            ? await js.InvokeAsync<string>("ilearnOffline.apiKey", ct)
            : apiKey.Trim();
        return await AiModelClient.ListOllamaModels(http, resolved, string.IsNullOrWhiteSpace(key) ? null : key, ct);
    }

    public Task<ResolvedAiProfile> Resolve(Guid playerId, CancellationToken ct = default) => Resolve(ct);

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
        if (policy.FixedOpenRouter) return DefaultStored();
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
        var normalized = AiSettingsMapper.ValidateAndNormalize(update, allowEmptyOllamaModel: allowEmptyOllamaModel);
        return new(
            AiDefaults.FormatProvider(normalized.Provider),
            normalized.Endpoint,
            normalized.Model,
            AiDefaults.FormatReasoning(normalized.Reasoning));
    }

    string ValidateKey(string value)
    {
        var key = value.Trim();
        if (value.Any(char.IsControl) || key.Length is < 8 or > 512 ||
            (policy.FixedOpenRouter && !Regex.IsMatch(key, @"\Ask-or-[A-Za-z0-9_-]{14,250}\z")))
            throw new ArgumentException("کلید API معتبر نیست.");
        return key;
    }

    static AiSettingsView BuildView(StoredSettings stored, bool hasKey) => AiSettingsMapper.BuildView(
        AiDefaults.ParseProvider(stored.Provider),
        stored.Endpoint,
        stored.Model,
        AiDefaults.ParseReasoning(stored.Reasoning),
        hasCustomKey: hasKey,
        hasServerDefaultKey: false);

    static ResolvedAiProfile BuildProfile(AiSettingsView view, string? key) => AiSettingsMapper.BuildProfile(
        view,
        key);

    sealed record StoredSettings(string Provider, string Endpoint, string Model, string Reasoning);
}
