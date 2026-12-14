using System.Linq;
using Microsoft.EntityFrameworkCore;
using ShopCore.Api.Features.Store;

namespace ShopCore.Api.Features.Orders.JoinQueries;

public static class OrderJoinQueries
{
    public static string BuildOrderUserJoinSql(StoreDbContext db)
    {
        var query = db.Orders
            .AsNoTracking()
            .SelectMany(
                o => db.Users.Where(u => u.Id == o.UserId).DefaultIfEmpty(),
                (o, u) => o.Status + ":" + (u != null ? u.Email : "guest"));
        return query.ToQueryString();
    }
}
