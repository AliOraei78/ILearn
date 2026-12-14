using System.Net;
using Microsoft.AspNetCore.Builder;
using Microsoft.AspNetCore.TestHost;
using ShopCore.Api.Features.Orders.Security;
using Xunit;

namespace ShopCore.Tests.Features.Orders.Security;

public sealed class RAJ17Lab02InitialTests
{
    [Fact]
    public async Task CookieEndpointWithoutCsrfGuardAcceptsCrossSitePostWith200()
    {
        var builder = WebApplication.CreateBuilder();
        builder.WebHost.UseTestServer();
        await using var app = builder.Build();
        app.MapCsrfProtectedEndpoint("https://shopcore.ir");
        await app.StartAsync();

        var evilPost = new HttpRequestMessage(HttpMethod.Post, "/api/csrf/transfer");
        evilPost.Headers.Add("Origin", "https://evil.example");
        evilPost.Headers.Add("Cookie", "session=s1; XSRF-TOKEN=abc");

        Assert.Equal(HttpStatusCode.OK, (await app.GetTestClient().SendAsync(evilPost)).StatusCode);
    }
}
