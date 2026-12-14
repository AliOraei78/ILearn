using ShopCore.Api.Features.Orders.DisposePattern;
using Xunit;

namespace ShopCore.Tests.Features.Orders.DisposePattern;

public sealed class CSJ14Lab02InitialTests
{
    [Fact]
    public void MissingDisposingCheckTouchesManagedFieldFromFinalizerPath()
    {
        var finalizerOnly = new ManagedBufferHolder();
        finalizerOnly.SimulateGcFinalizerOnly();
        Assert.True(finalizerOnly.ManagedDisposed);
    }
}
