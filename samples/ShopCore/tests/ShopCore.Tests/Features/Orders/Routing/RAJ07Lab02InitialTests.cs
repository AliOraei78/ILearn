using System.Net.Http.Json;
using Microsoft.AspNetCore.Builder;
using Microsoft.AspNetCore.Http;
using Microsoft.AspNetCore.TestHost;
using ShopCore.Api.Features.Orders.Routing;
using Xunit;

namespace ShopCore.Tests.Features.Orders.Routing;

public sealed class RAJ07Lab02InitialTests
{
    [Fact]
    public async Task HardcodedGetArgument0CrashesWhenCancellationTokenIsFirstParameter()
    {
        var builder = WebApplication.CreateBuilder();
        builder.WebHost.UseTestServer();
        await using var app = builder.Build();

        app.MapPost("/api/flt/safe", (CancellationToken ct, OrderCommand cmd) => TypedResults.Ok(cmd))
            .AddEndpointFilter<OrderValidationFilter>();
        await app.StartAsync();

        var client = app.GetTestClient();
        await Assert.ThrowsAsync<InvalidCastException>(
            () => client.PostAsJsonAsync("/api/flt/safe", new OrderCommand("ORD-1")));
    }
}
