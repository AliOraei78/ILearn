"""Execute the runnable authored C# assessment programs with the .NET compiler."""
import json
import re
import subprocess
import tempfile
from pathlib import Path
from legacy_content import LEGACY_CONTENT


ROOT = Path(__file__).resolve().parents[1]
FENCE = re.compile(r"```csharp\n(.*?)\n```", re.S)


def cases(pack):
    bank = json.loads((LEGACY_CONTENT / pack).read_text(encoding="utf-8"))
    for lesson, variants in bank.items():
        for version, variant in enumerate(variants):
            for question in variant:
                skill, answer = question["Skill"], question["Answer"]
                code = FENCE.search(question["Prompt"])
                if code is None:
                    continue
                label = f"{lesson} variant {version} {skill}"
                if "Options" not in question:
                    yield (label, code[1], answer, skill == "ارزیابی کوتاه‌مدار")
                    continue
                option = question["Options"][int(answer)]
                if skill == "ترتیب چاپ":
                    first, second = option.removeprefix("اول ").split("، بعد ")
                    yield (label, code[1], f"{first}\n{second}", False)
                elif skill == "نتیجهٔ Replace":
                    yield (label, code[1], option, False)
                elif skill == "سرریز عدد صحیح":
                    expected = "OVERFLOW" if option.startswith("OverflowException") else option.split()[0]
                    yield (label, code[1], expected, False)


PREAMBLE = """
using System.Globalization;
CultureInfo.CurrentCulture = CultureInfo.InvariantCulture;

static void Check(string name, Action run, string expected, bool lines)
{
    var original = Console.Out;
    using var capture = new StringWriter();
    Console.SetOut(capture);
    try { run(); }
    catch (OverflowException) { capture.WriteLine("OVERFLOW"); }
    finally { Console.SetOut(original); }
    var output = capture.ToString().Replace("\\r\\n", "\\n").TrimEnd('\\n');
    if (lines) output = output.Split('\\n', StringSplitOptions.RemoveEmptyEntries).Length.ToString();
    if (expected != output)
        throw new InvalidOperationException($"{name}: expected [{expected}], got [{output}]");
}
"""


def main():
    checks = list(cases("study-csharp.json")) + list(cases("study-csharp-advanced.json"))
    assert checks, "No runnable programs found in the authored C# bank"
    code = PREAMBLE + "\n".join(
        f"Check({json.dumps(name, ensure_ascii=False)}, () => {{\n{source}\n}}, "
        f"{json.dumps(expected, ensure_ascii=False)}, {str(lines).lower()});"
        for name, source, expected, lines in checks
    )
    with tempfile.TemporaryDirectory(prefix="ilearn-study-csharp-") as folder:
        path = Path(folder)
        (path / "Program.cs").write_text(code, encoding="utf-8")
        project = path / "Examples.csproj"
        project.write_text('<Project Sdk="Microsoft.NET.Sdk"><PropertyGroup><OutputType>Exe</OutputType>'
                           '<TargetFramework>net10.0</TargetFramework><ImplicitUsings>enable</ImplicitUsings><Nullable>enable</Nullable>'
                           '<NuGetAudit>false</NuGetAudit></PropertyGroup></Project>', encoding="utf-8")
        subprocess.run(["dotnet", "run", "--project", str(project), "--nologo"], cwd=ROOT, check=True)
    print(f"PASS {len(checks)} runnable C# study assessment examples")


if __name__ == "__main__":
    main()
