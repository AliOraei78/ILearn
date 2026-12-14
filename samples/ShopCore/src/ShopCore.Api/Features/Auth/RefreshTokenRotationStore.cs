namespace ShopCore.Api.Features.Auth;

public sealed record StoredRefreshToken(string Token, string FamilyId, bool Used);

public sealed class RefreshTokenRotationStore
{
    private readonly Dictionary<string, StoredRefreshToken> _tokens = new(StringComparer.Ordinal);

    public string SeedFamily(string familyId)
    {
        string first = $"{familyId}-t1";
        _tokens[first] = new StoredRefreshToken(first, familyId, Used: false);
        return first;
    }

    public (bool Success, string? NextToken, bool ReuseDetected) Rotate(string presentedToken)
    {
        if (!_tokens.TryGetValue(presentedToken, out var entry))
            return (false, null, false);

        string next = $"{entry.FamilyId}-t{_tokens.Count + 1}";
        _tokens[next] = new StoredRefreshToken(next, entry.FamilyId, Used: false);
        return (true, next, false);
    }
}
