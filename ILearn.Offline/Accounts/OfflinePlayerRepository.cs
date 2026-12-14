using System.Text.Json;
using System.Text.Json.Serialization.Metadata;
using Microsoft.JSInterop;

namespace ILearn.Offline.Accounts;

public sealed class OfflinePlayerRepository(IJSRuntime js) : IPlayerRepository
{
    static readonly JsonSerializerOptions CoreProgressJson = CreateCoreProgressOptions();
    readonly SemaphoreSlim saves = new(1, 1);

    static JsonSerializerOptions CreateCoreProgressOptions()
    {
        var resolver = new DefaultJsonTypeInfoResolver();
        resolver.Modifiers.Add(typeInfo =>
        {
            if (typeInfo.Type != typeof(StudyProgress)) return;
            for (var i = typeInfo.Properties.Count - 1; i >= 0; i--)
            {
                if (typeInfo.Properties[i].Name is nameof(StudyProgress.LabProgress) or nameof(StudyProgress.AssessmentAttempts))
                    typeInfo.Properties.RemoveAt(i);
            }
        });
        return new JsonSerializerOptions { TypeInfoResolver = resolver };
    }

    public async Task<Player> Profile(Guid owner)
    {
        var json = await js.InvokeAsync<string?>("ilearnOffline.read", "profile");
        return json is null ? new Player(owner, "بازیکن", PlayerPolicies.DefaultAvatar) :
            JsonSerializer.Deserialize<Player>(json) ?? throw new InvalidDataException("پروفایل خوانده نشد؛ از پشتیبان استفاده کن.");
    }

    public async Task Avatar(Guid owner, string avatar)
    {
        if (!PlayerPolicies.IsValidAvatar(avatar))
            throw new ArgumentException("کاراکتر نامعتبر است.");
        await SaveProfile((await Profile(owner)) with { Avatar = avatar });
    }

    public async Task SaveProfile(Player player)
    {
        if (!PlayerPolicies.IsValidName(player.Name) || !PlayerPolicies.IsValidAvatar(player.Avatar))
            throw new ArgumentException("نام باید بین ۱ تا ۵۰ نویسه باشد.");
        await js.InvokeVoidAsync("ilearnOffline.write", "profile",
            JsonSerializer.Serialize(player with { Name = player.Name.Trim() }));
    }

    sealed record LoadedProgressPayload(string? ProgressJson, UserLabProgress[] Labs, UserAssessmentAttempt[] Attempts);

    public async Task<Progress> Load(Guid owner)
    {
        var raw = await js.InvokeAsync<string?>("ilearnOffline.loadProgressWithStores");
        var payload = string.IsNullOrWhiteSpace(raw)
            ? new LoadedProgressPayload(null, [], [])
            : JsonSerializer.Deserialize<LoadedProgressPayload>(raw)
              ?? throw new InvalidDataException("سیو خوانده نشد؛ دادهٔ قبلی محفوظ است.");

        var progress = payload.ProgressJson is null
            ? new Progress()
            : JsonSerializer.Deserialize<Progress>(payload.ProgressJson)
              ?? throw new InvalidDataException("سیو خوانده نشد؛ دادهٔ قبلی محفوظ است.");

        progress.Study ??= new();
        progress.Study.LabProgress ??= [];
        progress.Study.AssessmentAttempts ??= [];

        foreach (var lp in payload.Labs ?? [])
        {
            if (!string.IsNullOrWhiteSpace(lp.LabId))
                progress.Study.LabProgress[lp.LabId] = lp;
        }

        foreach (var attempt in payload.Attempts ?? [])
        {
            if (progress.Study.AssessmentAttempts.All(existing => existing.Id != attempt.Id))
                progress.Study.AssessmentAttempts.Add(attempt);
        }

        return ProgressMigrator.NormalizeOnLoad(progress);
    }

    public async Task Save(Guid owner, Progress progress)
    {
        // Commit and revision check share one IndexedDB transaction, including across tabs.
        await saves.WaitAsync();
        try
        {
            ProgressMigrator.NormalizeOnLoad(progress);
            progress.Revision = await js.InvokeAsync<long>(
                "ilearnOffline.saveProgressWithStores",
                JsonSerializer.Serialize(progress, CoreProgressJson),
                JsonSerializer.Serialize(progress.Study.LabProgress.Values.ToArray()),
                JsonSerializer.Serialize(progress.Study.AssessmentAttempts.ToArray()));
        }
        finally { saves.Release(); }
    }
}
