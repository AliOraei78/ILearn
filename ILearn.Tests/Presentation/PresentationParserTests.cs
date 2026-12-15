using System.Net;
using System.Xml.Linq;
using ILearn.Features.Study.Session;
using ILearn.Shared;
using Microsoft.AspNetCore.Components;
using Microsoft.AspNetCore.Components.Web;
using Microsoft.Extensions.DependencyInjection;
using Microsoft.Extensions.Logging;

namespace ILearn.Tests;

public sealed class PresentationParserTests
{
    [Fact]
    public void PrimmContentParserSplitsStagesSpoilersAndMapsTestPaths()
    {
        const string stage3Text = """
            ### ۱. بررسی ریشه (Investigate)
            لاگ درخواست را بررسی کن.

            ### ۲. اصلاح هدفمند (Modify)
            کوئری را به AsNoTracking تغییر بده.

            ### ۳. ساخت و انتقال (Make)
            یک تست یکپارچگی بنویس.
            """;

        Assert.True(PrimmContentParser.TrySplitPrimmStage3(stage3Text, out var investigate, out var modify, out var make));
        Assert.Contains("لاگ درخواست", investigate);
        Assert.Contains("AsNoTracking", modify);
        Assert.Contains("تست یکپارچگی", make);

        const string spoiler = """
            راه‌حل پیشنهادی با تنظیم دقیق کش.
            ### تست پذیرش
            ```csharp
            public sealed class CatalogCacheTests { }
            ```
            """;
        Assert.True(PrimmContentParser.TrySplitSpoilerSolutionAndTests(spoiler, out var sol, out var tests, out var className));
        Assert.Contains("راه‌حل پیشنهادی", sol);
        Assert.Contains("CatalogCacheTests", tests);
        Assert.Equal("CatalogCacheTests", className);

        Assert.Equal(
            "tests/ShopCore.Tests/Features/Catalog/CatalogCacheTests.cs",
            PrimmContentParser.TargetTestPath("src/ShopCore.Api/Features/Catalog/CacheEndpoint.cs", "CatalogCacheTests"));
        Assert.Equal(
            "tests/ShopCore.Tests/Features/Catalog/CatalogCacheInitialTests.cs",
            PrimmContentParser.InitialTestPath("src/ShopCore.Api/Features/Catalog/CacheEndpoint.cs", "CatalogCacheTests"));
    }

    [Fact]
    public void LearningMarkdownParserExtractsHeadingsListsBlockquotesAndParagraphs()
    {
        const string markdown = """
            ## عنوان اصلی

            پاراگراف توضیحی درس.

            - نکته اول
            - نکته دوم

            1. گام یک
            2. گام دو

            > نقل‌قول معماری
            """;

        var blocks = LearningMarkdownParser.ParseMarkdownBlocks(markdown);
        Assert.Equal(5, blocks.Count);
        Assert.Equal((MarkdownBlockKind.Heading, 2), (blocks[0].Kind, blocks[0].Level));
        Assert.Equal(MarkdownBlockKind.Paragraph, blocks[1].Kind);
        Assert.Equal(MarkdownBlockKind.UnorderedList, blocks[2].Kind);
        Assert.Equal(2, blocks[2].Lines.Count);
        Assert.Equal(MarkdownBlockKind.OrderedList, blocks[3].Kind);
        Assert.Equal(MarkdownBlockKind.Blockquote, blocks[4].Kind);
    }

    [Fact]
    public void StarterRepoTemplatesStayInSyncWithShopCoreProjects()
    {
        var repoRoot = FindRepoRoot();
        var apiCsproj = XDocument.Load(Path.Combine(repoRoot, "samples", "ShopCore", "src", "ShopCore.Api", "ShopCore.Api.csproj"));
        var testsCsproj = XDocument.Load(Path.Combine(repoRoot, "samples", "ShopCore", "tests", "ShopCore.Tests", "ShopCore.Tests.csproj"));

        var apiPackages = apiCsproj.Descendants("PackageReference")
            .Select(e => e.Attribute("Include")?.Value)
            .Where(v => !string.IsNullOrWhiteSpace(v))
            .Cast<string>()
            .ToArray();
        var builtInXunit = new HashSet<string>(StringComparer.OrdinalIgnoreCase)
        {
            "xunit", "Microsoft.NET.Test.Sdk", "xunit.runner.visualstudio"
        };
        var testPackages = testsCsproj.Descendants("PackageReference")
            .Select(e => e.Attribute("Include")?.Value)
            .Where(v => !string.IsNullOrWhiteSpace(v) && !builtInXunit.Contains(v!))
            .Cast<string>()
            .ToArray();

        Assert.NotEmpty(apiPackages);
        Assert.NotEmpty(testPackages);

        foreach (var pkg in apiPackages)
            Assert.Contains($"dotnet add src/ShopCore.Api/ShopCore.Api.csproj package {pkg}", StarterRepoTemplates.AllPackageCommands, StringComparison.Ordinal);

        foreach (var pkg in testPackages)
            Assert.Contains($"dotnet add tests/ShopCore.Tests/ShopCore.Tests.csproj package {pkg}", StarterRepoTemplates.AllPackageCommands, StringComparison.Ordinal);

        Assert.DoesNotContain("Testcontainers.PostgreSql", StarterRepoTemplates.AllPackageCommands, StringComparison.Ordinal);
        Assert.Contains("--format slnx", StarterRepoTemplates.InitRepoAndSolutionCommands, StringComparison.Ordinal);
        Assert.Contains("git init -b main", StarterRepoTemplates.InitRepoAndSolutionCommands, StringComparison.Ordinal);
        Assert.Contains("dotnet new gitignore", StarterRepoTemplates.InitRepoAndSolutionCommands, StringComparison.Ordinal);
        Assert.Contains("OrderCalculatorTests", StarterRepoTemplates.FirstTestRunCommands, StringComparison.Ordinal);
        Assert.Contains("DEV00Lab01InitialTests", StarterRepoTemplates.EffectiveCliSetup(null), StringComparison.Ordinal);
    }

    [Fact]
    public async Task LearningMarkdownParserProtectsCliFlagsAndRtlPunctuation()
    {
        var flagHtml = await RenderAsync(LearningMarkdownParser.RenderRichInline("دستور `dotnet restore --force` را اجرا کن."));
        Assert.Contains("<span class=\"no-break\">--force</span>", flagHtml, StringComparison.Ordinal);
        Assert.DoesNotContain("\u2011", flagHtml, StringComparison.Ordinal);

        var rtlParensHtml = await RenderAsync(LearningMarkdownParser.RenderRichInline("از بخش Extensions (`Ctrl + Shift + X`) نصب کن."));
        Assert.Contains("(\u200F<code class=\"inline-code\" dir=\"ltr\">Ctrl + Shift + X</code>\u200F)", rtlParensHtml, StringComparison.Ordinal);

        var rtlCommaHtml = await RenderAsync(LearningMarkdownParser.RenderBidiContent("مثل Qwen3، DeepSeek-R1 و مدل‌های Reasoning"));
        Assert.Contains("</bdi>\u200F، \u200F<bdi dir=\"ltr\">DeepSeek-R1</bdi>", rtlCommaHtml, StringComparison.Ordinal);

        var pureLtrHtml = await RenderAsync(LearningMarkdownParser.RenderRichInline("Run (`dotnet restore --force`) now."));
        Assert.DoesNotContain("\u200F", pureLtrHtml, StringComparison.Ordinal);
        Assert.Contains("<span class=\"no-break\">--force</span>", pureLtrHtml, StringComparison.Ordinal);
    }

    static async Task<string> RenderAsync(RenderFragment fragment)
    {
        await using var services = new ServiceCollection().AddLogging().BuildServiceProvider();
        await using var renderer = new HtmlRenderer(services, services.GetRequiredService<ILoggerFactory>());
        return await renderer.Dispatcher.InvokeAsync(async () =>
        {
            var output = await renderer.RenderComponentAsync<FragmentHost>(
                ParameterView.FromDictionary(new Dictionary<string, object?> { [nameof(FragmentHost.Content)] = fragment }));
            return WebUtility.HtmlDecode(output.ToHtmlString());
        });
    }

    sealed class FragmentHost : IComponent
    {
        RenderHandle renderHandle;
        [Parameter] public RenderFragment? Content { get; set; }
        public void Attach(RenderHandle handle) => renderHandle = handle;
        public Task SetParametersAsync(ParameterView parameters)
        {
            parameters.SetParameterProperties(this);
            renderHandle.Render(Content ?? (_ => { }));
            return Task.CompletedTask;
        }
    }

    static string FindRepoRoot()
    {
        var dir = new DirectoryInfo(AppContext.BaseDirectory);
        while (dir is not null)
        {
            if (File.Exists(Path.Combine(dir.FullName, "ILearn.Web.slnx")))
                return dir.FullName;
            dir = dir.Parent;
        }
        throw new DirectoryNotFoundException("Could not locate ILearn.Web.slnx above test output directory.");
    }
}
