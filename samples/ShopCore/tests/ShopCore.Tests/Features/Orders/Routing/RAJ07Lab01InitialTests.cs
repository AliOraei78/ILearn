using System.Net;
using Microsoft.AspNetCore.Builder;
using Microsoft.AspNetCore.TestHost;
using ShopCore.Api.Features.Orders.Routing;
using Xunit;

namespace ShopCore.Tests.Features.Orders.Routing;

public sealed class RAJ07Lab01InitialTests
{
    [Fact]
    public async Task RouteConstraintSilentlyTurnsMalformedGuidInto404()
    {
        var builder = WebApplication.CreateBuilder();
        builder.WebHost.UseTestServer();
        await using var app = builder.Build();
        app.MapExplicitGuidOrderRoute(Guid.NewGuid());
        await app.StartAsync();

        var resp = await app.GetTestClient().GetAsync("/api/r7/orders/bad-id");
        Assert.Equal(HttpStatusCode.NotFound, resp.StatusCode);
    }
}
