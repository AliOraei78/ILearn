namespace ILearn.Domain.Accounts;

public static class Levels
{
    static readonly (int Xp, string Title)[] Ranks =
    [
        (0, "تازه‌وارد"), (200, "کدآموز"), (400, "کدکاو"), (700, "حل‌کنندهٔ مسئله"),
        (1000, "کدساز"), (1400, "کدنویس"), (1800, "عیب‌یاب"), (2300, "توسعه‌دهنده"),
        (3000, "کارآزموده"), (4000, "متخصص کد"), (5500, "طراح نرم‌افزار"), (7500, "راهبر کد")
    ];
    const int MasterXp = 10_000;
    const int MasterStep = 1000;

    public static int Number(int xp) => 1 + xp / 10;
    public static string Title(int xp) => Rank(xp).Title;

    public static (string Title, int Earned, int Target, string NextTitle) Rank(int xp)
    {
        if (xp >= MasterXp)
        {
            var master = (xp - MasterXp) / MasterStep + 1;
            return ($"استاد کد {master}", (xp - MasterXp) % MasterStep, MasterStep, $"استاد کد {master + 1}");
        }

        var index = Array.FindLastIndex(Ranks, rank => rank.Xp <= Math.Max(0, xp));
        var current = Ranks[index];
        var next = index + 1 < Ranks.Length ? Ranks[index + 1] : (Xp: MasterXp, Title: "استاد کد 1");
        return (current.Title, Math.Max(0, xp) - current.Xp, next.Xp - current.Xp, next.Title);
    }
}
