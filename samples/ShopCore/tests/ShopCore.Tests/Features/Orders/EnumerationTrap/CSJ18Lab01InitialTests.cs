using System;
using System.Threading.Tasks;
using Microsoft.EntityFrameworkCore;
using ShopCore.Api.Features.Orders.EnumerationTrap;
using ShopCore.Api.Features.Store;
using Xunit;

namespace ShopCore.Tests.Features.Orders.EnumerationTrap;

public sealed class CSJ18Lab01InitialTests
{
    [Fact]
    public async Task DoublePassOverYieldStreamAndFullMaterializationRevealsWaste()
    {
        var opt = new DbContextOptionsBuilder<StoreDbContext>()
            .UseSqlite("DataSource=:memory:")
            .Options;
        await using var db = new StoreDbContext(opt);
        await db.Database.OpenConnectionAsync();
        await db.Database.EnsureCreatedAsync();

        var user = new User { FullName = "Ali", Email = "ali@shopcore.local", CreatedAt = DateTimeOffset.UtcNow };
        db.Users.Add(user);
        await db.SaveChangesAsync();

        for (int i = 0; i < 30; i++)
            db.Orders.Add(new Order { UserId = user.Id, Status = "Paid", TotalAmount = 100m, PlacedAt = DateTimeOffset.UtcNow.AddMinutes(-i) });
        await db.SaveChangesAsync();

        var result = await EnumerationTrapEndpoints.GetActiveOrderBatchAsync(db, 10);
        Assert.Equal(30, result.Total);
        Assert.Equal(10, result.BatchCount);
        Assert.Equal(40, result.EvalCount);
        Assert.Equal("MATERIALIZED_ALL_ROWS", result.Sql);
    }
}
