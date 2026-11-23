using System.Security.Cryptography;
using System.Text.Json;
using ILearn.Infrastructure.Curriculum;
using Microsoft.JSInterop;

namespace ILearn.Offline.Curriculum;

static class OfflineCurriculum
{
    public static async Task<CurriculumSnapshot> Load(IJSRuntime js)
    {
        var cached = await js.InvokeAsync<CachedCurriculum?>("ilearnOffline.readCurriculum");
        var cachedVersion = cached is not null && Digest(cached.Bytes) == cached.Version ? cached.Version : null;
        try
        {
            var update = await js.InvokeAsync<CachedCurriculum?>("ilearnOffline.fetchCurriculum", cachedVersion);
            if (update is null) return CurriculumSnapshot.ReadPack(cached!.Bytes).RequirePublishedEdition();
            if (Digest(update.Bytes) != update.Version)
                throw new InvalidDataException("Offline curriculum pack does not match its version.");

            var content = CurriculumSnapshot.ReadPack(update.Bytes).RequirePublishedEdition();
            await js.InvokeVoidAsync("ilearnOffline.writeCurriculum", update.Version, update.Bytes);
            return content;
        }
        catch (Exception error) when (cachedVersion is not null && error is (IOException or InvalidDataException or JsonException or JSException))
        {
            return CurriculumSnapshot.ReadPack(cached!.Bytes).RequirePublishedEdition();
        }
    }

    static string Digest(byte[] bytes) => Convert.ToHexStringLower(SHA256.HashData(bytes));

    sealed record CachedCurriculum(string Version, byte[] Bytes);
}
