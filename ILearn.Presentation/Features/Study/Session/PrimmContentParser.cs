using System.Text.RegularExpressions;

namespace ILearn.Features.Study.Session;

/// <summary>Splits PRIMM lab markdown stages and acceptance-test sections and resolves ShopCore test file paths.</summary>
public static class PrimmContentParser
{
    public static readonly (string Key, string Label)[] MicroCheckpointSteps =
    [
        ("predict", "Predict: پیش‌بینی نوشته شد"),
        ("run", "Run: تست اولیه اجرا و رفتار غافلگیرکننده مشاهده شد"),
        ("investigate", "Investigate: ریزآزمایش‌های کشف ریشه انجام شد"),
        ("modify", "Modify: کد اولیه اصلاح و تست هدف سبز شد"),
        ("make", "Make: مسئلهٔ تازه در ShopCore پیاده‌سازی و تست شد")
    ];

    public static readonly (string Key, string Label)[] CrisisCheckpointSteps =
    [
        .. MicroCheckpointSteps,
        ("readme", "Document: خلاصهٔ آزمایش یا Mini-ADR ثبت شد")
    ];

    public static bool TrySplitPrimmStage3(string? text, out string investigate, out string modify, out string make)
    {
        investigate = "";
        modify = "";
        make = "";
        if (string.IsNullOrWhiteSpace(text)) return false;

        const string h1 = "### ۱. بررسی ریشه (Investigate)";
        const string h2 = "### ۲. اصلاح هدفمند (Modify)";
        const string h3 = "### ۳. ساخت و انتقال (Make)";

        int i1 = text.IndexOf(h1, StringComparison.Ordinal);
        int i2 = text.IndexOf(h2, StringComparison.Ordinal);
        int i3 = text.IndexOf(h3, StringComparison.Ordinal);
        if (i1 < 0 || i2 <= i1 || i3 <= i2) return false;

        investigate = text[(i1 + h1.Length)..i2].Trim();
        modify = text[(i2 + h2.Length)..i3].Trim();
        make = text[(i3 + h3.Length)..].Trim();
        return investigate.Length > 0 && modify.Length > 0 && make.Length > 0;
    }

    public static bool TrySplitSpoilerSolutionAndTests(string? spoiler, out string solutionMd, out string testsMd, out string testClassName)
    {
        solutionMd = "";
        testsMd = "";
        testClassName = "";
        if (string.IsNullOrWhiteSpace(spoiler)) return false;

        int testIdx = spoiler.IndexOf("### تست", StringComparison.Ordinal);
        if (testIdx <= 0) return false;

        solutionMd = spoiler[..testIdx].Trim();
        testsMd = spoiler[testIdx..].Trim();
        var match = Regex.Match(testsMd, @"public\s+(?:sealed\s+)?class\s+([A-Za-z0-9_]+Tests)\b");
        testClassName = match.Success ? match.Groups[1].Value : "LabTests";
        return solutionMd.Length > 0 && testsMd.Length > 0;
    }

    public static string TargetTestPath(string isolatedModulePath, string testClassName)
    {
        var normalized = (isolatedModulePath ?? "").Replace('\\', '/').Trim('/');
        if (normalized.StartsWith("src/ShopCore.Api/", StringComparison.Ordinal))
            normalized = "tests/ShopCore.Tests/" + normalized["src/ShopCore.Api/".Length..];
        else if (!normalized.StartsWith("tests/ShopCore.Tests/", StringComparison.Ordinal))
            normalized = "tests/ShopCore.Tests";
        var lastSlash = normalized.LastIndexOf('/');
        if (lastSlash > 0 && normalized.EndsWith(".cs", StringComparison.OrdinalIgnoreCase))
            normalized = normalized[..lastSlash];
        return $"{normalized}/{testClassName}.cs";
    }

    public static string InitialTestPath(string isolatedModulePath, string testClassName)
    {
        var targetPath = TargetTestPath(isolatedModulePath, testClassName);
        var initialName = testClassName.EndsWith("Tests", StringComparison.Ordinal)
            ? testClassName[..^"Tests".Length] + "InitialTests"
            : testClassName + "InitialTests";
        var lastSlash = targetPath.LastIndexOf('/');
        return lastSlash > 0 ? $"{targetPath[..lastSlash]}/{initialName}.cs" : $"{initialName}.cs";
    }

    public static string ArchetypeLabel(LabArchetype archetype) => archetype switch
    {
        LabArchetype.TechniqueVsWithout => "مقایسهٔ با/بدون تکنیک",
        LabArchetype.BugAndFix => "تشخیص و اصلاح باگ",
        LabArchetype.PerformanceBenchmark => "بنچمارک و کارایی",
        LabArchetype.ComparisonXY => "مقایسهٔ X در برابر Y",
        _ => "آزمایش عملی"
    };
}
