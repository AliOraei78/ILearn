using System.Reflection;
using ShopCore.Api.Features.Orders.SyncOverAsync;
using Xunit;

namespace ShopCore.Tests.Features.Orders.SyncOverAsync;

public sealed class CSJ20Lab02InitialTests
{
    [Fact]
    public void SyncOverAsyncBlocksCallerSynchronouslyReturningStringInsteadOfTask()
    {
        MethodInfo? fetchSync = typeof(OrderBatchSummaryClient).GetMethod("FetchSummary");
        Assert.NotNull(fetchSync);
        Assert.Equal(typeof(string), fetchSync!.ReturnType);
        Assert.Equal("SUMMARY-READY", OrderBatchSummaryClient.FetchSummary());
    }
}
