using ShopCore.Api.Features.Auth;
using Xunit;

namespace ShopCore.Tests.Features.Auth;

public sealed class RAJ15Lab02InitialTests
{
    [Fact]
    public void UnmarkedRefreshTokenAllowsReplayedTokenToMintNewTokensIndefinitely()
    {
        var store = new RefreshTokenRotationStore();
        string t1 = store.SeedFamily("fam-1");

        var firstUse = store.Rotate(t1);
        Assert.True(firstUse.Success);

        var replayAttempt = store.Rotate(t1);
        Assert.True(replayAttempt.Success);
        Assert.False(replayAttempt.ReuseDetected);
    }
}
