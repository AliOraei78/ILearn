using Microsoft.AspNetCore.Builder;
using Microsoft.AspNetCore.TestHost;
using ShopCore.Api.Features.Orders.Versioning;
using Xunit;

namespace ShopCore.Tests.Features.Orders.Versioning;

public sealed class RAJ12Lab01InitialTests
{
    [Fact]
    public async Task DeprecatedV1LacksExplicitDeprecationAndSunsetHeaders()
    {
        var builder = WebApplication.CreateBuilder();
        builder.WebHost.UseTestServer();
        builder.Services.AddOrderApiVersioning();
        await using var app = builder.Build();
        app.MapVersionedOrderGroups();
        await app.StartAsync();

        var v1 = await app.GetTestClient().GetAsync("/api/v1/orders/5");
        Assert.False(v1.Headers.Contains("Deprecation"));
        Assert.False(v1.Headers.Contains("Sunset"));
    }
}
