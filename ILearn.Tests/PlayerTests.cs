namespace ILearn.Tests;

public class PlayerTests
{
    [Theory]
    [InlineData(0, 1, "تازه‌وارد")]
    [InlineData(10, 2, "تازه‌وارد")]
    [InlineData(190, 20, "تازه‌وارد")]
    [InlineData(200, 21, "کدآموز")]
    [InlineData(300, 31, "کدآموز")]
    [InlineData(400, 41, "کدکاو")]
    [InlineData(1200, 121, "کدساز")]
    [InlineData(10_000, 1001, "استاد کد 1")]
    [InlineData(11_000, 1101, "استاد کد 2")]
    public void LevelBoundaries(int xp, int level, string title)
    { Assert.Equal(level, Levels.Number(xp)); Assert.Equal(title, Levels.Title(xp)); }

    [Theory]
    [InlineData(199, 199, 200, "کدآموز")]
    [InlineData(200, 0, 200, "کدکاو")]
    [InlineData(1200, 200, 400, "کدنویس")]
    [InlineData(9999, 2499, 2500, "استاد کد 1")]
    [InlineData(10_000, 0, 1000, "استاد کد 2")]
    [InlineData(11_990, 990, 1000, "استاد کد 3")]
    public void ProgressTracksTheCurrentRank(int xp, int earned, int target, string next)
    {
        var rank = Levels.Rank(xp);
        Assert.Equal((earned, target, next), (rank.Earned, rank.Target, rank.NextTitle));
    }
    [Fact]
    public void ViewingAnswerDoesNotCompleteOrChangeDraft()
    { var entry = new Entry { Draft = "پاسخ من" }; entry.FullAnswer = "توضیح مدل"; Assert.False(entry.Complete); Assert.Equal("پاسخ من", entry.Draft); }
}
