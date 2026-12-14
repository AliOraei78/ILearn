using System;
using ShopCore.Api.Features.Orders.Extensions;
using Xunit;

namespace ShopCore.Tests.Features.Orders.Extensions;

public sealed class CSJ08Lab02InitialTests
{
    [Fact]
    public void ExtensionAllowsNullButInstanceMethodShadowsSameNameAndThrowsOnNull()
    {
        OrderHint? missing = null;
        Assert.False(missing.HasPriority());
        Assert.Equal("instance:A1", new OrderHint { Code = "A1" }.Describe());
        Assert.Throws<NullReferenceException>(() => missing!.Describe());
    }
}
