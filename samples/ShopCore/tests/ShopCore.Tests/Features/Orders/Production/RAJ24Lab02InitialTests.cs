using ShopCore.Api.Features.Orders.Production;
using Xunit;

namespace ShopCore.Tests.Features.Orders.Production;

public sealed class RAJ24Lab02InitialTests
{
    [Fact]
    public void UnboundedParserAllowsDeeplyNestedAndWideGraphQueries()
    {
        Assert.True(GraphDepthGuard.ValidateQuery("{ a { b { c { d { e { f } } } } } }", maxDepth: 4, maxFields: 25));
        string wide = "{ " + string.Join(" ", Enumerable.Range(1, 30).Select(i => $"f{i}")) + " }";
        Assert.True(GraphDepthGuard.ValidateQuery(wide, maxDepth: 4, maxFields: 25));
    }
}
