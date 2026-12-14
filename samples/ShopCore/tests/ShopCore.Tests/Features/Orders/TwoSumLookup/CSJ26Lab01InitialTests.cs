using ShopCore.Api.Features.Orders.TwoSumLookup;
using Xunit;

namespace ShopCore.Tests.Features.Orders.TwoSumLookup;

public sealed class CSJ26Lab01InitialTests
{
    [Fact]
    public void PrePopulatedDictionaryPairsElementWithItselfOnHalfTarget()
    {
        bool found = OrderPairFinder.TryFindTwoSum([3, 7], 6, out int a, out int b);
        Assert.True(found);
        Assert.Equal((0, 0), (a, b));
    }
}
