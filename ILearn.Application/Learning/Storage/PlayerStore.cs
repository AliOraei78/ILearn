using ILearn.Application.Identity;

namespace ILearn.Application.Learning;

/// <summary>Authenticated application service wrapping <see cref="IPlayerRepository"/> for the current learner.</summary>
public sealed class PlayerStore(IPlayerRepository repository, ICurrentPlayer current)
{
    public async Task<Player> Profile() => await repository.Profile((await current.Get()).PlayerId);

    public async Task SaveProfile(Player player)
    {
        var session = await current.Get();
        if (session.PlayerId != player.Id) throw new UnauthorizedAccessException();
        await repository.SaveProfile(player);
    }

    public async Task Avatar(string avatar) => await repository.Avatar((await current.Get()).PlayerId, avatar);
    public async Task<Progress> Load() => await repository.Load((await current.Get()).PlayerId);
    public async Task Save(Progress progress) => await repository.Save((await current.Get()).PlayerId, progress);
}
