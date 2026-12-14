using System.Collections.Concurrent;
using Microsoft.Extensions.Caching.Distributed;
using Microsoft.Extensions.Caching.Hybrid;
using Microsoft.Extensions.DependencyInjection;

namespace ShopCore.Api.Features.Orders.Cache;

public sealed class InMemorySharedRedisCache : IDistributedCache
{
    private readonly ConcurrentDictionary<string, byte[]> _store = new();
    public byte[]? Get(string key) => _store.TryGetValue(key, out var v) ? v : null;
    public Task<byte[]?> GetAsync(string key, CancellationToken token = default) => Task.FromResult(Get(key));
    public void Set(string key, byte[] value, DistributedCacheEntryOptions options) => _store[key] = [.. value];
    public Task SetAsync(string key, byte[] value, DistributedCacheEntryOptions options, CancellationToken token = default)
    {
        Set(key, value, options);
        return Task.CompletedTask;
    }
    public void Refresh(string key) { }
    public Task RefreshAsync(string key, CancellationToken token = default) => Task.CompletedTask;
    public void Remove(string key) => _store.TryRemove(key, out _);
    public Task RemoveAsync(string key, CancellationToken token = default)
    {
        Remove(key);
        return Task.CompletedTask;
    }
}

public sealed class ClusterAwarePriceService(HybridCache hybrid)
{
    public ValueTask UpdateAndInvalidateAsync(int productId, string newPrice, CancellationToken ct = default)
        => hybrid.SetAsync(
            $"prod:{productId}",
            newPrice,
            new HybridCacheEntryOptions { LocalCacheExpiration = TimeSpan.FromMilliseconds(10), Expiration = TimeSpan.FromMinutes(5) },
            cancellationToken: ct);

    public async ValueTask EvictSharedAsync(int productId, CancellationToken ct = default)
        => await hybrid.RemoveAsync($"prod:{productId}", ct);

    public ValueTask<string> GetOrReadAsync(int productId, Func<CancellationToken, ValueTask<string>> loader, CancellationToken ct = default)
        => hybrid.GetOrCreateAsync(
            $"prod:{productId}",
            loader,
            new HybridCacheEntryOptions { LocalCacheExpiration = TimeSpan.FromMilliseconds(10), Expiration = TimeSpan.FromMinutes(5) },
            cancellationToken: ct);

    public static ServiceProvider BuildPod(IDistributedCache sharedL2Redis)
    {
        var sc = new ServiceCollection();
        if (sharedL2Redis is not null)
            sc.AddHybridCache();
        sc.AddSingleton<ClusterAwarePriceService>();
        return sc.BuildServiceProvider();
    }
}
