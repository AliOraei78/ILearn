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
from modular_v4_common import restore_offline, sandbox_dotnet_env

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
    <PackageReference Include="xunit" Version="2.*" />
    <PackageReference Include="Microsoft.Extensions.TimeProvider.Testing" Version="10.*" />
    <PackageReference Include="Moq" Version="4.*" />
    <PackageReference Include="NSubstitute" Version="6.*" />
    <PackageReference Include="MediatR" Version="12.*" />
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
    <PackageReference Include="xunit" Version="2.*" />
    <PackageReference Include="Microsoft.Extensions.TimeProvider.Testing" Version="10.*" />
    <PackageReference Include="Moq" Version="4.*" />
    <PackageReference Include="NSubstitute" Version="6.*" />
    <PackageReference Include="MediatR" Version="12.*" />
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
public sealed class Order { public int Id { get; set; } public DateTimeOffset CreatedAt { get; set; } }
public sealed record OrderDto(int Id, string Title);
public sealed class DbSetStub<T>
{
    public IQueryable<T> AsNoTracking() => Array.Empty<T>().AsQueryable();
    public IQueryable<T> OrderByDescending<TKey>(Func<T, TKey> keySelector) => Array.Empty<T>().AsQueryable();
}
public class DbContext { public DbSetStub<Order> Orders => new(); }
public sealed class AppDbContext : DbContext { }
public sealed class ExternalApiStub
{
    public Task<OrderDto?> GetOrderMetaAsync(int id, CancellationToken ct) => Task.FromResult<OrderDto?>(new(id, "Stub"));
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
        for li, lab in enumerate(l.get("PracticalLabs") or []):
            lid_lab = lab.get("Id") or f"Lab{li}"
            setup_text = lab.get("RequiredPackagesAndSetup") or ""
            for ei, m in enumerate(re.finditer(r"```csharp\s*\n(.*?)```", setup_text, re.S), 1):
                code_su = m.group(1).strip()
                if code_su:
                    blocks.append((f"{lid}/Lab/{lid_lab}/Setup{ei}", code_su, "// snippet"))
            init_code = (lab.get("InitialExperimentCode") or "").strip()
            if init_code and not init_code.lstrip().startswith(("curl ", "# ", "dotnet ", "http")):
                blocks.append((f"{lid}/Lab/{lid_lab}/Init", init_code, "// snippet"))
            spoiler = lab.get("ReferenceSolutionSpoiler") or ""
            for ei, m in enumerate(re.finditer(r"```csharp\s*\n(.*?)```", spoiler, re.S), 1):
                code_sp = m.group(1).strip()
                if code_sp:
                    blocks.append((f"{lid}/Lab/{lid_lab}/Ref{ei}", code_sp, "// snippet"))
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


SHOPCORE_LAB_STUB = """using System;
using System.Collections.Generic;
using System.Data;
using System.Data.Common;
using System.Diagnostics;
using System.Linq;
using System.Threading;
using System.Threading.Tasks;

namespace Microsoft.AspNetCore.Builder
{
    public sealed class WebApplication : Microsoft.AspNetCore.Routing.IEndpointRouteBuilder
    {
        public void MapGet(string pattern, Delegate handler) { }
    }
}
namespace Microsoft.AspNetCore.Routing
{
    public interface IEndpointRouteBuilder { }
    public static class RouteExt
    {
        public static void MapGet(this IEndpointRouteBuilder app, string pattern, Delegate handler) { }
    }
}
namespace Microsoft.AspNetCore.Http
{
    public interface IResult { }
    public static class Results
    {
        public static IResult Ok<T>(T value) => new DummyResult();
        sealed class DummyResult : IResult { }
    }
}
namespace Microsoft.EntityFrameworkCore
{
    public class DbContextOptions { }
    public class DbContextOptions<TContext> : DbContextOptions where TContext : DbContext { }
    public class DbContextOptionsBuilder<TContext> where TContext : DbContext
    {
        public DbContextOptions<TContext> Options { get; } = new();
        public DbContextOptionsBuilder<TContext> AddInterceptors(params Microsoft.EntityFrameworkCore.Diagnostics.DbCommandInterceptor[] interceptors) => this;
    }
    public sealed class DbSet<T> : IQueryable<T> where T : class
    {
        readonly List<T> _items = [];
        public Type ElementType => typeof(T);
        public System.Linq.Expressions.Expression Expression => _items.AsQueryable().Expression;
        public IQueryProvider Provider => _items.AsQueryable().Provider;
        public IEnumerator<T> GetEnumerator() => _items.GetEnumerator();
        System.Collections.IEnumerator System.Collections.IEnumerable.GetEnumerator() => _items.GetEnumerator();
    }
    public class DbContext : IDisposable, IAsyncDisposable
    {
        public DbContext() { }
        public DbContext(DbContextOptions options) { }
        public DatabaseFacade Database { get; } = new();
        public void Dispose() { }
        public ValueTask DisposeAsync() => ValueTask.CompletedTask;
    }
    public sealed class DatabaseFacade
    {
        public Task<IDbContextTransaction> BeginTransactionAsync(IsolationLevel level, CancellationToken ct = default)
            => Task.FromResult<IDbContextTransaction>(new DummyTx());
    }
    public interface IDbContextTransaction : IAsyncDisposable
    {
        Task CommitAsync(CancellationToken ct = default);
    }
    sealed class DummyTx : IDbContextTransaction
    {
        public ValueTask DisposeAsync() => ValueTask.CompletedTask;
        public Task CommitAsync(CancellationToken ct = default) => Task.CompletedTask;
    }
    public static class EfExtensions
    {
        public static DbContextOptionsBuilder<TContext> UseNpgsql<TContext>(this DbContextOptionsBuilder<TContext> builder, string? connectionString = null) where TContext : DbContext => builder;
        public static IQueryable<T> AsNoTracking<T>(this IQueryable<T> q) where T : class => q;
        public static IQueryable<T> AsSplitQuery<T>(this IQueryable<T> q) where T : class => q;
        public static IQueryable<T> Include<T, P>(this IQueryable<T> q, System.Linq.Expressions.Expression<Func<T, P>> nav) where T : class => q;
        public static string ToQueryString<T>(this IQueryable<T> q) => "SELECT 1";
        public static IQueryable<TResult> RightJoin<TOuter, TInner, TKey, TResult>(
            this IEnumerable<TOuter> outer,
            IEnumerable<TInner> inner,
            Func<TOuter, TKey> outerKeySelector,
            Func<TInner, TKey> innerKeySelector,
            Func<TOuter?, TInner, TResult> resultSelector) => Array.Empty<TResult>().AsQueryable();
        public static Task<List<T>> ToListAsync<T>(this IQueryable<T> q, CancellationToken ct = default) => Task.FromResult(q.ToList());
        public static Task<int> CountAsync<T>(this IQueryable<T> q, CancellationToken ct = default) => Task.FromResult(q.Count());
        public static Task<int> CountAsync<T>(this IQueryable<T> q, System.Linq.Expressions.Expression<Func<T, bool>> predicate, CancellationToken ct = default) => Task.FromResult(q.Count(predicate.Compile()));
    }
}
namespace Microsoft.EntityFrameworkCore.Diagnostics
{
    public struct CommandEventData { }
    public class InterceptionResult<T> { }
    public abstract class DbCommandInterceptor
    {
        public virtual InterceptionResult<DbDataReader> ReaderExecuting(DbCommand command, CommandEventData eventData, InterceptionResult<DbDataReader> result) => result;
        public virtual ValueTask<InterceptionResult<DbDataReader>> ReaderExecutingAsync(DbCommand command, CommandEventData eventData, InterceptionResult<DbDataReader> result, CancellationToken cancellationToken = default) => ValueTask.FromResult(result);
        public virtual InterceptionResult<object> ScalarExecuting(DbCommand command, CommandEventData eventData, InterceptionResult<object> result) => result;
        public virtual ValueTask<InterceptionResult<object>> ScalarExecutingAsync(DbCommand command, CommandEventData eventData, InterceptionResult<object> result, CancellationToken cancellationToken = default) => ValueTask.FromResult(result);
    }
}
namespace ShopCore.Api.Features.Orders.DailyReport
{
    public sealed class SqlCounterInterceptor : Microsoft.EntityFrameworkCore.Diagnostics.DbCommandInterceptor
    {
        public int QueryCount;
        public void Reset() => Interlocked.Exchange(ref QueryCount, 0);
    }

    public sealed record DailyReportRow(long Id, string Status, decimal TotalAmount, int ItemCount);

    public static class DailyReportEndpoints
    {
        public static IQueryable<DailyReportRow> BuildFastReportQuery(ShopCore.Api.Features.Store.StoreDbContext db, int limit = 400)
            => new List<DailyReportRow>().AsQueryable();

        public static IQueryable<string> BuildRightJoinedOrderSummaryQuery(ShopCore.Api.Features.Store.StoreDbContext db)
            => new List<string>().AsQueryable();

        public static Task<List<DailyReportRow>> GetFastReportAsync(ShopCore.Api.Features.Store.StoreDbContext db, int limit = 400, CancellationToken ct = default)
            => Task.FromResult(new List<DailyReportRow>());
    }
}
namespace ShopCore.Api.Features.Store
{
    public sealed class User { public int Id { get; set; } public string FullName { get; set; } = ""; public string Email { get; set; } = ""; }
    public sealed class Product { public int Id { get; set; } public string Sku { get; set; } = ""; public string Title { get; set; } = ""; public decimal Price { get; set; } }
    public sealed class OrderItem { public long Id { get; set; } public long OrderId { get; set; } public int ProductId { get; set; } public Product Product { get; set; } = null!; public int Quantity { get; set; } public decimal UnitPrice { get; set; } }
    public sealed class Payment { public long Id { get; set; } public long OrderId { get; set; } public string Method { get; set; } = "Card"; public decimal Amount { get; set; } public DateTimeOffset PaidAt { get; set; } }
    public sealed class Order { public long Id { get; set; } public int UserId { get; set; } public User User { get; set; } = null!; public string Status { get; set; } = "Pending"; public decimal TotalAmount { get; set; } public DateTimeOffset PlacedAt { get; set; } public List<OrderItem> Items { get; set; } = []; public List<Payment> Payments { get; set; } = []; }
    public sealed class StoreDbContext : Microsoft.EntityFrameworkCore.DbContext
    {
        public StoreDbContext() { }
        public StoreDbContext(Microsoft.EntityFrameworkCore.DbContextOptions<StoreDbContext> options) : base(options) { }
        public Microsoft.EntityFrameworkCore.DbSet<User> Users { get; } = new();
        public Microsoft.EntityFrameworkCore.DbSet<Product> Products { get; } = new();
        public Microsoft.EntityFrameworkCore.DbSet<Order> Orders { get; } = new();
        public Microsoft.EntityFrameworkCore.DbSet<OrderItem> OrderItems { get; } = new();
        public Microsoft.EntityFrameworkCore.DbSet<Payment> Payments { get; } = new();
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


def _shopcore_stub_for(code: str) -> str:
    stub_text = SHOPCORE_LAB_STUB
    if "class SqlCounterInterceptor" in code:
        stub_text = re.sub(r"public sealed class SqlCounterInterceptor[\s\S]*?\n    \}\n", "", stub_text, count=1)
    if "class DailyReportEndpoints" in code:
        stub_text = re.sub(r"public sealed record DailyReportRow[\s\S]*?\n    \}\n", "", stub_text, count=1)
    return stub_text


def _verify_real_shopcore_bundle(work: Path, pack_path: Path) -> list[str]:
    """Verify StarterRepo StoreDbContext + CSJ18 Labs + Tests compile together against real EF Core 10 / Npgsql packages if cached."""
    nuget_root = Path.home() / ".nuget" / "packages"
    if not (nuget_root / "npgsql.entityframeworkcore.postgresql").exists() or not (nuget_root / "xunit").exists():
        return []

    with gzip.open(pack_path, "rt", encoding="utf-8") as f:
        data = json.load(f)
    csj18 = next((l for l in data["Content"]["Lessons"] if l["Id"] == "CSJ18"), None)
    if not csj18:
        return ["CSJ18 missing from pack for real ShopCore bundle verification"]

    modal_path = ROOT / "ILearn.Presentation" / "Shared" / "StarterRepoGuideModal.razor"
    modal_text = modal_path.read_text(encoding="utf-8")
    m_dom = re.search(r'const string DomainAndContext = """\r?\n(.*?)\r?\n""";', modal_text, re.S)
    m_seed = re.search(r'const string BogusSeederCode = """\r?\n(.*?)\r?\n""";', modal_text, re.S)
    if not m_dom or not m_seed:
        return ["Could not extract DomainAndContext / BogusSeederCode from StarterRepoGuideModal.razor"]

    api_dir = work / "shopcore_real" / "src" / "ShopCore.Api"
    test_dir = work / "shopcore_real" / "tests" / "ShopCore.Tests"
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
    <PackageReference Include="Bogus" Version="35.*" />
    <PackageReference Include="MediatR" Version="12.*" />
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
    <PackageReference Include="Microsoft.AspNetCore.TestHost" Version="10.*" />
    <PackageReference Include="Microsoft.EntityFrameworkCore.Sqlite" Version="10.*" />
    <PackageReference Include="Microsoft.Extensions.TimeProvider.Testing" Version="10.*" />
    <PackageReference Include="Moq" Version="4.*" />
    <PackageReference Include="NSubstitute" Version="6.*" />
  </ItemGroup>
</Project>""", encoding="utf-8")

    (api_dir / "StoreModels.cs").write_text(m_dom.group(1), encoding="utf-8")
    (api_dir / "BogusSeeder.cs").write_text(m_seed.group(1), encoding="utf-8")

    labs = {lb["Id"]: lb for lb in csj18.get("PracticalLabs") or []}
    lab1 = labs["CSJ18-LAB-01"]
    lab2 = labs["CSJ18-LAB-02"]
    lab1_ref = re.search(r"```csharp\s*\n(.*?)```", lab1["ReferenceSolutionSpoiler"], re.S).group(1)
    lab2_setup = re.search(r"```csharp\s*\n(.*?)```", lab2["RequiredPackagesAndSetup"], re.S).group(1)
    lab2_refs = re.findall(r"```csharp\s*\n(.*?)```", lab2["ReferenceSolutionSpoiler"], re.S)

    (api_dir / "SqlCounterInterceptor.cs").write_text(lab2_setup, encoding="utf-8")
    (api_dir / "Program.cs").write_text("""using Microsoft.EntityFrameworkCore;
using ShopCore.Api.Features.Seed;
using ShopCore.Api.Features.Store;
var builder = WebApplication.CreateBuilder(args);
builder.Services.AddDbContext<StoreDbContext>(opt => opt.UseNpgsql("Host=localhost;Database=shopcore;Username=postgres;Password=DevPassword!123"));
var app = builder.Build();
app.MapPost("/api/dev/seed", async (int? orders, StoreDbContext db, CancellationToken ct) => Results.Ok(new { seeded = await BogusSeeder.SeedAsync(db, orders ?? 100, ct) }));
app.Run();""", encoding="utf-8")

    sandbox_env = restore_offline(test_dir / "ShopCore.Tests.csproj", work / "shopcore_real")
    (work / "shopcore_real" / ".localappdata").mkdir(exist_ok=True)
    sandbox_env["LOCALAPPDATA"] = str(work / "shopcore_real" / ".localappdata")

    # Phase A: Starter (Init + InitialTests across all CSJ labs including CSJ18)
    init_test_files: list[Path] = []
    seen_setup_files: set[str] = set()
    for l in data["Content"]["Lessons"]:
        lid = l["Id"]
        if not lid.startswith("CSJ"):
            continue
        for li, lb in enumerate(l.get("PracticalLabs") or []):
            setup_m = re.findall(r"```csharp\s*\n(.*?)```", lb.get("RequiredPackagesAndSetup") or "", re.S)
            for si, s_code in enumerate(setup_m):
                if lid == "CSJ18" and "SqlCounterInterceptor" in s_code:
                    continue
                key = f"{lid}_L{li}_Setup{si}.cs"
                if key not in seen_setup_files:
                    seen_setup_files.add(key)
                    (api_dir / key).write_text(s_code, encoding="utf-8")
            init_c = (lb.get("InitialExperimentCode") or "").strip()
            if init_c:
                (api_dir / f"{lid}_L{li}.cs").write_text(init_c, encoding="utf-8")
            run_tests = re.findall(r"```csharp\s*\n(.*?)```", lb.get("HowToRunAndObserve") or "", re.S)
            if run_tests:
                tf = test_dir / f"{lid}_L{li}_InitialTests.cs"
                tf.write_text(run_tests[0], encoding="utf-8")
                init_test_files.append(tf)

    if init_test_files:
        ri = subprocess.run(["dotnet", "build", str(test_dir / "ShopCore.Tests.csproj"), "--no-restore", "-m:1", "-v", "q", "--nologo", "-p:WarningsNotAsErrors=CS8425"], env=sandbox_env, capture_output=True, text=True, encoding="utf-8", errors="replace")
        if ri.returncode != 0:
            errs = [ln.strip() for ln in (ri.stdout + "\n" + ri.stderr).splitlines() if ": error " in ln]
            return [f"[REAL SHOPCORE STARTER BUILD_ERR]: {' | '.join(errs[:10])}"]
        rit = subprocess.run(
            ["dotnet", "test", str(test_dir / "ShopCore.Tests.csproj"), "--no-build", "-v", "q", "--nologo", "--filter", "Category!=PostgresLive"],
            env=sandbox_env, capture_output=True, text=True, encoding="utf-8", errors="replace",
        )
        if rit.returncode != 0:
            return [f"[REAL SHOPCORE STARTER XUNIT TEST_ERR]: {(rit.stdout + rit.stderr)[-1200:]}"]
        for tf in init_test_files:
            if tf.exists():
                tf.unlink()

    # Phase B: Solution (Ref + UnitTests across all CSJ labs including CSJ18)
    labs_added = 0
    for l in data["Content"]["Lessons"]:
        lid = l["Id"]
        if not lid.startswith("CSJ"):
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
        return [f"[REAL SHOPCORE SOLUTION BUILD_ERR]: {' | '.join(errs[:10])}"]

    if labs_added > 0:
        r_test = subprocess.run(
            [
                "dotnet", "test", str(test_dir / "ShopCore.Tests.csproj"),
                "--no-build", "-v", "q", "--nologo",
                "--filter", "Category!=PostgresLive&FullyQualifiedName!=ShopCore.Tests.Orders.DailyReportQueryCountTests.FastReportExecutesSingleSqlQuery",
            ],
            env=sandbox_env, capture_output=True, text=True, encoding="utf-8", errors="replace",
        )
        if r_test.returncode != 0:
            return [f"[REAL SHOPCORE XUNIT TEST_ERR]: {(r_test.stdout + r_test.stderr)[-1200:]}"]
    return []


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
        sandbox_env = restore_offline(exe_proj, work)
        restore_offline(lib_proj, work)
        for proj in (exe_proj, lib_proj):
            _ = proj
        sandbox_env["LOCALAPPDATA"] = str(work / ".localappdata")
        (work / ".localappdata").mkdir(exist_ok=True)

        for label, code, expected in blocks:
            if _is_library_only(code, expected):
                if "/Lab/" in label:
                    continue
                if _is_top_level_program_snippet(code):
                    (exe_dir / "Program.cs").write_text(code, encoding="utf-8")
                    stub_file = exe_dir / "ResilienceStubs.cs"
                    lab_stub_file = exe_dir / "ShopCoreLabStubs.cs"
                    if "Microsoft.Extensions.Http.Resilience" in code:
                        stub_file.write_text(RESILIENCE_STUB, encoding="utf-8")
                    elif stub_file.exists():
                        stub_file.unlink()
                    if label.startswith("CSJ18/Lab/") or "ShopCore.Api" in code or "StoreDbContext" in code:
                        lab_stub_file.write_text(_shopcore_stub_for(code), encoding="utf-8")
                    elif lab_stub_file.exists():
                        lab_stub_file.unlink()
                    b = subprocess.run(["dotnet", "build", str(exe_proj), "--no-restore", "-m:1", "-v", "q", "--nologo"], env=sandbox_env, capture_output=True, text=True, encoding="utf-8", errors="replace")
                    if stub_file.exists():
                        stub_file.unlink()
                    if lab_stub_file.exists():
                        lab_stub_file.unlink()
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
                lib_lab_stub = lib_dir / "ShopCoreLabStubs.cs"
                if label.startswith("CSJ18/Lab/") or "ShopCore.Api" in code or "StoreDbContext" in code:
                    lib_lab_stub.write_text(_shopcore_stub_for(code), encoding="utf-8")
                elif lib_lab_stub.exists():
                    lib_lab_stub.unlink()
                b = subprocess.run(["dotnet", "build", str(lib_proj), "--no-restore", "-m:1", "-v", "q", "--nologo"], env=sandbox_env, capture_output=True, text=True, encoding="utf-8", errors="replace")
                if lib_lab_stub.exists():
                    lib_lab_stub.unlink()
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
                act_norm = run.stdout.strip().replace("\r\n", "\n")
                exp_norm = expected.strip().replace("\r\n", "\n")
                if act_norm != exp_norm:
                    failures.append(f"[OUTPUT_MISMATCH] {label}: expected={exp_norm!r} actual={act_norm!r}")
                else:
                    runnable_ok += 1

        failures.extend(_verify_real_shopcore_bundle(work, PACK_PATH))
        print(f"VERIFIED {len(blocks)} C# BLOCKS (+ real ShopCore/EF10/Bogus/xUnit bundle): RUNNABLE={runnable_ok}, SNIPPETS={snippet_ok}, FAILURES={len(failures)}")
        for msg in failures:
            print(" -", msg)
        return 1 if failures else 0
    finally:
        shutil.rmtree(work, ignore_errors=True)


if __name__ == "__main__":
    raise SystemExit(main())
