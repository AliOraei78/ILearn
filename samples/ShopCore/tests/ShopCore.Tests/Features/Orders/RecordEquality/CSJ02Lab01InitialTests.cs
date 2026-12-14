using System.Collections.Generic;
using ShopCore.Api.Features.Orders.RecordEquality;
using Xunit;

namespace ShopCore.Tests.Features.Orders.RecordEquality;

public sealed class CSJ02Lab01InitialTests
{
    [Fact]
    public void RecordUsesReferenceEqualityForNestedList()
    {
        var a = new OrderBatch("B1", [101L, 102L]);
        var b = new OrderBatch("B1", [101L, 102L]);
        Assert.NotEqual(a, b);
        Assert.Equal(2, new HashSet<OrderBatch> { a, b }.Count);
    }
}
