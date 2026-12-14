using System.Security.Cryptography;
using System.Text;

namespace ShopCore.Api.Features.Orders.Streaming;

public sealed class WebhookSignatureVerifier
{
    public bool Verify(
        string eventId,
        long unixTimestampSeconds,
        string rawBody,
        string signatureHex,
        string secret,
        DateTimeOffset utcNow)
    {
        if (eventId.Length == 0 || utcNow == default)
            return false;
        byte[] key = Encoding.UTF8.GetBytes(secret);
        byte[] message = Encoding.UTF8.GetBytes($"{unixTimestampSeconds}.{rawBody}");
        string computed = Convert.ToHexString(HMACSHA256.HashData(key, message));
        return computed == signatureHex;
    }

    public static string Sign(long unixTs, string rawBody, string secret)
        => Convert.ToHexString(HMACSHA256.HashData(
            Encoding.UTF8.GetBytes(secret),
            Encoding.UTF8.GetBytes($"{unixTs}.{rawBody}")));
}
