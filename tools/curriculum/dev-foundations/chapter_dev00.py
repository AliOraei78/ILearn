"""Authoritative chapter definition for DEV00 (Terminal, File System & .NET 10 CLI)."""
from __future__ import annotations

import sys
from pathlib import Path

TOOLS_PARENT = Path(__file__).resolve().parents[1]
if str(TOOLS_PARENT) not in sys.path:
    sys.path.insert(0, str(TOOLS_PARENT))

from modular_v4_common import make_lab

DEV00_LAB_01_INIT = """namespace ShopCore.Api.Features.Foundations;

public static class ProjectManifestInspector
{
    public static string NormalizeCiPath(string rawPath)
    {
        return rawPath.Replace('/', '\\\\');
    }

    public static bool ShouldIgnoreInGit(string relativePath)
    {
        return relativePath == "bin/";
    }

    public static string ClassifyCsprojLine(string xmlLine)
    {
        if (xmlLine.Contains("Reference", StringComparison.Ordinal))
            return "package-ref";

        return "setting";
    }
}
"""

DEV00_LAB_01_INIT_TESTS = """using ShopCore.Api.Features.Foundations;
using Xunit;

namespace ShopCore.Tests.Features.Foundations;

public sealed class DEV00Lab01InitialTests
{
    [Fact]
    public void ObservesCurrentPathIgnoreAndXmlLineOutput()
    {
        string path = ProjectManifestInspector.NormalizeCiPath("samples\\\\ShopCore//src/ShopCore.Api/");
        Assert.Contains("\\\\", path);

        Assert.False(ProjectManifestInspector.ShouldIgnoreInGit("src/ShopCore.Api/bin/Debug/net10.0/ShopCore.Api.dll"));

        string role = ProjectManifestInspector.ClassifyCsprojLine("<ProjectReference Include=\\"..\\\\ShopCore.Domain\\\\ShopCore.Domain.csproj\\" />");
        Assert.Equal("package-ref", role);
    }
}
"""

DEV00_LAB_01_REF = """namespace ShopCore.Api.Features.Foundations;

public static class ProjectManifestInspector
{
    public static string NormalizeCiPath(string rawPath)
    {
        if (string.IsNullOrWhiteSpace(rawPath))
            return "";

        string normalized = rawPath.Replace('\\\\', '/').Trim();
        normalized = normalized.Replace("//", "/").Replace("//", "/");

        return normalized.Trim('/');
    }

    public static bool ShouldIgnoreInGit(string relativePath)
    {
        string normalized = "/" + NormalizeCiPath(relativePath) + "/";
        if (normalized == "//")
            return false;

        if (normalized.Contains("/bin/", StringComparison.OrdinalIgnoreCase))
            return true;
        if (normalized.Contains("/obj/", StringComparison.OrdinalIgnoreCase))
            return true;
        if (normalized.Contains("/.vs/", StringComparison.OrdinalIgnoreCase))
            return true;

        return normalized.EndsWith("/.env/", StringComparison.OrdinalIgnoreCase)
            || normalized.Contains("/.env.", StringComparison.OrdinalIgnoreCase);
    }

    public static string ClassifyCsprojLine(string xmlLine)
    {
        if (xmlLine.Contains("<ProjectReference", StringComparison.OrdinalIgnoreCase))
            return "project-ref";
        if (xmlLine.Contains("<PackageReference", StringComparison.OrdinalIgnoreCase))
            return "package-ref";
        if (xmlLine.Contains("<TargetFramework", StringComparison.OrdinalIgnoreCase))
            return "target-framework";

        return "other";
    }
}
"""

DEV00_LAB_01_TESTS = """using ShopCore.Api.Features.Foundations;
using Xunit;

namespace ShopCore.Tests.Features.Foundations;

public sealed class DEV00Lab01Tests
{
    [Fact]
    public void NormalizesCiPathWithoutBackslashesOrDoubleSlashes()
    {
        string path = ProjectManifestInspector.NormalizeCiPath("samples\\\\ShopCore//src/ShopCore.Api/");
        Assert.Equal("samples/ShopCore/src/ShopCore.Api", path);
    }

    [Fact]
    public void IgnoresNestedBuildArtifactsAndEnvSecretsWhileKeepingSourceFiles()
    {
        Assert.True(ProjectManifestInspector.ShouldIgnoreInGit("src/ShopCore.Api/bin/Debug/net10.0/ShopCore.Api.dll"));
        Assert.True(ProjectManifestInspector.ShouldIgnoreInGit("src\\\\ShopCore.Api\\\\obj\\\\project.assets.json"));
        Assert.True(ProjectManifestInspector.ShouldIgnoreInGit("src/ShopCore.Api/.env"));
        Assert.True(ProjectManifestInspector.ShouldIgnoreInGit("src/ShopCore.Api/.env.production"));
        Assert.False(ProjectManifestInspector.ShouldIgnoreInGit("src/ShopCore.Api/ShopCore.Api.csproj"));
        Assert.False(ProjectManifestInspector.ShouldIgnoreInGit("src/ShopCore.Api/EnvironmentSettings.cs"));
    }

    [Fact]
    public void DistinguishesProjectReferencePackageReferenceAndTargetFramework()
    {
        Assert.Equal("project-ref", ProjectManifestInspector.ClassifyCsprojLine("<ProjectReference Include=\\"..\\\\ShopCore.Api\\\\ShopCore.Api.csproj\\" />"));
        Assert.Equal("package-ref", ProjectManifestInspector.ClassifyCsprojLine("<PackageReference Include=\\"Npgsql.EntityFrameworkCore.PostgreSQL\\" Version=\\"10.*\\" />"));
        Assert.Equal("target-framework", ProjectManifestInspector.ClassifyCsprojLine("<TargetFramework>net10.0</TargetFramework>"));
    }
}
"""

DEV00_LAB_02_INIT = """namespace ShopCore.Api.Features.Foundations;

public static class CliWorkflowPlanner
{
    public static string[] BuildCiCommands(
        string solutionPath,
        string appProjectPath,
        string testProjectPath,
        bool selfContained,
        string runtimeId)
    {
        return
        [
            $"dotnet build {appProjectPath} --no-restore",
            $"dotnet restore {solutionPath}",
            $"dotnet test {appProjectPath} --no-build",
            $"dotnet publish {appProjectPath} -c Debug",
        ];
    }

    public static bool ShouldStopPipeline(int exitCode)
    {
        return false;
    }

    public static string ClassifyArtifact(string filePath)
    {
        if (filePath.EndsWith(".dll", StringComparison.OrdinalIgnoreCase))
            return "binary";

        return "other";
    }
}
"""

DEV00_LAB_02_INIT_TESTS = """using ShopCore.Api.Features.Foundations;
using Xunit;

namespace ShopCore.Tests.Features.Foundations;

public sealed class DEV00Lab02InitialTests
{
    [Fact]
    public void ObservesCurrentCliStepsExitHandlingAndArtifactLabel()
    {
        string[] steps = CliWorkflowPlanner.BuildCiCommands(
            "ShopCore.slnx",
            "src/ShopCore.Api/ShopCore.Api.csproj",
            "tests/ShopCore.Tests/ShopCore.Tests.csproj",
            selfContained: false,
            runtimeId: "");

        Assert.Equal("dotnet build src/ShopCore.Api/ShopCore.Api.csproj --no-restore", steps[0]);
        Assert.False(CliWorkflowPlanner.ShouldStopPipeline(1));
        Assert.Equal("other", CliWorkflowPlanner.ClassifyArtifact("bin/Release/net10.0/ShopCore.Api.deps.json"));
    }
}
"""

DEV00_LAB_02_REF = """namespace ShopCore.Api.Features.Foundations;

public static class CliWorkflowPlanner
{
    public static string[] BuildCiCommands(
        string solutionPath,
        string appProjectPath,
        string testProjectPath,
        bool selfContained,
        string runtimeId)
    {
        string sln = solutionPath.Replace('\\\\', '/').Trim();
        string appProj = appProjectPath.Replace('\\\\', '/').Trim();
        string testProj = testProjectPath.Replace('\\\\', '/').Trim();

        if (!selfContained)
        {
            return
            [
                $"dotnet restore {sln}",
                $"dotnet build {sln} --no-restore -c Release",
                $"dotnet test {testProj} --no-build -c Release",
                $"dotnet publish {appProj} --no-build -c Release --self-contained false",
            ];
        }

        string rid = runtimeId.Trim();
        if (rid.Length == 0)
            return [];

        return
        [
            $"dotnet test {testProj} -c Release",
            $"dotnet restore {appProj} -r {rid}",
            $"dotnet build {appProj} --no-restore -c Release -r {rid}",
            $"dotnet publish {appProj} --no-build -c Release --self-contained true -r {rid}",
        ];
    }

    public static bool ShouldStopPipeline(int exitCode)
    {
        return exitCode != 0;
    }

    public static string ClassifyArtifact(string filePath)
    {
        string path = "/" + filePath.Replace('\\\\', '/').Trim().Trim('/');
        if (path.EndsWith(".deps.json", StringComparison.OrdinalIgnoreCase))
            return "deps-manifest";
        if (path.EndsWith(".runtimeconfig.json", StringComparison.OrdinalIgnoreCase))
            return "runtime-config";
        if (path.EndsWith("/project.assets.json", StringComparison.OrdinalIgnoreCase))
            return "nuget-assets";
        if (path.Contains("/obj/", StringComparison.OrdinalIgnoreCase))
            return "intermediate";
        if (path.Contains("/bin/", StringComparison.OrdinalIgnoreCase))
            return "binary";

        return "other";
    }
}
"""

DEV00_LAB_02_TESTS = """using ShopCore.Api.Features.Foundations;
using Xunit;

namespace ShopCore.Tests.Features.Foundations;

public sealed class DEV00Lab02Tests
{
    [Fact]
    public void BuildsOrderedFrameworkDependentCiStepsFromSolution()
    {
        string[] steps = CliWorkflowPlanner.BuildCiCommands(
            "ShopCore.slnx",
            "src/ShopCore.Api/ShopCore.Api.csproj",
            "tests/ShopCore.Tests/ShopCore.Tests.csproj",
            selfContained: false,
            runtimeId: "");

        Assert.Equal("dotnet restore ShopCore.slnx", steps[0]);
        Assert.Equal("dotnet build ShopCore.slnx --no-restore -c Release", steps[1]);
        Assert.Equal("dotnet test tests/ShopCore.Tests/ShopCore.Tests.csproj --no-build -c Release", steps[2]);
        Assert.Equal("dotnet publish src/ShopCore.Api/ShopCore.Api.csproj --no-build -c Release --self-contained false", steps[3]);
    }

    [Fact]
    public void RunsTestsBeforeRidSpecificPublishToPreventNetsdk1047()
    {
        string[] steps = CliWorkflowPlanner.BuildCiCommands(
            "ShopCore.slnx",
            "src/ShopCore.Api/ShopCore.Api.csproj",
            "tests/ShopCore.Tests/ShopCore.Tests.csproj",
            selfContained: true,
            runtimeId: "linux-x64");

        Assert.Equal("dotnet test tests/ShopCore.Tests/ShopCore.Tests.csproj -c Release", steps[0]);
        Assert.Equal("dotnet restore src/ShopCore.Api/ShopCore.Api.csproj -r linux-x64", steps[1]);
        Assert.Equal("dotnet build src/ShopCore.Api/ShopCore.Api.csproj --no-restore -c Release -r linux-x64", steps[2]);
        Assert.Equal("dotnet publish src/ShopCore.Api/ShopCore.Api.csproj --no-build -c Release --self-contained true -r linux-x64", steps[3]);

        Assert.Empty(CliWorkflowPlanner.BuildCiCommands(
            "ShopCore.slnx",
            "src/ShopCore.Api/ShopCore.Api.csproj",
            "tests/ShopCore.Tests/ShopCore.Tests.csproj",
            selfContained: true,
            runtimeId: ""));
    }

    [Fact]
    public void StopsPipelineOnNonZeroExitCodeAndClassifiesArtifacts()
    {
        Assert.False(CliWorkflowPlanner.ShouldStopPipeline(0));
        Assert.True(CliWorkflowPlanner.ShouldStopPipeline(1));
        Assert.True(CliWorkflowPlanner.ShouldStopPipeline(2));

        Assert.Equal("deps-manifest", CliWorkflowPlanner.ClassifyArtifact("bin/Release/net10.0/ShopCore.Api.deps.json"));
        Assert.Equal("runtime-config", CliWorkflowPlanner.ClassifyArtifact("bin/Release/net10.0/ShopCore.Api.runtimeconfig.json"));
        Assert.Equal("nuget-assets", CliWorkflowPlanner.ClassifyArtifact("src/ShopCore.Api/obj/project.assets.json"));
        Assert.Equal("intermediate", CliWorkflowPlanner.ClassifyArtifact("src/ShopCore.Api/obj/Release/net10.0/ShopCore.Api.dll"));
        Assert.Equal("binary", CliWorkflowPlanner.ClassifyArtifact("src/ShopCore.Api/bin/Release/net10.0/ShopCore.Api.dll"));
    }
}
"""


def build_dev00() -> dict:
    lab01 = make_lab(
        "DEV00-LAB-01",
        "تحلیل مسیر پروژه، قواعد gitignore و خطوط .csproj در ShopCore",
        "MicroLab",
        "BugAndFix",
        14,
        1,
        "src/ShopCore.Api/Features/Foundations/ProjectManifestInspector.cs",
        [0, 1],
        "فقط `.NET 10 SDK` و `xunit` بدون نیاز به Docker؛ علامت `[Fact]` یک آزمون خودکار است، `Assert.Equal`/`Assert.True` مقدار مورد انتظار را با خروجی مقایسه می‌کنند و `\\\\` درون رشتهٔ C# یعنی یک `\\` واقعی.",
        "پیش از اجرای تست، خروجی سه متد `NormalizeCiPath`، `ShouldIgnoreInGit` و `ClassifyCsprojLine` را روی کد اولیه حدس بزن: کدام جداکننده در مسیر خروجی می‌آید، فایل زیرپوشهٔ `bin/` مجاز می‌ماند یا رد می‌شود، و سطر دارای ProjectReference چه برچسبی می‌گیرد؟",
        DEV00_LAB_01_INIT,
        "تست `DEV00Lab01InitialTests` سبز می‌شود و نشان می‌دهد مسیر خروجی دارای `\\` است، فایل داخل پوشهٔ `bin/` رد نمی‌شود (`false`)، و تگ `ProjectReference` به اشتباه `package-ref` گزارش می‌شود.",
        "",
        DEV00_LAB_01_REF,
        DEV00_LAB_01_TESTS,
        initial_tests=DEV00_LAB_01_INIT_TESTS,
        investigate_steps=[
            "در ترمینال داخل پوشهٔ `samples/ShopCore` سه دستور `dotnet --list-sdks`، `dotnet list src/ShopCore.Api/ShopCore.Api.csproj package` و `cat Directory.Build.props` (در PowerShell: `Get-Content Directory.Build.props`) را اجرا کن و ببین چرا `<TargetFramework>` به‌جای `ShopCore.Api.csproj` داخل `Directory.Build.props` قرار دارد.",
            "در فایل `DEV00Lab01InitialTests.cs` روی خط `Assert.False` موقتاً به‌جای پوشهٔ `bin/` مسیر `src/ShopCore.Api/obj/project.assets.json` را قرار بده و دستور `Assert.False` را به `Assert.True` عوض کن؛ سپس با `dotnet test tests/ShopCore.Tests --filter DEV00Lab01InitialTests` ببین پیام شکست تست (`Expected: True, Actual: False`) چطور نشان می‌دهد کد اولیه `obj/` را نشناخته است.",
        ],
        modify_task=(
            "در فایل `src/ShopCore.Api/Features/Foundations/ProjectManifestInspector.cs` سه متد را فقط با دستورهای سادهٔ رشته (`Replace`، `Trim`، `Contains`، `EndsWith`) و شرط `if` اصلاح کن: "
            "(۱) `NormalizeCiPath` بک‌اسلش و اسلش‌های تکراری را به `/` تمیز تبدیل کند و `/` ابتدا و انتها را بردارد، "
            "(۲) `ShouldIgnoreInGit` هر مسیری با پوشهٔ `bin`، `obj`، `.vs` یا فایل `.env`/`.env.*` را با هر عمق و جداکننده‌ای `true` برگرداند (بدون رد کردن فایل‌های کد مثل `EnvironmentSettings.cs`)، و "
            "(۳) `ClassifyCsprojLine` سطرهای `<ProjectReference`، `<PackageReference` و `<TargetFramework` را دقیق از هم تفکیک کند."
        ),
        make_challenge=(
            "در مخزن `ShopCore` ابتدا فایل `tests/ShopCore.Tests/ShopCore.Tests.csproj` را باز کن و تگ واقعی `<ProjectReference>` را ببین؛ سپس در `src/ShopCore.Api/Features/Foundations/ProjectManifestInspector.cs` متد آمادهٔ زیر را اضافه کن و از `tests/ShopCore.Tests/Features/Foundations/DEV00Lab01Tests.cs` با `[Fact]` صدا بزن و با `dotnet test tests/ShopCore.Tests --filter DEV00Lab01Tests` تأیید کن:\n\n"
            "```csharp\npublic static bool IsSolutionManifest(string fileName) =>\n"
            "    fileName.EndsWith(\".slnx\", StringComparison.OrdinalIgnoreCase)\n"
            "    || fileName.EndsWith(\".csproj\", StringComparison.OrdinalIgnoreCase);\n```"
        ),
        trap_test="اگر توسعه‌دهنده برای سادگی بنویسد `Contains(\"env\")` یا `Contains(\".env\")` چه تفاوتی پیش می‌آید؟ `Contains(\"env\")` حتی فایل کد `EnvironmentSettings.cs` را اشتباهاً مسدود می‌کند و `Contains(\".env\")` فایل الگوی مجاز `config.env.template` را می‌اندازد.",
        failure_mode="هاردکد کردن `\\` یا استفاده از `Path.Combine(\"samples/ShopCore\", \"/src\")` روی لینوکس یا وقتی بخش دوم با `/` شروع شود، مسیر را می‌شکند یا بخش اول را دور می‌ریزد.",
        test_filter="DEV00Lab01Tests",
    )

    lab02 = make_lab(
        "DEV00-LAB-02",
        "مقایسهٔ زنجیرهٔ بیلد و انتشار Debug/Release و FDD/SCD در ShopCore",
        "MicroLab",
        "ComparisonXY",
        15,
        2,
        "src/ShopCore.Api/Features/Foundations/CliWorkflowPlanner.cs",
        [2, 3],
        "فقط `.NET 10 SDK` و `xunit` بدون نیاز به Docker؛ در C# عبارت `[...]` آرایهٔ فهرست دستورها و `$\"...\"` قرار دادن نام فایل درون متن است، و هر `[Fact]` نتیجهٔ متد را با `Assert.Equal`/`Assert.True` بررسی می‌کند.",
        "پیش از اجرا پیش‌بینی کن در `CliWorkflowPlanner`: عنصر اول خروجی `BuildCiCommands` چیست، آیا `ShouldStopPipeline(1)` روی خطای `1` متوقف می‌شود، و `ClassifyArtifact` برای فایل مانیفست deps.json چه برچسبی برمی‌گرداند؟",
        DEV00_LAB_02_INIT,
        "تست `DEV00Lab02InitialTests` سبز می‌شود و نشان می‌دهد دستور `build --no-restore` پیش از `restore` آمده، `ShouldStopPipeline(1)` مقدار `false` برمی‌گرداند و فایل مانیفست با برچسب `other` شناخته می‌شود.",
        "",
        DEV00_LAB_02_REF,
        DEV00_LAB_02_TESTS,
        initial_tests=DEV00_LAB_02_INIT_TESTS,
        investigate_steps=[
            "در ترمینال داخل `samples/ShopCore` دستور `dotnet build ShopCore.slnx -c Release` را اجرا کن و با `ls src/ShopCore.Api/bin/Release/net10.0` (یا `dir`) فایل‌های `ShopCore.Api.deps.json`، `ShopCore.Api.runtimeconfig.json` و `.pdb` را ببین.",
            "حالا `dotnet clean ShopCore.slnx -c Release` بزن و بلافاصله ببین آیا فایل `src/ShopCore.Api/obj/project.assets.json` پاک شده یا همچنان سر جایش است؛ سپس `dotnet restore ShopCore.slnx --force` را اجرا کن.",
            "در محیط ایزوله یا کپی تمرینی، ترتیب `dotnet restore src/ShopCore.Api/ShopCore.Api.csproj -r win-x64` -> `dotnet build ... --no-restore -c Release -r win-x64` -> `dotnet test tests/ShopCore.Tests/ShopCore.Tests.csproj -c Release` -> `dotnet publish src/ShopCore.Api/ShopCore.Api.csproj --no-build -c Release --self-contained true -r win-x64` را اجرا کن و ببین پیام خطای نهایی در کنسول چیست.",
        ],
        modify_task=(
            "فایل `src/ShopCore.Api/Features/Foundations/CliWorkflowPlanner.cs` را اصلاح کن تا: "
            "(۱) در حالت `FDD` چهار فرمان با پایهٔ سولوشن به‌ترتیب `restore <sln> -> build <sln> --no-restore -c Release -> test <testProj> --no-build -c Release -> publish <appProj> --no-build -c Release --self-contained false` تولید شوند، "
            "(۲) در حالت `SCD` (با `runtimeId` غیرخالی) ابتدا `dotnet test <testProj> -c Release` اجرا شود تا تداخل `RestoreRecursive` رخ ندهد و سپس `-r <rid>` یکسان روی `restore`، `build --no-restore` و `publish --no-build` بیاید (اگر `runtimeId` خالی بود `[]` برگردد)، "
            "(۳) `ShouldStopPipeline` برای هر `exitCode != 0` مقدار `true` برگرداند، و "
            "(۴) `ClassifyArtifact` فایل‌های `deps-manifest`، `runtime-config`، `nuget-assets`، `intermediate` و `binary` را دقیق برچسب بزند."
        ),
        make_challenge=(
            "در ترمینال `samples/ShopCore` یک بار `dotnet build ShopCore.slnx -c Debug` و یک بار `dotnet build ShopCore.slnx -c Release` بزن و خروجی پوشه‌های `bin/Debug/net10.0` و `bin/Release/net10.0` را مقایسه کن؛ سپس متد زیر را به `src/ShopCore.Api/Features/Foundations/CliWorkflowPlanner.cs` اضافه کن و در `tests/ShopCore.Tests/Features/Foundations/DEV00Lab02Tests.cs` با `[Fact]` و `dotnet test tests/ShopCore.Tests --filter DEV00Lab02Tests` تأیید کن:\n\n"
            "```csharp\npublic static bool RequiresForceRestore(string artifactRole) =>\n"
            "    artifactRole == \"nuget-assets\";\n```"
        ),
        anti_pattern="هدف قرار دادن پروژهٔ API به‌جای پروژهٔ تست در `dotnet test` (یا زدن `dotnet test --no-build` وقتی فقط API بیلد شده) یا اجرا نکردن تست‌ها قبل از `restore -r` باعث خطای `NETSDK1047` و باگ CI می‌شود.",
        tradeoff="اگر `--no-build` می‌زنی باید همهٔ پروژه‌های درگیر در همان پیکربندی و `RID` قبلاً `restore` و `build` شده باشند؛ همچنین روی پروژه‌های دارای EF Core مثل `ShopCore` نباید `-p:PublishTrimmed=true` را بدون آماده‌سازی Reflection فعال کرد چون با `IL2026` می‌شکند.",
        test_filter="DEV00Lab02Tests",
    )

    sessions = [
        {
            "Title": "ترمینال، فایل‌سیستم، مسیرها، PATH و کد خروج (Exit Code)",
            "Goal": "کار عملی با دستورهای پایهٔ ترمینال، تفکیک مسیر مطلق و نسبی، عیب‌یابی PATH و خواندن Exit Code در PowerShell/Bash/CMD و CI.",
            "ResumeIndex": 0,
            "SessionType": "Lesson",
            "EstimatedMinutes": 13,
            "Practice": None,
            "ActivityIds": [],
            "IsDeprecated": False,
            "Text": """### ۱. دستورات پایهٔ ترمینال برای شروع از صفر

در محیط سرور و خط لوله‌های خودکار (`CI`) دکمه‌های گرافیکی وجود ندارد؛ برنامه‌نویس بک‌اند مخزن را از طریق **ترمینال** مدیریت می‌کند. در `VS Code` می‌توانی ترمینال را با میانبر `Ctrl + ~` (دکمهٔ بالای `Tab` / زیر `Esc`) یا از منوی `Terminal -> New Terminal` باز کنی.

| هدف روزمره | در PowerShell (پیش‌فرض ویندوز) | در Bash (لینوکس / مک / Git Bash) | در CMD ویندوز |
|---|---|---|---|
| دیدن پوشهٔ فعلی | `Get-Location` یا `pwd` | `pwd` | `cd` |
| دیدن فهرست فایل‌ها | `ls` یا `dir` | `ls` | `dir` |
| ورود / برگشت یک پله | `cd samples/ShopCore` و `cd ..` | `cd samples/ShopCore` و `cd ..` | `cd samples\\ShopCore` و `cd ..` |
| ساخت پوشه / خواندن فایل | `mkdir src` و `Get-Content app.cs` | `mkdir src` و `cat app.cs` | `mkdir src` و `type app.cs` |

```bash
# نمونهٔ کار واقعی برای رسیدن به پروژهٔ ShopCore از ریشهٔ مخزن ILearn:
pwd
ls samples
cd samples/ShopCore
ls
```

```output
E:\\Products\\ILearn
ShopCore
Directory: E:\\Products\\ILearn\\samples\\ShopCore
ShopCore.slnx   Directory.Build.props   README.md   docker-compose.yml   src   tests
```

### ۲. مسیر مطلق در برابر نسبی و متغیر `PATH`

* **مسیر مطلق (`Absolute Path`):** از ریشهٔ سیستم شروع می‌شود (مثل `E:\\Products\\ILearn\\samples\\ShopCore` در ویندوز یا `/app/ShopCore` در لینوکس). اگر مسیر مطلق یا بک‌اسلش ویندوزی (`\\`) را در کد یا اسکریپت `CI` هاردکد کنی، روی کامپیوتر هم‌تیمی و سرور لینوکس می‌شکند.
* **مسیر نسبی (`Relative Path`):** نسبت به پوشهٔ فعلی معنا دارد (مثل `src/ShopCore.Api/ShopCore.Api.csproj`). یک نقطه `.` یعنی همین پوشه و دو نقطه `..` یعنی یک سطح بالاتر. در `.NET` متد `Path.Combine` فقط برای ترکیب بخش‌های **بدون اسلش ابتدایی** مناسب است و مسیرهای `CI` همیشه با `/` یکسان می‌شوند.
* **متغیر محیطی `PATH`:** وقتی تایپ می‌کنی `dotnet --info`، سیستم‌عامل پوشه‌های فهرست‌شده در `PATH` را می‌گردد. اگر پس از نصب SDK خطای «فرمان شناخته نشد» گرفتی، ترمینال را ببند و دوباره باز کن یا مسیر نصب SDK را در `PATH` بررسی کن.

### ۳. کد خروج (`Exit Code`) و دامِ مهلک `|| true`

هر دستوری پس از پایان، یک عدد مخفی برمی‌گرداند: **`0` یعنی موفق** و **هر عدد غیرصفر (`1`, `2`, ...) یعنی خطا**. ترمینال و سرورهای `CI` تنها از روی همین عدد تشخیص می‌دهند بیلد یا تست شکست خورده است.

```bash
# بررسی نسخه و کد خروج در لینوکس/مک (Bash) و ویندوز (PowerShell / CMD)
dotnet --list-sdks
echo $?             # در Bash (عدد 0 یعنی موفق)
echo $LASTEXITCODE  # در PowerShell برای فرمان‌های خارجی مثل dotnet
echo %ERRORLEVEL%   # در CMD ویندوز

# تلهٔ خطرناک در اسکریپت‌های CI:
dotnet test tests/ShopCore.Tests/ShopCore.Tests.csproj || true
```

قرار دادن **`|| true`** در انتهای دستور تست در Bash باعث می‌شود حتی اگر ۵۰ تست قرمز شوند، `Exit Code` به اجبار `0` شود و خط لوله به اشتباه ادامه پیدا کند!""",
            "CommonMistake": "هاردکد کردن مسیر ویندوزی مثل `samples\\ShopCore\\src` در اسکریپت‌های CI یا گذاشتن `|| true` بعد از `dotnet test` که باعث می‌شود کد شکسته با وضعیت ظاهراً موفق منتشر شود.",
        },
        {
            "Title": "SDK در برابر Runtime، ساختار .slnx، .csproj و dotnet run app.cs در .NET 10",
            "Goal": "تفکیک .NET SDK از Runtime، خواندن واقعی XML پروژه (.slnx، .csproj، Directory.Build.props) و JSON تنظیمات (global.json)، و اجرای تک‌فایل app.cs در .NET 10.",
            "ResumeIndex": 1,
            "SessionType": "Lesson",
            "EstimatedMinutes": 13,
            "Practice": None,
            "ActivityIds": [],
            "IsDeprecated": False,
            "Text": """### ۱. تفاوت حیاتی `.NET SDK` و `.NET Runtime`

* **`.NET SDK`:** جعبه ابزار کامل ساخت نرم‌افزار؛ شامل کامپایلر `C#`، موتور بیلد `MSBuild`، مدیر بستهٔ `NuGet`، فرمان‌های `dotnet CLI` **و** خود Runtime است. جای آن روی لپ‌تاپ برنامه‌نویس و سرور Build است.
* **`.NET Runtime`:** فقط موتور سبک اجرای برنامهٔ ازپیش‌کامپایل‌شده است؛ شامل `CLR` (محیط اجرای مشترک دات‌نت)، `JIT` (تبدیل لحظه‌ای کد میانی به زبان ماشین پردازنده)، `GC` (بازیافت خودکار حافظه) و کتابخانه‌های پایه (`BCL`) است.

| پرسش مصاحبه | `.NET SDK` | `.NET Runtime` |
|---|---|---|
| قابلیت کامپایل (`build` / `publish`) | دارد | ندارد |
| قابلیت اجرای `ShopCore.Api.dll` | دارد | دارد |
| انتخاب استاندارد سرور پروداکشن | خیر (حجم زیاد و سطح حملهٔ بیشتر) | **بله** (ایمیج سبک و امن `aspnet`) |

### ۲. ساختار سولوشن و پروژه در `.NET 10` (نمونه‌های واقعی `ShopCore`)

در `.NET 10` فایل XML ساده و خوانای **`.slnx`** جایگزین پیش‌فرض `.sln` قدیمی شده است تا دیگر `GUID`های تکراری در تیم باعث تعارض Git نشوند (`dotnet new sln` خودش `.slnx` می‌سازد و `dotnet sln old.sln migrate` نسخهٔ قدیمی را تبدیل می‌کند). فایل `.csproj` سبک SDK نیز خودکار تمام `.cs`های پوشه را می‌خواند.

```xml
<!-- ShopCore.slnx (فرمت جدید .NET 10 بدون GUID) -->
<Solution>
  <Folder Name="/src/">
    <Project Path="src/ShopCore.Api/ShopCore.Api.csproj" />
  </Folder>
  <Folder Name="/tests/">
    <Project Path="tests/ShopCore.Tests/ShopCore.Tests.csproj" />
  </Folder>
</Solution>
```

```xml
<!-- Directory.Build.props واقعی در ریشهٔ samples/ShopCore (به ارث برده شده در همهٔ پروژه‌ها) -->
<Project>
  <PropertyGroup>
    <TargetFramework>net10.0</TargetFramework>
    <ImplicitUsings>enable</ImplicitUsings>
    <Nullable>enable</Nullable>
  </PropertyGroup>
</Project>
```

```json
{
  "sdk": {
    "version": "10.0.100",
    "rollForward": "latestFeature"
  }
}
```

فایل **`global.json`** نسخهٔ SDK تیم را قفل می‌کند، **`Directory.Build.props`** ویژگی‌های مشترک (مثل `TargetFramework` و `Nullable` و در صورت نیاز `TreatWarningsAsErrors` یا تعریف آن داخل هر `.csproj`) را بدون تکرار به همهٔ پروژه‌ها می‌دهد، و **`Directory.Packages.props`** نسخهٔ پکیج‌های `NuGet` را در کل سولوشن متمرکز (`CPM`) می‌کند.

### ۳. اجرای تک‌فایل در `.NET 10`: `dotnet run app.cs`

از `.NET 10` برای اسکریپت‌های سریع یا تمرین اول‌بار می‌توانی بدون ساخت `.csproj` یک فایل مستقل اجرا کنی و با `#:package` کتابخانه اضافه کنی. نکتهٔ مهم: `dotnet run app.cs` به‌طور پیش‌فرض `<PublishAot>true</PublishAot>` دارد که با `#:property PublishAot=false` قابل خاموش کردن است و هر وقت پروژه بزرگ شد با `dotnet project convert app.cs` به پروژهٔ کامل تبدیل می‌شود.

```csharp
#:package Humanizer@2.14.1
#:property PublishAot=false
using Humanizer;

Console.WriteLine("order-status-ready".Humanize());
```

```output
Order status ready
```""",
            "CommonMistake": "نصب `.NET SDK` کامل روی سرورهای پروداکشن به‌جای `Runtime`، یا تکرار دستی `<TargetFramework>` و نسخهٔ پکیج‌ها داخل ده‌ها `.csproj` به‌جای `Directory.Build.props` و `Directory.Packages.props`.",
        },
        {
            "Title": "ProjectReference در برابر NuGet، پوشه‌های bin/obj و dotnet restore --force",
            "Goal": "تشخیص ProjectReference از PackageReference در XML، درک محتوای دقیق bin/ و obj/، فرق dotnet clean با dotnet restore --force، و خواندن deps.json و runtimeconfig.json.",
            "ResumeIndex": 2,
            "SessionType": "Lesson",
            "EstimatedMinutes": 13,
            "Practice": None,
            "ActivityIds": [],
            "IsDeprecated": False,
            "Text": """### ۱. تفاوت `ProjectReference` و `PackageReference` (`NuGet`)

در فایل `.csproj` دو مدل ارجاع وابستگی می‌بینی:

```xml
<Project Sdk="Microsoft.NET.Sdk">
  <ItemGroup>
    <ProjectReference Include="..\\..\\src\\ShopCore.Api\\ShopCore.Api.csproj" />
    <PackageReference Include="xunit" Version="2.*" />
    <PackageReference Include="Microsoft.NET.Test.Sdk" Version="18.*" />
  </ItemGroup>
</Project>
```

* **`ProjectReference`:** وقتی دو پروژه داخل **یک سولوشن** هستند و هم‌زمان توسعه می‌یابند (مثل اتصال `ShopCore.Tests` به `ShopCore.Api`). هر ویرایش در پروژهٔ مرجع بلافاصله با بیلد بعدی در دسترس است.
* **`PackageReference` (`NuGet`):** برای استفاده از کتابخانه‌های آماده یا اشتراک کد بین تیم‌ها و ریپوهای مستقل با نسخه‌بندی دقیق. فرمان `dotnet add package Npgsql` آن را به `.csproj` اضافه می‌کند و `dotnet list package` کل درخت پکیج‌ها را نشان می‌دهد. تمام فایل‌های دانلودشده در کش سراسری ماشین (مثل `~/.nuget/packages`) ذخیره می‌شوند تا تکراری دانلود نشوند.

### ۲. پوشه‌های `bin/` و `obj/`، فایل `.gitignore` و تفاوت `clean` با `restore --force`

| پوشه | محتوای واقعی | چرا نباید در Git باشد |
|---|---|---|
| `obj/` | خروجی میانی کامپایل و فایل **`project.assets.json`** (نقشهٔ وابستگی‌های NuGet) | خودکار برای هر ماشین تولید می‌شود و حجم ریپو را بالا می‌برد |
| `bin/` | خروجی نهایی کامپایل‌شده (`.dll`، تنظیمات اجرایی و وابستگی‌ها) | قابل بازساخت از کد است؛ در Git باعث تعارض همیشگی می‌شود |

```gitignore
bin/
obj/
.vs/
.env
.env.*
```

**یک نکتهٔ کلیدی مصاحبه که خیلی‌ها اشتباه می‌کنند:** پس از تغییر Branch در Git که نسخهٔ `PackageReference` تغییر کرده، دستور **`dotnet clean` فایل `obj/project.assets.json` را پاک نمی‌کند** و فقط فایل‌های کامپایل‌شدهٔ تنظیم فعلی (`Debug` به صورت پیش‌فرض) را حذف می‌کند. برای بازسازی گراف پکیج‌های NuGet باید **`dotnet restore --force`** بزنی (یا پوشه‌های `bin/` و `obj/` را کامل حذف و از نو `restore` کنی).

### ۳. فایل‌های `runtimeconfig.json` و `deps.json` کنار خروجی `bin/`

```json
{
  "runtimeOptions": {
    "tfm": "net10.0",
    "framework": {
      "name": "Microsoft.AspNetCore.App",
      "version": "10.0.0"
    }
  }
}
```

* **`runtimeconfig.json`:** به هاست `dotnet` می‌گوید برنامه با کدام نسخه و نوع Runtime (مثلاً `Microsoft.AspNetCore.App`) و چه تنظیمات GC بالا بیاید.
* **`deps.json`:** فهرست کامل تمام `.dll`ها و گراف دقیق نسخه‌های `NuGet` است تا در لحظهٔ اجرا (`dotnet ShopCore.Api.dll`) هیچ اسمبلی گم نشود.

```output
src/ShopCore.Api/bin/Release/net10.0/
  ├── ShopCore.Api.dll
  ├── ShopCore.Api.deps.json
  ├── ShopCore.Api.runtimeconfig.json
  └── ShopCore.Api.pdb
```""",
            "CommonMistake": "تصور اینکه `dotnet clean` گراف پکیج‌های `obj/project.assets.json` را پس از تعویض Branch پاک می‌کند (باید `dotnet restore --force` زد)، یا کامیت کردن `bin/`، `obj/` و `.env` در Git.",
        },
        {
            "Title": "چرخهٔ دقیق .NET CLI در CI، Debug در برابر Release و انتشار FDD / SCD",
            "Goal": "ساخت زنجیرهٔ بدون خطای CI برای FDD و SCD (اجتناب از NETSDK1047 و MSB3030)، تفکیک دقیق Debug و Release و شناخت محدودیت Trimming/AOT.",
            "ResumeIndex": 3,
            "SessionType": "Lesson",
            "EstimatedMinutes": 13,
            "Practice": None,
            "ActivityIds": [],
            "IsDeprecated": False,
            "Text": """### ۱. چرخهٔ استاندارد `CI` برای `FDD` و تلهٔ `SCD` روی `.NET 10`

در توسعهٔ محلی فرمان `dotnet run` یا `dotnet watch` سریع و راحت است، اما در `CI` و `Docker` مراحل را جدا می‌کنیم تا کش لایه‌ها به هدر نرود و حتماً کل سولوشن (`ShopCore.slnx`) بیلد و پروژهٔ تست (`ShopCore.Tests.csproj`) اجرا شود، نه `.csproj` پروژهٔ API (که هیچ تستی ندارد و با موفقیت دروغین ۰ تست پاس می‌شود!).

```bash
# الگوی استاندارد Framework-Dependent (پیشنهادی برای کانتینر Docker و سرور کلود)
dotnet restore ShopCore.slnx
dotnet build ShopCore.slnx --no-restore -c Release
dotnet test tests/ShopCore.Tests/ShopCore.Tests.csproj --no-build -c Release
dotnet publish src/ShopCore.Api/ShopCore.Api.csproj --no-build -c Release --self-contained false -o ./out
```

```output
Restore succeeded in 1.2s
Build succeeded. 0 Error(s)
Passed! - Failed: 0, Passed: 136, Skipped: 0
Published ShopCore.Api -> ./out/
```

**قانون طلایی `--no-build` در انتشار `Self-Contained` (`SCD`):** اگر `-r linux-x64` فقط در `publish --no-build` بیاید، خطای **`NETSDK1047`** و **`MSB3030`** می‌گیری. بنابراین در حالت `SCD` باید `-r <RID>` روی `restore` و `build` هم هم‌تراز باشد.

**دام مهم‌تر (`RestoreRecursive`):** اگر بعد از `restore -r linux-x64` دستور `dotnet test tests/ShopCore.Tests/ShopCore.Tests.csproj` را اجرا کنی، از آنجا که `ShopCore.Tests` به `ShopCore.Api` ارجاع دارد، فایل `obj/project.assets.json` بدون `-r` بازنویسی شده و `publish --no-build -r` باز هم با **`NETSDK1047`** می‌شکند! پس همیشه `dotnet test` را **قبل** از زنجیرهٔ `restore -r -> build --no-restore -r -> publish --no-build -r` اجرا کن.

```bash
# الگوی صحیح Self-Contained (اجرای تست پیش از زنجیرهٔ RID-محور تا NETSDK1047 رخ ندهد)
dotnet test tests/ShopCore.Tests/ShopCore.Tests.csproj -c Release
dotnet restore src/ShopCore.Api/ShopCore.Api.csproj -r linux-x64
dotnet build src/ShopCore.Api/ShopCore.Api.csproj --no-restore -c Release -r linux-x64
dotnet publish src/ShopCore.Api/ShopCore.Api.csproj --no-build -c Release --self-contained true -r linux-x64 -o ./out-linux
```

### ۲. زیر کاپوت `Debug` در برابر `Release` چه عوض می‌شود؟

| ویژگی | پیکربندی `Debug` (پیش‌فرض محلی) | پیکربندی `Release` (استاندارد پروداکشن) |
|---|---|---|
| بهینه‌سازی کامپایلر و `JIT` | خاموش (برای شکست خط‌به‌خط Breakpoint) | فعال (مثل `Inlining` متدهای کوچک و حذف کد مرده) |
| بلوک‌های `#if DEBUG` | کامپایل و اجرا می‌شوند | به‌طور کامل حذف می‌شوند |
| فایل‌های سمبل (`.pdb`) | کامل (برای دیباگر محلی) | فشرده (`portable`) و بهینه |

### ۳. `Framework-Dependent (FDD)` در برابر `Self-Contained (SCD)` و محدودیت `Trimming`

* **`Framework-Dependent (FDD)`:** خروجی چند ده/صد کیلوبایتی بدون نیاز به `-r`؛ نیازمند Runtime روی هاست/کانتینر است و با آپدیت ایمیج پایه، پچ‌های امنیتی Runtime را خودکار می‌گیرد.
* **`Self-Contained (SCD)`:** کل Runtime را داخل بسته می‌گذارد و مخصوص یک سیستم‌عامل هدف (`linux-x64`) ساخته می‌شود؛ برای سرورهای ایزوله مناسب است اما تیم باید برای پچ امنیتی Runtime دوباره بیلد و Deploy کند.

برای کوچک کردن بستهٔ `SCD` گزینه‌های **`-p:PublishTrimmed=true`** (حذف کدهای استفاده‌نشده) و **`-p:PublishAot=true`** (کامپایل مستقیم به کد ماشین برای حذف `JIT`) وجود دارند؛ اما ابزارهای متکی بر **`Reflection`** (کاوش داینامیک نوع‌ها در زمان اجرا مثل برخی قابلیت‌های استاندارد EF Core و سریال‌سازی پویا) در صورت ناسازگاری باعث خطاهای کامپایل **`IL2026`/`IL2070`** روی پروژه‌هایی با `TreatWarningsAsErrors=true` می‌شوند.""",
            "CommonMistake": "اجرای `dotnet test` روی پروژهٔ API، گذاشتن `dotnet test` وسط زنجیرهٔ `restore -r` و `publish --no-build -r` که `project.assets.json` را بازنویسی و `NETSDK1047` تولید می‌کند، یا فعال کردن کورکورانهٔ `-p:PublishTrimmed=true` روی سرویس‌های مبتنی بر Reflection.",
        },
    ]

    interview = {
        "ScenarioTitle": "عیب‌یابی خط لولهٔ CI، پوشه‌های بیلد و استراتژی انتشار ShopCore",
        "MainQuestion": (
            "اسکریپت CI زیر برای پروژهٔ `ShopCore` روی سرور لینوکس شکست خورده و هم‌زمان پوشه‌های `bin/`، `obj/` و فایل `.env` هم وارد Git شده‌اند. "
            "دقیق تحلیل کن: (۱) ریشهٔ هر ۴ ایراد در این اسکریپت چیست و چطور زنجیرهٔ صحیح `FDD` و `SCD` (با رعایت انتخاب بین `.NET SDK` و `Runtime` در ایمیج سرور) را بدون خطاهای `NETSDK1047` و `MSB3030` بازنویسی می‌کنی؟ "
            "(۲) چرا فایل‌های `bin/`، `obj/` و `.env` نباید در Git بمانند و تفاوت `.slnx` با `.sln` قدیمی در همکاری تیمی چیست؟"
        ),
        "Code": r"""# بخشی از اسکریپت فعلی CI روی لینوکس:
dotnet build samples\ShopCore\src\ShopCore.Api\ShopCore.Api.csproj --no-restore
dotnet restore samples\ShopCore\ShopCore.slnx
dotnet test samples\ShopCore\src\ShopCore.Api\ShopCore.Api.csproj || true
dotnet publish samples\ShopCore\src\ShopCore.Api\ShopCore.Api.csproj --no-build -c Debug --self-contained true -r linux-x64""",
        "FollowUps": [
            "بعد از تعویض Branch، نسخهٔ یک `PackageReference` تغییر کرده و با خطای شبح در بیلد روبه‌رو می‌شوی. چرا `dotnet clean` به‌تنهایی `obj/project.assets.json` را پاک نمی‌کند و راه قطعی چیست؛ ضمناً فایل‌های `deps.json` و `runtimeconfig.json` در زمان اجرا چه نقشی دارند؟",
            "اگر سولوشن `ShopCore` ده پروژهٔ مختلف داشته باشد، چگونه تنظیمات `TargetFramework`، `Nullable` و نسخهٔ `.NET SDK` را بدون تکرار یکسان نگه می‌داری و چه زمانی بین دو پروژه به‌جای `ProjectReference` از پکیج `NuGet` استفاده می‌کنی؟",
        ],
        "ModelAnswer": (
            "چهار ایراد قطعی در اسکریپت وجود دارد: (۱) بک‌اسلش ویندوزی `\\` روی لینوکس خراب می‌شود؛ مسیرها باید `/` باشند. "
            "(۲) اجرای `build --no-restore` پیش از `restore`، و اجرای `dotnet test` روی پروژهٔ API (که ۰ تست دارد) همراه با `|| true` که حتی شکست تست را به `Exit Code = 0` تبدیل می‌کند؛ باید پروژهٔ تست `ShopCore.Tests.csproj` بدون `|| true` اجرا شود. "
            "(۳) انتشار با `-c Debug` به‌جای `-c Release` بهینه‌سازی JIT را خاموش و `#if DEBUG` را وارد خروجی می‌کند. "
            "(۴) اجرای `dotnet publish --no-build -r linux-x64` بعد از `restore`/`build` بدون `-r` باعث خطاهای `NETSDK1047` و `MSB3030` می‌شود. "
            "اسکریپت صحیح برای کانتینر سرور (`FDD` روی `.NET Runtime` به‌جای نصب سنگین `SDK`):\n"
            "`dotnet restore samples/ShopCore/ShopCore.slnx`\n"
            "`dotnet build samples/ShopCore/ShopCore.slnx --no-restore -c Release`\n"
            "`dotnet test samples/ShopCore/tests/ShopCore.Tests/ShopCore.Tests.csproj --no-build -c Release`\n"
            "`dotnet publish samples/ShopCore/src/ShopCore.Api/ShopCore.Api.csproj --no-build -c Release --self-contained false -o ./out`\n"
            "(و در صورت نیاز به `SCD`، ابتدا `dotnet test` را اجرا می‌کنیم تا `RestoreRecursive` فایل `obj/project.assets.json` پروژهٔ API را بازنویسی نکند و سپس `-r linux-x64` را روی `restore`، `build --no-restore` و `publish --no-build` به‌صورت هم‌تراز می‌گذاریم، یا `--no-build` را برمی‌داریم). "
            "پوشه‌های `bin/` (خروجی نهایی) و `obj/` (فایل‌های میانی) هر بار قابل بازساخت هستند و در `.gitignore` می‌روند و `.env` نیز ریسک نشت کلید دارد؛ `.slnx` در `.NET 10` بدون `GUID` است و تعارض Git را کم می‌کند. "
            "همچنین برای تغییر نسخهٔ پکیج بین Branchها به‌جای `dotnet clean` (که `obj/project.assets.json` را پاک نمی‌کند) باید `dotnet restore --force` یا حذف کامل `bin/` و `obj/` زد؛ در اجرا نیز `runtimeconfig.json` نسخهٔ Runtime و `deps.json` گراف پکیج‌ها را مشخص می‌کند. "
            "برای ۱۰ پروژه نیز `Directory.Build.props`، `Directory.Packages.props` و `global.json` را به کار می‌بریم و `ProjectReference` را برای پروژه‌های هم‌سولوشن و `NuGet` را برای اشتراک بین ریپوها و تیم‌های جدا انتخاب می‌کنیم."
        ),
        "Rubric": [
            {
                "Criterion": "اصلاح مسیرهای `/`، حذف `|| true`، هدف‌گیری `ShopCore.Tests.csproj` در `dotnet test` و حذف `bin/`، `obj/` و `.env` از Git با `.gitignore`",
                "Weight": 25,
                "RedFlagHint": "نگه‌داشتن `|| true` بعد از `dotnet test`، اجرای `dotnet test` روی پروژهٔ API، یا کامیت کردن `bin/` و `obj/`",
                "LinkedLessonResumeIndex": 0,
                "LinkedLabId": "DEV00-LAB-01",
            },
            {
                "Criterion": "انتخاب صحیح `.NET Runtime` به‌جای `SDK` برای ایمیج نهایی سرور و توضیح نقش `.slnx`، `Directory.Build.props` و `global.json` در یکسان‌سازی سولوشن",
                "Weight": 25,
                "RedFlagHint": "توصیه به نصب `.NET SDK` کامل روی سرورهای پروداکشن یا نادیده گرفتن تکرار تنظیمات بین `.csproj`ها",
                "LinkedLessonResumeIndex": 1,
                "LinkedLabId": "DEV00-LAB-01",
            },
            {
                "Criterion": "توضیح تفاوت `ProjectReference` و `NuGet`، چرایی نیاز به `dotnet restore --force` در برابر `dotnet clean` برای `project.assets.json`، و نقش `deps.json` / `runtimeconfig.json`",
                "Weight": 25,
                "RedFlagHint": "ادعای اینکه `dotnet clean` فایل `obj/project.assets.json` را پاک می‌کند یا نداشتن تفکیک بین `ProjectReference` و `NuGet`",
                "LinkedLessonResumeIndex": 2,
                "LinkedLabId": "DEV00-LAB-02",
            },
            {
                "Criterion": "بازنویسی صحیح ترتیب `FDD` و `SCD` (اجرای `dotnet test` قبل از `-r <RID>` و هم‌ترازی `-r` برای جلوگیری از `NETSDK1047`/`MSB3030`) و مقایسهٔ درست `FDD` و `SCD`",
                "Weight": 25,
                "RedFlagHint": "انتشار نسخهٔ `Debug` در پروداکشن، یا اجرای `dotnet publish --no-build -r linux-x64` بدون هم‌ترازی `-r` / قرار دادن `dotnet test` بین `build -r` و `publish --no-build -r`",
                "LinkedLessonResumeIndex": 3,
                "LinkedLabId": "DEV00-LAB-02",
            },
        ],
    }

    return {
        "Id": "DEV00",
        "Title": "ترمینال، فایل‌سیستم و خط لولهٔ .NET 10 CLI",
        "Summary": "آشنایی عملی از صفر با ترمینال، مسیرها، Exit Code، تفاوت SDK و Runtime، فایل‌های .slnx/.csproj/Directory.Build.props، کش obj/bin و چرخهٔ درست بیلد و انتشار Release روی مخزن ShopCore.",
        "Phase": 0,
        "PhaseTitle": "شروع از صفر و محیط توسعه",
        "Prerequisites": [],
        "Topics": "Terminal Basics · Absolute vs Relative Path · PATH · Exit Code · SDK vs Runtime · .slnx · .csproj · Directory.Build.props · global.json · dotnet run app.cs · ProjectReference vs NuGet · bin/obj · dotnet restore --force · deps.json · runtimeconfig.json · Debug vs Release · FDD vs SCD",
        "Objective": "بتوانی بدون ترس از ترمینال، مخزن .NET 10 را پیمایش کنی، ساختار XML/JSON پروژه را بخوانی، کش‌های بیلد را درست بازسازی کنی و خط لولهٔ Release را برای FDD یا SCD بدون خطای NETSDK1047 بچینی.",
        "Example": (
            "cd samples/ShopCore\n"
            "dotnet restore ShopCore.slnx\n"
            "dotnet build ShopCore.slnx --no-restore -c Release\n"
            "dotnet test tests/ShopCore.Tests/ShopCore.Tests.csproj --no-build -c Release --filter DEV00Lab01InitialTests\n"
            "dotnet publish src/ShopCore.Api/ShopCore.Api.csproj --no-build -c Release --self-contained false -o ./out"
        ),
        "ExampleOutput": (
            "Restore succeeded -> Build succeeded (0 Error(s)) -> "
            "Passed! - Failed: 0, Passed: 1, Skipped: 0 -> "
            "Published ShopCore.Api.dll + ShopCore.Api.deps.json + ShopCore.Api.runtimeconfig.json to ./out (Exit Code: 0)"
        ),
        "Sessions": sessions,
        "Activities": [],
        "CourseId": "dev-foundations",
        "JobReady": {
            "IsFoundationPrimer": True,
            "UsesModularFlow": True,
            "BriefingEstimatedMinutes": 5,
            "InterviewEstimatedMinutes": 15,
            "CoreQuestion": "وقتی مخزن ShopCore را روی ماشین خودت یا سرور CI اجرا می‌کنی، فایل‌های .slnx، .csproj، Directory.Build.props، پوشه‌های bin/obj و زنجیرهٔ فرمان‌های dotnet restore/build/test/publish چه نقشی دارند و چرا یک پرچم اشتباه کل خط لوله را می‌اندازد؟",
            "BigPicture": "در چرخهٔ حیات یک پروژهٔ .NET 10، کدهای `.cs` به کمک `.csproj` و `Directory.Build.props` خوانده می‌شوند، پکیج‌های `NuGet` از طریق `restore` درون `obj/project.assets.json` نقشه‌برداری می‌شوند، و `MSBuild` خروجی اجرایی (`.dll` به‌همراه `deps.json` و `runtimeconfig.json`) را درون `bin/` می‌سازد تا هاست سبک `Runtime` آن را روی سرور اجرا کند.",
            "ProblemSolved": "حذف سردرگمی روز اول با ترمینال و جلوگیری از خطاهای کلاسیک بیلد بین ویندوز و لینوکس CI (مسیرهای خراب، کش مانده در project.assets.json، تست جعلی روی پروژهٔ API، خطای NETSDK1047/MSB3030 و انتشار نسخهٔ Debug).",
            "WhenNotToUse": "از انتشار `Self-Contained` همراه با `-p:PublishTrimmed=true` یا `PublishAot` برای سرویس‌های متکی بر Reflection داینامیک (مثل الگوهای سنتی EF Core) تا پیش از تطبیق کامل کد پرهیز کن، و در صورت آشنایی روزمره با کل `.NET CLI` این فصل را در `Self-Check` روی `Skip` بگذار.",
            "EssentialPrerequisitesNote": "بدون هیچ پیش‌نیاز برنامه‌نویسی؛ طراحی‌شده برای شروع از صفر مطلق پیش از یادگیری Git و C#.",
            "ReviewDeepSummary": "مسیرهای CI همیشه `/` هستند و `bin/`/`obj/`/`.env` در `.gitignore` می‌روند. `SDK` ابزار بیلد و `Runtime` موتور سبک اجراست. تغییر نسخهٔ `PackageReference` بین Branchها با `dotnet restore --force` حل می‌شود (چون `dotnet clean` فایل `obj/project.assets.json` را پاک نمی‌کند). در خط لولهٔ `FDD` ترتیب `restore <sln> -> build <sln> --no-restore -c Release -> test <TestCsproj> --no-build -c Release -> publish <AppCsproj> --no-build --self-contained false` اجرا می‌شود و در حالت `SCD` ابتدا `dotnet test` اجرا شده و سپس `-r <RID>` یکسان روی `restore`، `build` و `publish` می‌آید تا خطای `NETSDK1047` و `MSB3030` رخ ندهد.",
            "RedFlags": [
                "هاردکد کردن بک‌اسلش ویندوزی (`\\`) یا کامیت کردن `bin/`، `obj/` و `.env` در مخزن Git",
                "توصیه به نصب `.NET SDK` کامل روی سرورهای پروداکشن به‌جای `.NET Runtime`",
                "هدف قرار دادن پروژهٔ API به‌جای پروژهٔ تست یا گذاشتن `|| true` پس از `dotnet test`",
                "قرار دادن `dotnet test` بین `build -r` و `publish --no-build -r` (بازنویسی `project.assets.json` و خطای `NETSDK1047`/`MSB3030`) یا ادعای پاک شدن `project.assets.json` با `dotnet clean`",
            ],
            "Interview": interview,
        },
        "PracticalLabs": [lab01, lab02],
    }
