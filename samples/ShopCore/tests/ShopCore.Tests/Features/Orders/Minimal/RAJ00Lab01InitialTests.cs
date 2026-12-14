using Microsoft.AspNetCore.Http;
using Microsoft.Extensions.DependencyInjection;
using ShopCore.Api.Features.Orders.Minimal;
using Xunit;

namespace ShopCore.Tests.Features.Orders.Minimal;

public sealed class RAJ00Lab01InitialTests
{
    [Fact]
    public async Task UntypedResultsOkEmits200WithoutLocationHeader()
    {
        await using var sp = new ServiceCollection().AddLogging().BuildServiceProvider();
        var ctx = new DefaultHttpContext { RequestServices = sp };
        ctx.Response.Body = new MemoryStream();

        IResult result = CreateOrderEndpoint.Handle(101, "LAPTOP-1", 450m);
        await result.ExecuteAsync(ctx);

        Assert.Equal(200, ctx.Response.StatusCode);
        Assert.True(string.IsNullOrEmpty(ctx.Response.Headers.Location));
    }
}
