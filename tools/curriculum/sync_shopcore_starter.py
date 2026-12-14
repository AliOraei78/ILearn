"""Synchronize the Zero-Friction ShopCore starter solution (samples/ShopCore) from curriculum-study.pack."""
from __future__ import annotations

import gzip
import json
import re
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

from modular_v4_common import derive_test_namespace_and_path, restore_offline

ROOT = Path(__file__).resolve().parents[2]
PACK_PATH = ROOT / "artifacts" / "curriculum-study.pack"
SHOPCORE_DIR = ROOT / "samples" / "ShopCore"
MODAL_PATH = ROOT / "ILearn.Presentation" / "Shared" / "StarterRepoGuideModal.razor"


def _extract_modal_code(const_name: str) -> str:
    modal_text = MODAL_PATH.read_text(encoding="utf-8")
    m = re.search(rf'const string {const_name} = """\r?\n(.*?)\r?\n""";', modal_text, re.S)
    if not m:
        raise RuntimeError(f"Could not extract {const_name} from {MODAL_PATH}")
    return m.group(1)


def sync_starter(pack_path: Path = PACK_PATH, out_dir: Path = SHOPCORE_DIR, force: bool = False) -> tuple[int, int]:
    """Synchronize samples/ShopCore starter files without deleting learner edits unless force=True."""
    with gzip.open(pack_path, "rt", encoding="utf-8") as f:
        pack = json.load(f)["Content"]

    api_dir = out_dir / "src" / "ShopCore.Api"
    test_dir = out_dir / "tests" / "ShopCore.Tests"

    if force:
        for target in (api_dir / "Features", test_dir / "Features"):
            if target.exists():
                shutil.rmtree(target)

    api_dir.mkdir(parents=True, exist_ok=True)
    test_dir.mkdir(parents=True, exist_ok=True)
    (api_dir / "Features" / "Store").mkdir(parents=True, exist_ok=True)
    (api_dir / "Features" / "Seed").mkdir(parents=True, exist_ok=True)

    (out_dir / "ShopCore.slnx").write_text(
        """<Solution>
  <Folder Name="/src/">
    <Project Path="src/ShopCore.Api/ShopCore.Api.csproj" />
  </Folder>
  <Folder Name="/tests/">
    <Project Path="tests/ShopCore.Tests/ShopCore.Tests.csproj" />
  </Folder>
</Solution>
""",
        encoding="utf-8",
    )

    (out_dir / "Directory.Build.props").write_text(
        """<Project>
  <PropertyGroup>
    <TargetFramework>net10.0</TargetFramework>
    <ImplicitUsings>enable</ImplicitUsings>
    <Nullable>enable</Nullable>
  </PropertyGroup>
</Project>
""",
        encoding="utf-8",
    )

    (out_dir / "docker-compose.yml").write_text(_extract_modal_code("DockerCompose") + "\n", encoding="utf-8")
    (out_dir / "README.md").write_text(
        """# ShopCore — مخزن آمادهٔ اجرای آزمایش‌های PRIMM

این مخزن به‌صورت **بدون اصطکاک (Zero-Friction)** آماده شده است تا هر آزمایشگاه را مستقیم روی `.NET 10` اجرا کنی:

- **آزمایشگاه‌های سینتکسی، دامنه، حافظه، هم‌زمانی و WebAPI (`TestServer` / `.ToQueryString()`):** بدون نیاز به Docker، PostgreSQL یا Redis با یک دستور اجرا می‌شوند:
  ```bash
  dotnet test tests/ShopCore.Tests --filter <InitialTestsName>
  ```
- **تست‌های اختیاری پایگاه‌دادهٔ زنده (`PostgresLive`):** فقط در صورت نیاز به تست یکپارچگی زنده با PostgreSQL 18، دستور `docker compose up -d` را اجرا کن.
""",
        encoding="utf-8",
    )

    (api_dir / "ShopCore.Api.csproj").write_text(
        """<Project Sdk="Microsoft.NET.Sdk.Web">
  <PropertyGroup>
    <TreatWarningsAsErrors>true</TreatWarningsAsErrors>
    <WarningsNotAsErrors>CS8425</WarningsNotAsErrors>
    <StaticWebAssetsEnabled>false</StaticWebAssetsEnabled>
  </PropertyGroup>
  <ItemGroup>
    <PackageReference Include="Npgsql.EntityFrameworkCore.PostgreSQL" Version="10.*" />
    <PackageReference Include="Microsoft.EntityFrameworkCore.Sqlite" Version="10.*" />
    <PackageReference Include="Bogus" Version="35.*" />
    <PackageReference Include="BenchmarkDotNet" Version="*" />
    <PackageReference Include="StackExchange.Redis" Version="*" />
    <PackageReference Include="Microsoft.AspNetCore.OpenApi" Version="10.*" />
    <PackageReference Include="Scalar.AspNetCore" Version="*" />
    <PackageReference Include="Microsoft.Extensions.Caching.Hybrid" Version="10.*" />
    <PackageReference Include="Microsoft.Extensions.Http.Resilience" Version="10.*" />
    <PackageReference Include="Microsoft.Extensions.TimeProvider.Testing" Version="10.*" />
    <PackageReference Include="Microsoft.AspNetCore.TestHost" Version="10.*" />
    <PackageReference Include="Asp.Versioning.Http" Version="*" />
    <PackageReference Include="OpenTelemetry.Extensions.Hosting" Version="*" />
    <PackageReference Include="MediatR" Version="12.*" />
  </ItemGroup>
</Project>
""",
        encoding="utf-8",
    )

    (test_dir / "ShopCore.Tests.csproj").write_text(
        """<Project Sdk="Microsoft.NET.Sdk">
  <PropertyGroup>
    <IsPackable>false</IsPackable>
    <TreatWarningsAsErrors>true</TreatWarningsAsErrors>
  </PropertyGroup>
  <ItemGroup>
    <ProjectReference Include="..\\..\\src\\ShopCore.Api\\ShopCore.Api.csproj" />
    <PackageReference Include="xunit" Version="2.*" />
    <PackageReference Include="Microsoft.NET.Test.Sdk" Version="18.*" />
    <PackageReference Include="xunit.runner.visualstudio" Version="2.*" />
    <PackageReference Include="Microsoft.AspNetCore.Mvc.Testing" Version="10.*" />
    <PackageReference Include="Microsoft.AspNetCore.TestHost" Version="10.*" />
    <PackageReference Include="Microsoft.EntityFrameworkCore.Sqlite" Version="10.*" />
    <PackageReference Include="Microsoft.Extensions.TimeProvider.Testing" Version="10.*" />
    <PackageReference Include="Moq" Version="4.*" />
    <PackageReference Include="NSubstitute" Version="6.*" />
  </ItemGroup>
</Project>
""",
        encoding="utf-8",
    )

    (api_dir / "Features" / "Store" / "StoreModels.cs").write_text(_extract_modal_code("DomainAndContext") + "\n", encoding="utf-8")
    (api_dir / "Features" / "Seed" / "BogusSeeder.cs").write_text(_extract_modal_code("BogusSeederCode") + "\n", encoding="utf-8")
    (api_dir / "Program.cs").write_text(
        """using Microsoft.EntityFrameworkCore;
using ShopCore.Api.Features.Seed;
using ShopCore.Api.Features.Store;

var builder = WebApplication.CreateBuilder(args);

var pgConn = builder.Configuration.GetConnectionString("Postgres")
    ?? "Host=localhost;Port=5432;Database=shopcore;Username=postgres;Password=DevPassword!123";
builder.Services.AddDbContext<StoreDbContext>(opt => opt.UseNpgsql(pgConn));

var app = builder.Build();
app.MapPost("/api/dev/seed", async (int? orders, StoreDbContext db, CancellationToken ct) =>
    Results.Ok(new { seededOrders = await BogusSeeder.SeedAsync(db, orders ?? 10_000, ct) }));
app.Run();
""",
        encoding="utf-8",
    )

    lab_files = 0
    test_files = 0
    seen_setup_paths: set[Path] = set()

    for lesson in pack["Lessons"]:
        for lab in lesson.get("PracticalLabs") or []:
            iso_path = lab.get("IsolatedModulePath") or ""
            init_code = (lab.get("InitialExperimentCode") or "").strip()
            if not iso_path or not init_code:
                continue

            mod_file = out_dir / iso_path
            mod_file.parent.mkdir(parents=True, exist_ok=True)
            if force or not mod_file.exists():
                mod_file.write_text(init_code + "\n", encoding="utf-8")
            lab_files += 1

            setup_blocks = re.findall(r"```csharp\s*\n(.*?)```", lab.get("RequiredPackagesAndSetup") or "", re.S)
            for si, sc in enumerate(setup_blocks):
                first_line = sc.strip().splitlines()[0] if sc.strip() else ""
                m_path = re.match(r"^//\s*(src/ShopCore\.Api/[^\s]+\.cs)", first_line)
                if m_path:
                    s_file = out_dir / m_path.group(1)
                else:
                    s_file = mod_file.parent / f"Setup{si if si > 0 else ''}.cs"
                if s_file not in seen_setup_paths:
                    seen_setup_paths.add(s_file)
                    s_file.parent.mkdir(parents=True, exist_ok=True)
                    if force or not s_file.exists():
                        s_file.write_text(sc.strip() + "\n", encoding="utf-8")

            run_blocks = re.findall(r"```csharp\s*\n(.*?)```", lab.get("HowToRunAndObserve") or "", re.S)
            if run_blocks:
                t_code = run_blocks[0].strip()
                m_cls = re.search(r"\bpublic\s+(?:sealed\s+)?class\s+(\w+(?:InitialTests|Tests))\b", t_code) or re.search(r"\bclass\s+(\w+)", t_code)
                cls_name = m_cls.group(1) if m_cls else (lab["Id"].replace("-LAB-", "Lab") + "InitialTests")
                _, rel_test_path = derive_test_namespace_and_path(iso_path, cls_name)
                t_file = out_dir / rel_test_path
                t_file.parent.mkdir(parents=True, exist_ok=True)
                if force or not t_file.exists():
                    t_file.write_text(t_code + "\n", encoding="utf-8")
                test_files += 1

    return lab_files, test_files


def verify_starter(out_dir: Path = SHOPCORE_DIR) -> None:
    """Restore offline, build, and execute all non-Docker initial observation xUnit tests in samples/ShopCore."""
    slnx = out_dir / "ShopCore.slnx"
    test_proj = out_dir / "tests" / "ShopCore.Tests" / "ShopCore.Tests.csproj"
    work = Path(tempfile.mkdtemp(prefix="shopcore_verify_"))
    try:
        env = restore_offline(test_proj, work)
        env["LOCALAPPDATA"] = str(work / ".localappdata")
        (work / ".localappdata").mkdir(exist_ok=True)
        b = subprocess.run(
            ["dotnet", "build", str(slnx), "--no-restore", "-m:1", "--nologo"],
            env=env,
            capture_output=True,
            text=True,
            encoding="utf-8",
            errors="replace",
        )
        if b.returncode != 0:
            raise RuntimeError(f"samples/ShopCore build failed:\n{b.stdout}\n{b.stderr}")
        t = subprocess.run(
            [
                "dotnet", "test", str(test_proj), "--no-build",
                "--filter", "Category!=PostgresLive", "-m:1", "--nologo",
            ],
            env=env,
            capture_output=True,
            text=True,
            encoding="utf-8",
            errors="replace",
        )
        if t.returncode != 0:
            raise RuntimeError(f"samples/ShopCore tests failed:\n{t.stdout}\n{t.stderr}")
        summary_lines = [ln for ln in t.stdout.splitlines() if "Passed!" in ln or "Total:" in ln or "Failed:" in ln]
        print("SHOPCORE STARTER BUILD & TESTS PASSED:", " | ".join(summary_lines[-2:]) if summary_lines else "OK")
    finally:
        shutil.rmtree(work, ignore_errors=True)


if __name__ == "__main__":
    force_flag = "--force" in sys.argv
    labs_n, tests_n = sync_starter(force=force_flag)
    print(f"SYNCED SHOPCORE STARTER (force={force_flag}): LabModules={labs_n}, InitialTestFiles={tests_n} -> {SHOPCORE_DIR}")
    if "--verify" in sys.argv:
        verify_starter()
    sys.exit(0)
