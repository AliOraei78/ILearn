using System.Net;
using System.Net.Http.Headers;
using System.Net.Http.Json;
using System.Text;
using System.Text.Json;
using System.Text.Json.Serialization;

namespace ILearn.Infrastructure.Reviewing;

public sealed class AiModelClient(HttpClient http)
{
    const int DefaultMaxResponseBytes = 64 * 1024;
    const int OllamaMaxResponseBytes = 512 * 1024;
    static readonly TimeSpan RequestDeadline = TimeSpan.FromSeconds(180);

    static readonly JsonSerializerOptions PayloadOptions = new(JsonSerializerDefaults.Web)
    {
        DefaultIgnoreCondition = JsonIgnoreCondition.WhenWritingNull
    };

    public static ResolvedAiProfile ProfileFromConfig(IConfiguration config)
    {
        var raw = config["OpenRouter:Url"] ?? AiDefaults.OpenRouterEndpoint;
        var url = new Uri(raw);
        var validHost = url.Scheme == "https" && url.Host == "openrouter.ai" && url.IsDefaultPort
            || url.Scheme == "http" && url.IsLoopback;
        if (!validHost || url.UserInfo.Length != 0 || url.Query.Length != 0 || url.Fragment.Length != 0 ||
            url.AbsolutePath != "/api/v1/chat/completions")
            throw new InvalidOperationException("Only the fixed HTTPS OpenRouter endpoint or a loopback test fixture is allowed.");
        return new(
            AiProviderKind.OpenRouter,
            url,
            AiDefaults.OpenRouterModel,
            AiReasoningLevel.Off,
            config["OpenRouter:ApiKey"],
            IsDefaultFreeOpenRouter: true);
    }

    public async Task<string> Complete(ResolvedAiProfile profile, object messages, object? schema, CancellationToken ct)
    {
        Uri validatedEndpoint;
        if (profile.IsDefaultFreeOpenRouter)
        {
            var url = profile.Endpoint;
            var validHost = url.Scheme == "https" && url.Host == "openrouter.ai" && url.IsDefaultPort
                || url.Scheme == "http" && url.IsLoopback;
            if (!validHost || url.UserInfo.Length != 0 || url.Query.Length != 0 || url.Fragment.Length != 0 ||
                url.AbsolutePath != "/api/v1/chat/completions")
                throw new InvalidOperationException("Only the fixed HTTPS OpenRouter endpoint or a loopback test fixture is allowed.");
            validatedEndpoint = url;
        }
        else
        {
            validatedEndpoint = AiDefaults.ValidateAndResolveEndpoint(
                profile.Provider,
                profile.Endpoint.ToString(),
                AiDefaults.IsRunningInContainer);
        }
        var normalized = profile with { Endpoint = validatedEndpoint, Model = profile.Model.Trim() };

        if (normalized.Provider == AiProviderKind.OpenRouter && string.IsNullOrWhiteSpace(normalized.ApiKey))
            throw new InvalidOperationException("کلید API برای OpenRouter تنظیم نشده است.");
        if (string.IsNullOrWhiteSpace(normalized.Model))
            throw new ArgumentException("نام مدل هوش مصنوعی را مشخص کن.");

        return normalized.Provider switch
        {
            AiProviderKind.Ollama => await CompleteOllama(normalized, messages, schema, ct),
            AiProviderKind.CustomOpenAi => await CompleteCustomOpenAi(normalized, messages, schema, ct),
            _ => await CompleteOpenRouter(normalized, messages, schema, ct)
        };
    }

    public static async Task<string[]> ListOllamaModels(HttpClient http, Uri ollamaEndpoint, string? apiKey, CancellationToken ct)
    {
        var resolvedChat = AiDefaults.ValidateAndResolveEndpoint(
            AiProviderKind.Ollama,
            ollamaEndpoint.ToString(),
            AiDefaults.IsRunningInContainer);
        var tagsUri = AiDefaults.OllamaTagsUri(resolvedChat);

        using var request = new HttpRequestMessage(HttpMethod.Get, tagsUri);
        if (!string.IsNullOrWhiteSpace(apiKey))
            request.Headers.Authorization = new AuthenticationHeaderValue("Bearer", apiKey.Trim());

        using var response = await http.SendAsync(request, HttpCompletionOption.ResponseHeadersRead, ct);
        response.EnsureSuccessStatusCode();
        var raw = await ReadBody(response, OllamaMaxResponseBytes, ct);
        using var doc = JsonDocument.Parse(raw);
        if (!doc.RootElement.TryGetProperty("models", out var models) || models.ValueKind != JsonValueKind.Array)
            return [];

        var names = new SortedSet<string>(StringComparer.OrdinalIgnoreCase);
        foreach (var item in models.EnumerateArray())
        {
            if (item.TryGetProperty("name", out var nameProp) && nameProp.GetString() is { Length: > 0 } name)
                names.Add(name.Trim());
        }
        return [.. names];
    }

    public async Task<AiConnectionTestResult> TestConnection(ResolvedAiProfile profile, CancellationToken ct)
    {
        try
        {
            if (profile.Provider == AiProviderKind.Ollama)
            {
                var models = await ListOllamaModels(http, profile.Endpoint, profile.ApiKey, ct);
                if (models.Length == 0)
                    return new(false, "اتصال به Ollama برقرار شد، اما هنوز هیچ مدلی روی سیستم نصب نشده است (با دستور ollama pull یک مدل نصب کن).", models);

                if (string.IsNullOrWhiteSpace(profile.Model))
                    return new(true, $"اتصال به Ollama برقرار شد؛ {models.Length} مدل برای انتخاب آماده است.", models);

                if (!models.Contains(profile.Model.Trim(), StringComparer.OrdinalIgnoreCase))
                    return new(false, $"اتصال به Ollama برقرار شد، اما مدل «{profile.Model}» در فهرست مدل‌های نصب‌شده نیست.", models);

                var ping = await Complete(profile, new[] { new { role = "user", content = "فقط بنویس: آماده" } }, null, ct);
                var reply = Reviewer.ExtractReplyText(ping);
                return string.IsNullOrWhiteSpace(reply)
                    ? new(false, "Ollama پاسخ خالی برگرداند.", models)
                    : new(true, $"اتصال به Ollama با مدل «{profile.Model}» با موفقیت انجام شد.", models);
            }

            if (string.IsNullOrWhiteSpace(profile.Model))
                return new(false, "نام مدل را وارد کن.", []);

            var raw = await Complete(profile, new[] { new { role = "user", content = "فقط بنویس: آماده" } }, null, ct);
            var text = Reviewer.ExtractReplyText(raw);
            return string.IsNullOrWhiteSpace(text)
                ? new(false, "مدل پاسخ خالی برگرداند.", [])
                : new(true, $"اتصال به مدل «{profile.Model}» با موفقیت برقرار شد.", []);
        }
        catch (HttpRequestException ex) when (ex.StatusCode is HttpStatusCode.Unauthorized or HttpStatusCode.Forbidden)
        {
            return new(false, "احراز هویت ناموفق بود (۴۰۱/۴۰۳)؛ کلید API یا دسترسی مدل را بررسی کن.", []);
        }
        catch (HttpRequestException ex) when (ex.StatusCode == HttpStatusCode.NotFound)
        {
            return new(false, "Endpoint یا نام مدل پیدا نشد (۴۰۴)؛ آدرس و نام دقیق مدل را بررسی کن.", []);
        }
        catch (HttpRequestException ex) when (ex.StatusCode == HttpStatusCode.PaymentRequired)
        {
            return new(false, "اعتبار حساب برای این مدل کافی نیست یا مدل پولی است (۴۰۲).", []);
        }
        catch (HttpRequestException ex)
        {
            var code = ex.StatusCode is { } s ? $" (کد {(int)s})" : "";
            return new(false, $"ارتباط با سرویس هوش مصنوعی برقرار نشد{code}. آدرس Endpoint و در دسترس بودن سرویس را بررسی کن.", []);
        }
        catch (TaskCanceledException)
        {
            return new(false, "مهلت انتظار پاسخ تمام شد. اگر از مدل محلی سنگین یا Reasoning بالا استفاده می‌کنی، لحظاتی بعد دوباره امتحان کن.", []);
        }
        catch (Exception ex) when (ex is ArgumentException or InvalidOperationException or InvalidDataException or JsonException)
        {
            return new(false, ex.Message, []);
        }
    }

    async Task<string> CompleteOpenRouter(ResolvedAiProfile profile, object messages, object? schema, CancellationToken ct)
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
            max_tokens = MaxTokens(profile.Reasoning),
            reasoning = reasoningObj,
            provider = providerOptions,
            response_format = schema is null ? null : new { type = "json_schema", json_schema = new { name = "answer_review", strict = true, schema } },
            messages
        };
        return await SendJsonPost(profile.Endpoint, profile.ApiKey, payload, DefaultMaxResponseBytes, ct);
    }

    async Task<string> CompleteCustomOpenAi(ResolvedAiProfile profile, object messages, object? schema, CancellationToken ct)
    {
        object BuildPayload(bool includeSchema) => new
        {
            model = profile.Model,
            stream = false,
            temperature = 0,
            max_tokens = MaxTokens(profile.Reasoning),
            reasoning_effort = AiDefaults.ReasoningEffort(profile.Reasoning),
            response_format = includeSchema && schema is not null
                ? new { type = "json_schema", json_schema = new { name = "answer_review", strict = true, schema } }
                : null,
            messages
        };

        try
        {
            return await SendJsonPost(profile.Endpoint, profile.ApiKey, BuildPayload(schema is not null), DefaultMaxResponseBytes, ct);
        }
        catch (HttpRequestException ex) when (schema is not null && ex.StatusCode is HttpStatusCode.BadRequest or (HttpStatusCode)422)
        {
            return await SendJsonPost(profile.Endpoint, profile.ApiKey, BuildPayload(false), DefaultMaxResponseBytes, ct);
        }
    }

    async Task<string> CompleteOllama(ResolvedAiProfile profile, object messages, object? schema, CancellationToken ct)
    {
        object? ThinkValue() => profile.Reasoning switch
        {
            AiReasoningLevel.Low => "low",
            AiReasoningLevel.Medium => "medium",
            AiReasoningLevel.High => "high",
            _ => false
        };

        object BuildPayload(object? thinkValue) => new
        {
            model = profile.Model,
            stream = false,
            think = thinkValue,
            format = schema,
            options = new
            {
                temperature = 0,
                num_predict = MaxTokens(profile.Reasoning)
            },
            messages
        };

        try
        {
            return await SendJsonPost(profile.Endpoint, profile.ApiKey, BuildPayload(ThinkValue()), OllamaMaxResponseBytes, ct);
        }
        catch (HttpRequestException ex) when (ex.StatusCode == HttpStatusCode.BadRequest)
        {
            if (profile.Reasoning != AiReasoningLevel.Off)
            {
                try
                {
                    return await SendJsonPost(profile.Endpoint, profile.ApiKey, BuildPayload(true), OllamaMaxResponseBytes, ct);
                }
                catch (HttpRequestException inner) when (inner.StatusCode == HttpStatusCode.BadRequest)
                {
                    return await SendJsonPost(profile.Endpoint, profile.ApiKey, BuildPayload(null), OllamaMaxResponseBytes, ct);
                }
            }
            return await SendJsonPost(profile.Endpoint, profile.ApiKey, BuildPayload(null), OllamaMaxResponseBytes, ct);
        }
    }

    async Task<string> SendJsonPost(Uri endpoint, string? apiKey, object payload, int maxBytes, CancellationToken ct)
    {
        using var request = new HttpRequestMessage(HttpMethod.Post, endpoint);
        if (!string.IsNullOrWhiteSpace(apiKey))
            request.Headers.Authorization = new AuthenticationHeaderValue("Bearer", apiKey.Trim());
        request.Content = JsonContent.Create(payload, options: PayloadOptions);

        using var response = await http.SendAsync(request, HttpCompletionOption.ResponseHeadersRead, ct);
        response.EnsureSuccessStatusCode();
        return await ReadBody(response, maxBytes, ct);
    }

    static int MaxTokens(AiReasoningLevel level) => level == AiReasoningLevel.Off ? 900 : 2400;

    static async Task<string> ReadBody(HttpResponseMessage response, int maxBytes, CancellationToken ct)
    {
        if (response.Content.Headers.ContentLength > maxBytes)
            throw new InvalidDataException("Model response is too large.");
        using var deadline = CancellationTokenSource.CreateLinkedTokenSource(ct);
        deadline.CancelAfter(RequestDeadline);
        await using var stream = await response.Content.ReadAsStreamAsync(deadline.Token);
        using var body = new MemoryStream();
        var buffer = new byte[8192];
        int count;
        while ((count = await stream.ReadAsync(buffer, deadline.Token)) != 0)
        {
            if (body.Length + count > maxBytes)
                throw new InvalidDataException("Model response is too large.");
            body.Write(buffer, 0, count);
        }
        return Encoding.UTF8.GetString(body.ToArray());
    }
}
