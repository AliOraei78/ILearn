using ShopCore.Api.Features.Orders.PriorityDispatch;
using Xunit;

namespace ShopCore.Tests.Features.Orders.PriorityDispatch;

public sealed class CSJ26Lab03InitialTests
{
    [Fact]
    public void FifoQueueIgnoresNumericPriorityAndReturnsArrivalOrder()
    {
        var topTwo = UrgentOrderDispatcher.DrainTopUrgent(
            [("ORD-Low", 5), ("ORD-Vip", 1), ("ORD-Med", 2)],
            2);

        Assert.Equal(["ORD-Low", "ORD-Vip"], topTwo);
    }
}
