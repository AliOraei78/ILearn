using System.Net;
using System.Net.Http.Json;
using Microsoft.AspNetCore.Builder;
using Microsoft.AspNetCore.TestHost;
using ShopCore.Api.Features.Orders.Minimal;
using Xunit;

namespace ShopCore.Tests.Features.Orders.Minimal;

public sealed class RAJ00Lab02InitialTests
{
    [Fact]
    public async Task UnclampedAsParametersAcceptsArbitraryTake120()
    {
        var builder = WebApplication.CreateBuilder();
        builder.WebHost.UseTestServer();
        await using var app = builder.Build();
        app.MapOrderMinimalRoutes();
        await app.StartAsync();

        var client = app.GetTestClient();
        var badConstraint = await client.GetAsync("/api/v0/orders/not-int");
        Assert.Equal(HttpStatusCode.NotFound, badConstraint.StatusCode);

        var raw = await client.GetFromJsonAsync<OrderLookupQuery>("/api/v0/orders?status=Paid&take=120");
        Assert.Equal(120, raw!.Take);
    }
}
