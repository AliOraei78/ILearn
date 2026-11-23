namespace ILearn.Application.Interviews;

public interface IInterviewCatalog
{
    IReadOnlyList<InterviewSubject> Interviews { get; }
}
