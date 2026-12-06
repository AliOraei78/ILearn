namespace ILearn.Application.Reviewing;

public sealed record AiPolicyOptions(bool FixedOpenRouter = false);

public interface IAiProfileResolver
{
    Task<ResolvedAiProfile> Resolve(Guid playerId, CancellationToken ct = default);
}
