using System.Text;

namespace ShopCore.Api.Features.Orders.Paging;

public sealed record CursorPage<T>(IReadOnlyList<T> Items, string? NextCursor, bool HasMore);

public static class OpaqueCursorPager
{
    public static CursorPage<long> GetKeysetPage(IReadOnlyList<long> descSortedIds, string? cursor, int limit)
    {
        int skip = cursor is null ? 0 : int.Parse(cursor);
        var items = descSortedIds.Skip(skip).Take(limit).ToList();
        bool hasMore = skip + items.Count < descSortedIds.Count;
        string? nextCursor = hasMore ? (skip + items.Count).ToString() : null;
        return new CursorPage<long>(items, nextCursor, hasMore);
    }
}
