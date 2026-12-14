using ShopCore.Api.Features.Orders.StructListCopy;
using Xunit;

namespace ShopCore.Tests.Features.Orders.StructListCopy;

public sealed class CSJ01Lab01InitialTests
{
    [Fact]
    public void MutatingCopiedStructFromListIndexerLeavesOriginalElementUnchanged()
    {
        Assert.Equal(10m, DiscountRuleUpdater.TryIncreaseFirst());
    }
}
