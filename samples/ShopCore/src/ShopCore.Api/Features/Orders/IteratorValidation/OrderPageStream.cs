using System;
using System.Collections.Generic;

namespace ShopCore.Api.Features.Orders.IteratorValidation;

public static class OrderPageStream
{
    public static IEnumerable<int> StreamOrders(int pageSize)
    {
        if (pageSize <= 0)
            throw new ArgumentOutOfRangeException(nameof(pageSize));

        for (int i = 1; i <= pageSize; i++)
            yield return i;
    }
}
