using System.Collections.Generic;
using ShopCore.Api.Features.Orders.CollectionContract;
using Xunit;

namespace ShopCore.Tests.Features.Orders.CollectionContract;

public sealed class CSJ16Lab02InitialTests
{
    [Fact]
    public void CallingAnyThenCountReEnumeratesDeferredSourceTwice()
    {
        int executions = 0;
        IEnumerable<int> YieldOrders()
        {
            executions++;
            yield return 10;
            yield return 20;
        }

        var res = OrderStreamEvaluator.Inspect(YieldOrders());
        Assert.True(res.Any);
        Assert.Equal(2, res.Count);
        Assert.Equal(2, executions);
    }
}
