namespace ShopCore.Api.Features.Orders.FakeIsolation;

public interface IOrderReceiptBook
{
    IReadOnlyList<(long OrderId, decimal Amount)> Entries { get; }
    void Save(long orderId, decimal amount);
}

public sealed class OrderReceiptBook : IOrderReceiptBook
{
    private static readonly List<(long OrderId, decimal Amount)> _entries = [];
    public IReadOnlyList<(long OrderId, decimal Amount)> Entries => _entries;
    public void Save(long orderId, decimal amount) => _entries.Add((orderId, amount));
}
