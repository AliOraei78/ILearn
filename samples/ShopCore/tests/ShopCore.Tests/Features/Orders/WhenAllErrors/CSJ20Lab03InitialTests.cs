using System;
using System.Threading.Tasks;
using ShopCore.Api.Features.Orders.WhenAllErrors;
using Xunit;

namespace ShopCore.Tests.Features.Orders.WhenAllErrors;

public sealed class CSJ20Lab03InitialTests
{
    [Fact]
    public async Task PlainAwaitWhenAllCatchLosesSecondFailure()
    {
        var errors = await ParallelBatchCollector.RunAndCollectErrorsAsync(
            () => Task.FromException(new InvalidOperationException("E1")),
            () => Task.FromException(new TimeoutException("E2")));

        Assert.Single(errors);
        Assert.Equal("E1", errors[0]);
    }
}
