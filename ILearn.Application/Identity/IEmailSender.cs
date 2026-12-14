namespace ILearn.Application.Identity;

public interface IEmailSender
{
    Task Send(string email, string code);
}
