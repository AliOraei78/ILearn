namespace ShopCore.Api.Features.Orders.Production;

public sealed class UserBatchDataLoader(Func<IReadOnlyCollection<int>, IDictionary<int, string>> batchFetcher)
{
    public int BatchRoundTrips { get; private set; }

    public IReadOnlyDictionary<int, string> LoadMany(IEnumerable<int> userIds)
    {
        var map = new Dictionary<int, string>();
        foreach (int id in userIds)
        {
            BatchRoundTrips++;
            foreach (var kv in batchFetcher([id]))
                map[kv.Key] = kv.Value;
        }
        return map;
    }
}
