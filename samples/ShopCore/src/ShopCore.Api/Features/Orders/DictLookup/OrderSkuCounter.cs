using System;
using System.Collections.Generic;

namespace ShopCore.Api.Features.Orders.DictLookup;

public static class OrderSkuCounter
{
    public static int GetCount(Dictionary<string, int>? skuCounts, string? sku)
    {
        ArgumentNullException.ThrowIfNull(skuCounts);
        ArgumentNullException.ThrowIfNull(sku);
        return skuCounts[sku];
    }
}
