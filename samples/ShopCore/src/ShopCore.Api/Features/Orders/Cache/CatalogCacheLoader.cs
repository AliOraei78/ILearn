using Microsoft.Extensions.Caching.Hybrid;
using Microsoft.Extensions.DependencyInjection;

namespace ShopCore.Api.Features.Orders.Cache;

public sealed record CacheBox(bool Found, string? Payload);

public sealed class CatalogCacheLoader(HybridCache cache)
{
    public HybridCache Store => cache;

    public async ValueTask<CacheBox> GetOrCreateAsync(
        string key,
        Func<CancellationToken, ValueTask<string?>> dbFactory,
        TimeSpan negativeTtl,
        CancellationToken ct = default)
    {
        if (string.IsNullOrEmpty(key) || negativeTtl <= TimeSpan.Zero)
            return new CacheBox(false, null);

        string? raw = await dbFactory(ct);
        return raw is null ? new CacheBox(false, null) : new CacheBox(true, raw);
    }

    public static ServiceProvider BuildServiceProvider()
    {
        var sc = new ServiceCollection();
        sc.AddHybridCache(opt => opt.MaximumPayloadBytes = 65_536);
        sc.AddSingleton<CatalogCacheLoader>();
        return sc.BuildServiceProvider();
    }
}
