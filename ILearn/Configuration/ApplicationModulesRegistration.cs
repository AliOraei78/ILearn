using ILearn.Presentation;

namespace ILearn.Configuration;

internal static class ApplicationModulesRegistration
{
    public static IServiceCollection AddApplicationModules(this IServiceCollection services)
    {
        services.AddSingleton(TimeProvider.System);
        services.AddScoped<ICurrentPlayer, CurrentPlayer>();
        services.AddScoped<PlayerStore>();
        services.AddScoped<ExperienceCalculator>();
        services.AddScoped(sp => new StudyPlanner(StudyCatalog.FromCurriculum(sp.GetRequiredService<IAcademyCatalog>())));
        services.AddScoped<StudySessionEngine>();
        services.AddScoped<CoursePlacementService>();
        services.AddScoped<InterviewSimulatorService>();
        services.AddScoped<StudyWorkflowService>();
        services.AddScoped(_ => new StudyTime());
        services.AddSingleton(new LearningUiOptions());
        return services;
    }
}
