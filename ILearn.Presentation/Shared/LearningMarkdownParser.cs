using System.Text.RegularExpressions;
using Microsoft.AspNetCore.Components;

namespace ILearn.Shared;

public enum MarkdownBlockKind { Heading, UnorderedList, OrderedList, Blockquote, Paragraph }

public sealed record MarkdownBlock(MarkdownBlockKind Kind, int Level, List<string> Lines);

/// <summary>Parses code blocks, pipe tables, markdown prose blocks, and mixed RTL/LTR Bidi spans.</summary>
public static class LearningMarkdownParser
{
    public static readonly Regex Blocks = new(
        @"```(?<language>[^\r\n]*)\r?\n(?<code>[\s\S]*?)```|^\|[^\r\n]+\|\r?\n\|[ \t]*(?:-{3,}[ \t]*\|[ \t]*)+\r?\n(?:\|[^\r\n]+\|(?:\r?\n|$))+",
        RegexOptions.Compiled | RegexOptions.Multiline);

    static readonly Regex HeadingLine = new(@"^(?<hashes>#{1,4})[ \t]+(?<text>.+?)[ \t]*#*$", RegexOptions.Compiled);
    static readonly Regex UnorderedItemLine = new(@"^[-*•][ \t]+(?<text>.+)$", RegexOptions.Compiled);
    static readonly Regex OrderedItemLine = new(@"^\d+[.)][ \t]+(?<text>.+)$", RegexOptions.Compiled);
    static readonly Regex BlockquoteLine = new(@"^>[ \t]?(?<text>.*)$", RegexOptions.Compiled);

    public static readonly Regex RichInlineRegex = new(
        @"(?<code>`[^`\r\n]+`)|(?<bold>\*\*(?=\S)(?:[^*\r\n]|\*(?!\*))+?(?<=\S)\*\*)|(?<italic>(?<![A-Za-z0-9_*])\*(?=\S)[^*\r\n]+?(?<=\S)\*(?![A-Za-z0-9_*]))",
        RegexOptions.Compiled);

    const string Word = "[A-Za-z0-9_]+";
    const string StringLiteral = @"(?:(?:\$@|@\$|@)""(?:[^""\r\n]|"""")*""|\$?""(?:[^""\\\r\n]|\\[^\r\n])*"")";
    const string CharacterLiteral = @"'(?:[^'\\\r\n]|\\.)+'";
    const string Escape = @"\\(?:u[0-9a-fA-F]{4}|U[0-9a-fA-F]{8}|x[0-9a-fA-F]{1,4}|[pP]\{[A-Za-z0-9_]+\}|[0-9A-Za-z\\'""?])";
    const string Parenthesized = $@"\((?:{StringLiteral}|{CharacterLiteral}|[^()'""\r\n\u0600-\u06ff]|\([^()\r\n\u0600-\u06ff]*\))*\)";
    const string Bracketed = @"\[[^\]\r\n\u0600-\u06ff]*\]";
    // Match the outer closing bracket only after any nested type arguments close.
    const string TypeArguments = @"<(?:[A-Za-z0-9_.,?()\[\] \t]|(?<typeDepth><)|(?<-typeDepth>>))*(?(typeDepth)(?!))>";
    const string CompoundOperator = @"(?:\?\?=?|&&|\|\||->>?|\#>>?|@>|<@|@@|::|<>|<<=?|>>=?|[<>!+*/%&|^=-]=|=>)";
    const string Operand = $@"(?:(?:\+\+|--|[-+.!~#])?{Word}|{StringLiteral}|{CharacterLiteral}|{Bracketed}|{Parenthesized}(?:{Word}|{Parenthesized})?)";
    const string PathSegment = @"(?:[A-Za-z0-9._~%\-]|\{[A-Za-z0-9_.:*?=\-]+\})+";
    const string Route = $@"(?:\.{{1,2}})?/{PathSegment}(?:/{PathSegment})*/?(?:\?[A-Za-z0-9._~%=&+\-]+)?(?<!\.)";
    const string WindowsPath = @"(?<![A-Za-z0-9_])(?:[A-Za-z]:\\+|\\\\[A-Za-z0-9._$-]+\\+)[A-Za-z0-9._$-]*(?:\\+[A-Za-z0-9._$-]+)*\\?";
    const string HttpMethod = @"(?:GET|HEAD|POST|PUT|PATCH|DELETE|OPTIONS)";
    const string Timestamp = @"[0-9]{4}-[0-9]{2}-[0-9]{2}[T ][0-9]{2}:[0-9]{2}(?::[0-9]{2}(?:\.[0-9]+)?)?(?:Z|[+-][0-9]{2}(?::?[0-9]{2})?)?";

    static readonly Regex Latin = new($@"
        `[^`\r\n]+` | [0-9۰-۹]+٪ |
        https?://[A-Za-z0-9._:%/?#=&+~-]+[A-Za-z0-9_/%#] | (?<![A-Za-z0-9_])(?:{HttpMethod}[ \t]+)?{Route} | {Timestamp} | {WindowsPath} |
        {Operand}(?:
            \+\+ | -- | (?:[.#-]|\?\.|\\+){Word} | [ \t]*{Parenthesized}
            | {TypeArguments} | {Bracketed} | [ \t]*\{{[^\r\n\u0600-\u06ff]*?\}}
            | [ \t]*(?:{CompoundOperator}|[<>+*/%&|^=?:-])[ \t]*{Operand}
            | [,;][ \t]*{Operand} | [+/#?!;] | [ \t]+(?!https?://|{HttpMethod}[ \t]+/){Word}
        )* | {Escape} | \+\+ | -- | \?: | // | /\* | \*/ | {CompoundOperator}",
        RegexOptions.Compiled | RegexOptions.IgnorePatternWhitespace);

    static readonly Regex InlineBacktick = new(@"`([^`\r\n]+)`", RegexOptions.Compiled);
    static readonly Regex CliFlagRegex = new(@"(?:(?<=^)|(?<=\s))(?:--[A-Za-z0-9][A-Za-z0-9-]*|-[A-Za-z][A-Za-z0-9-]*)", RegexOptions.Compiled);
    static readonly Regex PersianCharRegex = new(@"[\u0600-\u06ff]", RegexOptions.Compiled);
    static readonly Regex DoubleQuotedRegex = new(@"(?<!\\)""(?:\\.|[^""\\])*""", RegexOptions.Compiled);
    static readonly Regex EscapedDoubleQuotedRegex = new(@"\\""(?:\\\\.|[^""\\])*\\""", RegexOptions.Compiled);
    static readonly Regex CodeBidiSegmentRegex = new(
        @"(?<xml><!--[\s\S]*?-->)" +
        @"|(?<raw>""""""[\s\S]*?"""""")" +
        @"|(?<str>(?<!\\)""(?:\\.|[^""\\])*"")" +
        @"|(?<block>/\*[\s\S]*?\*/)" +
        @"|(?<line>(?<!:)//.*$|(?:(?<=^)|(?<=\s))#.*$|(?:(?<=^)|(?<=\s))--(?=\s|$).*$)",
        RegexOptions.Compiled);
    static readonly Regex PlainOutputBidiSegmentRegex = new(
        @"(?<str>(?<!\\)""(?:\\.|[^""\\])*"")" +
        @"|(?<line>(?<!:)//.*$)",
        RegexOptions.Compiled);
    static readonly Regex PlainOutputArrowLineRegex = new(
        @"^(?<prefix>[^\u0600-\u06ff]+?\s(?:<--|=>|->)[ \t]+)(?<rest>.+)$",
        RegexOptions.Compiled);

    public static List<MarkdownBlock> ParseMarkdownBlocks(string text)
    {
        var blocks = new List<MarkdownBlock>();
        var rawLines = text.Replace("\r\n", "\n", StringComparison.Ordinal).Split('\n');
        var i = 0;
        while (i < rawLines.Length)
        {
            var trimmed = rawLines[i].Trim();
            if (trimmed.Length == 0)
            {
                i++;
                continue;
            }

            if (HeadingLine.Match(trimmed) is { Success: true } headingMatch)
            {
                blocks.Add(new(MarkdownBlockKind.Heading, headingMatch.Groups["hashes"].Value.Length, [headingMatch.Groups["text"].Value]));
                i++;
                continue;
            }

            if (UnorderedItemLine.IsMatch(trimmed))
            {
                var items = CollectMatchingLines(rawLines, ref i, UnorderedItemLine);
                blocks.Add(new(MarkdownBlockKind.UnorderedList, 0, items));
                continue;
            }

            if (OrderedItemLine.IsMatch(trimmed))
            {
                var items = CollectMatchingLines(rawLines, ref i, OrderedItemLine);
                blocks.Add(new(MarkdownBlockKind.OrderedList, 0, items));
                continue;
            }

            if (BlockquoteLine.IsMatch(trimmed))
            {
                var lines = CollectMatchingLines(rawLines, ref i, BlockquoteLine);
                blocks.Add(new(MarkdownBlockKind.Blockquote, 0, lines));
                continue;
            }

            var paragraph = new List<string>();
            while (i < rawLines.Length)
            {
                var line = rawLines[i].Trim();
                if (line.Length == 0 ||
                    HeadingLine.IsMatch(line) ||
                    UnorderedItemLine.IsMatch(line) ||
                    OrderedItemLine.IsMatch(line) ||
                    BlockquoteLine.IsMatch(line))
                    break;
                paragraph.Add(rawLines[i].TrimEnd());
                i++;
            }
            if (paragraph.Count > 0)
                blocks.Add(new(MarkdownBlockKind.Paragraph, 0, paragraph));
        }
        return blocks;
    }

    public static string FirstCodeExcerpt(string text)
    {
        var first = Blocks.Matches(text).Cast<Match>()
            .FirstOrDefault(match => match.Groups["code"].Success && match.Groups["language"].Value.Trim() != "output");
        if (first is null) return "";
        var lines = first.Groups["code"].Value.TrimEnd().Split('\n');
        var excerpt = string.Join('\n', lines.Take(3).Select(line => line.TrimEnd('\r')));
        return lines.Length > 3 ? excerpt + "\n…" : excerpt;
    }

    public static string? CodeLabel(string language)
    {
        if (language.StartsWith("csharp-error ", StringComparison.Ordinal))
            return "خطای کامپایل " + language["csharp-error ".Length..];
        return language.ToLowerInvariant() switch
        {
            "csharp" or "cs" or "c#" or "cs-snippet" or "file-csharp" => "C#",
            "output" => "خروجی",
            "shell" or "bash" or "sh" or "zsh" => "ترمینال",
            "powershell" or "ps1" => "PowerShell",
            "xml" or "xaml" => "XML",
            "json" => "JSON",
            "sql" or "pgsql" or "tsql" => "SQL",
            "http" => "HTTP",
            "ini" => "INI",
            "js" or "javascript" => "JavaScript",
            "ts" or "typescript" => "TypeScript",
            "html" => "HTML",
            "css" => "CSS",
            "yaml" or "yml" => "YAML",
            "dockerfile" or "docker" => "Dockerfile",
            "python" or "py" => "Python",
            "diff" => "Diff",
            "text" or "plaintext" => "متن",
            _ => null
        };
    }

    public static string Direction(string value) =>
        value.Any(c => c is >= '\u0600' and <= '\u06ff') ? "rtl" : "ltr";

    // Native select options cannot contain <bdi>.
    public static string Isolate(string value) =>
        Latin.Replace(value, match => "\u2066" + FragmentText(match) + "\u2069");

    public static MatchCollection MatchBidiSegments(string value) => Latin.Matches(value);

    public static string FragmentText(Match match)
    {
        var text = InlineBacktick.Replace(match.Value, "$1");
        return text.EndsWith('٪')
            ? string.Concat(text.Select(c => c is >= '0' and <= '9' ? (char)('۰' + c - '0') : c))
            : text;
    }

    public static RenderFragment RenderProse(string text) => builder =>
    {
        foreach (var block in ParseMarkdownBlocks(text))
        {
            switch (block.Kind)
            {
                case MarkdownBlockKind.Heading:
                    builder.OpenElement(10, "p");
                    builder.AddAttribute(11, "class", $"md-heading md-h{block.Level}");
                    builder.AddContent(12, RenderRichInline(block.Lines[0]));
                    builder.CloseElement();
                    break;
                case MarkdownBlockKind.UnorderedList:
                    RenderList(builder, "ul", block.Lines);
                    break;
                case MarkdownBlockKind.OrderedList:
                    RenderList(builder, "ol", block.Lines);
                    break;
                case MarkdownBlockKind.Blockquote:
                    RenderLineContainer(builder, "blockquote", "md-quote", block.Lines);
                    break;
                default:
                    RenderLineContainer(builder, "p", "md-paragraph", block.Lines);
                    break;
            }
        }
    };

    public static RenderFragment RenderRichInline(string value, bool allowBold = true, bool allowItalic = true) =>
        RenderRichInlineCore(value, allowBold, allowItalic, Direction(value) == "rtl");

    static RenderFragment RenderRichInlineCore(string value, bool allowBold, bool allowItalic, bool isRtl) => builder =>
    {
        var position = 0;
        foreach (Match match in RichInlineRegex.Matches(value))
        {
            if (match.Index > position)
                builder.AddContent(0, RenderBidiContentCore(value[position..match.Index], isRtl));

            if (match.Groups["code"].Success)
            {
                var codeText = match.Value[1..^1];
                var prevChar = match.Index > 0 ? value[match.Index - 1] : '\0';
                var nextIndex = match.Index + match.Length;
                var nextChar = nextIndex < value.Length ? value[nextIndex] : '\0';
                if (isRtl && prevChar == '(')
                    builder.AddContent(9, "\u200F");
                builder.OpenElement(10, "code");
                builder.AddAttribute(11, "class", "inline-code");
                builder.AddAttribute(12, "dir", "ltr");
                builder.AddContent(13, RenderInlineCodeText(codeText));
                builder.CloseElement();
                if (isRtl && nextChar is ')' or '،')
                    builder.AddContent(14, "\u200F");
            }
            else if (allowBold && match.Groups["bold"].Success)
            {
                builder.OpenElement(20, "strong");
                builder.AddContent(21, RenderRichInlineCore(match.Value[2..^2], allowBold: false, allowItalic: allowItalic, isRtl));
                builder.CloseElement();
            }
            else if (allowItalic && match.Groups["italic"].Success)
            {
                builder.OpenElement(25, "em");
                builder.AddContent(26, RenderRichInlineCore(match.Value[1..^1], allowBold: allowBold, allowItalic: false, isRtl));
                builder.CloseElement();
            }
            else
            {
                builder.AddContent(30, RenderBidiContentCore(match.Value, isRtl));
            }
            position = match.Index + match.Length;
        }
        if (position < value.Length)
            builder.AddContent(40, RenderBidiContentCore(value[position..], isRtl));
    };

    static RenderFragment RenderInlineCodeText(string codeText) => builder =>
    {
        var position = 0;
        foreach (Match match in CliFlagRegex.Matches(codeText))
        {
            if (match.Index > position)
                builder.AddContent(0, codeText[position..match.Index]);
            builder.OpenElement(1, "span");
            builder.AddAttribute(2, "class", "no-break");
            builder.AddContent(3, match.Value);
            builder.CloseElement();
            position = match.Index + match.Length;
        }
        if (position < codeText.Length)
            builder.AddContent(4, codeText[position..]);
    };

    public static RenderFragment RenderBidiContent(string value) =>
        RenderBidiContentCore(value, Direction(value) == "rtl");

    /// <summary>Renders code lines keeping code LTR while isolating Persian comment, string, and output segments inside &lt;bdi dir="rtl"&gt;.</summary>
    public static RenderFragment RenderCodeWithBidiComments(string? code, bool treatPlainPersianLinesAsRtl = false) => builder =>
    {
        if (string.IsNullOrEmpty(code)) return;
        if (!PersianCharRegex.IsMatch(code))
        {
            builder.AddContent(0, code);
            return;
        }

        var lines = code.Replace("\r\n", "\n", StringComparison.Ordinal).Split('\n');
        for (var i = 0; i < lines.Length; i++)
        {
            if (i > 0) builder.AddContent(1, "\n");
            var line = lines[i];
            if (!PersianCharRegex.IsMatch(line))
            {
                builder.AddContent(2, line);
                continue;
            }

            var segmentRegex = treatPlainPersianLinesAsRtl ? PlainOutputBidiSegmentRegex : CodeBidiSegmentRegex;
            if (treatPlainPersianLinesAsRtl && !segmentRegex.IsMatch(line))
            {
                if (PlainOutputArrowLineRegex.Match(line) is { Success: true } arrowMatch &&
                    PersianCharRegex.IsMatch(arrowMatch.Groups["rest"].Value))
                {
                    builder.AddContent(3, arrowMatch.Groups["prefix"].Value);
                    EmitRtlBdi(builder, arrowMatch.Groups["rest"].Value);
                    continue;
                }
                var indentLen = line.Length - line.TrimStart().Length;
                if (indentLen > 0) builder.AddContent(3, line[..indentLen]);
                EmitRtlBdi(builder, line[indentLen..]);
                continue;
            }

            var pos = 0;
            foreach (Match m in segmentRegex.Matches(line))
            {
                if (!PersianCharRegex.IsMatch(m.Value)) continue;
                if (m.Index > pos) builder.AddContent(4, line[pos..m.Index]);

                if (m.Groups["xml"].Success)
                {
                    var inner = m.Value[4..^3];
                    var trimmedInner = inner.Trim();
                    var leadLen = inner.IndexOf(trimmedInner, StringComparison.Ordinal);
                    builder.AddContent(11, "<!--" + inner[..leadLen]);
                    EmitRtlBdi(builder, trimmedInner);
                    builder.AddContent(12, inner[(leadLen + trimmedInner.Length)..] + "-->");
                }
                else if (m.Groups["raw"].Success)
                {
                    builder.AddContent(13, "\"\"\"");
                    EmitQuotedSegments(builder, m.Value[3..^3], DoubleQuotedRegex, "\"");
                    builder.AddContent(14, "\"\"\"");
                }
                else if (m.Groups["str"].Success)
                {
                    var innerStr = m.Value[1..^1];
                    builder.AddContent(5, "\"");
                    if (innerStr.Contains("\\\"", StringComparison.Ordinal) && EscapedDoubleQuotedRegex.IsMatch(innerStr))
                        EmitQuotedSegments(builder, innerStr, EscapedDoubleQuotedRegex, "\\\"");
                    else
                        EmitRtlBdi(builder, innerStr);
                    builder.AddContent(6, "\"");
                }
                else if (m.Groups["block"].Success)
                {
                    var inner = m.Value[2..^2];
                    var trimmedInner = inner.Trim();
                    var leadLen = inner.IndexOf(trimmedInner, StringComparison.Ordinal);
                    builder.AddContent(7, "/*" + inner[..leadLen]);
                    EmitRtlBdi(builder, trimmedInner);
                    builder.AddContent(8, inner[(leadLen + trimmedInner.Length)..] + "*/");
                }
                else
                {
                    var prefixLen = m.Value.StartsWith("//", StringComparison.Ordinal) || m.Value.StartsWith("--", StringComparison.Ordinal) ? 2 : 1;
                    var afterPrefix = m.Value[prefixLen..];
                    var trimmed = afterPrefix.TrimStart();
                    var wsLen = afterPrefix.Length - trimmed.Length;
                    builder.AddContent(9, m.Value[..prefixLen] + afterPrefix[..wsLen]);
                    EmitRtlBdi(builder, trimmed);
                }

                pos = m.Index + m.Length;
            }

            if (pos < line.Length)
                builder.AddContent(10, line[pos..]);
        }
    };

    static void EmitQuotedSegments(
        Microsoft.AspNetCore.Components.Rendering.RenderTreeBuilder builder,
        string inner,
        Regex quoteRegex,
        string delimiter)
    {
        var pos = 0;
        var delimLen = delimiter.Length;
        foreach (Match q in quoteRegex.Matches(inner))
        {
            if (!PersianCharRegex.IsMatch(q.Value)) continue;
            if (q.Index > pos) EmitRawGap(builder, inner[pos..q.Index]);
            builder.AddContent(15, delimiter);
            EmitRtlBdi(builder, q.Value[delimLen..^delimLen]);
            builder.AddContent(16, delimiter);
            pos = q.Index + q.Length;
        }
        if (pos < inner.Length) EmitRawGap(builder, inner[pos..]);
    }

    static void EmitRawGap(Microsoft.AspNetCore.Components.Rendering.RenderTreeBuilder builder, string gap)
    {
        if (PersianCharRegex.IsMatch(gap)) EmitRtlBdi(builder, gap);
        else builder.AddContent(17, gap);
    }

    static void EmitRtlBdi(Microsoft.AspNetCore.Components.Rendering.RenderTreeBuilder builder, string text)
    {
        if (text.Length == 0) return;
        builder.OpenElement(20, "bdi");
        builder.AddAttribute(21, "dir", "rtl");
        var position = 0;
        foreach (Match match in MatchBidiSegments(text))
        {
            if (match.Index > position)
                builder.AddContent(22, text[position..match.Index]);
            builder.OpenElement(23, "bdi");
            builder.AddAttribute(24, "dir", "ltr");
            builder.AddContent(25, FragmentText(match));
            builder.CloseElement();
            position = match.Index + match.Length;
        }
        if (position < text.Length)
            builder.AddContent(26, text[position..]);
        builder.CloseElement();
    }

    static RenderFragment RenderBidiContentCore(string value, bool isRtl) => builder =>
    {
        var position = 0;
        foreach (Match match in MatchBidiSegments(value))
        {
            var gap = value[position..match.Index];
            if (isRtl && position > 0 && gap.Contains('،') && gap.All(c => c == '،' || char.IsWhiteSpace(c)))
                builder.AddContent(0, "\u200F" + gap + "\u200F");
            else
                builder.AddContent(0, gap);
            builder.OpenElement(1, "bdi");
            builder.AddAttribute(2, "dir", "ltr");
            builder.AddContent(3, FragmentText(match));
            builder.CloseElement();
            position = match.Index + match.Length;
        }
        builder.AddContent(4, value[position..]);
    };

    static List<string> CollectMatchingLines(string[] rawLines, ref int index, Regex pattern)
    {
        var items = new List<string>();
        while (index < rawLines.Length && pattern.Match(rawLines[index].Trim()) is { Success: true } m)
        {
            items.Add(m.Groups["text"].Value);
            index++;
        }
        return items;
    }

    static void RenderList(Microsoft.AspNetCore.Components.Rendering.RenderTreeBuilder builder, string tagName, List<string> items)
    {
        builder.OpenElement(20, tagName);
        builder.AddAttribute(21, "class", "md-list");
        foreach (var item in items)
        {
            builder.OpenElement(22, "li");
            builder.AddContent(23, RenderRichInline(item));
            builder.CloseElement();
        }
        builder.CloseElement();
    }

    static void RenderLineContainer(Microsoft.AspNetCore.Components.Rendering.RenderTreeBuilder builder, string tagName, string cssClass, List<string> lines)
    {
        builder.OpenElement(40, tagName);
        builder.AddAttribute(41, "class", cssClass);
        for (var j = 0; j < lines.Count; j++)
        {
            if (j > 0) builder.AddContent(42, "\n");
            builder.AddContent(43, RenderRichInline(lines[j]));
        }
        builder.CloseElement();
    }
}
