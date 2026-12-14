namespace ILearn.Application.Identity;

public interface ICurrentPlayer
{
    Task<SessionIdentity> Get();
}
