using System;
using Microsoft.EntityFrameworkCore;
using ShopCore.Api.Features.Orders.JoinQueries;
using ShopCore.Api.Features.Store;
using Xunit;

namespace ShopCore.Tests.Features.Orders.JoinQueries;

public sealed class CSJ18Lab03InitialTests
{
    [Fact]
    public void LegacySelectManyProducesLeftJoinInsteadOfRightJoin()
    {
        var options = new DbContextOptionsBuilder<StoreDbContext>()
            .UseNpgsql("Host=localhost;Port=5432;Database=shopcore;Username=postgres;Password=DevPassword!123")
            .Options;
        using var db = new StoreDbContext(options);
        string sql = OrderJoinQueries.BuildOrderUserJoinSql(db);
        Assert.DoesNotContain("RIGHT JOIN", sql, StringComparison.OrdinalIgnoreCase);
        Assert.Contains("LEFT JOIN", sql, StringComparison.OrdinalIgnoreCase);
    }
}
