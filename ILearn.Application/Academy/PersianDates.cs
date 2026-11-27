using System.Globalization;

namespace ILearn.Application.Academy;

public sealed record ShamsiDate(int Year, int Month, int Day);

public sealed record ShamsiMonthGrid(
    int Year,
    int Month,
    string MonthName,
    string Title,
    int LeadingEmptyCells,
    IReadOnlyList<DateOnly> Days);

public static class PersianDates
{
    static readonly PersianCalendar Calendar = new();

    static readonly string[] MonthNames =
    [
        "فروردین", "اردیبهشت", "خرداد",
        "تیر", "مرداد", "شهریور",
        "مهر", "آبان", "آذر",
        "دی", "بهمن", "اسفند"
    ];

    public static ShamsiDate ToShamsi(DateOnly date)
    {
        var dt = date.ToDateTime(TimeOnly.MinValue);
        return new(Calendar.GetYear(dt), Calendar.GetMonth(dt), Calendar.GetDayOfMonth(dt));
    }

    public static DateOnly FromShamsi(int year, int month, int day) =>
        DateOnly.FromDateTime(Calendar.ToDateTime(year, month, day, 0, 0, 0, 0));

    public static int MonthLength(int year, int month) =>
        Calendar.GetDaysInMonth(year, month);

    public static string MonthName(int month) =>
        month is >= 1 and <= 12 ? MonthNames[month - 1] : "";

    public static int SaturdayOffset(DayOfWeek day) => ((int)day + 1) % 7;

    public static string DayName(DayOfWeek day) => day switch
    {
        DayOfWeek.Saturday => "شنبه",
        DayOfWeek.Sunday => "یکشنبه",
        DayOfWeek.Monday => "دوشنبه",
        DayOfWeek.Tuesday => "سه‌شنبه",
        DayOfWeek.Wednesday => "چهارشنبه",
        DayOfWeek.Thursday => "پنجشنبه",
        _ => "جمعه"
    };

    public static string ShortDayName(DayOfWeek day) => day switch
    {
        DayOfWeek.Saturday => "ش",
        DayOfWeek.Sunday => "ی",
        DayOfWeek.Monday => "د",
        DayOfWeek.Tuesday => "س",
        DayOfWeek.Wednesday => "چ",
        DayOfWeek.Thursday => "پ",
        _ => "ج"
    };

    public static string ToPersianDigits(int value) =>
        ToPersianDigits(value.ToString(CultureInfo.InvariantCulture));

    public static string ToPersianDigits(string value) =>
        string.Concat(value.Select(c => c is >= '0' and <= '9' ? (char)('۰' + (c - '0')) : c));

    public static string FormatNumeric(DateOnly date)
    {
        var s = ToShamsi(date);
        return ToPersianDigits($"{s.Year:0000}/{s.Month:00}/{s.Day:00}");
    }

    public static string FormatReadable(DateOnly date)
    {
        var s = ToShamsi(date);
        return $"{ToPersianDigits(s.Day)} {MonthName(s.Month)} {ToPersianDigits(s.Year)}";
    }

    public static string FormatFull(DateOnly date) =>
        $"{DayName(date.DayOfWeek)}، {FormatReadable(date)}";

    public static string FormatShort(DateOnly date)
    {
        var s = ToShamsi(date);
        return $"{ToPersianDigits(s.Day)} {MonthName(s.Month)}";
    }

    public static (int Year, int Month) AddShamsiMonths(int year, int month, int offset)
    {
        var totalMonths = (year - 1) * 12 + (month - 1) + offset;
        if (totalMonths < 0) return (1, 1);
        return (totalMonths / 12 + 1, totalMonths % 12 + 1);
    }

    public static ShamsiMonthGrid BuildMonthGrid(DateOnly anchor, int monthOffset = 0)
    {
        var shamsi = ToShamsi(anchor);
        var (year, month) = AddShamsiMonths(shamsi.Year, shamsi.Month, monthOffset);
        var length = MonthLength(year, month);
        var firstDay = FromShamsi(year, month, 1);
        var leading = SaturdayOffset(firstDay.DayOfWeek);
        var days = Enumerable.Range(1, length).Select(day => FromShamsi(year, month, day)).ToArray();
        var name = MonthName(month);
        return new(year, month, name, $"{name} {ToPersianDigits(year)}", leading, days);
    }

    public static IReadOnlyList<DateOnly> BuildWeek(DateOnly anchor, int weekOffsetDays = 0)
    {
        var shifted = anchor.AddDays(weekOffsetDays);
        var saturday = shifted.AddDays(-SaturdayOffset(shifted.DayOfWeek));
        return Enumerable.Range(0, 7).Select(saturday.AddDays).ToArray();
    }
}
