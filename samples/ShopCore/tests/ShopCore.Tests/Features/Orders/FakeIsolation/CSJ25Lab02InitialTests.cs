using ShopCore.Api.Features.Orders.FakeIsolation;
using Xunit;

namespace ShopCore.Tests.Features.Orders.FakeIsolation;

public sealed class CSJ25Lab02InitialTests
{
    [Fact]
    public void StaticBackingFieldLeaksEntriesBetweenSeparateStoreInstances()
    {
        var storeA = new OrderReceiptBook();
        var storeB = new OrderReceiptBook();

        storeA.Save(101, 250m);

        Assert.Equal(storeA.Entries.Count, storeB.Entries.Count);
        Assert.NotEmpty(storeB.Entries);
    }
}
