using System;
using ShopCore.Api.Features.Orders.CaptiveDi;
using Xunit;

namespace ShopCore.Tests.Features.Orders.CaptiveDi;

public sealed class CSJ07Lab03InitialTests
{
    [Fact]
    public void CaptiveScopedDependencyInsideSingletonFailsScopeValidation()
    {
        Assert.Throws<AggregateException>(() => AuditDiSetup.BuildProvider(validateScopes: true));
    }
}
