using System;
using Microsoft.EntityFrameworkCore;
using ShopCore.Api.Features.Orders.QueryableTrap;
using ShopCore.Api.Features.Store;
using Xunit;

namespace ShopCore.Tests.Features.Orders.QueryableTrap;

public sealed class CSJ17Lab01InitialTests
{
    [Fact]
    public void SwitchingToEnumerableTooEarlyLeavesSqlWithoutWhereOrLimit()
    {
        var opts = new DbContextOptionsBuilder<StoreDbContext>()
            .UseSqlite("DataSource=:memory:")
            .Options;
        using var db = new StoreDbContext(opts);
        db.Database.OpenConnection();
        db.Database.EnsureCreated();

        var (sql, _) = OrderFilterQuery.BuildOrdersQuerySql(db);
        Assert.DoesNotContain("WHERE", sql, StringComparison.OrdinalIgnoreCase);
        Assert.DoesNotContain("LIMIT", sql, StringComparison.OrdinalIgnoreCase);
    }
}
