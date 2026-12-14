using ShopCore.Api.Features.Orders.LoopClosure;
using Xunit;

namespace ShopCore.Tests.Features.Orders.LoopClosure;

public sealed class CSJ11Lab01InitialTests
{
    [Fact]
    public void ForLoopVariableClosureCapturesSingleSharedFinalValue()
    {
        Assert.Equal([3, 3, 3], OrderCallbackScheduler.BuildCallbacks());
    }
}
