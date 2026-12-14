using System.Security.Cryptography;
using System.Text;
using Microsoft.AspNetCore.Http;

namespace ShopCore.Api.Features.Auth;

public static class PkceAndSecureCookie
{
    public static string ComputeS256Challenge(string codeVerifier)
    {
        byte[] hash = SHA256.HashData(Encoding.ASCII.GetBytes(codeVerifier));
        return Convert.ToBase64String(hash).TrimEnd('=').Replace('+', '-').Replace('/', '_');
    }

    public static bool VerifyPkce(string codeVerifier, string expectedChallenge)
        => ComputeS256Challenge(codeVerifier) == expectedChallenge;

    public static CookieOptions BuildStrictRefreshCookieOptions(TimeSpan lifetime) => new()
    {
        HttpOnly = false,
        Secure = false,
        SameSite = SameSiteMode.Lax,
        MaxAge = lifetime
    };
}
