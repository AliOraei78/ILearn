using System.Security.Cryptography;
using ILearn.Application.Reviewing;
using ILearn.Infrastructure.Reviewing;
using Microsoft.AspNetCore.DataProtection;
using Npgsql;

namespace ILearn.Infrastructure.Accounts;

public sealed class ServerAiSettingsStore(
    NpgsqlDataSource source,
    ICurrentPlayer current,
    IDataProtectionProvider protection,
    IConfiguration config,
    SchemaInitializer schema,
    IHttpClientFactory httpFactory) : IAiSettingsStore
{
    readonly IDataProtector protector = protection.CreateProtector("ILearn.AiSettings.ApiKey.v1");

    string ServerDefaultUrl => string.IsNullOrWhiteSpace(config["OpenRouter:Url"])
        ? AiDefaults.OpenRouterEndpoint
        : config["OpenRouter:Url"]!.Trim();

    string? ServerDefaultKey => string.IsNullOrWhiteSpace(config["OpenRouter:ApiKey"])
        ? null
        : config["OpenRouter:ApiKey"]!.Trim();

    public async Task<AiSettingsView> Load(CancellationToken ct = default)
    {
        var session = await current.Get();
        return await LoadForPlayer(session.PlayerId, ct);
    }

    public async Task<AiSettingsView> LoadForPlayer(Guid playerId, CancellationToken ct = default)
    {
        var record = await ReadStoredRecord(playerId, ct);
        return BuildView(record);
    }

    public async Task<AiSettingsView> Save(AiSettingsUpdate update, CancellationToken ct = default)
    {
        var session = await current.Get();
        return await SaveForPlayer(session.PlayerId, update, ct);
    }

    public async Task<AiSettingsView> SaveForPlayer(Guid playerId, AiSettingsUpdate update, CancellationToken ct = default)
    {
        var existing = await ReadStoredRecord(playerId, ct);
        var normalized = NormalizeUpdate(update, existing);

        await StorageErrors.Run(async () =>
        {
            await schema.Initialize();
            await using var cmd = source.CreateCommand("""
                INSERT INTO player_ai_settings(profile_id, provider, endpoint, model, reasoning, api_key_protected, updated_at)
                VALUES($1, $2, $3, $4, $5, $6, clock_timestamp())
                ON CONFLICT (profile_id) DO UPDATE
                    SET provider = EXCLUDED.provider,
                        endpoint = EXCLUDED.endpoint,
                        model = EXCLUDED.model,
                        reasoning = EXCLUDED.reasoning,
                        api_key_protected = EXCLUDED.api_key_protected,
                        updated_at = clock_timestamp();
                """);
            cmd.Parameters.AddWithValue(playerId);
            cmd.Parameters.AddWithValue(AiDefaults.FormatProvider(normalized.Provider));
            cmd.Parameters.AddWithValue(normalized.Endpoint);
            cmd.Parameters.AddWithValue(normalized.Model);
            cmd.Parameters.AddWithValue(AiDefaults.FormatReasoning(normalized.Reasoning));
            cmd.Parameters.AddWithValue(normalized.ProtectedKey);
            await cmd.ExecuteNonQueryAsync(ct);
        });

        return await LoadForPlayer(playerId, ct);
    }

    public async Task<AiSettingsView> Reset(CancellationToken ct = default)
    {
        var session = await current.Get();
        return await ResetForPlayer(session.PlayerId, ct);
    }

    public async Task<AiSettingsView> ResetForPlayer(Guid playerId, CancellationToken ct = default)
    {
        await StorageErrors.Run(async () =>
        {
            await schema.Initialize();
            await using var cmd = source.CreateCommand("DELETE FROM player_ai_settings WHERE profile_id = $1");
            cmd.Parameters.AddWithValue(playerId);
            await cmd.ExecuteNonQueryAsync(ct);
        });
        return await LoadForPlayer(playerId, ct);
    }

    public async Task<ResolvedAiProfile> ResolveForPlayer(Guid playerId, CancellationToken ct = default)
    {
        var record = await ReadStoredRecord(playerId, ct);
        var view = BuildView(record);
        var customKey = UnprotectKey(record?.ProtectedKey);
        return BuildProfile(view, customKey);
    }

    public async Task<AiConnectionTestResult> TestConnection(AiSettingsUpdate candidate, CancellationToken ct = default)
    {
        var session = await current.Get();
        var existing = await ReadStoredRecord(session.PlayerId, ct);
        NormalizedRecord normalized;
        try
        {
            normalized = NormalizeUpdate(candidate, existing, allowEmptyOllamaModel: true);
        }
        catch (ArgumentException ex)
        {
            return new(false, ex.Message, []);
        }

        var view = BuildView(new(normalized.Provider, normalized.Endpoint, normalized.Model, normalized.Reasoning, normalized.ProtectedKey));
        var customKey = candidate.ClearApiKey
            ? null
            : !string.IsNullOrWhiteSpace(candidate.ApiKey)
                ? candidate.ApiKey.Trim()
                : UnprotectKey(existing?.ProtectedKey);

        var profile = BuildProfile(view, customKey);
        var client = new AiModelClient(httpFactory.CreateClient("AiModel"));
        return await client.TestConnection(profile, ct);
    }

    public async Task<string[]> ListOllamaModels(string? endpoint, string? apiKey = null, CancellationToken ct = default)
    {
        var resolved = AiDefaults.ValidateAndResolveEndpoint(
            AiProviderKind.Ollama,
            endpoint,
            AiDefaults.IsRunningInContainer);
        var effectiveKey = apiKey?.Trim();
        if (string.IsNullOrWhiteSpace(effectiveKey))
        {
            var session = await current.Get();
            var existing = await ReadStoredRecord(session.PlayerId, ct);
            if (existing?.Provider == AiProviderKind.Ollama)
                effectiveKey = UnprotectKey(existing.ProtectedKey);
        }
        return await AiModelClient.ListOllamaModels(httpFactory.CreateClient("AiModel"), resolved, effectiveKey, ct);
    }

    async Task<StoredRecord?> ReadStoredRecord(Guid playerId, CancellationToken ct) =>
        await StorageErrors.Run(async () =>
        {
            await schema.Initialize();
            await using var cmd = source.CreateCommand(
                "SELECT provider, endpoint, model, reasoning, api_key_protected FROM player_ai_settings WHERE profile_id = $1");
            cmd.Parameters.AddWithValue(playerId);
            await using var reader = await cmd.ExecuteReaderAsync(ct);
            if (!await reader.ReadAsync(ct)) return null;
            return new StoredRecord(
                AiDefaults.ParseProvider(reader.GetString(0)),
                reader.GetString(1),
                reader.GetString(2),
                AiDefaults.ParseReasoning(reader.GetString(3)),
                reader.GetString(4));
        });

    NormalizedRecord NormalizeUpdate(AiSettingsUpdate update, StoredRecord? existing, bool allowEmptyOllamaModel = false)
    {
        AiDefaults.ValidateAndResolveEndpoint(
            update.Provider,
            update.Endpoint,
            AiDefaults.IsRunningInContainer,
            ServerDefaultUrl);

        var displayEndpoint = AiDefaults.NormalizeEndpointForDisplay(update.Provider, update.Endpoint, ServerDefaultUrl);
        var model = update.Model?.Trim() ?? "";
        if (update.Provider == AiProviderKind.OpenRouter && model.Length == 0)
            model = AiDefaults.OpenRouterModel;
        else if (!allowEmptyOllamaModel && model.Length == 0)
            throw new ArgumentException("نام مدل هوش مصنوعی را وارد کن.");

        if (model.Length > 200 || model.Any(char.IsControl))
            throw new ArgumentException("نام مدل معتبر نیست.");
        if (displayEndpoint.Length > 500 || displayEndpoint.Any(char.IsControl))
            throw new ArgumentException("آدرس Endpoint معتبر نیست.");

        string protectedKey;
        if (update.ClearApiKey)
        {
            protectedKey = "";
        }
        else if (!string.IsNullOrWhiteSpace(update.ApiKey))
        {
            var rawKey = update.ApiKey.Trim();
            if (rawKey.Length > 512 || rawKey.Any(char.IsControl))
                throw new ArgumentException("کلید API معتبر نیست.");
            protectedKey = protector.Protect(rawKey);
        }
        else
        {
            protectedKey = existing?.ProtectedKey ?? "";
        }

        return new(update.Provider, displayEndpoint, model, update.Reasoning, protectedKey);
    }

    AiSettingsView BuildView(StoredRecord? record)
    {
        var provider = record?.Provider ?? AiProviderKind.OpenRouter;
        var defaultEndpoint = provider == AiProviderKind.Ollama ? AiDefaults.OllamaEndpoint : ServerDefaultUrl;
        var defaultModel = provider == AiProviderKind.OpenRouter ? AiDefaults.OpenRouterModel : "";

        var endpoint = string.IsNullOrWhiteSpace(record?.Endpoint)
            ? defaultEndpoint
            : AiDefaults.NormalizeEndpointForDisplay(provider, record.Endpoint, ServerDefaultUrl);
        var model = string.IsNullOrWhiteSpace(record?.Model) ? defaultModel : record.Model;
        var reasoning = record?.Reasoning ?? AiReasoningLevel.Off;
        var hasCustomKey = !string.IsNullOrWhiteSpace(UnprotectKey(record?.ProtectedKey));

        var isLocal = Uri.TryCreate(endpoint, UriKind.Absolute, out var parsed) && AiDefaults.IsLoopbackOrDockerHost(parsed.Host);
        return new(
            provider,
            endpoint,
            model,
            reasoning,
            hasCustomKey,
            !string.IsNullOrWhiteSpace(ServerDefaultKey),
            defaultEndpoint,
            defaultModel,
            isLocal);
    }

    ResolvedAiProfile BuildProfile(AiSettingsView view, string? customKey)
    {
        var endpoint = AiDefaults.ValidateAndResolveEndpoint(
            view.Provider,
            view.Endpoint,
            AiDefaults.IsRunningInContainer,
            ServerDefaultUrl);

        var defaultEndpoint = AiDefaults.ValidateAndResolveEndpoint(
            AiProviderKind.OpenRouter,
            ServerDefaultUrl,
            AiDefaults.IsRunningInContainer,
            ServerDefaultUrl);

        var hasCustomKey = !string.IsNullOrWhiteSpace(customKey);
        var usesServerDefaultEndpoint = view.Provider == AiProviderKind.OpenRouter && endpoint == defaultEndpoint;
        // Never send the server's own OpenRouter API key to a user-overridden host.
        var apiKey = view.Provider == AiProviderKind.OpenRouter
            ? (hasCustomKey ? customKey : (usesServerDefaultEndpoint ? ServerDefaultKey : null))
            : (hasCustomKey ? customKey : null);

        var isDefaultFree = usesServerDefaultEndpoint &&
                            !hasCustomKey &&
                            string.Equals(view.Model, AiDefaults.OpenRouterModel, StringComparison.OrdinalIgnoreCase);

        return new(view.Provider, endpoint, view.Model, view.Reasoning, apiKey, isDefaultFree);
    }

    string? UnprotectKey(string? protectedValue)
    {
        if (string.IsNullOrWhiteSpace(protectedValue)) return null;
        try
        {
            return protector.Unprotect(protectedValue);
        }
        catch (CryptographicException)
        {
            return null;
        }
    }

    sealed record StoredRecord(AiProviderKind Provider, string Endpoint, string Model, AiReasoningLevel Reasoning, string ProtectedKey);
    sealed record NormalizedRecord(AiProviderKind Provider, string Endpoint, string Model, AiReasoningLevel Reasoning, string ProtectedKey);
}
