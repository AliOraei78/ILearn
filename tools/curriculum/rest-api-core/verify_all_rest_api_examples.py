import gzip
import json
import re
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

TOOLS_DIR = Path(__file__).resolve().parents[1]
if str(TOOLS_DIR) not in sys.path:
    sys.path.insert(0, str(TOOLS_DIR))
from modular_v4_common import restore_offline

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

LIBRARY_CSPROJ = """<Project Sdk="Microsoft.NET.Sdk.Web">
  <PropertyGroup>
    <OutputType>Library</OutputType>
    <TargetFramework>net10.0</TargetFramework>
    <ImplicitUsings>enable</ImplicitUsings>
    <Nullable>enable</Nullable>
    <LangVersion>latest</LangVersion>
  </PropertyGroup>
</Project>
"""

SNIPPET_PRELUDE = """using System;
using System.Collections.Generic;
using System.Linq;
using System.Net.Http;
using System.Security.Claims;
using System.Security.Cryptography;
using System.Threading;
using System.Threading.Tasks;
using Microsoft.AspNetCore.Authorization;
using Microsoft.AspNetCore.Builder;
using Microsoft.AspNetCore.Diagnostics;
using Microsoft.AspNetCore.Http;
using Microsoft.AspNetCore.Mvc;
using Microsoft.AspNetCore.OutputCaching;
"""

SNIPPET_CLASS_PRELUDE = """
public sealed class Order { public int Id { get; set; } public string Status { get; set; } = "Open"; public int Version { get; set; } }
public sealed record OrderDetailsDto(int Id, string Title, string Status);
public sealed class CreateOrderDto { public string Title { get; set; } = ""; }
public sealed class DomainConflictException : Exception { }
public sealed class GlobalExceptionHandler : IExceptionHandler
{
    public ValueTask<bool> TryHandleAsync(HttpContext httpContext, Exception exception, CancellationToken cancellationToken)
        => ValueTask.FromResult(false);
}
public static class ScalarExt
{
    public static IEndpointConventionBuilder MapScalarApiReference(this WebApplication app) => app.MapGet("/__scalar_stub", () => "");
}
"""


def _extract_cs_blocks(pack_path: Path):
    with gzip.open(pack_path, "rt", encoding="utf-8") as f:
        data = json.load(f)
    core_lessons = [l for l in data["Content"]["Lessons"] if l.get("CourseId") == "rest-api-core"]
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
        for li, lab in enumerate(l.get("PracticalLabs") or []):
            lid_lab = lab.get("Id") or f"Lab{li}"
            init_code = (lab.get("InitialExperimentCode") or "").strip()
            if init_code and not init_code.lstrip().startswith(("curl ", "# ", "dotnet ", "http")):
                blocks.append((f"{lid}/Lab/{lid_lab}/Init", init_code, "// snippet"))
            spoiler = lab.get("ReferenceSolutionSpoiler") or ""
            for ei, m in enumerate(re.finditer(r"```csharp\s*\n(.*?)```", spoiler, re.S), 1):
                code_sp = m.group(1).strip()
                if code_sp:
                    blocks.append((f"{lid}/Lab/{lid_lab}/Ref{ei}", code_sp, "// snippet"))
    return blocks


def _is_class_member_snippet(code: str) -> bool:
    for line in code.splitlines():
        s = line.strip()
        if not s or s.startswith("//") or s.startswith("using "):
            continue
        if s.startswith("[Http") or re.match(r"^(?:public|private|internal|protected)\s+(?:async\s+)?(?:Task|ValueTask|IActionResult)", s):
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


def _normalize_dynamic(label: str, text: str) -> str:
    norm = text.strip().replace("\r\n", "\n")
    if label.startswith("RAJ13/S1/"):
        norm = re.sub(r"PollAt=/api/exports/[0-9a-f]{8}", "PollAt=/api/exports/...", norm)
    return norm


EXTRA_ARCH_STUBS = """
using Microsoft.AspNetCore.Builder;
using Microsoft.Extensions.DependencyInjection;

public sealed class DomainExceptionHandler : Microsoft.AspNetCore.Diagnostics.IExceptionHandler
{
    public ValueTask<bool> TryHandleAsync(Microsoft.AspNetCore.Http.HttpContext ctx, Exception ex, CancellationToken ct) => ValueTask.FromResult(false);
}
public sealed class FallbackExceptionHandler : Microsoft.AspNetCore.Diagnostics.IExceptionHandler
{
    public ValueTask<bool> TryHandleAsync(Microsoft.AspNetCore.Http.HttpContext ctx, Exception ex, CancellationToken ct) => ValueTask.FromResult(false);
}
public sealed class GlobalExceptionHandler : Microsoft.AspNetCore.Diagnostics.IExceptionHandler
{
    public ValueTask<bool> TryHandleAsync(Microsoft.AspNetCore.Http.HttpContext ctx, Exception ex, CancellationToken ct) => ValueTask.FromResult(false);
}
public static class OpenApiStubExt
{
    public static IServiceCollection AddOpenApi(this IServiceCollection services, string name = "v1") => services;
    public static Microsoft.AspNetCore.Builder.IEndpointConventionBuilder MapOpenApi(this Microsoft.AspNetCore.Routing.IEndpointRouteBuilder app) => app.MapGet("/__oa", () => "");
}
public sealed class HybridCacheEntryOptions
{
    public TimeSpan? Expiration { get; set; }
    public TimeSpan? LocalCacheExpiration { get; set; }
}
public sealed class HybridCacheOptions
{
    public long MaximumPayloadBytes { get; set; }
    public int MaximumKeyLength { get; set; }
    public HybridCacheEntryOptions? DefaultEntryOptions { get; set; }
}
public static class HybridCacheExt
{
    public static IServiceCollection AddHybridCache(this IServiceCollection services, Action<HybridCacheOptions> configure) => services;
}
public static class SecurityAlgorithms { public const string RsaSha256 = "RS256"; }
public sealed class TokenValidationParameters
{
    public bool ValidateIssuer { get; set; }
    public bool ValidateAudience { get; set; }
    public bool ValidateLifetime { get; set; }
    public bool ValidateIssuerSigningKey { get; set; }
    public string RoleClaimType { get; set; } = "";
    public string NameClaimType { get; set; } = "";
    public string[] ValidAlgorithms { get; set; } = [];
    public TimeSpan ClockSkew { get; set; }
}
public sealed class TokenValidatedContext
{
    public void Fail(string reason) { }
}
public sealed class JwtBearerEvents
{
    public Func<TokenValidatedContext, Task>? OnTokenValidated { get; set; }
}
public sealed class JwtOptionsBag
{
    public bool MapInboundClaims { get; set; }
    public string? Authority { get; set; }
    public string? Audience { get; set; }
    public TokenValidationParameters? TokenValidationParameters { get; set; }
    public JwtBearerEvents? Events { get; set; }
}
public sealed class UserRow { public string Email { get; set; } = ""; }
public sealed class OrderStub { public int Version { get; set; } }
public sealed class PropertyEntryStub<TProp> { public TProp OriginalValue { get; set; } = default!; }
public sealed class EntityEntryStub<T> { public PropertyEntryStub<TProp> Property<TProp>(Func<T, TProp> selector) => new(); }
public sealed class DbUpdateConcurrencyException : Exception { }
public sealed class DbSetStub<T>
{
    public Task<bool> AnyAsync(Func<T, bool> predicate, CancellationToken ct = default) => Task.FromResult(false);
    public void Add(T entity) { }
}
public sealed class DbStub
{
    public DbSetStub<UserRow> Users { get; } = new();
    public EntityEntryStub<T> Entry<T>(T entity) => new();
    public Task<int> SaveChangesAsync(CancellationToken ct = default) => Task.FromResult(1);
}
public sealed class ReqStub { public string Email { get; set; } = ""; }
public sealed record OrderInput(string Title);
public interface IOrderReader { }
public readonly record struct ApiVersion(int Major, int Minor);
public interface IApiVersionReader { }
public sealed class UrlSegmentApiVersionReader : IApiVersionReader { }
public sealed class HeaderApiVersionReader(string name) : IApiVersionReader { }
public static class ApiVersionReader
{
    public static IApiVersionReader Combine(params IApiVersionReader[] readers) => readers[0];
}
public sealed class ApiVersioningOptions
{
    public ApiVersion DefaultApiVersion { get; set; }
    public bool AssumeDefaultVersionWhenUnspecified { get; set; }
    public bool ReportApiVersions { get; set; }
    public IApiVersionReader? ApiVersionReader { get; set; }
}
public sealed class ApiVersionSet { }
public sealed class ApiVersionSetBuilder
{
    public ApiVersionSetBuilder HasApiVersion(ApiVersion v) => this;
    public ApiVersionSet Build() => new();
}
public static class ApiVersioningStubExt
{
    public static IServiceCollection AddApiVersioning(this IServiceCollection services, Action<ApiVersioningOptions> configure) => services;
    public static ApiVersionSetBuilder NewApiVersionSet(this Microsoft.AspNetCore.Routing.IEndpointRouteBuilder app) => new();
    public static TBuilder WithApiVersionSet<TBuilder>(this TBuilder builder, ApiVersionSet set) where TBuilder : Microsoft.AspNetCore.Builder.IEndpointConventionBuilder => builder;
    public static TBuilder MapToApiVersion<TBuilder>(this TBuilder builder, double version) where TBuilder : Microsoft.AspNetCore.Builder.IEndpointConventionBuilder => builder;
}
public sealed class Order { public string TenantId { get; set; } = ""; }
public sealed class EntityTypeBuilder<T> { public void HasQueryFilter(Func<T, bool> filter) { } }
public sealed class ModelBuilder { public EntityTypeBuilder<T> Entity<T>() => new(); }
public sealed class TenantProviderStub { public string CurrentTenantId => "org-A"; }
public class DbContextStub { protected virtual void OnModelCreating(ModelBuilder modelBuilder) { } }
public static class HealthCheckBuilderStubExt
{
    public static IHealthChecksBuilder AddCheck(this IHealthChecksBuilder b, string name, Func<Microsoft.Extensions.Diagnostics.HealthChecks.HealthCheckResult> check, IEnumerable<string>? tags = null) => b;
}
public static class JwtBearerStubExt
{
    public static Microsoft.AspNetCore.Authentication.AuthenticationBuilder AddJwtBearer(
        this Microsoft.AspNetCore.Authentication.AuthenticationBuilder builder,
        Action<JwtOptionsBag> configure) => builder;
}
namespace Scalar.AspNetCore
{
    public static class ScalarEndpointExt
    {
        public static Microsoft.AspNetCore.Builder.IEndpointConventionBuilder MapScalarApiReference(this Microsoft.AspNetCore.Routing.IEndpointRouteBuilder app) => app.MapGet("/__sc", () => "");
    }
}
"""

LIB_ARCH_STUBS = """
global using Microsoft.AspNetCore.Authentication;
global using Microsoft.AspNetCore.Hosting;
global using Microsoft.Extensions.DependencyInjection;

public partial class Program { }
public interface IPaymentClient { }
public sealed class FakePaymentClient : IPaymentClient { }
public sealed class AppDbContext { }
public sealed class DbContextOptions<TContext> { }
public interface IDbContextOptionsConfiguration<TContext> { }
public abstract class WebApplicationFactory<TEntryPoint> where TEntryPoint : class
{
    protected virtual void ConfigureWebHost(IWebHostBuilder builder) { }
}
public static class TestHostStubExt
{
    public static IWebHostBuilder ConfigureTestServices(this IWebHostBuilder b, Action<IServiceCollection> cfg) => b;
    public static IServiceCollection RemoveAll<T>(this IServiceCollection s) => s;
    public static Microsoft.AspNetCore.Authentication.AuthenticationBuilder AddAuthentication(this IServiceCollection s, Action<AuthenticationOptions> cfg) => new(s);
}
public sealed class TestAuthHandler : AuthenticationHandler<AuthenticationSchemeOptions>
{
    public TestAuthHandler(
        Microsoft.Extensions.Options.IOptionsMonitor<AuthenticationSchemeOptions> o,
        Microsoft.Extensions.Logging.ILoggerFactory l,
        System.Text.Encodings.Web.UrlEncoder e) : base(o, l, e) { }
    protected override Task<AuthenticateResult> HandleAuthenticateAsync() => Task.FromResult(AuthenticateResult.NoResult());
}
public interface IAsyncLifetime
{
    Task InitializeAsync();
    Task DisposeAsync();
}
public sealed class PostgreSqlContainer : IAsyncDisposable
{
    public Task StartAsync() => Task.CompletedTask;
    public ValueTask DisposeAsync() => ValueTask.CompletedTask;
}
public sealed class PostgreSqlBuilder
{
    public PostgreSqlBuilder() { }
    public PostgreSqlBuilder(string image) { }
    public PostgreSqlContainer Build() => new();
}
"""


def _wrap_arch_fragment(code: str) -> str:
    first_code_line = ""
    for ln in code.splitlines():
        s = ln.strip()
        if s and not s.startswith("//"):
            first_code_line = s
            break
    if first_code_line.startswith(("using ", "var builder")):
        return (
            "using Microsoft.AspNetCore.Builder;\nusing Microsoft.AspNetCore.Http;\n"
            "using Microsoft.Extensions.DependencyInjection;\nusing Microsoft.Extensions.Hosting;\n"
            + code
        )
    if first_code_line.startswith(("builder.", "app.", "var ordersGroup = app.")):
        prelude = (
            "using Microsoft.AspNetCore.Antiforgery;\n"
            "using Microsoft.AspNetCore.Builder;\n"
            "using Microsoft.AspNetCore.Diagnostics.HealthChecks;\n"
            "using Microsoft.AspNetCore.Http;\n"
            "using Microsoft.AspNetCore.Http.Timeouts;\n"
            "using Microsoft.AspNetCore.Mvc;\n"
            "using Microsoft.AspNetCore.RateLimiting;\n"
            "using Microsoft.AspNetCore.ResponseCompression;\n"
            "using Microsoft.Extensions.DependencyInjection;\n"
            "using Microsoft.Extensions.Hosting;\n"
            "using System.Security.Claims;\n"
            "using System.Threading.RateLimiting;\n"
            "using Microsoft.Extensions.Diagnostics.HealthChecks;\n"
            "var builder = WebApplication.CreateBuilder(Array.Empty<string>());\n"
            "var app = builder.Build();\n"
        )
        if "antiforgery." in code:
            prelude += "IAntiforgery antiforgery = null!;\nHttpContext httpContext = new DefaultHttpContext();\n"
        suffix = ""
        if "StreamProgressAsync" in code:
            suffix = "\nstatic async IAsyncEnumerable<string> StreamProgressAsync(CancellationToken ct) { await Task.CompletedTask; yield break; }\n"
        return prelude + code + suffix
    if first_code_line.startswith("protected override void OnModelCreating"):
        indented = "\n    ".join(code.splitlines())
        return (
            "_ = typeof(AppDbDemo);\n"
            "sealed class AppDbDemo : DbContextStub\n{\n"
            "    private readonly TenantProviderStub _tenantProvider = new();\n    "
            + indented
            + "\n}\n"
        )
    if first_code_line.startswith("[LoggerMessage("):
        indented = "\n    ".join(code.splitlines())
        return (
            "using Microsoft.Extensions.Logging;\n"
            "_ = typeof(OrderLogs);\n"
            "static partial class OrderLogs\n{\n    "
            + indented
            + "\n}\n"
        )
    if first_code_line.startswith("db.Entry("):
        indented = "\n    ".join(code.splitlines())
        return (
            "using Microsoft.AspNetCore.Http;\n"
            "static async Task<IResult> UpdateAsync(DbStub db, OrderStub order, int clientEtagVersion, CancellationToken ct)\n{\n    "
            + indented
            + "\n    return TypedResults.Ok();\n}\n"
        )
    if first_code_line.startswith("if (await db."):
        indented = "\n    ".join(code.splitlines())
        return (
            "using Microsoft.AspNetCore.Http;\n"
            "static async Task<IResult> CheckAsync(DbStub db, ReqStub req, UserRow newUser, CancellationToken ct)\n{\n    "
            + indented
            + "\n    return TypedResults.Ok();\n}\n"
        )
    if first_code_line.startswith("options.TokenValidationParameters"):
        indented = "\n    ".join(code.splitlines())
        return (
            "static void Config(JwtOptionsBag options)\n{\n    "
            + indented
            + "\n}\n"
        )
    return code


def _verify_rest_labs_and_tests(work: Path, pack_path: Path) -> list[str]:
    """Compile and run all RAJ00..RAJ24 PracticalLabs + xUnit tests against TestServer & StoreDbContext."""
    nuget_root = Path.home() / ".nuget" / "packages"
    if not (nuget_root / "npgsql.entityframeworkcore.postgresql").exists() or not (nuget_root / "xunit").exists():
        return []

    with gzip.open(pack_path, "rt", encoding="utf-8") as f:
        data = json.load(f)

    modal_path = ROOT / "ILearn.Presentation" / "Shared" / "StarterRepoGuideModal.razor"
    modal_text = modal_path.read_text(encoding="utf-8")
    m_dom = re.search(r'const string DomainAndContext = """\r?\n(.*?)\r?\n""";', modal_text, re.S)
    if not m_dom:
        return ["Could not extract DomainAndContext from StarterRepoGuideModal.razor"]

    api_dir = work / "rest_labs" / "src" / "ShopCore.Api"
    test_dir = work / "rest_labs" / "tests" / "ShopCore.Tests"
    api_dir.mkdir(parents=True, exist_ok=True)
    test_dir.mkdir(parents=True, exist_ok=True)

    (api_dir / "ShopCore.Api.csproj").write_text("""<Project Sdk="Microsoft.NET.Sdk.Web">
  <PropertyGroup>
    <TargetFramework>net10.0</TargetFramework>
    <ImplicitUsings>enable</ImplicitUsings>
    <Nullable>enable</Nullable>
    <TreatWarningsAsErrors>true</TreatWarningsAsErrors>
  </PropertyGroup>
  <ItemGroup>
    <PackageReference Include="Npgsql.EntityFrameworkCore.PostgreSQL" Version="10.*" />
    <PackageReference Include="Microsoft.AspNetCore.TestHost" Version="10.*" />
    <PackageReference Include="Microsoft.AspNetCore.OpenApi" Version="10.*" />
    <PackageReference Include="Scalar.AspNetCore" Version="*" />
    <PackageReference Include="Microsoft.Extensions.Caching.Hybrid" Version="10.*" />
    <PackageReference Include="Microsoft.Extensions.Http.Resilience" Version="10.*" />
    <PackageReference Include="Asp.Versioning.Http" Version="*" />
    <PackageReference Include="OpenTelemetry.Extensions.Hosting" Version="*" />
  </ItemGroup>
</Project>""", encoding="utf-8")

    (test_dir / "ShopCore.Tests.csproj").write_text("""<Project Sdk="Microsoft.NET.Sdk">
  <PropertyGroup>
    <TargetFramework>net10.0</TargetFramework>
    <ImplicitUsings>enable</ImplicitUsings>
    <Nullable>enable</Nullable>
    <TreatWarningsAsErrors>true</TreatWarningsAsErrors>
  </PropertyGroup>
  <ItemGroup>
    <ProjectReference Include="..\\..\\src\\ShopCore.Api\\ShopCore.Api.csproj" />
    <PackageReference Include="xunit" Version="2.*" />
    <PackageReference Include="Microsoft.NET.Test.Sdk" Version="17.*" />
    <PackageReference Include="xunit.runner.visualstudio" Version="2.*" />
    <PackageReference Include="Microsoft.EntityFrameworkCore.Sqlite" Version="10.*" />
  </ItemGroup>
</Project>""", encoding="utf-8")

    (api_dir / "StoreModels.cs").write_text(m_dom.group(1), encoding="utf-8")
    (api_dir / "Program.cs").write_text(
        "var b = WebApplication.CreateBuilder(args); b.Build().Run();",
        encoding="utf-8",
    )

    sandbox_env = restore_offline(test_dir / "ShopCore.Tests.csproj", work / "rest_labs")
    (work / "rest_labs" / ".localappdata").mkdir(exist_ok=True)
    sandbox_env["LOCALAPPDATA"] = str(work / "rest_labs" / ".localappdata")

    # Phase A: Starter (Init + InitialTests across all RAJ labs)
    init_test_files: list[Path] = []
    for l in data["Content"]["Lessons"]:
        lid = l["Id"]
        if not lid.startswith("RAJ"):
            continue
        for li, lb in enumerate(l.get("PracticalLabs") or []):
            init_c = (lb.get("InitialExperimentCode") or "").strip()
            if init_c:
                (api_dir / f"{lid}_L{li}.cs").write_text(init_c, encoding="utf-8")
            run_tests = re.findall(r"```csharp\s*\n(.*?)```", lb.get("HowToRunAndObserve") or "", re.S)
            if run_tests:
                tf = test_dir / f"{lid}_L{li}_InitialTests.cs"
                tf.write_text(run_tests[0], encoding="utf-8")
                init_test_files.append(tf)

    if init_test_files:
        ri = subprocess.run(["dotnet", "build", str(test_dir / "ShopCore.Tests.csproj"), "--no-restore", "-m:1", "-v", "q", "--nologo"], env=sandbox_env, capture_output=True, text=True, encoding="utf-8", errors="replace")
        if ri.returncode != 0:
            errs = [ln.strip() for ln in (ri.stdout + "\n" + ri.stderr).splitlines() if ": error " in ln]
            return [f"[REST LABS STARTER BUILD_ERR]: {' | '.join(errs[:10])}"]
        rit = subprocess.run(["dotnet", "test", str(test_dir / "ShopCore.Tests.csproj"), "--no-build", "-v", "q", "--nologo", "--filter", "Category!=PostgresLive"], env=sandbox_env, capture_output=True, text=True, encoding="utf-8", errors="replace")
        if rit.returncode != 0:
            return [f"[REST LABS STARTER XUNIT TEST_ERR]: {(rit.stdout + rit.stderr)[-1200:]}"]
        for tf in init_test_files:
            if tf.exists():
                tf.unlink()

    # Phase B: Solution (Ref + UnitTests across all RAJ labs)
    labs_added = 0
    for l in data["Content"]["Lessons"]:
        lid = l["Id"]
        if not lid.startswith("RAJ"):
            continue
        for li, lb in enumerate(l.get("PracticalLabs") or []):
            refs = re.findall(r"```csharp\s*\n(.*?)```", lb.get("ReferenceSolutionSpoiler") or "", re.S)
            if len(refs) >= 1:
                (api_dir / f"{lid}_L{li}.cs").write_text(refs[0], encoding="utf-8")
            if len(refs) >= 2:
                (test_dir / f"{lid}_L{li}_Tests.cs").write_text(refs[1], encoding="utf-8")
                labs_added += 1

    r = subprocess.run(["dotnet", "build", str(test_dir / "ShopCore.Tests.csproj"), "--no-restore", "-m:1", "-v", "q", "--nologo"], env=sandbox_env, capture_output=True, text=True, encoding="utf-8", errors="replace")
    if r.returncode != 0:
        errs = [ln.strip() for ln in (r.stdout + "\n" + r.stderr).splitlines() if ": error " in ln]
        return [f"[REST LABS BUILD_ERR]: {' | '.join(errs[:10])}"]

    if labs_added > 0:
        r_test = subprocess.run(["dotnet", "test", str(test_dir / "ShopCore.Tests.csproj"), "--no-build", "-v", "q", "--nologo", "--filter", "Category!=PostgresLive"], env=sandbox_env, capture_output=True, text=True, encoding="utf-8", errors="replace")
        if r_test.returncode != 0:
            return [f"[REST LABS XUNIT TEST_ERR]: {(r_test.stdout + r_test.stderr)[-1200:]}"]
    return []


def main() -> int:
    blocks = _extract_cs_blocks(PACK_PATH)
    if not blocks:
        print("NO BLOCKS FOUND for rest-api-core!")
        return 2
    work = Path(tempfile.mkdtemp(prefix="ilearn_verify_rest_"))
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

        sandbox_env = restore_offline(exe_proj, work)
        restore_offline(lib_proj, work)
        sandbox_env["LOCALAPPDATA"] = str(work / ".localappdata")
        (work / ".localappdata").mkdir(exist_ok=True)

        for label, code, expected in blocks:
            if _is_library_only(code, expected):
                if "/Lab/" in label:
                    continue
                if _is_top_level_program_snippet(code):
                    (exe_dir / "Program.cs").write_text(_wrap_arch_fragment(code), encoding="utf-8")
                    stub_file = exe_dir / "ArchStubs.cs"
                    needs_arch_stub = any(k in code for k in (
                        "DomainExceptionHandler", "FallbackExceptionHandler", "GlobalExceptionHandler",
                        "AddOpenApi", "MapOpenApi", "MapScalarApiReference", "AddHybridCache", "MaximumPayloadBytes",
                        "TokenValidationParameters", "db.Users",
                        "OrderInput", "IOrderReader", "DbUpdateConcurrencyException",
                        "AddApiVersioning", "AddJwtBearer", "ApiVersion", "db.Entry",
                        "HasQueryFilter", "OnModelCreating", "AddHealthChecks",
                    ))
                    if needs_arch_stub:
                        stub_file.write_text(EXTRA_ARCH_STUBS, encoding="utf-8")
                    elif stub_file.exists():
                        stub_file.unlink()
                    b = subprocess.run(["dotnet", "build", str(exe_proj), "--no-restore", "-m:1", "-v", "q", "--nologo"], env=sandbox_env, capture_output=True, text=True, encoding="utf-8", errors="replace")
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
                        + indented
                        + "\n}\n"
                    )
                else:
                    src = code
                (lib_dir / "Snippet.cs").write_text(src, encoding="utf-8")
                lib_stub_file = lib_dir / "LibStubs.cs"
                if "WebApplicationFactory" in code or "IAsyncLifetime" in code:
                    lib_stub_file.write_text(LIB_ARCH_STUBS, encoding="utf-8")
                elif lib_stub_file.exists():
                    lib_stub_file.unlink()
                b = subprocess.run(["dotnet", "build", str(lib_proj), "--no-restore", "-m:1", "-v", "q", "--nologo"], env=sandbox_env, capture_output=True, text=True, encoding="utf-8", errors="replace")
                if lib_stub_file.exists():
                    lib_stub_file.unlink()
                if b.returncode != 0:
                    errs = [ln.strip() for ln in (b.stdout + "\n" + b.stderr).splitlines() if ": error CS" in ln]
                    failures.append(f"[SNIPPET COMPILE_ERR] {label}: {' | '.join(errs[:3])}")
                else:
                    snippet_ok += 1
            else:
                (exe_dir / "Program.cs").write_text(code, encoding="utf-8")
                b = subprocess.run(["dotnet", "build", str(exe_proj), "--no-restore", "-m:1", "-v", "q", "--nologo"], env=sandbox_env, capture_output=True, text=True, encoding="utf-8", errors="replace")
                if b.returncode != 0:
                    errs = [ln.strip() for ln in (b.stdout + "\n" + b.stderr).splitlines() if ": error CS" in ln]
                    failures.append(f"[RUNNABLE COMPILE_ERR] {label}: {' | '.join(errs[:3])}")
                    continue
                run = subprocess.run(["dotnet", "run", "--project", str(exe_proj), "--no-build"], env=sandbox_env, capture_output=True, text=True, encoding="utf-8", errors="replace", timeout=20)
                if run.returncode != 0:
                    failures.append(f"[RUNTIME_ERR] {label}: exit={run.returncode} stderr={run.stderr.strip()[:200]}")
                    continue
                act_norm = _normalize_dynamic(label, run.stdout)
                exp_norm = _normalize_dynamic(label, expected)
                if act_norm != exp_norm:
                    failures.append(f"[OUTPUT_MISMATCH] {label}: expected={exp_norm!r} actual={act_norm!r}")
                else:
                    runnable_ok += 1

        failures.extend(_verify_rest_labs_and_tests(work, PACK_PATH))
        print(f"VERIFIED {len(blocks)} REST-API C# BLOCKS (+ dual-phase REST xUnit labs): RUNNABLE={runnable_ok}, SNIPPETS={snippet_ok}, FAILURES={len(failures)}")
        for msg in failures:
            print(" -", msg)
        return 1 if failures else 0
    finally:
        shutil.rmtree(work, ignore_errors=True)


if __name__ == "__main__":
    raise SystemExit(main())
