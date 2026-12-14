using System.Text.Json;
using ShopCore.Api.Features.Orders.JsonCycle;
using Xunit;

namespace ShopCore.Tests.Features.Orders.JsonCycle;

public sealed class CSJ15Lab01InitialTests
{
    [Fact]
    public void BidirectionalEntityReferenceThrowsJsonCycleException()
    {
        var order = new CircularOrder { Id = 7 };
        order.Items.Add(new CircularItem { Id = 99, Order = order });

        Assert.Throws<JsonException>(() => OrderGraphSerializer.SerializeOrder(order));
    }
}
