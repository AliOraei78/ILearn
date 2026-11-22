using ILearn.Accounts;
namespace ILearn.Tests;

public class AccountNavigationTests
{
    [Theory]
    [InlineData(null, "/study")]
    [InlineData("/study", "/study")]
    [InlineData("/profile", "/profile")]
    [InlineData("/lobby?lesson=S08&activity=3", "/lobby?lesson=S08&activity=3")]
    [InlineData("/code-room?subject=redis&template=predict", "/code-room?subject=redis&template=predict")]
    [InlineData("/interview", "/interview")]
    [InlineData("/interview?subject=csharp&question=C017", "/interview?subject=csharp&question=C017")]
    [InlineData("/code-room/../login", "/study")]
    [InlineData("/interview\\example.com", "/study")]
    [InlineData("https://example.com/profile", "/study")]
    [InlineData("//example.com/profile", "/study")]
    [InlineData("/lobby\\example.com", "/study")]
    [InlineData("/profile\r\nLocation: https://example.com", "/study")]
    [InlineData("/login", "/study")]
    public void ReturnDestinationIsLimitedToLocalApplicationPages(string? input, string expected)
        => Assert.Equal(expected, AccountEndpoints.ReturnDestination(input));

    [Theory]
    [InlineData("۰۱۲۳۴۵", "012345")]
    [InlineData("٠١٢٣٤٥", "012345")]
    [InlineData("۰١2۳۴۵", "012345")]
    [InlineData("123456", "123456")]
    [InlineData("12345x", "12345x")]
    public void VerificationAcceptsLocalDigitsWithoutAcceptingOtherCharacters(string input, string expected)
        => Assert.Equal(expected, ILearn.Infrastructure.Accounts.EmailVerification.NormalizeCode(input));
}
