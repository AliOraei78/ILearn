using System.Net.Http.Json;
using Microsoft.AspNetCore.TestHost;
using ShopCore.Api.Features.Orders.Cache;
using Xunit;

namespace ShopCore.Tests.Features.Orders.Cache;

public sealed class RAJ19Lab02InitialTests
{
    private sealed record ComputeDto(int ComputeCount);

    [Fact]
    public async Task UnEvictedOutputCacheServesStaleComputeCount1AfterInvalidatePost()
    {
        await using var app = TaggedOutputCacheEndpoints.BuildOutputCacheCatalogApp();
        await app.StartAsync();
        var client = app.GetTestClient();

        await client.GetFromJsonAsync<ComputeDto>("/api/oc/products");
        await client.PostAsync("/api/oc/products/invalidate", null);

        var afterInvalidate = await client.GetFromJsonAsync<ComputeDto>("/api/oc/products");
        Assert.Equal(1, afterInvalidate!.ComputeCount);
    }
}
