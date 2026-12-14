namespace ILearn.Application.Reviewing;

public interface IReviewer
{
    Task<Review> Get(Activity activity, string draft, CancellationToken ct, Lesson? lesson = null, string technology = "C#", string? template = null);
    Task<InterviewEvaluationResult> EvaluateInterview(
        Lesson lesson,
        string mainAnswer,
        string[] followUpAnswers,
        CancellationToken ct,
        int scenarioIndex = 0,
        int passScore = InterviewEvaluationResult.DefaultPassScore);
}
