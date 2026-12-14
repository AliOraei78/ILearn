using System.Net;
using System.Net.Http.Json;
using Microsoft.AspNetCore.Builder;
using Microsoft.AspNetCore.TestHost;
using ShopCore.Api.Features.Orders.Dto;
using Xunit;

namespace ShopCore.Tests.Features.Orders.Dto;

public sealed class RAJ04Lab02InitialTests
{
    [Fact]
    public async Task MinimalApiWithoutEndpointFilterAllowsInvalidRangeAndLengthWith200()
    {
        var builder = WebApplication.CreateBuilder();
        builder.WebHost.UseTestServer();
        await using var app = builder.Build();
        app.MapValidated();
        await app.StartAsync();

        var client = app.GetTestClient();
        var resp = await client.PostAsJsonAsync("/api/val/checked", new OrderLineInput("A", -5));
        Assert.Equal(HttpStatusCode.OK, resp.StatusCode);
    }
}
