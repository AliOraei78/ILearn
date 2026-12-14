using ShopCore.Api.Features.Orders.BracketStack;
using Xunit;

namespace ShopCore.Tests.Features.Orders.BracketStack;

public sealed class CSJ26Lab02InitialTests
{
    [Fact]
    public void MissingEmptyStackCheckWronglyAcceptsUnclosedOpeningBrackets()
    {
        Assert.True(BracketBalanceChecker.IsBalanced("(("));
    }
}
