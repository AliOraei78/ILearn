using System;

namespace ShopCore.Api.Features.Orders.DstSchedule;

public static class SubscriptionScheduleConverter
{
    public static DateTime ConvertNewYorkWallClockToUtc(DateTime wallClockLocal)
        => new DateTimeOffset(wallClockLocal, TimeSpan.FromHours(-5)).UtcDateTime;
}
