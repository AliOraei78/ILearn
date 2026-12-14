using System;
using System.Collections.Generic;
using System.Linq;
using ShopCore.Api.Features.Store;

namespace ShopCore.Api.Features.Orders.DisposedQueryable;

public static class OrderPageRepository
{
    public static IEnumerable<long> GetPendingIds(Func<StoreDbContext> factory, int take = 10)
    {
        using var db = factory();
        return db.Orders
            .Where(o => o.Status == "Pending")
            .Take(take)
            .Select(o => o.Id);
    }
}
