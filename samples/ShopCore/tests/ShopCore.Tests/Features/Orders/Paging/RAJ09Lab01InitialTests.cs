using System.Linq;
using ShopCore.Api.Features.Orders.Paging;
using Xunit;

namespace ShopCore.Tests.Features.Orders.Paging;

public sealed class RAJ09Lab01InitialTests
{
    [Fact]
    public void MissingWhitelistAndTieBreakerAcceptUnknownSortAndPreserveInputOrder()
    {
        Assert.NotNull(OrderCatalogSorter.SortOrNull([], "PasswordHash"));

        var t = new DateTimeOffset(2026, 12, 1, 10, 0, 0, TimeSpan.Zero);
        var sorted = OrderCatalogSorter.SortOrNull(
            [new(1, 50m, t), new(3, 50m, t), new(2, 50m, t)],
            "placed_at");
        Assert.Equal([1L, 3L, 2L], sorted!.Select(x => x.Id).ToArray());
    }
}
