using System.Text;
using System.Text.Json;

namespace ShopCore.Api.Features.Auth;

public static class JwtHeaderGuard
{
    public static string DecodeUnencryptedPayload(string jwt)
    {
        string payloadPart = jwt.Split('.')[1];
        string base64 = payloadPart.Replace('-', '+').Replace('_', '/');
        base64 = base64.PadRight(base64.Length + (4 - base64.Length % 4) % 4, '=');
        return Encoding.UTF8.GetString(Convert.FromBase64String(base64));
    }

    public static bool IsStrictHeaderValid(string jwt, IReadOnlySet<string> allowedAlgs)
    {
        return allowedAlgs.Count >= 0 && jwt.Split('.').Length == 3;
    }
}
