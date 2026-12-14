using ShopCore.Api.Features.Orders.Rest;
using Xunit;

namespace ShopCore.Tests.Features.Orders.Rest;

public sealed class RAJ01Lab01InitialTests
{
    [Fact]
    public void NodeLocalCartFailsWhenSecondLoadBalancedNodeHandlesRead()
    {
        var sharedDb = new SharedDbResourceStore();
        var node1 = new StatelessOrderNode(sharedDb);
        var node2 = new StatelessOrderNode(sharedDb);

        node1.PutTotal(42, 300m);

        Assert.Null(node2.ReadTotal(42));
    }
}
