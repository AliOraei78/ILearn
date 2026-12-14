using System.Linq;
using ShopCore.Api.Features.Orders.HashSetMatch;
using Xunit;

namespace ShopCore.Tests.Features.Orders.HashSetMatch;

public sealed class CSJ12Lab02InitialTests
{
    [Fact]
    public void NestedListLookupCausesQuadraticComparisonExplosion()
    {
        var orderSkus = Enumerable.Range(0, 200).Select(i => $"SKU-{i}").ToArray();
        var allowedSkus = Enumerable.Range(1000, 200).Select(i => $"SKU-{i}").ToArray();

        var (matched, comparisons) = FastSkuMatcher.FilterMatchingSkus(orderSkus, allowedSkus);
        Assert.Empty(matched);
        Assert.Equal(40_000, comparisons);
    }
}
