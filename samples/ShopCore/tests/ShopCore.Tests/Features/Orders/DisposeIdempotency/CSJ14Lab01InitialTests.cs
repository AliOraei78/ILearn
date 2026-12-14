using System;
using ShopCore.Api.Features.Orders.DisposeIdempotency;
using Xunit;

namespace ShopCore.Tests.Features.Orders.DisposeIdempotency;

public sealed class CSJ14Lab01InitialTests
{
    [Fact]
    public void SecondDisposeThrowsUnexpectedInvalidOperation()
    {
        var writer = new ReceiptWriter();
        writer.Dispose();
        Assert.Throws<InvalidOperationException>(() => writer.Dispose());
    }
}
