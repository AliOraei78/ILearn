import gzip
import json
from pathlib import Path
import re
import shutil
import subprocess
import sys
import tempfile

ROOT = Path(__file__).resolve().parents[3]
PACK_PATH = ROOT / "artifacts" / "curriculum-study.pack"

RUNNABLE_CSPROJ = """<Project Sdk="Microsoft.NET.Sdk">
  <PropertyGroup>
    <OutputType>Exe</OutputType>
    <TargetFramework>net10.0</TargetFramework>
    <ImplicitUsings>enable</ImplicitUsings>
    <Nullable>enable</Nullable>
    <LangVersion>latest</LangVersion>
  </PropertyGroup>
  <ItemGroup>
    <FrameworkReference Include="Microsoft.AspNetCore.App" />
  </ItemGroup>
</Project>
"""

LIBRARY_CSPROJ = """<Project Sdk="Microsoft.NET.Sdk">
  <PropertyGroup>
    <OutputType>Library</OutputType>
    <TargetFramework>net10.0</TargetFramework>
    <ImplicitUsings>enable</ImplicitUsings>
    <Nullable>enable</Nullable>
    <LangVersion>latest</LangVersion>
  </PropertyGroup>
  <ItemGroup>
    <FrameworkReference Include="Microsoft.AspNetCore.App" />
  </ItemGroup>
</Project>
"""

SNIPPET_PRELUDE = """using System;
using System.Collections.Generic;
using System.Linq;
using System.Net.Http;
using System.Threading;
using System.Threading.Tasks;
using Microsoft.AspNetCore.Mvc;
"""

SNIPPET_CLASS_PRELUDE = """
public sealed class Ticket { public int Id { get; set; } public DateTimeOffset CreatedAt { get; set; } }
public sealed record TicketDto(int Id, string Title);
public sealed class DbSetStub<T>
{
    public IQueryable<T> AsNoTracking() => Array.Empty<T>().AsQueryable();
    public IQueryable<T> OrderByDescending<TKey>(Func<T, TKey> keySelector) => Array.Empty<T>().AsQueryable();
}
public class DbContext { public DbSetStub<Ticket> Tickets => new(); }
public sealed class AppDbContext : DbContext { }
public sealed class ExternalApiStub
{
    public Task<TicketDto?> GetTicketMetaAsync(int id, CancellationToken ct) => Task.FromResult<TicketDto?>(new(id, "Stub"));
}
public static class QueryExt
{
    public static Task<T?> FirstOrDefaultAsync<T>(this IQueryable<T> q, Func<T, bool> p, CancellationToken ct) => Task.FromResult<T?>(default);
    public static Task<List<T>> ToListAsync<T>(this IQueryable<T> q, CancellationToken ct) => Task.FromResult(new List<T>());
}
"""


def _extract_cs_blocks(pack_path: Path):
    with gzip.open(pack_path, "rt", encoding="utf-8") as f:
        data = json.load(f)
    core_lessons = [l for l in data["Content"]["Lessons"] if l.get("CourseId") == "csharp-core"]
    blocks = []
    for l in core_lessons:
        lid = l["Id"]
        ex = (l.get("Example") or "").strip()
        ex_out = (l.get("ExampleOutput") or "").strip()
        if ex:
            blocks.append((f"{lid}/Lesson.Example", ex, ex_out))
        for si, s in enumerate(l.get("Sessions") or []):
            txt = s.get("Text") or ""
            for ei, m in enumerate(re.finditer(r"```csharp\s*\n(.*?)```\s*(?:```output\s*\n(.*?)```)?", txt, re.S), 1):
                blocks.append((f"{lid}/S{si}/ex{ei}", m.group(1).strip(), (m.group(2) or "").strip()))
    return blocks


RESILIENCE_STUB = """global using Microsoft.AspNetCore.Builder;
global using Microsoft.Extensions.DependencyInjection;

namespace Microsoft.Extensions.Http.Resilience
{
    public sealed class RetryOptions
    {
        public void DisableForUnsafeHttpMethods() { }
    }
    public sealed class ResilienceOptions
    {
        public RetryOptions Retry { get; } = new();
    }
    public static class ResilienceServiceCollectionExtensions
    {
        public static IHttpClientBuilder AddStandardResilienceHandler(
            this IHttpClientBuilder builder,
            Action<ResilienceOptions> configure) => builder;
    }
}
"""


def _is_class_member_snippet(code: str) -> bool:
    for line in code.splitlines():
        s = line.strip()
        if not s or s.startswith("//") or s.startswith("using "):
            continue
        if s.startswith("[Http") or re.match(r"^(?:public|private|internal|protected)\s+(?:async\s+)?Task", s):
            return True
        return False
    return False


def _is_top_level_program_snippet(code: str) -> bool:
    if _is_class_member_snippet(code):
        return False
    decl_re = re.compile(
        r"^(?:\[[^\]]+\]\s*)*(?:(?:public|internal|private|protected|file|sealed|abstract|static|partial|readonly|ref)\s+)*(?:class|struct|record|interface|enum|delegate|namespace)\b"
    )
    for line in code.splitlines():
        s = line.strip()
        if not s or s.startswith("//") or s.startswith("using "):
            continue
        return not decl_re.match(s)
    return False


def _is_library_only(code: str, expected: str) -> bool:
    return (not expected) or expected.startswith("//")


def main() -> int:
    blocks = _extract_cs_blocks(PACK_PATH)
    work = Path(tempfile.mkdtemp(prefix="ilearn_verify_all_"))
    try:
        exe_dir = work / "exe"
        lib_dir = work / "lib"
        exe_dir.mkdir(parents=True, exist_ok=True)
        lib_dir.mkdir(parents=True, exist_ok=True)
        exe_proj = exe_dir / "ExeVerify.csproj"
        lib_proj = lib_dir / "LibVerify.csproj"
        exe_proj.write_text(RUNNABLE_CSPROJ, encoding="utf-8")
        lib_proj.write_text(LIBRARY_CSPROJ, encoding="utf-8")

        runnable_ok = 0
        snippet_ok = 0
        failures = []

        # Restore once per template project offline/fast
        for proj in (exe_proj, lib_proj):
            r = subprocess.run(["dotnet", "restore", str(proj), "-v", "q", "--nologo"], capture_output=True, text=True, encoding="utf-8", errors="replace")
            if r.returncode != 0:
                print(f"Restore failed for {proj}: {r.stdout}\n{r.stderr}")
                return 2

        for label, code, expected in blocks:
            if _is_library_only(code, expected):
                if _is_top_level_program_snippet(code):
                    (exe_dir / "Program.cs").write_text(code, encoding="utf-8")
                    stub_file = exe_dir / "ResilienceStubs.cs"
                    if "Microsoft.Extensions.Http.Resilience" in code:
                        stub_file.write_text(RESILIENCE_STUB, encoding="utf-8")
                    elif stub_file.exists():
                        stub_file.unlink()
                    b = subprocess.run(["dotnet", "build", str(exe_proj), "--no-restore", "-v", "q", "--nologo"], capture_output=True, text=True, encoding="utf-8", errors="replace")
                    if stub_file.exists():
                        stub_file.unlink()
                    if b.returncode != 0:
                        errs = [ln.strip() for ln in (b.stdout + "\n" + b.stderr).splitlines() if ": error CS" in ln]
                        failures.append(f"[SNIPPET COMPILE_ERR] {label}: {' | '.join(errs[:3])}")
                    else:
                        snippet_ok += 1
                    continue
                if _is_class_member_snippet(code):
                    indented = "\n".join("    " + ln for ln in code.splitlines())
                    src = (
                        SNIPPET_PRELUDE
                        + SNIPPET_CLASS_PRELUDE
                        + "\npublic sealed class SnippetHost : ControllerBase\n{\n"
                        + "    private readonly DbContext _db = new();\n"
                        + "    private readonly ExternalApiStub _externalApi = new();\n"
                        + indented
                        + "\n}\n"
                    )
                else:
                    src = code
                (lib_dir / "Snippet.cs").write_text(src, encoding="utf-8")
                b = subprocess.run(["dotnet", "build", str(lib_proj), "--no-restore", "-v", "q", "--nologo"], capture_output=True, text=True, encoding="utf-8", errors="replace")
                if b.returncode != 0:
                    errs = [ln.strip() for ln in (b.stdout + "\n" + b.stderr).splitlines() if ": error CS" in ln]
                    failures.append(f"[SNIPPET COMPILE_ERR] {label}: {' | '.join(errs[:3])}")
                else:
                    snippet_ok += 1
            else:
                (exe_dir / "Program.cs").write_text(code, encoding="utf-8")
                b = subprocess.run(["dotnet", "build", str(exe_proj), "--no-restore", "-v", "q", "--nologo"], capture_output=True, text=True, encoding="utf-8", errors="replace")
                if b.returncode != 0:
                    errs = [ln.strip() for ln in (b.stdout + "\n" + b.stderr).splitlines() if ": error CS" in ln]
                    failures.append(f"[RUNNABLE COMPILE_ERR] {label}: {' | '.join(errs[:3])}")
                    continue
                run = subprocess.run(["dotnet", "run", "--project", str(exe_proj), "--no-build"], capture_output=True, text=True, encoding="utf-8", errors="replace", timeout=20)
                if run.returncode != 0:
                    failures.append(f"[RUNTIME_ERR] {label}: exit={run.returncode} stderr={run.stderr.strip()[:200]}")
                    continue
                act_norm = run.stdout.strip().replace("\r\n", "\n")
                exp_norm = expected.strip().replace("\r\n", "\n")
                if act_norm != exp_norm:
                    failures.append(f"[OUTPUT_MISMATCH] {label}: expected={exp_norm!r} actual={act_norm!r}")
                else:
                    runnable_ok += 1

        print(f"VERIFIED {len(blocks)} C# BLOCKS: RUNNABLE={runnable_ok}, SNIPPETS={snippet_ok}, FAILURES={len(failures)}")
        for msg in failures:
            print(" -", msg)
        return 1 if failures else 0
    finally:
        shutil.rmtree(work, ignore_errors=True)


if __name__ == "__main__":
    raise SystemExit(main())
