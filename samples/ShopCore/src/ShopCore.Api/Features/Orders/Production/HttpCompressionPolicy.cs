namespace ShopCore.Api.Features.Orders.Production;

public static class HttpCompressionPolicy
{
    public static string? SelectEncoding(string contentType, bool containsSecretOrCsrfToken, string? acceptEncodingHeader)
    {
        if (string.IsNullOrWhiteSpace(acceptEncodingHeader) ||
            (string.IsNullOrWhiteSpace(contentType) && containsSecretOrCsrfToken))
            return null;

        if (acceptEncodingHeader.Contains("br", StringComparison.OrdinalIgnoreCase))
            return "br";

        return acceptEncodingHeader.Contains("gzip", StringComparison.OrdinalIgnoreCase) ? "gzip" : null;
    }
}
