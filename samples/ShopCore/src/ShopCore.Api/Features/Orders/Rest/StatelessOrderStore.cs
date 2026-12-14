namespace ShopCore.Api.Features.Orders.Rest;

public interface ISharedResourceStore
{
    void SaveOrderDraft(long orderId, decimal total);
    decimal? LoadOrderDraft(long orderId);
}

public sealed class SharedDbResourceStore : ISharedResourceStore
{
    private readonly System.Collections.Concurrent.ConcurrentDictionary<long, decimal> _db = new();
    public void SaveOrderDraft(long orderId, decimal total) => _db[orderId] = total;
    public decimal? LoadOrderDraft(long orderId) => _db.TryGetValue(orderId, out var v) ? v : null;
}

public sealed class StatelessOrderNode(ISharedResourceStore sharedDb)
{
    private readonly Dictionary<long, decimal> _nodeLocalCart = new();
    public string StoreName => sharedDb.GetType().Name;

    public void PutTotal(long orderId, decimal total) => _nodeLocalCart[orderId] = total;
    public decimal? ReadTotal(long orderId) => _nodeLocalCart.TryGetValue(orderId, out var v) ? v : null;
}
