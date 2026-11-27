using System.Globalization;
using System.Security.Cryptography;
using System.Text;
using System.Text.Json.Serialization;

namespace ILearn.Application.Academy;

public sealed record StudyQuestion(string Skill, string Prompt, string Answer, string Feedback, string[]? Options = null)
{
    public static readonly string[] ValidKinds =
        ["choice", "multi-choice", "number", "text", "code-blank", "bug-line", "order", "code-fix"];

    [JsonIgnore(Condition = JsonIgnoreCondition.WhenWritingDefault)]
    public int ContentVersion { get; init; }

    [JsonIgnore(Condition = JsonIgnoreCondition.WhenWritingNull)]
    public string? Kind { get; init; }

    [JsonIgnore(Condition = JsonIgnoreCondition.WhenWritingNull)]
    public string? Code { get; init; }

    [JsonIgnore(Condition = JsonIgnoreCondition.WhenWritingNull)]
    public string[]? AcceptedAnswers { get; init; }

    [JsonIgnore(Condition = JsonIgnoreCondition.WhenWritingNull)]
    public string[]? OptionHints { get; init; }

    [JsonIgnore(Condition = JsonIgnoreCondition.WhenWritingNull)]
    public string? Placeholder { get; init; }

    [JsonIgnore]
    public string EffectiveKind => Kind ?? (Options is not null ? "choice" : "number");

    public IEnumerable<int> OptionOrder(Guid playerId, int salt = 0)
    {
        if (Options is null) return [];
        var saltPart = salt == 0 ? "" : $"/{salt}";
        var order = Enumerable.Range(0, Options.Length).OrderBy(index => Convert.ToHexString(
            SHA256.HashData(Encoding.UTF8.GetBytes($"{playerId:N}/{index}{saltPart}/{Prompt}")))).ToArray();
        if (EffectiveKind == "order" && order.Length > 1)
        {
            bool IsSolved(int[] candidate)
            {
                var key = string.Join(",", candidate);
                return key == Answer || (AcceptedAnswers?.Contains(key) ?? false);
            }
            if (IsSolved(order))
            {
                for (int i = 0; i < order.Length - 1 && IsSolved(order); i++)
                    (order[i], order[i + 1]) = (order[i + 1], order[i]);
            }
        }
        return order;
    }

    public int[] ItemOrder(Guid playerId, int salt = 0) => [.. OptionOrder(playerId, salt)];

    public string[] CodeLines() => string.IsNullOrEmpty(Code)
        ? []
        : Code.Replace("\r\n", "\n").Split('\n');

    public string TextMode(string? path = null) => EffectiveKind switch
    {
        "text" => "text",
        "code-blank" or "code-fix" => path is Lesson.SqlSubject or Lesson.PostgreSqlSubject or Lesson.SqlServerSubject or Lesson.RestApiSubject
            ? "sql"
            : "code",
        _ => "number"
    };

    public int? DiagnosticHintIndex(string answer)
    {
        if (OptionHints is null || Options is null || EffectiveKind != "choice") return null;
        return int.TryParse(answer.Trim(), NumberStyles.None, CultureInfo.InvariantCulture, out var index) &&
               index >= 0 && index < OptionHints.Length && !string.IsNullOrWhiteSpace(OptionHints[index])
            ? index
            : null;
    }
}
