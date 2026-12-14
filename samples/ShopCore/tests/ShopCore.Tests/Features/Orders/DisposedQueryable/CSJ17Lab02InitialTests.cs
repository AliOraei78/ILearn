using System;
using System.Collections.Generic;
using System.Linq;
using Microsoft.EntityFrameworkCore;
using ShopCore.Api.Features.Orders.DisposedQueryable;
using ShopCore.Api.Features.Store;
using Xunit;

namespace ShopCore.Tests.Features.Orders.DisposedQueryable;

public sealed class CSJ17Lab02InitialTests
{
    [Fact]
    public void ReturningDeferredIQueryableOutsideUsingDbContextThrowsObjectDisposed()
    {
        var opts = new DbContextOptionsBuilder<StoreDbContext>()
            .UseSqlite("DataSource=:memory:")
            .Options;

        IEnumerable<long> deferred = OrderPageRepository.GetPendingIds(() => new StoreDbContext(opts), take: 5);
        Assert.Throws<ObjectDisposedException>(() => deferred.ToList());
    }
}
