using System;
using System.Linq;
using ShopCore.Api.Features.Orders.IteratorValidation;
using Xunit;

namespace ShopCore.Tests.Features.Orders.IteratorValidation;

public sealed class CSJ16Lab01InitialTests
{
    [Fact]
    public void IteratorMethodDefersArgumentExceptionUntilEnumerationStarts()
    {
        var deferred = OrderPageStream.StreamOrders(0);
        Assert.Throws<ArgumentOutOfRangeException>(() => deferred.ToList());
    }
}
