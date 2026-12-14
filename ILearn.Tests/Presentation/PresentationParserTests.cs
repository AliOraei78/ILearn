using ILearn.Features.Study.Session;
using ILearn.Shared;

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
}
