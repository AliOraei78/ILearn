"""Strict per-lab isolated compiler + runtime verification for every PracticalLab in curriculum-study.pack."""
from __future__ import annotations

import concurrent.futures
import gzip
import json
import os
import re
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

os.environ.setdefault("DOTNET_CLI_TELEMETRY_OPTOUT", "1")
os.environ.setdefault("DOTNET_NOLOGO", "1")

ROOT = Path(__file__).resolve().parents[2]
PACK_PATH = ROOT / "artifacts" / "curriculum-study.pack"
MODAL_PATH = ROOT / "ILearn.Presentation" / "Shared" / "StarterRepoGuideModal.razor"

TEST_RUNNER_PROGRAM = r"""using System;
using System.IO;
using System.Linq;
using System.Reflection;
using System.Runtime.Loader;
using System.Threading.Tasks;
using Xunit;

internal sealed class LabContext(string runDir, string runnerDir) : AssemblyLoadContext(isCollectible: false)
{
    protected override Assembly? Load(AssemblyName assemblyName)
    {
        if (string.Equals(assemblyName.Name, "ShopCore.Api", StringComparison.OrdinalIgnoreCase))
        {
            string local = Path.Combine(runDir, "ShopCore.Api.dll");
            if (File.Exists(local))
                return LoadFromAssemblyPath(local);
        }
        if (assemblyName.Name is "Moq" or "NSubstitute" or "Castle.Core")
        {
            string dep = Path.Combine(runnerDir, assemblyName.Name + ".dll");
            if (File.Exists(dep))
                return LoadFromAssemblyPath(dep);
        }
        return null;
    }
}

public static class LabHarnessRunner
{
    public static async Task<int> Main(string[] args)
    {
        if (args.Length < 1 || !File.Exists(args[0]))
        {
            Console.Error.WriteLine("Missing pairs file");
            return 2;
        }
        string runnerDir = args.Length >= 2 && !args[1].StartsWith("--", StringComparison.Ordinal)
            ? args[1]
            : AppContext.BaseDirectory;
        bool expectFailMode = args.Contains("--expect-fail", StringComparer.OrdinalIgnoreCase);
        int failed = 0;
        int totalTests = 0;
        int totalPairs = 0;
        int unexpectedPass = 0;
        foreach (string line in File.ReadAllLines(args[0]))
        {
            if (string.IsNullOrWhiteSpace(line)) continue;
            totalPairs++;
            int failedThisPair = 0;
            string[] parts = line.Split('|', 3);
            string lid = parts[0];
            string runDir = parts[1];
            string testDll = parts[2];

            var alc = new LabContext(runDir, runnerDir);
            try
            {
                var asm = alc.LoadFromAssemblyPath(testDll);
                foreach (var t in asm.GetTypes().Where(x => x.IsClass && !x.IsAbstract && x.IsPublic))
                {
                    foreach (var m in t.GetMethods(BindingFlags.Public | BindingFlags.Instance | BindingFlags.Static))
                    {
                        bool isFact = m.GetCustomAttribute<FactAttribute>() is not null;
                        var inlineDatas = m.GetCustomAttributes<InlineDataAttribute>().ToArray();
                        if (!isFact && inlineDatas.Length == 0) continue;

                        object?[][] argSets = inlineDatas.Length == 0
                            ? [Array.Empty<object?>()]
                            : inlineDatas.SelectMany(a => a.GetData(m)).ToArray();

                        foreach (var callArgs in argSets)
                        {
                            totalTests++;
                            object? instance = null;
                            if (!m.IsStatic)
                            {
                                var ctor = t.GetConstructors(BindingFlags.Public | BindingFlags.Instance).OrderBy(c => c.GetParameters().Length).First();
                                var ctorArgs = ctor.GetParameters().Select(p => Activator.CreateInstance(p.ParameterType)).ToArray();
                                instance = ctor.Invoke(ctorArgs);
                            }
                            try
                            {
                                object? res = m.Invoke(instance, callArgs);
                                if (res is Task task)
                                    await task;
                                else if (res is ValueTask vt)
                                    await vt;
                            }
                            catch (TargetInvocationException tie)
                            {
                                failedThisPair++;
                                if (!expectFailMode)
                                {
                                    failed++;
                                    Console.Error.WriteLine($"FAIL {lid} {t.Name}.{m.Name}: {tie.InnerException?.GetType().Name}: {tie.InnerException?.Message}");
                                }
                            }
                            catch (Exception ex)
                            {
                                failedThisPair++;
                                if (!expectFailMode)
                                {
                                    failed++;
                                    Console.Error.WriteLine($"FAIL {lid} {t.Name}.{m.Name}: {ex.GetType().Name}: {ex.Message}");
                                }
                            }
                            finally
                            {
                                if (instance is IAsyncDisposable ad) await ad.DisposeAsync();
                                else if (instance is IDisposable d) d.Dispose();
                            }
                        }
                    }
                }
                if (expectFailMode && failedThisPair == 0)
                {
                    unexpectedPass++;
                    Console.Error.WriteLine($"NO_OBSERVABLE_FAILURE {lid}: post-fix UnitTests passed unexpectedly on InitialExperimentCode!");
                }
            }
            catch (Exception ex)
            {
                failed++;
                Console.Error.WriteLine($"LOAD_FAIL {lid}: {ex.GetType().Name}: {ex.Message}");
            }
        }
        if (expectFailMode)
        {
            Console.WriteLine($"CONTRAST_CHECKED={totalPairs}, UNEXPECTED_PASS={unexpectedPass}");
            return unexpectedPass == 0 && failed == 0 ? 0 : 1;
        }
        Console.WriteLine($"LAB_RUNTIME_EXECUTED={totalTests}, FAILED={failed}");
        return failed == 0 ? 0 : 1;
    }
}
"""


def _extract_modal_blocks() -> tuple[str, str]:
    modal_text = MODAL_PATH.read_text(encoding="utf-8")
    dom = re.search(r'const string DomainAndContext = """\r?\n(.*?)\r?\n""";', modal_text, re.S)
    bogus = re.search(r'const string BogusSeederCode = """\r?\n(.*?)\r?\n""";', modal_text, re.S)
    if not dom or not bogus:
        raise RuntimeError("Could not extract DomainAndContext / BogusSeederCode from StarterRepoGuideModal.razor")
    return dom.group(1), bogus.group(1)


def verify_pack(pack_path: Path = PACK_PATH, *, run_runtime_tests: bool = True, max_workers: int = 10) -> None:
    """Compile Init ALONE, Ref ALONE, Init+Ref for all labs, and execute xUnit [Fact]/[Theory] tests."""
    with gzip.open(pack_path, "rt", encoding="utf-8") as f:
        pack = json.load(f)["Content"]

    dom_code, bogus_code = _extract_modal_blocks()
    sdk_ver = subprocess.check_output(["dotnet", "--version"], text=True).strip()
    dotnet_dir = Path(shutil.which("dotnet") or "dotnet").resolve().parent
    sdk_csc = str(dotnet_dir / "sdk" / sdk_ver / "Roslyn" / "bincore" / "csc.dll")

    work = Path(tempfile.mkdtemp(prefix="verify_labs_iso_"))
    try:
        api = work / "src" / "ShopCore.Api"
        tst = work / "tests" / "ShopCore.Tests"
        runner = work / "tests" / "LabHarnessRunner"
        api.mkdir(parents=True)
        tst.mkdir(parents=True)
        runner.mkdir(parents=True)

        (api / "ShopCore.Api.csproj").write_text(
            """<Project Sdk="Microsoft.NET.Sdk.Web">
  <PropertyGroup>
    <TargetFramework>net10.0</TargetFramework>
    <ImplicitUsings>enable</ImplicitUsings>
    <Nullable>enable</Nullable>
    <GenerateAssemblyInfo>false</GenerateAssemblyInfo>
    <StaticWebAssetsEnabled>false</StaticWebAssetsEnabled>
  </PropertyGroup>
  <ItemGroup>
    <PackageReference Include="Npgsql.EntityFrameworkCore.PostgreSQL" Version="10.*" />
    <PackageReference Include="Bogus" Version="35.*" />
    <PackageReference Include="BenchmarkDotNet" Version="*" />
    <PackageReference Include="StackExchange.Redis" Version="*" />
    <PackageReference Include="Microsoft.AspNetCore.OpenApi" Version="10.*" />
    <PackageReference Include="Scalar.AspNetCore" Version="*" />
    <PackageReference Include="Microsoft.Extensions.Caching.Hybrid" Version="10.*" />
    <PackageReference Include="Microsoft.Extensions.Http.Resilience" Version="10.*" />
    <PackageReference Include="Asp.Versioning.Http" Version="*" />
    <PackageReference Include="OpenTelemetry.Extensions.Hosting" Version="*" />
    <PackageReference Include="MediatR" Version="12.*" />
  </ItemGroup>
  <Target Name="DumpRefs" AfterTargets="CoreCompile">
    <WriteLinesToFile File="refs.txt" Lines="@(ReferencePath)" Overwrite="true" />
    <WriteLinesToFile File="analyzers.txt" Lines="@(Analyzer)" Overwrite="true" />
    <WriteLinesToFile File="editorconfigs.txt" Lines="@(AnalyzerConfigFiles)" Overwrite="true" />
  </Target>
</Project>""",
            encoding="utf-8",
        )

        (tst / "ShopCore.Tests.csproj").write_text(
            """<Project Sdk="Microsoft.NET.Sdk">
  <PropertyGroup>
    <TargetFramework>net10.0</TargetFramework>
    <ImplicitUsings>enable</ImplicitUsings>
    <Nullable>enable</Nullable>
    <GenerateAssemblyInfo>false</GenerateAssemblyInfo>
  </PropertyGroup>
  <ItemGroup>
    <ProjectReference Include="..\\..\\src\\ShopCore.Api\\ShopCore.Api.csproj" />
    <PackageReference Include="xunit" Version="2.*" />
    <PackageReference Include="Microsoft.AspNetCore.Mvc.Testing" Version="10.*" />
    <PackageReference Include="Microsoft.AspNetCore.TestHost" Version="10.*" />
    <PackageReference Include="Microsoft.EntityFrameworkCore.Sqlite" Version="10.*" />
    <PackageReference Include="Testcontainers.PostgreSql" Version="*" />
    <PackageReference Include="Microsoft.Extensions.TimeProvider.Testing" Version="10.*" />
    <PackageReference Include="Moq" Version="4.*" />
    <PackageReference Include="NSubstitute" Version="6.*" />
  </ItemGroup>
  <Target Name="DumpRefs" AfterTargets="CoreCompile">
    <WriteLinesToFile File="refs.txt" Lines="@(ReferencePath)" Overwrite="true" />
    <WriteLinesToFile File="analyzers.txt" Lines="@(Analyzer)" Overwrite="true" />
    <WriteLinesToFile File="editorconfigs.txt" Lines="@(AnalyzerConfigFiles)" Overwrite="true" />
  </Target>
</Project>""",
            encoding="utf-8",
        )

        (runner / "LabHarnessRunner.csproj").write_text(
            """<Project Sdk="Microsoft.NET.Sdk">
  <PropertyGroup>
    <OutputType>Exe</OutputType>
    <TargetFramework>net10.0</TargetFramework>
    <ImplicitUsings>enable</ImplicitUsings>
    <Nullable>enable</Nullable>
    <StaticWebAssetsEnabled>false</StaticWebAssetsEnabled>
  </PropertyGroup>
  <ItemGroup>
    <FrameworkReference Include="Microsoft.AspNetCore.App" />
    <ProjectReference Include="..\\ShopCore.Tests\\ShopCore.Tests.csproj" />
  </ItemGroup>
</Project>""",
            encoding="utf-8",
        )

        (api / "StoreModels.cs").write_text(dom_code, encoding="utf-8")
        (api / "BogusSeeder.cs").write_text(bogus_code, encoding="utf-8")
        (api / "Program.cs").write_text("var b = WebApplication.CreateBuilder(args);", encoding="utf-8")
        (runner / "Program.cs").write_text(TEST_RUNNER_PROGRAM, encoding="utf-8")

        local_nuget = Path.home() / ".nuget" / "packages"
        sandbox_env = os.environ.copy()
        sandbox_env["APPDATA"] = str(work / "appdata")
        sandbox_env["LOCALAPPDATA"] = str(work / "localappdata")
        sandbox_env["NUGET_PACKAGES"] = str(local_nuget)
        (work / "appdata").mkdir(parents=True, exist_ok=True)
        (work / "localappdata").mkdir(parents=True, exist_ok=True)
        restore_res = None
        if local_nuget.exists():
            nuget_cfg = work / "NuGet.Config"
            nuget_cfg.write_text(
                f"""<?xml version="1.0" encoding="utf-8"?>
<configuration>
  <packageSources>
    <clear />
    <add key="local-cache" value="{local_nuget}" />
  </packageSources>
</configuration>""",
                encoding="utf-8",
            )
            restore_res = subprocess.run(
                [
                    "dotnet", "restore", str(runner / "LabHarnessRunner.csproj"),
                    "--configfile", str(nuget_cfg),
                    "-p:RestoreIgnoreFailedSources=true", "--nologo",
                ],
                env=sandbox_env,
                capture_output=True,
                text=True,
                encoding="utf-8",
                errors="replace",
            )
        if restore_res is None or restore_res.returncode != 0:
            r2 = subprocess.run(
                ["dotnet", "restore", str(runner / "LabHarnessRunner.csproj"), "--nologo"],
                env=sandbox_env,
                capture_output=True,
                text=True,
                encoding="utf-8",
                errors="replace",
            )
            if r2.returncode != 0:
                raise RuntimeError(
                    "Lab verification baseline restore failed:\n"
                    + (restore_res.stdout + "\n" + restore_res.stderr if restore_res else "")
                    + "\n---\n"
                    + r2.stdout + "\n" + r2.stderr
                )

        build_res = subprocess.run(
            ["dotnet", "build", str(runner / "LabHarnessRunner.csproj"), "--no-restore", "-m:1", "-v", "q", "--nologo"],
            env=sandbox_env,
            capture_output=True,
            text=True,
            encoding="utf-8",
            errors="replace",
        )
        if build_res.returncode != 0:
            raise RuntimeError(
                "Lab verification baseline build failed:\n"
                + build_res.stdout[-1500:]
                + "\n"
                + build_res.stderr[-1500:]
            )

        api_refs = [l.strip() for l in (api / "refs.txt").read_text(encoding="utf-8").splitlines() if l.strip()]
        keep_gens = (
            "RegularExpressions.Generator",
            "OpenApi.SourceGenerators",
            "RequestDelegateGenerator",
            "Logging.Generators",
            "Options.SourceGeneration",
            "Text.Json.SourceGeneration",
        )
        api_analyzers = [
            l.strip()
            for l in (api / "analyzers.txt").read_text(encoding="utf-8").splitlines()
            if l.strip() and any(g in Path(l.strip()).name for g in keep_gens)
        ]
        api_configs = [l.strip() for l in (api / "editorconfigs.txt").read_text(encoding="utf-8").splitlines() if l.strip()]
        tst_refs = [l.strip() for l in (tst / "refs.txt").read_text(encoding="utf-8").splitlines() if l.strip()]
        tst_analyzers = [
            l.strip()
            for l in (tst / "analyzers.txt").read_text(encoding="utf-8").splitlines()
            if l.strip() and any(g in Path(l.strip()).name for g in keep_gens)
        ]
        tst_configs = [l.strip() for l in (tst / "editorconfigs.txt").read_text(encoding="utf-8").splitlines() if l.strip()]

        api_usings = str(next((api / "obj").rglob("ShopCore.Api.GlobalUsings.g.cs")))
        tst_usings = str(next((tst / "obj").rglob("ShopCore.Tests.GlobalUsings.g.cs")))
        extra_api_refs = [r for r in tst_refs if any(x in r for x in ("TestHost", "TimeProvider.Testing", "Mvc.Testing", "Sqlite"))]
        merged_api_refs = list(dict.fromkeys(api_refs + extra_api_refs))

        def write_rsp(path: Path, refs: list[str], analyzers: list[str], configs: list[str], out_dll: Path, target: str = "library") -> None:
            lines = [
                f"-target:{target}",
                "-langversion:latest",
                "-nullable:enable",
                "-nologo",
                "-nowarn:CS1701,CS1702,CS7022",
                "-features:InterceptorsNamespaces=Microsoft.AspNetCore.OpenApi.Generated",
                f"-out:{out_dll}",
            ]
            for r in refs:
                lines.append(f'-r:"{r}"')
            for a in analyzers:
                lines.append(f'-a:"{a}"')
            for c in configs:
                lines.append(f'-analyzerconfig:"{c}"')
            path.write_text("\n".join(lines), encoding="utf-8")

        labs = [(lesson["Id"], lab) for lesson in pack["Lessons"] for lab in (lesson.get("PracticalLabs") or [])]
        filter_args = [a.split("=", 1)[1] if a.startswith("--filter=") else a for i, a in enumerate(sys.argv[1:]) if a != "--compile-only" and (a.startswith("--filter=") or (i > 0 and sys.argv[i] == "--filter"))]
        if filter_args:
            labs = [(lid, lab) for lid, lab in labs if any(f.lower() in lab["Id"].lower() for f in filter_args)]
            if not labs:
                raise RuntimeError(f"No labs matched filter: {filter_args}")

        def check_one_lab(item):
            _, lab = item
            lid = lab["Id"]
            init_c = (lab.get("InitialExperimentCode") or "").strip()
            setup_m = re.findall(r"```csharp\s*\n(.*?)```", lab.get("RequiredPackagesAndSetup") or "", re.S)
            init_test_blocks = re.findall(r"```csharp\s*\n(.*?)```", lab.get("HowToRunAndObserve") or "", re.S)
            init_test_code = init_test_blocks[0] if init_test_blocks else ""
            refs = re.findall(r"```csharp\s*\n(.*?)```", lab.get("ReferenceSolutionSpoiler") or "", re.S)
            ref_code = refs[0] if len(refs) >= 1 else ""
            test_code = refs[1] if len(refs) >= 2 else ""

            def compile_bundle(api_source: str, xunit_source: str, tag: str):
                tmpdir = work / f"run_{lid}_{tag}"
                tmpdir.mkdir(exist_ok=True)
                api_dll = tmpdir / "ShopCore.Api.dll"
                api_rsp = tmpdir / "api.rsp"
                write_rsp(api_rsp, merged_api_refs, api_analyzers, api_configs, api_dll, "exe")
                api_srcs = [api_usings, str(api / "StoreModels.cs"), str(api / "BogusSeeder.cs"), str(api / "Program.cs")]
                for si, sc in enumerate(setup_m):
                    f = tmpdir / f"Setup{si}.cs"
                    f.write_text(sc, encoding="utf-8")
                    api_srcs.append(str(f))
                if api_source:
                    f = tmpdir / "LabCode.cs"
                    f.write_text(api_source, encoding="utf-8")
                    api_srcs.append(str(f))
                r1 = subprocess.run(
                    ["dotnet", "exec", sdk_csc, f"@{api_rsp}"] + api_srcs,
                    capture_output=True,
                    text=True,
                    encoding="utf-8",
                    errors="replace",
                )
                if r1.returncode != 0:
                    raw = (r1.stdout + "\n" + r1.stderr).strip()
                    errs = [l.strip() for l in raw.splitlines() if ": error " in l] or [raw.replace("\n", " | ")[:300]]
                    return None, f"API({r1.returncode}): {' | '.join(errs[:2])}"
                if xunit_source:
                    tst_dll = tmpdir / "ShopCore.Tests.dll"
                    tst_rsp = tmpdir / "tst.rsp"
                    t_refs = [str(api_dll) if r.endswith("ShopCore.Api.dll") else r for r in tst_refs]
                    if str(api_dll) not in t_refs:
                        t_refs.append(str(api_dll))
                    write_rsp(tst_rsp, t_refs, tst_analyzers, tst_configs, tst_dll, "library")
                    tf = tmpdir / "LabTests.cs"
                    tf.write_text(xunit_source, encoding="utf-8")
                    r2 = subprocess.run(
                        ["dotnet", "exec", sdk_csc, f"@{tst_rsp}", tst_usings, str(tf)],
                        capture_output=True,
                        text=True,
                        encoding="utf-8",
                        errors="replace",
                    )
                    if r2.returncode != 0:
                        raw2 = (r2.stdout + "\n" + r2.stderr).strip()
                        errs = [l.strip() for l in raw2.splitlines() if ": error " in l] or [raw2.replace("\n", " | ")[:300]]
                        return None, f"TEST({r2.returncode}): {' | '.join(errs[:2])}"
                    return (lid, str(tmpdir), str(tst_dll)), None
                return None, None

            init_pair = compile_bundle(init_c, init_test_code, "init") if init_c else (None, None)
            ref_pair = compile_bundle(ref_code, test_code, "ref")
            # Contrast check: if a lab defines an initial observation test AND Init+UnitTests compiles,
            # UnitTests MUST fail against Init (otherwise initial bug wasn't observable!).
            contrast_pair = None
            if init_c and init_test_code and test_code:
                c_pair, c_err = compile_bundle(init_c, test_code, "contrast")
                if c_err is None and c_pair is not None:
                    contrast_pair = c_pair
            return lid, init_pair[1], ref_pair[1], init_pair[0], ref_pair[0], contrast_pair

        with concurrent.futures.ThreadPoolExecutor(max_workers=max_workers) as ex:
            results = list(ex.map(check_one_lab, labs))

        init_fails = [(lid, e) for lid, e, _, _, _, _ in results if e]
        ref_alone_fails = [(lid, e) for lid, _, e, _, _, _ in results if e]

        if init_fails or ref_alone_fails:
            lines = [
                f"ISOLATED LAB COMPILE FAILED (Init={len(init_fails)}, RefAlone={len(ref_alone_fails)}):"
            ]
            for tag, lst in [("INIT ALONE", init_fails), ("REF ALONE", ref_alone_fails)]:
                for lid, err in lst:
                    lines.append(f"  [{tag}] {lid}: {err}")
            raise RuntimeError("\n".join(lines))

        executed_info = "compile-only"
        if run_runtime_tests:
            init_pairs = [p for _, _, _, p, _, _ in results if p is not None]
            ref_pairs = [p for _, _, _, _, p, _ in results if p is not None]
            contrast_pairs = [p for _, _, _, _, _, p in results if p is not None]
            pairs = [((f"{lid}[Init]", d, dll)) for lid, d, dll in init_pairs] + [((f"{lid}[Ref]", d, dll)) for lid, d, dll in ref_pairs]
            pairs_file = work / "pairs.txt"
            pairs_file.write_text("\n".join(f"{lid}|{d}|{dll}" for lid, d, dll in pairs), encoding="utf-8")
            runner_bin = next((runner / "bin").rglob("LabHarnessRunner.dll"))
            run_out = subprocess.run(
                ["dotnet", "exec", str(runner_bin), str(pairs_file), str(runner_bin.parent)],
                env=sandbox_env,
                capture_output=True,
                text=True,
                encoding="utf-8",
                errors="replace",
            )
            if run_out.returncode != 0:
                raise RuntimeError(
                    "ISOLATED LAB RUNTIME TESTS FAILED:\n"
                    + run_out.stdout.strip()
                    + "\n"
                    + run_out.stderr.strip()
                )
            executed_info = run_out.stdout.strip()
            m_exec = re.search(r"LAB_RUNTIME_EXECUTED=(\d+)", executed_info)
            if not m_exec or int(m_exec.group(1)) < len(pairs):
                raise RuntimeError(f"Expected >= {len(pairs)} runtime lab tests executed, got: {executed_info}")

            if contrast_pairs:
                contrast_file = work / "contrast_pairs.txt"
                contrast_file.write_text("\n".join(f"{lid}|{d}|{dll}" for lid, d, dll in contrast_pairs), encoding="utf-8")
                c_out = subprocess.run(
                    ["dotnet", "exec", str(runner_bin), str(contrast_file), str(runner_bin.parent), "--expect-fail"],
                    env=sandbox_env,
                    capture_output=True,
                    text=True,
                    encoding="utf-8",
                    errors="replace",
                )
                if c_out.returncode != 0:
                    raise RuntimeError(
                        "PRIMM BUG-OBSERVABILITY CONTRAST FAILED (UnitTests passed on Init!):\n"
                        + c_out.stdout.strip()
                        + "\n"
                        + c_out.stderr.strip()
                    )
                executed_info += f" | {c_out.stdout.strip()}"

        print(f"ISOLATED LABS VERIFIED CLEANLY: Labs={len(labs)}, InitFails=0, RefAloneFails=0 | {executed_info}")
    finally:
        shutil.rmtree(work, ignore_errors=True)


if __name__ == "__main__":
    skip_run = "--compile-only" in sys.argv
    verify_pack(run_runtime_tests=not skip_run)
