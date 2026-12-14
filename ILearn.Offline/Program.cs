using ILearn;
using ILearn.Offline;
using ILearn.Offline.Accounts;
using ILearn.Offline.Curriculum;
using ILearn.Offline.Reviewing;
using ILearn.Infrastructure.Curriculum;
using ILearn.Presentation;
using Microsoft.AspNetCore.Components.Web;
using Microsoft.AspNetCore.Components.WebAssembly.Hosting;
using Microsoft.JSInterop;

var builder = WebAssemblyHostBuilder.CreateDefault(args);
builder.RootComponents.Add<App>("#app");
builder.RootComponents.Add<HeadOutlet>("head::after");
CurriculumSnapshot? curriculum = null;
builder.Services.AddSingleton<IAcademyCatalog>(_ => curriculum
    ?? throw new InvalidOperationException("Offline curriculum has not been loaded."));
builder.Services.AddSingleton(TimeProvider.System);
builder.Services.AddScoped<ExperienceCalculator>();
builder.Services.AddScoped(sp => new StudyPlanner(StudyCatalog.FromCurriculum(sp.GetRequiredService<IAcademyCatalog>())));
builder.Services.AddScoped<StudySessionEngine>();
builder.Services.AddScoped<CoursePlacementService>();
builder.Services.AddScoped<InterviewSimulatorService>();
builder.Services.AddScoped<StudyWorkflowService>();
builder.Services.AddScoped(_ => new StudyTime());
builder.Services.AddScoped<IPlayerRepository, OfflinePlayerRepository>();
builder.Services.AddScoped<ICurrentPlayer, OfflineCurrentPlayer>();
builder.Services.AddScoped<PlayerStore>();
builder.Services.AddSingleton(sp =>
{
    var fixedOpenRouter = ((IJSInProcessRuntime)sp.GetRequiredService<IJSRuntime>()).Invoke<bool>("ilearnOffline.isAndroid");
    return new AiPolicyOptions(FixedOpenRouter: fixedOpenRouter);
});
builder.Services.AddSingleton(new LearningUiOptions { LocalProfile = true });
builder.Services.AddScoped(_ => new HttpClient { Timeout = TimeSpan.FromSeconds(180) });
builder.Services.AddScoped<OfflineAiSettingsStore>();
builder.Services.AddScoped<IAiSettingsStore>(sp => sp.GetRequiredService<OfflineAiSettingsStore>());
builder.Services.AddScoped<IAiProfileResolver>(sp => sp.GetRequiredService<OfflineAiSettingsStore>());
builder.Services.AddScoped<MobileReviewer>();
builder.Services.AddScoped<IReviewer>(sp => sp.GetRequiredService<MobileReviewer>());
builder.Services.AddScoped<ITutorModel>(sp => sp.GetRequiredService<MobileReviewer>());
builder.Services.AddScoped<ITutorChatStore, OfflineTutorChatStore>();
builder.Services.AddScoped<TutorChat>();
builder.Services.AddScoped<TutorContextState>();
var host = builder.Build();
var js = host.Services.GetRequiredService<IJSRuntime>();
try
{
    curriculum = await OfflineCurriculum.Load(js);
}
catch (Exception error)
{
    Console.Error.WriteLine(error);
    await js.InvokeVoidAsync("ilearnOffline.showCurriculumError");
    throw;
}
await host.RunAsync();
