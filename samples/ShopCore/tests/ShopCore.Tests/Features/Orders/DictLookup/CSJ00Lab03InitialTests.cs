using System.Collections.Generic;
using ShopCore.Api.Features.Orders.DictLookup;
using Xunit;

namespace ShopCore.Tests.Features.Orders.DictLookup;

public sealed class CSJ00Lab03InitialTests
{
    [Fact]
    public void IndexerLookupThrowsKeyNotFoundExceptionWhenKeyMissing()
    {
        var counts = new Dictionary<string, int> { ["SKU-1"] = 3 };
        Assert.Throws<KeyNotFoundException>(() => OrderSkuCounter.GetCount(counts, "MISSING"));
    }
}
