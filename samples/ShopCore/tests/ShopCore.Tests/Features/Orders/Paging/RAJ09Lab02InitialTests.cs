using ShopCore.Api.Features.Orders.Paging;
using Xunit;

namespace ShopCore.Tests.Features.Orders.Paging;

public sealed class RAJ09Lab02InitialTests
{
    [Fact]
    public void OffsetPaginationDuplicatesRow9AfterNewTopInserts()
    {
        var tableDesc = new List<long> { 10, 9, 8, 7, 6 };
        var p1 = OpaqueCursorPager.GetKeysetPage(tableDesc, cursor: null, limit: 2);
        Assert.Equal([10L, 9L], p1.Items);

        tableDesc.Insert(0, 11);
        tableDesc.Insert(0, 12);

        var p2 = OpaqueCursorPager.GetKeysetPage(tableDesc, p1.NextCursor, limit: 2);
        Assert.Equal([10L, 9L], p2.Items);
    }
}
