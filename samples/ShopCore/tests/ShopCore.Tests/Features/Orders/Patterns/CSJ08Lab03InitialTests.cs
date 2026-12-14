using System.Dynamic;
using Microsoft.CSharp.RuntimeBinder;
using ShopCore.Api.Features.Orders.Patterns;
using Xunit;

namespace ShopCore.Tests.Features.Orders.Patterns;

public sealed class CSJ08Lab03InitialTests
{
    [Fact]
    public void DynamicPayloadFailsOnlyAtRuntimeWithRuntimeBinderException()
    {
        dynamic payload = new ExpandoObject();
        payload.Kind = "Paid";
        Assert.Throws<RuntimeBinderException>(() => OrderEventRouter.Route(payload));
    }
}
