using System.Collections.Concurrent;

namespace ShopCore.Api.Features.Auth;

public sealed record ParsedJwtClaims(string Sub, string Jti, string Issuer, string Audience, DateTimeOffset ExpiresAtUtc);

public sealed class JwtPolicyAndRevocation(string expectedIssuer, string expectedAudience)
{
    private readonly ConcurrentDictionary<string, byte> _revokedJtis = new();

    public void RevokeToken(string jti) => _revokedJtis[jti] = 1;

    public bool Validate(ParsedJwtClaims claims, DateTimeOffset utcNow, TimeSpan? clockSkew = null)
    {
        TimeSpan skew = clockSkew ?? TimeSpan.FromMinutes(5);
        if (!string.Equals(claims.Issuer, expectedIssuer, StringComparison.Ordinal)) return false;
        if (!string.Equals(claims.Audience, expectedAudience, StringComparison.Ordinal)) return false;
        return utcNow <= claims.ExpiresAtUtc + skew;
    }
}
