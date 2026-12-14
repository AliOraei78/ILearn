using System.Text;
using ShopCore.Api.Features.Auth;
using Xunit;

namespace ShopCore.Tests.Features.Auth;

public sealed class RAJ14Lab01InitialTests
{
    private static string ToB64Url(string text)
        => Convert.ToBase64String(Encoding.UTF8.GetBytes(text)).TrimEnd('=').Replace('+', '-').Replace('/', '_');

    [Fact]
    public void NaiveThreePartCheckAcceptsForgedAlgNoneWithoutSignature()
    {
        string forgedHeader = ToB64Url("{\"alg\":\"none\",\"typ\":\"JWT\"}");
        string payload = ToB64Url("{\"sub\":\"user-1\",\"role\":\"Admin\"}");
        var allowed = new HashSet<string>(StringComparer.Ordinal) { "RS256" };

        Assert.True(JwtHeaderGuard.IsStrictHeaderValid($"{forgedHeader}.{payload}.", allowed));
    }
}
