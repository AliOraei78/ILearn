using System;
using ShopCore.Api.Features.Orders.DstSchedule;
using Xunit;

namespace ShopCore.Tests.Features.Orders.DstSchedule;

public sealed class CSJ04Lab04InitialTests
{
    [Fact]
    public void FixedOffsetDriftsByOneHourDuringSummerDst()
    {
        var summerUtc = SubscriptionScheduleConverter.ConvertNewYorkWallClockToUtc(new DateTime(2026, 7, 15, 9, 0, 0));
        Assert.Equal(14, summerUtc.Hour);
    }
}
