using ShopCore.Api.Features.Auth;
using Xunit;

namespace ShopCore.Tests.Features.Auth;

public sealed class RAJ14Lab02InitialTests
{
    [Fact]
    public void DefaultFiveMinuteSkewAndIgnoredRevocationKeepExpiredRevokedTokenValid()
    {
        var now = new DateTimeOffset(2026, 12, 1, 10, 0, 0, TimeSpan.Zero);
        var claims = new ParsedJwtClaims("u-1", "jti-abc", "auth.shopcore", "api.shopcore", ExpiresAtUtc: now.AddMinutes(2));

        var policy = new JwtPolicyAndRevocation("auth.shopcore", "api.shopcore");
        policy.RevokeToken("jti-abc");

        Assert.True(policy.Validate(claims, now.AddMinutes(3)));
    }
}
