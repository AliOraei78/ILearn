using Microsoft.Extensions.Hosting;
using Microsoft.Extensions.Logging;

namespace ILearn.Infrastructure.Curriculum;

sealed class CurriculumRuntime(PostgresCurriculum store, ILogger<CurriculumRuntime> logger) : BackgroundService
{
    CurriculumRevision? current;

    public CurriculumSnapshot Content => Volatile.Read(ref current)?.Content
        ?? throw new InvalidOperationException("Curriculum was requested before the database was loaded.");

    public override async Task StartAsync(CancellationToken cancellationToken)
    {
        await store.Initialize(cancellationToken);
        var revision = (await store.Read(cancellationToken: cancellationToken))!;
        revision.Content.RequirePublishedEdition();
        Volatile.Write(ref current, revision);
        await base.StartAsync(cancellationToken);
    }

    protected override async Task ExecuteAsync(CancellationToken stoppingToken)
    {
        using var timer = new PeriodicTimer(TimeSpan.FromSeconds(30));
        while (await timer.WaitForNextTickAsync(stoppingToken))
        {
            try
            {
                if (await store.Read(Volatile.Read(ref current)!.Number, stoppingToken) is { } revision)
                {
                    revision.Content.RequirePublishedEdition();
                    Volatile.Write(ref current, revision);
                }
            }
            catch (Exception error) when (!stoppingToken.IsCancellationRequested)
            {
                logger.LogError(error, "Could not refresh the curriculum from PostgreSQL. Keeping the previous validated version.");
            }
        }
    }
}
