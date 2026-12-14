using System.Net;
using Microsoft.AspNetCore.TestHost;
using ShopCore.Api.Features.Orders.Observability;
using Xunit;

namespace ShopCore.Tests.Features.Orders.Observability;

public sealed class RAJ23Lab01InitialTests
{
    [Fact]
    public async Task UnfilteredLiveEndpointDropsTo503WhenDatabaseIsDown()
    {
        await using var app = SplitHealthEndpoints.BuildHealthSplitApp(() => false);
        await app.StartAsync();

        var live = await app.GetTestClient().GetAsync("/health/live");
        Assert.Equal(HttpStatusCode.ServiceUnavailable, live.StatusCode);
    }
}
