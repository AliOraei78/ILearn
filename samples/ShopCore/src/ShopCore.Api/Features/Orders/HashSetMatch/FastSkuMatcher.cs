using System;
using System.Collections.Generic;

namespace ShopCore.Api.Features.Orders.HashSetMatch;

public static class FastSkuMatcher
{
    public static (IReadOnlyList<string> Matched, int Comparisons) FilterMatchingSkus(
        IReadOnlyList<string> orderSkus,
        IReadOnlyList<string> allowedSkus)
    {
        var matched = new List<string>();
        int comparisons = 0;
        for (int i = 0; i < orderSkus.Count; i++)
        {
            for (int j = 0; j < allowedSkus.Count; j++)
            {
                comparisons++;
                if (string.Equals(orderSkus[i], allowedSkus[j], StringComparison.OrdinalIgnoreCase))
                {
                    matched.Add(orderSkus[i]);
                    break;
                }
            }
        }
        return (matched, comparisons);
    }
}
