namespace ILearn.Features.Study.Calendar;

internal static class StudyDates
{
    internal static IReadOnlyList<DayOfWeek> Weekdays { get; } =
    [
        DayOfWeek.Saturday,
        DayOfWeek.Sunday,
        DayOfWeek.Monday,
        DayOfWeek.Tuesday,
        DayOfWeek.Wednesday,
        DayOfWeek.Thursday,
        DayOfWeek.Friday
    ];

    internal static string DateLabel(DateOnly date) => PersianDates.FormatReadable(date);
    internal static string NumericDateLabel(DateOnly date) => PersianDates.FormatNumeric(date);
    internal static string FullDateLabel(DateOnly date) => PersianDates.FormatFull(date);
    internal static string ShortDateLabel(DateOnly date) => PersianDates.FormatShort(date);
    internal static string DayName(DayOfWeek day) => PersianDates.DayName(day);
    internal static string ShortDayName(DayOfWeek day) => PersianDates.ShortDayName(day);

    internal static string FormatInterval(int days) =>
        $"{PersianDates.ToPersianDigits(Math.Max(1, days))} روز";

    internal static string FormatCompactDate(DateOnly date, DateOnly today) =>
        PersianDates.ToShamsi(date).Year == PersianDates.ToShamsi(today).Year
            ? ShortDateLabel(date)
            : DateLabel(date);

    internal static string FormatRelativeDue(DateOnly due, DateOnly today)
    {
        var delta = due.DayNumber - today.DayNumber;
        return delta switch
        {
            < 0 => $"{PersianDates.ToPersianDigits(-delta)} روز عقب‌افتاده",
            0 => "امروز",
            1 => "فردا",
            _ => $"{PersianDates.ToPersianDigits(delta)} روز دیگر"
        };
    }
}
