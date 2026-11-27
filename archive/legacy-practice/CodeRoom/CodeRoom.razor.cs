using ILearn.Features.Study.Views;
using Microsoft.AspNetCore.Components;

namespace ILearn.Features.CodeRoom;

public partial class CodeRoom
{
    [SupplyParameterFromQuery(Name = "subject")] public string? SubjectQuery { get; set; }
    [SupplyParameterFromQuery(Name = "chapter")] public string? ChapterQuery { get; set; }
    [SupplyParameterFromQuery(Name = "template")] public string? TemplateQuery { get; set; }
    [SupplyParameterFromQuery(Name = "exercise")] public string? ExerciseQuery { get; set; }

    CodeExercise? exercise;
    List<CodeExercise> filtered = [];
    string subject = "", chapter = "", template = "", selectionNotice = "";

    protected override Entry? entry => GetEntry(exercise?.Key);
    protected override string AnswerLabel => "متن";
    protected override string LoadError => "تمرین‌ها باز نشدند؛ اتصال را بررسی کن و دوباره تلاش کن.";

    IReadOnlyList<CodeSubject> SubjectOptions =>
        CodeRoomCatalog.CodeSubjects
            .Where(s => CodeRoomCatalog.CodeExercises.Any(e => e.Subject == s.Id))
            .Concat(CodeRoomCatalog.CodeExercises
                .Where(e => CodeRoomCatalog.CodeSubjects.All(s => s.Id != e.Subject))
                .GroupBy(e => e.Subject)
                .Select(g => new CodeSubject(g.Key, g.First().Technology, null)))
            .ToList();

    string DefaultSubject => SubjectOptions.FirstOrDefault()?.Id ?? "";
    string SubjectTitle(string id) => SubjectOptions.FirstOrDefault(s => s.Id == id)?.Title ?? id;
    bool IsPreviewSubject => exercise is not null &&
        CodeRoomCatalog.CodeSubjects.FirstOrDefault(s => s.Id == exercise.Subject)?.CourseId is null;

    CodeTemplate? Format => exercise is null
        ? null
        : CodeRoomCatalog.CodeTemplates.FirstOrDefault(item => item.Id == exercise.Template);

    string? PreparationLink
    {
        get
        {
            if (exercise is null ||
                Academy.Lessons.FirstOrDefault(lesson => lesson.Subject == exercise.Subject && lesson.Id == exercise.LessonId) is not { } item)
                return null;
            var position = Array.FindIndex(item.Sessions, part => part.ActivityIds.Contains(exercise.Activity.Id));
            return StudyLinks.Chapter(item.Id, item.GetSessionResumeIndex(Math.Max(0, position)));
        }
    }

    IEnumerable<CodeExercise> SubjectExercises => CodeRoomCatalog.CodeExercises.Where(item => item.Subject == subject);

    IReadOnlyList<KeyValuePair<string, string>> ExerciseOptions => filtered
        .Select(item => new KeyValuePair<string, string>(
            item.Key,
            item.LessonId + " · " + item.Activity.Title + (progress!.Entries.GetValueOrDefault(item.Key)?.Complete == true ? " ✓" : "")))
        .ToList();

    IReadOnlyList<KeyValuePair<string, string>> ChapterOptions =>
        new[] { new KeyValuePair<string, string>("", "همه فصل‌ها") }
            .Concat(SubjectExercises.GroupBy(item => item.LessonId).OrderBy(group => group.Key)
                .Select(group => new KeyValuePair<string, string>(group.Key, group.Key + " · " + group.First().LessonTitle)))
            .ToList();

    int Xp { get; set; }

    protected override void RefreshSavedProgress() => Xp = ExperienceCalc.Calculate(progress!);

    protected override async Task OnParametersSetAsync()
    {
        if (progress is null) return;
        CancelReview();
        saveStatus = "";
        var requested = CodeRoomCatalog.CodeExercises.FirstOrDefault(item => item.Key == ExerciseQuery);
        var remembered = CodeRoomCatalog.CodeExercises.FirstOrDefault(item => item.Key == progress.CodeRoomExercise);
        subject = SubjectQuery ?? requested?.Subject ?? remembered?.Subject ?? DefaultSubject;
        var invalidSubject = !CodeRoomCatalog.CodeExercises.Any(item => item.Subject == subject);
        if (invalidSubject) subject = DefaultSubject;
        chapter = ChapterQuery ?? "";
        template = TemplateQuery ?? "";
        filtered = SubjectExercises.Where(item =>
            (chapter.Length == 0 || item.LessonId == chapter) &&
            (template.Length == 0 || item.Template == template)).ToList();
        exercise = filtered.FirstOrDefault(item => item.Key == ExerciseQuery) ??
            (ExerciseQuery is null ? filtered.FirstOrDefault(item => item.Key == progress.CodeRoomExercise) : null) ??
            filtered.FirstOrDefault(item => item.LessonId == progress.Lesson) ??
            filtered.FirstOrDefault();
        if (exercise is not null && progress.CodeRoomExercise != exercise.Key)
        {
            progress.CodeRoomExercise = exercise.Key;
            MarkChanged();
            await Save(false);
        }
        selectionNotice = ExerciseQuery is not null && exercise?.Key != ExerciseQuery
            ? "تمرین درخواستی پیدا نشد؛ تمرین‌های آماده نمایش داده شدند."
            : invalidSubject ? $"موضوع درخواستی پیدا نشد؛ تمرین‌های {SubjectTitle(subject)} نمایش داده شدند." : "";
    }

    string Url(string selectedSubject, string selectedChapter, string selectedTemplate, string? key = null) =>
        "/code-room?subject=" + Uri.EscapeDataString(selectedSubject) +
        (selectedChapter.Length > 0 ? "&chapter=" + Uri.EscapeDataString(selectedChapter) : "") +
        (selectedTemplate.Length > 0 ? "&template=" + Uri.EscapeDataString(selectedTemplate) : "") +
        (key is not null ? "&exercise=" + Uri.EscapeDataString(key) : "");

    Task ChangeSubject(ChangeEventArgs e) => Go(Url(e.Value?.ToString() ?? DefaultSubject, "", template));
    Task ChangeChapter(ChangeEventArgs e) => Go(Url(subject, e.Value?.ToString() ?? "", template));
    Task ChangeTemplate(ChangeEventArgs e) => Go(Url(subject, chapter, e.Value?.ToString() ?? ""));
    Task ChangeExercise(ChangeEventArgs e) => Go(Url(subject, chapter, template, e.Value?.ToString()));
    Task ClearFilters() => Go(Url(CodeRoomCatalog.CodeExercises.Any(item => item.Subject == subject) ? subject : DefaultSubject, "", ""));

    Task UseStarter() => entry is not null && entry.Draft.Length == 0
        ? DraftChanged(new ChangeEventArgs { Value = exercise!.Activity.Code })
        : Task.CompletedTask;

    Task AskAi()
    {
        if (exercise is not { } task) return Task.CompletedTask;
        return ReviewAnswer((draft, token) =>
        {
            var lesson = new Lesson { Id = task.LessonId, Title = task.LessonTitle };
            var technique = CodeRoomCatalog.CodeTemplates.Single(item => item.Id == task.Template);
            return Reviewer.Get(task.Activity, draft, token, lesson, task.Technology, task.Template, technique.Description);
        });
    }
}
