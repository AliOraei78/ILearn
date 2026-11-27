using System.Net;

namespace ILearn.Application.Reviewing;

public enum AiProviderKind
{
    OpenRouter,
    CustomOpenAi,
    Ollama
}

public enum AiReasoningLevel
{
    Off,
    Low,
    Medium,
    High
}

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

public interface IAiSettingsStore
{
    Task<AiSettingsView> Load(CancellationToken ct = default);
    Task<AiSettingsView> Save(AiSettingsUpdate update, CancellationToken ct = default);
    Task<AiSettingsView> Reset(CancellationToken ct = default);
    Task<AiConnectionTestResult> TestConnection(AiSettingsUpdate candidate, CancellationToken ct = default);
    Task<string[]> ListOllamaModels(string? endpoint, string? apiKey = null, CancellationToken ct = default);
}

public static class AiDefaults
{
    public const string OpenRouterEndpoint = "https://openrouter.ai/api/v1/chat/completions";
    public const string OpenRouterModel = "nvidia/nemotron-3.5-super-vl:free";
    public const string OllamaEndpoint = "http://localhost:11434";

    public static bool IsRunningInContainer =>
        string.Equals(Environment.GetEnvironmentVariable("DOTNET_RUNNING_IN_CONTAINER"), "true", StringComparison.OrdinalIgnoreCase);

    public static AiProviderKind ParseProvider(string? value) => value?.Trim().ToLowerInvariant() switch
    {
        "custom" or "customopenai" or "custom-openai" or "openai" => AiProviderKind.CustomOpenAi,
        "ollama" => AiProviderKind.Ollama,
        _ => AiProviderKind.OpenRouter
    };

    public static string FormatProvider(AiProviderKind provider) => provider switch
    {
        AiProviderKind.CustomOpenAi => "custom",
        AiProviderKind.Ollama => "ollama",
        _ => "openrouter"
    };

    public static AiReasoningLevel ParseReasoning(string? value) => value?.Trim().ToLowerInvariant() switch
    {
        "low" => AiReasoningLevel.Low,
        "medium" or "med" => AiReasoningLevel.Medium,
        "high" => AiReasoningLevel.High,
        _ => AiReasoningLevel.Off
    };

    public static string FormatReasoning(AiReasoningLevel level) => level switch
    {
        AiReasoningLevel.Low => "low",
        AiReasoningLevel.Medium => "medium",
        AiReasoningLevel.High => "high",
        _ => "off"
    };

    public static string? ReasoningEffort(AiReasoningLevel level) => level switch
    {
        AiReasoningLevel.Low => "low",
        AiReasoningLevel.Medium => "medium",
        AiReasoningLevel.High => "high",
        _ => null
    };

    public static bool IsLoopbackOrDockerHost(string host)
    {
        if (string.IsNullOrWhiteSpace(host)) return false;
        var clean = host.Trim('[', ']');
        if (clean.Equals("localhost", StringComparison.OrdinalIgnoreCase) ||
            clean.Equals("host.docker.internal", StringComparison.OrdinalIgnoreCase))
            return true;
        return IPAddress.TryParse(clean, out var ip) && IPAddress.IsLoopback(ip);
    }

    public static bool IsBlockedHost(string host)
    {
        if (string.IsNullOrWhiteSpace(host)) return true;
        var clean = host.Trim('[', ']');
        if (clean is "0.0.0.0" or "::" ||
            clean.Equals("metadata.google.internal", StringComparison.OrdinalIgnoreCase) ||
            clean.Equals("metadata", StringComparison.OrdinalIgnoreCase))
            return true;

        if (!IPAddress.TryParse(clean, out var ip)) return false;
        if (IPAddress.Any.Equals(ip) || IPAddress.IPv6Any.Equals(ip) || ip.IsIPv6LinkLocal)
            return true;

        var bytes = ip.GetAddressBytes();
        return bytes.Length == 4 && bytes[0] == 169 && bytes[1] == 254;
    }

    public static string NormalizeEndpointForDisplay(AiProviderKind provider, string? raw, string? serverDefaultOpenRouterUrl = null)
    {
        var trimmed = raw?.Trim() ?? "";
        if (provider == AiProviderKind.OpenRouter)
        {
            if (trimmed.Length == 0)
                return string.IsNullOrWhiteSpace(serverDefaultOpenRouterUrl) ? OpenRouterEndpoint : serverDefaultOpenRouterUrl.Trim();
            var uri = ParseHttpUri(trimmed);
            return ApplyOpenAiChatPath(uri).ToString();
        }
        if (provider == AiProviderKind.CustomOpenAi)
        {
            if (trimmed.Length == 0) return "";
            var uri = ParseHttpUri(trimmed);
            return ApplyOpenAiChatPath(uri).ToString();
        }
        if (trimmed.Length == 0) return OllamaEndpoint;
        return StripOllamaPath(ParseHttpUri(trimmed)).ToString().TrimEnd('/');
    }

    public static Uri ValidateAndResolveEndpoint(AiProviderKind provider, string? raw, bool runningInContainer = false, string? serverDefaultOpenRouterUrl = null)
    {
        var trimmed = raw?.Trim() ?? "";
        if (provider == AiProviderKind.OpenRouter && trimmed.Length == 0)
            trimmed = string.IsNullOrWhiteSpace(serverDefaultOpenRouterUrl) ? OpenRouterEndpoint : serverDefaultOpenRouterUrl.Trim();
        else if (provider == AiProviderKind.Ollama && trimmed.Length == 0)
            trimmed = OllamaEndpoint;

        if (trimmed.Length == 0)
            throw new ArgumentException("آدرس Endpoint سرویس هوش مصنوعی را وارد کن.");

        var parsed = ParseHttpUri(trimmed);
        if (parsed.UserInfo.Length != 0 || parsed.Fragment.Length != 0)
            throw new ArgumentException("آدرس Endpoint معتبر نیست.");
        if (IsBlockedHost(parsed.Host))
            throw new ArgumentException("این آدرس به دلایل امنیتی مجاز نیست.");
        if (parsed.Scheme == "http" && !IsLoopbackOrDockerHost(parsed.Host))
            throw new ArgumentException("برای آدرس‌های غیرمحلی فقط پروتکل امن https:// مجاز است.");

        var resolved = provider == AiProviderKind.Ollama
            ? new Uri(StripOllamaPath(parsed).ToString().TrimEnd('/') + "/api/chat", UriKind.Absolute)
            : ApplyOpenAiChatPath(parsed);

        if (provider == AiProviderKind.Ollama && runningInContainer && IsLoopbackLiteral(resolved.Host))
        {
            var builder = new UriBuilder(resolved) { Host = "host.docker.internal" };
            resolved = builder.Uri;
        }

        return resolved;
    }

    public static Uri OllamaTagsUri(Uri endpoint)
    {
        var path = endpoint.AbsolutePath;
        var basePath = path.EndsWith("/api/chat", StringComparison.OrdinalIgnoreCase)
            ? path[..^"/api/chat".Length]
            : path.TrimEnd('/');
        var builder = new UriBuilder(endpoint) { Path = basePath + "/api/tags", Query = "", Fragment = "" };
        return builder.Uri;
    }

    static bool IsLoopbackLiteral(string host)
    {
        var clean = host.Trim('[', ']');
        return clean.Equals("localhost", StringComparison.OrdinalIgnoreCase) || clean == "127.0.0.1" || clean == "::1";
    }

    static Uri ParseHttpUri(string raw)
    {
        if (!Uri.TryCreate(raw, UriKind.Absolute, out var uri) || uri.Scheme is not ("http" or "https"))
            throw new ArgumentException("آدرس Endpoint باید با https:// یا http:// شروع شود.");
        return uri;
    }

    static Uri ApplyOpenAiChatPath(Uri uri)
    {
        var path = uri.AbsolutePath;
        if (path is "" or "/")
            return new UriBuilder(uri) { Path = "/v1/chat/completions" }.Uri;
        if (path.EndsWith("/v1", StringComparison.OrdinalIgnoreCase))
            return new UriBuilder(uri) { Path = path + "/chat/completions" }.Uri;
        if (path.EndsWith("/v1/", StringComparison.OrdinalIgnoreCase))
            return new UriBuilder(uri) { Path = path + "chat/completions" }.Uri;
        return uri;
    }

    static Uri StripOllamaPath(Uri uri)
    {
        var path = uri.AbsolutePath.TrimEnd('/');
        foreach (var suffix in new[] { "/api/chat", "/api/tags", "/v1/chat/completions", "/v1" })
        {
            if (path.EndsWith(suffix, StringComparison.OrdinalIgnoreCase))
            {
                path = path[..^suffix.Length];
                break;
            }
        }
        return new UriBuilder(uri) { Path = string.IsNullOrEmpty(path) ? "/" : path, Query = "", Fragment = "" }.Uri;
    }
}
