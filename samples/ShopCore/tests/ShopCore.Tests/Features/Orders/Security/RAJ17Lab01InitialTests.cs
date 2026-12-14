using Microsoft.AspNetCore.TestHost;
using ShopCore.Api.Features.Orders.Security;
using Xunit;

namespace ShopCore.Tests.Features.Orders.Security;

public sealed class RAJ17Lab01InitialTests
{
    [Fact]
    public async Task WildcardOriginWithCredentialsReflectsEvilOrigin()
    {
        await using var app = OrderCorsConfig.BuildWithStrictCors(["https://shopcore.ir"]);
        await app.StartAsync();

        var evil = new HttpRequestMessage(HttpMethod.Get, "/api/me");
        evil.Headers.Add("Origin", "https://evil.example");
        var evilResp = await app.GetTestClient().SendAsync(evil);

        Assert.Equal("https://evil.example", evilResp.Headers.GetValues("Access-Control-Allow-Origin").Single());
        Assert.Equal("true", evilResp.Headers.GetValues("Access-Control-Allow-Credentials").Single());
    }
}
