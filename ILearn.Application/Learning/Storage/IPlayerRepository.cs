namespace ILearn.Application.Learning;

/// <summary>Persistence port for learner profile metadata and aggregate study progress.</summary>
public interface IPlayerRepository
{
    Task<Player> Profile(Guid owner);
    Task SaveProfile(Player player);
    Task Avatar(Guid owner, string avatar);
    Task<Progress> Load(Guid owner);
    Task Save(Guid owner, Progress progress);
}
