using Npgsql;

namespace ILearn.Infrastructure.Server.Shared;

/// <summary>Translates PostgreSQL exceptions into domain-level storage and duplicate-account errors.</summary>
internal static class StorageErrors
{
    internal static async Task<T> Run<T>(Func<Task<T>> action)
    {
        try
        {
            return await action();
        }
        catch (PostgresException ex) when (ex.SqlState == "23505")
        {
            throw new DuplicateAccountException(ex);
        }
        catch (NpgsqlException ex)
        {
            throw new AccountStorageException("Database operation failed.", ex);
        }
    }

    internal static Task Run(Func<Task> action) => Run(async () =>
    {
        await action();
        return true;
    });
}
