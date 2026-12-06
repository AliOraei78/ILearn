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
}
