using Microsoft.EntityFrameworkCore;
using ShopCore.Api.Features.Orders.Data;
using ShopCore.Api.Features.Store;
using Xunit;

namespace ShopCore.Tests.Features.Orders.Data;

public sealed class RAJ11Lab01InitialTests
{
    [Fact]
    public void ConcatenatedFromSqlRawEmbedsUnescapedOrConditionIntoSql()
    {
        var opts = new DbContextOptionsBuilder<StoreDbContext>()
            .UseNpgsql("Host=localhost;Database=shopcore_test;Username=postgres;Password=x")
            .Options;
        using var db = new StoreDbContext(opts);

        string sql = OrderSearchSqlQuery.BuildStatusSearchSql(db, "Paid' OR '1'='1");
        Assert.Contains("OR '1'='1", sql, StringComparison.Ordinal);
        Assert.DoesNotContain("@p0", sql, StringComparison.Ordinal);
    }
}
