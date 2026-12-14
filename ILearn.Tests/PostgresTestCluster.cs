using System.Diagnostics;
using System.Net;
using System.Net.Sockets;
using Npgsql;

namespace ILearn.Tests;

[CollectionDefinition("Postgres")]
public sealed class PostgresCollection : ICollectionFixture<PostgresTestCluster>;

public sealed class PostgresTestCluster : IAsyncLifetime
{
    readonly string dataDir = Path.Combine(Path.GetTempPath(), "ilearn-pg-test-" + Guid.NewGuid().ToString("N"));
    int port;
    string binDir = "";
    bool started;

    public string CurriculumConnection => Connection("ilearn_curriculum_test", "postgres");
    public string MigrationConnection => Connection("ilearn_migration_test", "postgres");
    public string PersistenceConnection => Connection("ilearn_persistence_test", "postgres");
    public string SecurityAppConnection => Connection("ilearn_security_test", "ilearn_test_app", "test-app-pw");

    public async Task InitializeAsync()
    {
        binDir = FindPgBin();
        port = GetFreePort();
        Directory.CreateDirectory(dataDir);

        RunTool("initdb.exe", $"\"{dataDir}\" -U postgres -E UTF8 --auth=trust -A trust");
        var logFile = Path.Combine(dataDir, "postgres.log");
        RunTool("pg_ctl.exe", $"start -D \"{dataDir}\" -l \"{logFile}\" -o \"-h 127.0.0.1 -p {port}\" -w");
        started = true;

        await using var admin = NpgsqlDataSource.Create(Connection("postgres", "postgres"));
        await using var conn = await admin.OpenConnectionAsync();
        await Execute(conn, "CREATE DATABASE ilearn_curriculum_test");
        await Execute(conn, "CREATE DATABASE ilearn_migration_test");
        await Execute(conn, "CREATE DATABASE ilearn_persistence_test");
        await Execute(conn, "CREATE DATABASE ilearn_security_test");
        await Execute(conn, """
            CREATE ROLE ilearn_test_app LOGIN NOSUPERUSER NOCREATEDB NOCREATEROLE NOREPLICATION NOBYPASSRLS PASSWORD 'test-app-pw';
            GRANT CONNECT ON DATABASE ilearn_security_test TO ilearn_test_app;
            """);

        await using var secAdmin = NpgsqlDataSource.Create(Connection("ilearn_security_test", "postgres"));
        await using var secConn = await secAdmin.OpenConnectionAsync();
        await Execute(secConn, "GRANT USAGE, CREATE ON SCHEMA public TO ilearn_test_app;");
    }

    public async Task DisposeAsync()
    {
        if (started)
        {
            try { RunTool("pg_ctl.exe", $"stop -D \"{dataDir}\" -m fast -w"); }
            catch { /* best effort cleanup */ }
        }

        NpgsqlConnection.ClearAllPools();

        for (var attempt = 0; attempt < 10; attempt++)
        {
            try
            {
                if (Directory.Exists(dataDir)) Directory.Delete(dataDir, recursive: true);
                break;
            }
            catch (IOException) { await Task.Delay(150); }
            catch (UnauthorizedAccessException) { await Task.Delay(150); }
        }
    }

    public async Task<string> CreateDatabaseAsync(string database)
    {
        await using var admin = NpgsqlDataSource.Create(Connection("postgres", "postgres"));
        await using var conn = await admin.OpenConnectionAsync();
        await Execute(conn, $"CREATE DATABASE \"{database.Replace("\"", "")}\"");
        return Connection(database, "postgres");
    }

    string Connection(string database, string username, string? password = null)
    {
        var builder = new NpgsqlConnectionStringBuilder
        {
            Host = "127.0.0.1",
            Port = port,
            Database = database,
            Username = username,
            Pooling = false
        };
        if (password is not null) builder.Password = password;
        return builder.ConnectionString;
    }

    static string FindPgBin()
    {
        var candidates = new[]
        {
            Environment.GetEnvironmentVariable("ILEARN_PG_BIN"),
            @"C:\Program Files\PostgreSQL\18\bin",
            @"C:\Program Files\PostgreSQL\17\bin",
            @"C:\Program Files\PostgreSQL\16\bin"
        };
        return candidates.FirstOrDefault(path => !string.IsNullOrWhiteSpace(path) && File.Exists(Path.Combine(path, "pg_ctl.exe")))
            ?? throw new InvalidOperationException("PostgreSQL binaries not found. Set ILEARN_PG_BIN.");
    }

    static int GetFreePort()
    {
        using var listener = new TcpListener(IPAddress.Loopback, 0);
        listener.Start();
        return ((IPEndPoint)listener.LocalEndpoint).Port;
    }

    static async Task Execute(NpgsqlConnection conn, string sql)
    {
        await using var cmd = new NpgsqlCommand(sql, conn);
        await cmd.ExecuteNonQueryAsync();
    }

    void RunTool(string exe, string arguments)
    {
        var info = new ProcessStartInfo(Path.Combine(binDir, exe), arguments)
        {
            UseShellExecute = false,
            CreateNoWindow = true
        };
        using var process = Process.Start(info)
            ?? throw new InvalidOperationException($"Failed to launch {exe}");
        if (!process.WaitForExit(30000))
        {
            try { process.Kill(entireProcessTree: true); } catch { }
            throw new TimeoutException($"{exe} timed out.");
        }
        if (process.ExitCode != 0)
            throw new InvalidOperationException($"{exe} exited with code {process.ExitCode}. Args: {arguments}");
    }
}
