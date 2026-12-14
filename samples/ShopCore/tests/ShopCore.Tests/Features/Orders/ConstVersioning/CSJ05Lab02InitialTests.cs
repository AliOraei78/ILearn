using System.Reflection;
using ShopCore.Api.Features.Orders.ConstVersioning;
using Xunit;

namespace ShopCore.Tests.Features.Orders.ConstVersioning;

public sealed class CSJ05Lab02InitialTests
{
    [Fact]
    public void ConstFieldIsBakedAsLiteralInMetadata()
    {
        FieldInfo field = typeof(TaxPolicyRegistry).GetField(nameof(TaxPolicyRegistry.DefaultVatPercent))!;
        Assert.True(field.IsLiteral);
        Assert.False(field.IsInitOnly);
        Assert.Equal(9, TaxPolicyRegistry.DefaultVatPercent);
    }
}
