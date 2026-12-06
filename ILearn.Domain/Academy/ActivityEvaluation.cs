using System.Globalization;
using System.Security.Cryptography;
using System.Text;
using System.Text.RegularExpressions;
using ILearn.Domain.Progress;

namespace ILearn.Domain.Academy;

public static partial class ActivityEvaluation
{
    public static readonly string[] StudyGuidedKinds =
        ["choice", "bug-line", "fill-blank", "order", "match", "repair", "explain", "workshop"];

    public static bool IsDeterministicGuided(Activity activity) =>
        activity.Kind is "choice" or "bug-line" or "fill-blank" or "order" or "match";

    public static bool HasChoices(Activity activity) =>
        activity.Kind is "choice" or "bug-line" or "order" or "match";

    public static bool Check(Activity activity, StudyGuidedResponse response) => activity.Kind switch
    {
        "choice" => activity.Check(response.Choices),
        "bug-line" => CheckBugLine(activity, response.Choices),
        "order" => CheckOrder(activity, response.Choices),
        "match" => activity.Rows.Length > 0 && response.Choices.Length == activity.Rows.Length && activity.Check(response.Choices),
        "fill-blank" => CheckFillBlank(activity, response.Draft),
        "repair" => CheckRepair(activity, response.Draft),
        _ => false
    };

    public static bool MatchesTextOrCode(string candidate, string expected, string[]? accepted, string mode)
    {
        var all = new List<string>();
        if (!string.IsNullOrWhiteSpace(expected)) all.Add(expected);
        if (accepted is not null)
            foreach (var alt in accepted)
                if (!string.IsNullOrWhiteSpace(alt)) all.Add(alt);
        if (all.Count == 0) return false;

        if (mode == "number")
            return all.Any(target => MatchesNumbers(target, candidate));

        var ignoreCase = mode is "text" or "text-ci" or "sql" or "http";
        var preserveQuotedCase = mode is "sql" or "http";
        var allowZwnjVariants = mode is "text" or "text-ci";
        var normalizedInput = Canonical(candidate, ignoreCase, preserveQuotedCase, mode != "text" && mode != "text-ci");
        if (string.IsNullOrWhiteSpace(normalizedInput)) return false;

        foreach (var target in all)
        {
            var normalizedTarget = Canonical(target, ignoreCase, preserveQuotedCase, mode != "text" && mode != "text-ci");
            if (normalizedInput == normalizedTarget) return true;
            if (allowZwnjVariants && StripZwnj(normalizedInput) == StripZwnj(normalizedTarget)) return true;
        }
        return false;
    }

    public static bool MatchesNumbers(string expected, string answer)
    {
        var normalized = NormalizeDigits(answer).Trim().Replace('،', ',');
        var parts = normalized.Split(',', StringSplitOptions.TrimEntries);
        return parts.Length == expected.Count(c => c == ',') + 1 &&
               parts.All(part => int.TryParse(part, NumberStyles.AllowLeadingSign, CultureInfo.InvariantCulture, out _)) &&
               string.Join(",", parts.Select(part => int.Parse(part, CultureInfo.InvariantCulture))) == expected;
    }

    public static string NormalizeDigits(string value) => string.Concat(value.Select(c => c switch
    {
        >= '۰' and <= '۹' => (char)('0' + c - '۰'),
        >= '٠' and <= '٩' => (char)('0' + c - '٠'),
        '−' => '-',
        'ي' => 'ی',
        'ك' => 'ک',
        _ => c
    }));

    public static int[] HashOrder(int count, Guid playerId, string key, int salt = 0)
    {
        if (count <= 1) return Enumerable.Range(0, count).ToArray();
        var saltPart = salt == 0 ? "" : $"/{salt}";
        return Enumerable.Range(0, count).OrderBy(index => Convert.ToHexString(
            SHA256.HashData(Encoding.UTF8.GetBytes($"{playerId:N}/{index}{saltPart}/{key}")))).ToArray();
    }

    public static int[] OrderSeed(int count, Guid playerId, string key, int[]? forbiddenOrder = null)
    {
        var order = HashOrder(count, playerId, key);
        if (count > 1 && forbiddenOrder is not null && order.SequenceEqual(forbiddenOrder))
            (order[0], order[1]) = (order[1], order[0]);
        return order;
    }

    static bool CheckBugLine(Activity activity, string[] choices)
    {
        if (choices.Length != 1 || activity.Answers.Length != 1) return false;
        return int.TryParse(NormalizeDigits(choices[0]).Trim(), NumberStyles.None, CultureInfo.InvariantCulture, out var selected) &&
               int.TryParse(activity.Answers[0], NumberStyles.None, CultureInfo.InvariantCulture, out var expected) &&
               selected == expected;
    }

    static bool CheckOrder(Activity activity, string[] choices)
    {
        if (choices.Length != activity.Options.Length) return false;
        if (activity.Answers.SequenceEqual(choices)) return true;
        if (activity.AcceptedAnswers.Length == 0) return false;
        var joined = string.Join(",", choices);
        return activity.AcceptedAnswers.Any(alt => string.Join(",", alt.Split(',', StringSplitOptions.TrimEntries)) == joined);
    }

    static bool CheckFillBlank(Activity activity, string draft)
    {
        var mode = activity.AnswerFormat switch
        {
            "number" => "number",
            "sql" => "sql",
            "http" => "http",
            "code" => "code",
            _ => "text"
        };
        var expected = mode == "code" && !string.IsNullOrWhiteSpace(activity.SolutionCode)
            ? activity.SolutionCode
            : activity.Solution;
        return MatchesTextOrCode(draft, expected, activity.AcceptedAnswers, mode);
    }

    static bool CheckRepair(Activity activity, string draft)
    {
        if (activity.MatchesReference(draft)) return true;
        var mode = string.IsNullOrWhiteSpace(activity.AnswerFormat) ? "code" : activity.AnswerFormat;
        var expected = !string.IsNullOrWhiteSpace(activity.SolutionCode) ? activity.SolutionCode : activity.Solution;
        return MatchesTextOrCode(draft, expected, activity.AcceptedAnswers, mode);
    }

    static string Canonical(string value, bool ignoreCase, bool preserveQuotedCase, bool isCode)
    {
        var normalized = NormalizeDigits(value).Replace("\r\n", "\n").Trim();
        if (isCode)
        {
            var lines = normalized.Split('\n')
                .Select(line => MultiSpace().Replace(line.Trim(), " "))
                .Where(line => line.Length > 0);
            normalized = string.Join("\n", lines);
        }
        else
        {
            normalized = normalized.Replace('\u200c', ' ').Replace('،', ',').Replace('؛', ';');
            normalized = MultiSpace().Replace(normalized, " ").Trim();
        }
        if (!ignoreCase) return normalized;
        return preserveQuotedCase ? LowerOutsideQuotes(normalized) : normalized.ToLowerInvariant();
    }

    static string LowerOutsideQuotes(string value)
    {
        var sb = new StringBuilder(value.Length);
        char quote = '\0';
        for (int i = 0; i < value.Length; i++)
        {
            var ch = value[i];
            if (quote == '\0')
            {
                if (ch is '\'' or '"') quote = ch;
                sb.Append(quote == '\0' ? char.ToLowerInvariant(ch) : ch);
            }
            else
            {
                sb.Append(ch);
                if (ch == '\\' && i + 1 < value.Length)
                    sb.Append(value[++i]);
                else if (ch == quote)
                {
                    if (i + 1 < value.Length && value[i + 1] == quote)
                        sb.Append(value[++i]);
                    else
                        quote = '\0';
                }
            }
        }
        return sb.ToString();
    }

    static string StripZwnj(string value) => MultiSpace().Replace(value.Replace(" ", ""), "");

    [GeneratedRegex(@"[ \t]+")]
    private static partial Regex MultiSpace();
}
