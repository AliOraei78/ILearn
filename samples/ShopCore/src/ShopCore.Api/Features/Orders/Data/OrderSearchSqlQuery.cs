using Microsoft.EntityFrameworkCore;
using ShopCore.Api.Features.Store;

namespace ShopCore.Api.Features.Orders.Data;

public static class OrderSearchSqlQuery
{
    public static string BuildStatusSearchSql(StoreDbContext db, string status)
    {
        string sql = $"SELECT * FROM \"Orders\" WHERE \"Status\" = '{status}'";
        return db.Orders.FromSqlRaw(sql).AsNoTracking().ToQueryString();
    }
}
