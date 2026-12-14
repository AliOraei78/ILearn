namespace ShopCore.Api.Features.Orders.Paging;

public sealed record OrderSortRow(long Id, decimal Amount, DateTimeOffset PlacedAt);

public static class OrderCatalogSorter
{
    public static IReadOnlyList<OrderSortRow>? SortOrNull(
        IEnumerable<OrderSortRow> rows,
        string? sortKey)
    {
        return (sortKey ?? "id").ToLowerInvariant() switch
        {
            "amount" => rows.OrderByDescending(r => r.Amount).ToList(),
            "placed_at" => rows.OrderByDescending(r => r.PlacedAt).ToList(),
            _ => rows.OrderBy(r => r.Id).ToList()
        };
    }
}
