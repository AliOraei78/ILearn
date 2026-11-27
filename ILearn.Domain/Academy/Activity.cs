namespace ILearn.Domain.Academy;

public sealed class Activity
{
    public string Id { get; set; } = "";
    public int ContentVersion { get; set; }
    public string Title { get; set; } = "";
    public string Kind { get; set; } = "choice";
    public string Prompt { get; set; } = "";
    public string Code { get; set; } = "";
    public string AnswerFormat { get; set; } = "";
    public string[] Options { get; set; } = [];
    public string[] OptionHints { get; set; } = [];
    public string[] Rows { get; set; } = [];
    public string[] Answers { get; set; } = [];
    public string[] AcceptedAnswers { get; set; } = [];
    public string[] RubricCriteria { get; set; } = [];
    public string? CodeRoomTemplate { get; set; }
    public string? Placeholder { get; set; }
    public string Explanation { get; set; } = "";
    public string Hint { get; set; } = "";
    public string Solution { get; set; } = "";
    public string SolutionCode { get; set; } = "";
    public Dictionary<string, string> ReferenceFiles { get; set; } = [];
    public bool Multiple { get; set; }

    public bool IsAi => Kind is "explain" or "workshop" or "repair";
    public int Xp => Kind == "workshop" ? 30 : 10;

    public bool Check(IEnumerable<string> values) => Answers.Order().SequenceEqual(values.Order());

    public Activity WithSolution(string solution)
    {
        var copy = (Activity)MemberwiseClone();
        copy.Solution = solution;
        return copy;
    }

    // Exact, complete references are authored answers; a model must not downgrade them.
    public bool MatchesReference(string draft)
    {
        static string Normalize(string value) => value.Replace("\r\n", "\n").Trim();
        var clean = Normalize(draft);
        if (string.IsNullOrWhiteSpace(clean)) return false;
        if (AnswerFormat is "code" or "sql" or "http")
        {
            if (ReferenceFiles.Count != 0) return false;
            return !string.IsNullOrWhiteSpace(SolutionCode) && clean == Normalize(SolutionCode) ||
                   AcceptedAnswers.Any(candidate => !string.IsNullOrWhiteSpace(candidate) && clean == Normalize(candidate));
        }
        if (AnswerFormat == "text")
        {
            return !string.IsNullOrWhiteSpace(Solution) && clean == Normalize(Solution) ||
                   AcceptedAnswers.Any(candidate => !string.IsNullOrWhiteSpace(candidate) && clean == Normalize(candidate));
        }
        return false;
    }
}
