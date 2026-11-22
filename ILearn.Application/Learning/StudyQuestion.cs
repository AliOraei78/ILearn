using System.Security.Cryptography;
using System.Text;
using System.Text.Json.Serialization;

namespace ILearn.Application.Learning;

public sealed record StudyQuestion(string Skill, string Prompt, string Answer, string Feedback, string[]? Options = null)
{
    [JsonIgnore(Condition = JsonIgnoreCondition.WhenWritingDefault)]
    public int ContentVersion { get; init; }

    public IEnumerable<int> OptionOrder(Guid playerId)
    {
        if (Options is null) return [];
        return Enumerable.Range(0, Options.Length).OrderBy(index => Convert.ToHexString(
            SHA256.HashData(Encoding.UTF8.GetBytes($"{playerId:N}/{index}/{Prompt}"))), StringComparer.Ordinal);
    }
}
