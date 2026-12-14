using ShopCore.Api.Features.Orders.Methods;
using Xunit;

namespace ShopCore.Tests.Features.Orders.Methods;

public sealed class RAJ02Lab01InitialTests
{
    [Fact]
    public void PutStyleAssignmentWipesOmittedShippingNoteWithNull()
    {
        var original = new OrderRecord(10, "Paid", "زنگ طبقه سوم");
        var patched = OrderPutVsPatch.ApplyMergePatch(original, new PatchOrderDto(Status: "Shipped"));

        Assert.Equal("Shipped", patched.Status);
        Assert.Null(patched.ShippingNote);
    }
}
