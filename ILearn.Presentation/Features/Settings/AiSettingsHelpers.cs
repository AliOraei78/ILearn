using ILearn.Application.AiTutor;

namespace ILearn.Features.Settings;

/// <summary>UI metadata, placeholder text, and provider-switch transition rules for <see cref="AiSettingsPanel"/>.</summary>
static class AiSettingsHelpers
{
    public static readonly (AiProviderKind Kind, string Title, string Subtitle)[] Providers =
    [
        (AiProviderKind.OpenRouter, "OpenRouter (پیش‌فرض)", "مدل فعلی و کلید پیش‌فرض"),
        (AiProviderKind.CustomOpenAi, "API سازگار با OpenAI", "Endpoint، مدل و کلید دلخواه"),
        (AiProviderKind.Ollama, "Ollama (مدل محلی)", "مدل‌های سیستم با Reasoning")
    ];

    public static readonly (AiReasoningLevel Level, string Title)[] ReasoningOptions =
    [
        (AiReasoningLevel.Off, "خاموش"),
        (AiReasoningLevel.Low, "کم"),
        (AiReasoningLevel.Medium, "متوسط"),
        (AiReasoningLevel.High, "زیاد")
    ];

    public static string EndpointPlaceholder(AiProviderKind provider, string defaultOpenRouterEndpoint) => provider switch
    {
        AiProviderKind.Ollama => AiDefaults.OllamaEndpoint,
        AiProviderKind.CustomOpenAi => "https://api.openai.com/v1/chat/completions",
        _ => defaultOpenRouterEndpoint
    };

    public static string ModelPlaceholder(AiProviderKind provider, string defaultOpenRouterModel) => provider switch
    {
        AiProviderKind.OpenRouter => defaultOpenRouterModel,
        AiProviderKind.CustomOpenAi => "gpt-4o-mini",
        _ => "qwen2.5-coder:7b"
    };

    public static string ApiKeyPlaceholder(AiProviderKind provider, bool hasCustomKey, bool hasServerDefaultKey) =>
        hasCustomKey
            ? "برای جایگزینی کلید ذخیره شده، کلید جدید وارد کن"
            : provider == AiProviderKind.OpenRouter && hasServerDefaultKey
                ? "کلید پیش‌فرض سرور فعال است (اختیاری)"
                : "کلید API را وارد کن";

    public static string ApiKeyHelpText(AiProviderKind provider, bool hasCustomKey, bool hasServerDefaultKey) =>
        hasCustomKey
            ? "کلید اختصاصی ذخیره شده است؛ در هر تغییر، بدون وارد کردن دوباره هم حفظ می‌شود."
            : provider == AiProviderKind.OpenRouter && hasServerDefaultKey
                ? "در حال حاضر کلید پیش‌فرض سرور برای OpenRouter فعال است."
                : provider == AiProviderKind.OpenRouter
                    ? "کلید OpenRouter روی همین دستگاه ذخیره می‌شود و وارد فایل پشتیبان نمی‌شود."
                    : "در صورت نیاز سرویس‌دهنده به توکن احراز هویت، کلید API را وارد کن.";

    public static (string Endpoint, string Model, bool ShouldFetchOllamaModels) SwitchProviderDefaults(
        AiProviderKind target,
        string endpoint,
        string model,
        string defaultOpenRouterEndpoint,
        string defaultOpenRouterModel,
        string[] ollamaModels)
    {
        if (target == AiProviderKind.OpenRouter)
        {
            var nextEndpoint = string.IsNullOrWhiteSpace(endpoint) || IsOllamaUrl(endpoint)
                ? defaultOpenRouterEndpoint
                : endpoint;
            var nextModel = string.IsNullOrWhiteSpace(model) || ollamaModels.Contains(model, StringComparer.OrdinalIgnoreCase)
                ? defaultOpenRouterModel
                : model;
            return (nextEndpoint, nextModel, false);
        }

        if (target == AiProviderKind.CustomOpenAi)
        {
            var nextEndpoint = string.Equals(endpoint, defaultOpenRouterEndpoint, StringComparison.OrdinalIgnoreCase) || IsOllamaUrl(endpoint)
                ? ""
                : endpoint;
            var nextModel = string.Equals(model, defaultOpenRouterModel, StringComparison.OrdinalIgnoreCase)
                ? ""
                : model;
            return (nextEndpoint, nextModel, false);
        }

        var ollamaEndpoint = string.IsNullOrWhiteSpace(endpoint) || !IsOllamaUrl(endpoint)
            ? AiDefaults.OllamaEndpoint
            : endpoint;
        var ollamaModel = string.Equals(model, defaultOpenRouterModel, StringComparison.OrdinalIgnoreCase)
            ? ""
            : model;
        return (ollamaEndpoint, ollamaModel, true);
    }

    public static bool IsOllamaUrl(string? value) =>
        !string.IsNullOrWhiteSpace(value) &&
        (value.Contains("11434", StringComparison.Ordinal) ||
         value.Contains("ollama", StringComparison.OrdinalIgnoreCase) ||
         value.Contains("localhost", StringComparison.OrdinalIgnoreCase) ||
         value.Contains("127.0.0.1", StringComparison.OrdinalIgnoreCase));
}
