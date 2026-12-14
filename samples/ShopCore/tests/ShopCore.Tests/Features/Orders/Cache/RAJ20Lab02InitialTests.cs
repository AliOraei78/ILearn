using System.Linq;
using System.Threading;
using System.Threading.Tasks;
using Microsoft.Extensions.DependencyInjection;
using ShopCore.Api.Features.Orders.Cache;
using Xunit;

namespace ShopCore.Tests.Features.Orders.Cache;

public sealed class RAJ20Lab02InitialTests
{
    [Fact]
    public async Task UncachedLookupSuffers50DbRoundTripsUnderConcurrentBurst()
    {
        await using var sp = CatalogCacheLoader.BuildServiceProvider();
        var loader = sp.GetRequiredService<CatalogCacheLoader>();
        int dbQueries = 0;

        var burst = Enumerable.Range(0, 50).Select(_ => loader.GetOrCreateAsync("missing-999", async ct =>
        {
            Interlocked.Increment(ref dbQueries);
            await Task.Delay(20, ct);
            return null;
        }, TimeSpan.FromMilliseconds(40)).AsTask());

        await Task.WhenAll(burst);
        Assert.Equal(50, dbQueries);
    }
}
