using System.Net;
using ILearn.Shared;
using Microsoft.AspNetCore.Components;
using Microsoft.AspNetCore.Components.Web;
using Microsoft.Extensions.DependencyInjection;
using Microsoft.Extensions.Logging;

namespace ILearn.Tests;

public class LearningTextTests
{
    [Fact]
    public void FolioUsesOnlyTheFirstThreeLinesOfTheFirstCodeExample()
    {
        const string text = "درس\r\n```output\r\nنتیجه\r\n```\r\n```csharp\r\nvar points = 3;\r\nvar saved = points;\r\npoints = 8;\r\nConsole.WriteLine(saved);\r\n```";
        Assert.Equal("var points = 3;\nvar saved = points;\npoints = 8;\n…", LearningText.FirstCodeExcerpt(text));
        Assert.Empty(LearningText.FirstCodeExcerpt("درس\n```output\n۳\n```"));
    }

    static async Task<string> Render(string text, bool richMarkdown = false, Func<string, Task<bool>>? copyCode = null)
    {
        await using var services = new ServiceCollection().AddLogging().BuildServiceProvider();
        await using var renderer = new HtmlRenderer(services, services.GetRequiredService<ILoggerFactory>());
        return await renderer.Dispatcher.InvokeAsync(async () =>
        {
            var parameters = new Dictionary<string, object?> { ["Text"] = text };
            if (richMarkdown) parameters["RichMarkdown"] = true;
            if (copyCode is not null) parameters["CopyCode"] = copyCode;
            return (await renderer.RenderComponentAsync<LearningText>(ParameterView.FromDictionary(parameters))).ToHtmlString();
        });
    }

    [Fact]
    public async Task PersianProseAndLatinFragmentsKeepIndependentDirections()
    {
        var html = WebUtility.HtmlDecode(await Render("تغییر Console به console در C# درست نیست."));
        Assert.Contains("dir=\"rtl\"", html);
        Assert.Contains("<bdi dir=\"ltr\">Console</bdi>", html);
        Assert.Contains("<bdi dir=\"ltr\">C#</bdi>", html);
    }

    [Fact]
    public async Task IdentifiersAndArithmeticKeepTheirLogicalOrder()
    {
        var html = WebUtility.HtmlDecode(await Render("سؤال C001-03 و حاصل 9 - 2 و مقدار -1 را بررسی کن."));
        Assert.Contains("<bdi dir=\"ltr\">C001-03</bdi>", html);
        Assert.Contains("<bdi dir=\"ltr\">9 - 2</bdi>", html);
        Assert.Contains("<bdi dir=\"ltr\">-1</bdi>", html);
    }

    [Theory]
    [InlineData("var count = 2;")]
    [InlineData("count = \"two\"")]
    [InlineData("Console.WriteLine(\"سلام\");")]
    [InlineData("sum += i; i++")]
    [InlineData("public int[] Items { get; }")]
    [InlineData("++count")]
    [InlineData("count++")]
    [InlineData("int first = n--;")]
    [InlineData("(double)(7 / 2)")]
    [InlineData("(double)7 / 2")]
    [InlineData("met ? 9 : 4")]
    [InlineData("ready || ++tries > 2")]
    [InlineData("cached ??= Load()")]
    [InlineData("0 ?? 5 = 0")]
    [InlineData("/books/7?available=true&limit=2")]
    [InlineData("GET /books/7?available=true&limit=2")]
    [InlineData("GET /reports/{year:int}")]
    [InlineData("/v2/books/{id:guid}/preview")]
    [InlineData("/openapi/{documentName}.json")]
    [InlineData("../Worker/Worker.csproj")]
    [InlineData("https://localhost:5081/books/7")]
    [InlineData("2025-03-10 00:15+03:30")]
    [InlineData("2025-03-10T23:50:10.123-04:00")]
    [InlineData("metadata ->> 'subtitle' IS NOT NULL")]
    [InlineData("tags @> ARRAY['space','guide']")]
    [InlineData("metadata #>> '{format,name}'")]
    [InlineData("text::jsonb")]
    [InlineData("note <> 'new'")]
    [InlineData("int?")]
    [InlineData("player?.Name ?? \"نامشخص\"")]
    [InlineData("++")]
    [InlineData("?:")]
    [InlineData(@"\t")]
    [InlineData(@"\u0628")]
    [InlineData(@"\z")]
    [InlineData(@"\p{L}")]
    [InlineData(@"A\tB")]
    [InlineData(@"C:\foo")]
    [InlineData(@"C:\labs\lesson-02\")]
    [InlineData(@"\\lab\share\notes.txt")]
    [InlineData(@"src\Program.cs")]
    [InlineData("'('")]
    [InlineData("[..^1]")]
    [InlineData("flags >>= 2")]
    [InlineData("/*")]
    [InlineData("Expression<Func<int, bool>>")]
    [InlineData("Task<Task<T>>")]
    [InlineData("Task<(SendOrPostCallback Run, object? State)>")]
    [InlineData("Crate<>")]
    [InlineData("$\"Cannot save {slot}\"")]
    [InlineData("@\"He said \"\"Start\"\"\"")]
    public async Task CodePunctuationStaysInsideTheLatinRun(string code)
    {
        var html = WebUtility.HtmlDecode(await Render($"دستور {code}؛ سپس توضیح فارسی."));
        Assert.Contains("dir=\"rtl\"", html);
        Assert.Contains($"<bdi dir=\"ltr\">{code}</bdi>؛", html);
    }

    [Fact]
    public async Task PercentagesStayTogetherAndUsePersianDigits()
    {
        var html = WebUtility.HtmlDecode(await Render("درستی پاسخ: 100٪"));
        Assert.Contains("<bdi dir=\"ltr\">۱۰۰٪</bdi>", html);
    }

    [Fact]
    public async Task ProtocolFragmentsKeepTheirDirectionAfterAnEnglishWord()
    {
        var html = WebUtility.HtmlDecode(await Render("برای curl GET /books/7 و curl https://localhost:5081/books/7."));
        Assert.Contains("<bdi dir=\"ltr\">GET /books/7</bdi>", html);
        Assert.Contains("<bdi dir=\"ltr\">https://localhost:5081/books/7</bdi>.", html);
        html = WebUtility.HtmlDecode(await Render("گزارش را از GET /reports/{year:int}. بخوان."));
        Assert.Contains("<bdi dir=\"ltr\">GET /reports/{year:int}</bdi>.", html);
    }

    [Fact]
    public void NativeOptionsIsolateCodeWithoutChangingTheUnderlyingAnswer()
    {
        Assert.Equal("برای \u2066int?\u2069، نتیجهٔ \u2066n ?? 5 = 0\u2069 است.",
            LearningText.Isolate("برای int?، نتیجهٔ `n ?? 5 = 0` است."));
        Assert.Equal("مسیر \u2066GET /books/7\u2069", LearningText.Isolate("مسیر GET /books/7"));
        Assert.Equal("مسیر \u2066GET /reports/{year:int}\u2069", LearningText.Isolate("مسیر GET /reports/{year:int}"));
        Assert.Equal("مسیر \u2066C:\\foo\u2069", LearningText.Isolate(@"مسیر C:\foo"));
    }

    [Fact]
    public async Task FencedCodeIsLtrAndUntrustedMarkupIsNeverExecuted()
    {
        var html = await Render("توضیح\n```csharp\nConsole.WriteLine(4 + 6);\n```\n<img src=x onerror=alert(1)>");
        Assert.Contains("<pre tabindex=\"0\" dir=\"ltr\"><code>Console.WriteLine(4 + 6);</code></pre>", WebUtility.HtmlDecode(html));
        Assert.DoesNotContain("<img", html);
        Assert.Contains("&lt;", html);
    }

    [Fact]
    public async Task TeachingTableAndOutputAreDistinguishableInRightToLeftText()
    {
        var html = WebUtility.HtmlDecode(await Render(
            "ردگیری\n| گام | مقدار |\n| --- | --- |\n| قبل | x = 2 |\n```output\n2\n```"));
        Assert.Contains("<th scope=\"col\">گام</th>", html);
        Assert.Contains("<td><bdi dir=\"ltr\">x = 2</bdi></td>", html);
        Assert.Contains("<figcaption class=\"muted\">خروجی</figcaption>", html);
        Assert.Contains("<pre tabindex=\"0\" dir=\"ltr\"><code>2</code></pre>", html);
    }

    [Fact]
    public async Task RichMarkdownRendersStructureCodeAliasesCopyButtonsAndEncodesHtml()
    {
        const string markdown = """
            ### عنوان مهم
            این **نکتهٔ `Main`** است.
            - مورد اول
            - مورد دوم
            1. گام یک
            > نقل‌قول

            ```cs
            Console.WriteLine(1);
            ```

            ```bash
            echo ok
            ```

            ```js
            const x = 1;
            ```
            <img src=x onerror=alert(1)>
            """;

        var rawHtml = await Render(markdown, richMarkdown: true, copyCode: _ => Task.FromResult(true));
        var html = WebUtility.HtmlDecode(rawHtml);
        Assert.Contains("<p class=\"md-heading md-h3\">عنوان مهم</p>", html);
        Assert.Contains("<strong>نکتهٔ <code class=\"inline-code\" dir=\"ltr\">Main</code></strong>", html);
        Assert.Contains("<ul class=\"md-list\"><li>مورد اول</li><li>مورد دوم</li></ul>", html);
        Assert.Contains("<ol class=\"md-list\"><li>گام یک</li></ol>", html);
        Assert.Contains("<blockquote class=\"md-quote\">نقل‌قول</blockquote>", html);
        Assert.Contains("<figcaption class=\"muted\"><bdi dir=\"ltr\">C#</bdi></figcaption>", html);
        Assert.Contains("<figcaption class=\"muted\">ترمینال</figcaption>", html);
        Assert.Contains("<figcaption class=\"muted\"><bdi dir=\"ltr\">JavaScript</bdi></figcaption>", html);
        Assert.Contains("class=\"tutor-code-copy-btn\"", html);
        Assert.DoesNotContain("<img", rawHtml);
        Assert.Contains("&lt;", rawHtml);

        var plainHtml = WebUtility.HtmlDecode(await Render("**bold** `code`", richMarkdown: false));
        Assert.DoesNotContain("<strong>", plainHtml);

        var italicHtml = WebUtility.HtmlDecode(await Render("*تأکید مهم `Span<T>`* در متن؛ نه `2 * 3 * 4`", richMarkdown: true));
        Assert.Contains("<em>تأکید مهم <code class=\"inline-code\" dir=\"ltr\">Span&lt;T&gt;</code></em>", italicHtml.Replace("<code class=\"inline-code\" dir=\"ltr\">Span<T></code>", "<code class=\"inline-code\" dir=\"ltr\">Span&lt;T&gt;</code>"));
    }

    [Fact]
    public async Task InlineRichMarkdownRendersBoldItalicAndInlineCode()
    {
        await using var services = new ServiceCollection().AddLogging().BuildServiceProvider();
        await using var renderer = new HtmlRenderer(services, services.GetRequiredService<ILoggerFactory>());
        var html = WebUtility.HtmlDecode(await renderer.Dispatcher.InvokeAsync(async () =>
        {
            var parameters = new Dictionary<string, object?>
            {
                ["Text"] = "برتری **`record`** و *تأکید* در `C#`",
                ["Inline"] = true,
                ["RichMarkdown"] = true,
            };
            return (await renderer.RenderComponentAsync<LearningText>(ParameterView.FromDictionary(parameters))).ToHtmlString();
        }));
        Assert.Contains("is-markdown", html);
        Assert.Contains("<strong><code class=\"inline-code\" dir=\"ltr\">record</code></strong>", html);
        Assert.Contains("<em>تأکید</em>", html);
    }

    [Fact]
    public async Task ParenthesizedBackticksStripInIsolateAndRenderRichInMarkdownMode()
    {
        var isolated = LearningText.Isolate("نقش کاربر (`admin`) و (`foreach` / `MoveNext`)");
        Assert.DoesNotContain("`", isolated);
        Assert.Contains("admin", isolated);

        var plainParenthesized = WebUtility.HtmlDecode(await Render("نقش (`admin`) و (`foreach` / `MoveNext`)", richMarkdown: false));
        Assert.DoesNotContain("`", plainParenthesized);
        Assert.Contains("<bdi dir=\"ltr\">(admin)</bdi>", plainParenthesized);

        var richHtml = WebUtility.HtmlDecode(await Render("نقش کاربر (`admin`) و **نکته**", richMarkdown: true));
        Assert.DoesNotContain("`", richHtml);
        Assert.DoesNotContain("**", richHtml);
        Assert.Contains("<code class=\"inline-code\" dir=\"ltr\">admin</code>", richHtml);
        Assert.Contains("<strong>نکته</strong>", richHtml);
    }
}
