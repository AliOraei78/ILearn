namespace ILearn.Domain.Accounts;

public static class PlayerPolicies
{
    public const int MaxNameLength = 50;
    public const int AvatarCount = 48;
    public const string DefaultAvatar = "avatar-01";

    public static IReadOnlyList<string> AllAvatars { get; } =
        [.. Enumerable.Range(1, AvatarCount).Select(i => $"avatar-{i:00}")];

    static readonly HashSet<string> ValidAvatarSet = [.. AllAvatars];

    public static bool IsValidName(string? name) =>
        !string.IsNullOrWhiteSpace(name) && name.Trim().Length <= MaxNameLength;

    public static bool IsValidAvatar(string? avatar) =>
        avatar is not null && ValidAvatarSet.Contains(avatar);
}
