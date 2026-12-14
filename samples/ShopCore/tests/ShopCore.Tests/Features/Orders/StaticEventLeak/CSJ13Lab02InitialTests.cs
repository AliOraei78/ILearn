using System;
using System.Runtime.CompilerServices;
using ShopCore.Api.Features.Orders.StaticEventLeak;
using Xunit;

namespace ShopCore.Tests.Features.Orders.StaticEventLeak;

public sealed class CSJ13Lab02InitialTests
{
    [MethodImpl(MethodImplOptions.NoInlining)]
    private static WeakReference CreateWithoutUnsubscribe()
    {
        var observer = new OrderObserver();
        return new WeakReference(observer);
    }

    [Fact]
    public void StaticEventRootKeepsDetachedScopeObserverAliveAcrossGc()
    {
        var weakRef = CreateWithoutUnsubscribe();
        GC.Collect();
        GC.WaitForPendingFinalizers();
        GC.Collect();

        Assert.True(weakRef.IsAlive);
    }
}
