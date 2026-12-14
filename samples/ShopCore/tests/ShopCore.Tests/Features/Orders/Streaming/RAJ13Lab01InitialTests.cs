using System.Collections.Concurrent;
using System.Net;
using Microsoft.AspNetCore.Builder;
using Microsoft.AspNetCore.TestHost;
using ShopCore.Api.Features.Orders.Streaming;
using Xunit;

namespace ShopCore.Tests.Features.Orders.Streaming;

public sealed class RAJ13Lab01InitialTests
{
    [Fact]
    public async Task SynchronousExportEndpointReturns200WithoutLocationHeader()
    {
        var jobs = new ConcurrentDictionary<string, string>();
        var builder = WebApplication.CreateBuilder();
        builder.WebHost.UseTestServer();
        await using var app = builder.Build();
        app.MapOrderExports(jobs);
        await app.StartAsync();

        var resp = await app.GetTestClient().PostAsync("/api/exports/orders", null);
        Assert.Equal(HttpStatusCode.OK, resp.StatusCode);
        Assert.Null(resp.Headers.Location);
    }
}
