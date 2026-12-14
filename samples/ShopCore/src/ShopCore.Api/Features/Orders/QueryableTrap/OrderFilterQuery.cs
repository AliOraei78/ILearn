using System.Collections.Generic;
using System.Linq;
using Microsoft.EntityFrameworkCore;
using ShopCore.Api.Features.Store;

namespace ShopCore.Api.Features.Orders.QueryableTrap;

public static class OrderFilterQuery
{
    public static (string Sql, int FilteredCount) BuildOrdersQuerySql(StoreDbContext db)
    {
        IQueryable<Order> root = db.Orders.AsNoTracking();
        string sql = root.ToQueryString();
        IEnumerable<Order> all = root;
        int count = all.Where(o => o.TotalAmount >= 1000m).Take(10).Count();
        return (sql, count);
    }
}
