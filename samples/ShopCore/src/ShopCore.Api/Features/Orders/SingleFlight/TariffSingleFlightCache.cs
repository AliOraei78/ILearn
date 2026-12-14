using System;
using System.Collections.Concurrent;
using System.Threading;
using System.Threading.Tasks;

namespace ShopCore.Api.Features.Orders.SingleFlight;

public sealed class TariffSingleFlightCache
{
    private readonly ConcurrentDictionary<string, string> _cache = new();

    public async Task<string> GetOrLoadAsync(string key, Func<Task<string>> factory)
    {
        if (_cache.TryGetValue(key, out string? existing))
            return existing;

        string computed = await factory();
        return _cache.GetOrAdd(key, computed);
    }
}
