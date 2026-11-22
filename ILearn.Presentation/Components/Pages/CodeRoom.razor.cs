using ILearn.Components.Learning.StudyViews;
using Microsoft.AspNetCore.Components;

namespace ILearn.Components.Pages;

public partial class CodeRoom
{
    [SupplyParameterFromQuery(Name = "subject")] public string? SubjectQuery { get; set; }
    [SupplyParameterFromQuery(Name = "chapter")] public string? ChapterQuery { get; set; }
    [SupplyParameterFromQuery(Name = "template")] public string? TemplateQuery { get; set; }
    [SupplyParameterFromQuery(Name = "exercise")] public string? ExerciseQuery { get; set; }

    CodeExercise? exercise;
    List<CodeExercise> filtered = [];
    string subject = "csharp", chapter = "", template = "", selectionNotice = "";
    protected override Entry? entry => GetEntry(exercise?.Key);
    protected override string AnswerLabel => "متن";
    protected override string LoadError => "تمرین‌ها باز نشدند؛ اتصال را بررسی کن و دوباره تلاش کن.";
    CodeTemplate? Format => exercise is null ? null : Content.CodeTemplates.FirstOrDefault(template => template.Id == exercise.Template);
    string? PreparationLink
    {
        get
        {
            if (exercise is null || Content.Lessons.FirstOrDefault(lesson => lesson.Subject == exercise.Subject &&
                lesson.Id == exercise.LessonId) is not { } chapter) return null;
            var position = Array.FindIndex(chapter.Sessions, part => part.ActivityIds.Contains(exercise.Activity.Id));
            return StudyLinks.Chapter(chapter.Id, chapter.GetSessionResumeIndex(Math.Max(0, position)));
        }
    }
    IEnumerable<CodeExercise> SubjectExercises => Content.CodeExercises.Where(item => item.Subject == subject);
    IReadOnlyList<KeyValuePair<string, string>> ExerciseOptions => filtered.Select(item => new KeyValuePair<string, string>(item.Key, item.LessonId + " · " + item.Activity.Title + (progress!.Entries.GetValueOrDefault(item.Key)?.Complete == true ? " ✓" : ""))).ToList();
    IReadOnlyList<KeyValuePair<string, string>> ChapterOptions => new[] { new KeyValuePair<string, string>("", "همه فصل‌ها") }.Concat(SubjectExercises.GroupBy(item => item.LessonId).OrderBy(group => group.Key).Select(group => new KeyValuePair<string, string>(group.Key, group.Key + " · " + group.First().LessonTitle))).ToList();
    int Xp { get; set; }
    protected override void RefreshSavedProgress() => Xp = LearningService.Xp(Content, progress!);

    protected override async Task OnParametersSetAsync()
    {
        if (progress is null) return;
        CancelReview();
        saveStatus = "";
        var requested = Content.CodeExercises.FirstOrDefault(item => item.Key == ExerciseQuery);
        var remembered = Content.CodeExercises.FirstOrDefault(item => item.Key == progress.CodeRoomExercise);
        subject = SubjectQuery ?? requested?.Subject ?? remembered?.Subject ?? "csharp";
        var invalidSubject = !Content.CodeExercises.Any(item => item.Subject == subject);
        if (invalidSubject) subject = "csharp";
        chapter = ChapterQuery ?? "";
        template = TemplateQuery ?? "";
        filtered = SubjectExercises.Where(item => (chapter.Length == 0 || item.LessonId == chapter) &&
            (template.Length == 0 || item.Template == template)).ToList();
        exercise = filtered.FirstOrDefault(item => item.Key == ExerciseQuery) ??
            (ExerciseQuery is null ? filtered.FirstOrDefault(item => item.Key == progress.CodeRoomExercise) : null) ??
            filtered.FirstOrDefault(item => item.LessonId == progress.Lesson) ?? filtered.FirstOrDefault();
        if (exercise is not null && progress.CodeRoomExercise != exercise.Key)
        {
            progress.CodeRoomExercise = exercise.Key;
            MarkChanged();
            await Save(false);
        }
        selectionNotice = ExerciseQuery is not null && exercise?.Key != ExerciseQuery ? "تمرین درخواستی پیدا نشد؛ تمرین‌های آماده نمایش داده شدند." :
            invalidSubject ? "موضوع درخواستی پیدا نشد؛ تمرین‌های C# نمایش داده شدند." : "";
    }

    string Url(string selectedSubject, string selectedChapter, string selectedTemplate, string? key = null) =>
        "/code-room?subject=" + Uri.EscapeDataString(selectedSubject) +
        (selectedChapter.Length > 0 ? "&chapter=" + Uri.EscapeDataString(selectedChapter) : "") +
        (selectedTemplate.Length > 0 ? "&template=" + Uri.EscapeDataString(selectedTemplate) : "") +
        (key is not null ? "&exercise=" + Uri.EscapeDataString(key) : "");

    Task ChangeSubject(ChangeEventArgs e) => Go(Url(e.Value?.ToString() ?? "csharp", "", template));
    Task ChangeChapter(ChangeEventArgs e) => Go(Url(subject, e.Value?.ToString() ?? "", template));
    Task ChangeTemplate(ChangeEventArgs e) => Go(Url(subject, chapter, e.Value?.ToString() ?? ""));
    Task ChangeExercise(ChangeEventArgs e) => Go(Url(subject, chapter, template, e.Value?.ToString()));
    Task ClearFilters() => Go(Url(Content.CodeExercises.Any(item => item.Subject == subject) ? subject : "csharp", "", ""));

    Task UseStarter() => entry is not null && entry.Draft.Length == 0
        ? DraftChanged(new ChangeEventArgs { Value = exercise!.Activity.Code }) : Task.CompletedTask;

    Task AskAi()
    {
        if (exercise is not { } task) return Task.CompletedTask;
        return ReviewAnswer((draft, token) =>
        {
            var lesson = new Lesson { Id = task.LessonId, Title = task.LessonTitle };
            var technique = Content.CodeTemplates.Single(template => template.Id == task.Template);
            return Reviewer.Get(task.Activity, draft, token, lesson, task.Technology, task.Template, technique.Description);
        });
    }
}
