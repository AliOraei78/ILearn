using System.Net.Http.Headers;
using System.Net.Http.Json;
using System.Text;
using System.Text.Json;
using System.Text.Json.Serialization;

namespace ILearn.Infrastructure.Reviewing;

internal sealed class OpenRouterClient(HttpClient http, IConfiguration config)
{
    const int MaxResponseBytes = 64 * 1024;
    static readonly JsonSerializerOptions PayloadOptions = new(JsonSerializerDefaults.Web)
    {
        DefaultIgnoreCondition = JsonIgnoreCondition.WhenWritingNull
    };

    public async Task<string> Complete(object messages, object? schema, CancellationToken ct)
    {
        var apiKey = config["OpenRouter:ApiKey"];
        if (string.IsNullOrWhiteSpace(apiKey))
            throw new InvalidOperationException("OpenRouter:ApiKey is required for model requests.");

        var url = ValidateEndpoint(config["OpenRouter:Url"] ?? "https://openrouter.ai/api/v1/chat/completions");
        using var request = new HttpRequestMessage(HttpMethod.Post, url);
        request.Headers.Authorization = new AuthenticationHeaderValue("Bearer", apiKey);
        request.Content = JsonContent.Create(new
        {
            // Keep the exact free model fixed; never route to an alternative or paid provider.
            model = "nvidia/nemotron-3.5-super-vl:free",
            stream = false,
            temperature = 0,
            max_tokens = 900,
            reasoning = new { enabled = false },
            provider = new { allow_fallbacks = false, require_parameters = true, max_price = new { prompt = 0, completion = 0, request = 0 } },
            response_format = schema is null ? null : new { type = "json_schema", json_schema = new { name = "answer_review", strict = true, schema } },
            messages
        }, options: PayloadOptions);

        using var response = await http.SendAsync(request, HttpCompletionOption.ResponseHeadersRead, ct);
        response.EnsureSuccessStatusCode();
        return await ReadBody(response, ct);
    }

    static Uri ValidateEndpoint(string raw)
    {
        var url = new Uri(raw);
        var validHost = url.Scheme == "https" && url.Host == "openrouter.ai" && url.IsDefaultPort
            || url.Scheme == "http" && url.IsLoopback;
        if (!validHost || url.UserInfo.Length != 0 || url.Query.Length != 0 || url.Fragment.Length != 0 ||
            url.AbsolutePath != "/api/v1/chat/completions")
            throw new InvalidOperationException("Only the fixed HTTPS OpenRouter endpoint or a loopback test fixture is allowed.");
        return url;
    }

    static async Task<string> ReadBody(HttpResponseMessage response, CancellationToken ct)
    {
        if (response.Content.Headers.ContentLength > MaxResponseBytes)
            throw new InvalidDataException("Model response is too large.");
        using var deadline = CancellationTokenSource.CreateLinkedTokenSource(ct);
        deadline.CancelAfter(TimeSpan.FromSeconds(90));
        await using var stream = await response.Content.ReadAsStreamAsync(deadline.Token);
        using var body = new MemoryStream();
        var buffer = new byte[8192];
        int count;
        while ((count = await stream.ReadAsync(buffer, deadline.Token)) != 0)
        {
            if (body.Length + count > MaxResponseBytes)
                throw new InvalidDataException("Model response is too large.");
            body.Write(buffer, 0, count);
        }
        return Encoding.UTF8.GetString(body.ToArray());
    }
}
