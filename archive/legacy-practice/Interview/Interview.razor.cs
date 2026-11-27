using Microsoft.AspNetCore.Components;

namespace ILearn.Features.Interview;

public partial class Interview
{
    [SupplyParameterFromQuery(Name = "subject")] public string? SubjectQuery { get; set; }
    [SupplyParameterFromQuery(Name = "category")] public string? CategoryQuery { get; set; }
    [SupplyParameterFromQuery(Name = "level")] public string? LevelQuery { get; set; }
    [SupplyParameterFromQuery(Name = "question")] public string? QuestionQuery { get; set; }

    InterviewSubject? subject;
    InterviewQuestion? question;
    List<InterviewQuestion> filtered = [];
    string category = "", level = "", selectionNotice = "";

    protected override Entry? entry => GetEntry(question?.Key(subject!.Id));
    protected override string AnswerLabel => "پاسخ";
    protected override string LoadError => "سؤال‌ها باز نشدند؛ اتصال را بررسی کن و دوباره تلاش کن.";

    IReadOnlyList<KeyValuePair<string, string>> QuestionOptions => filtered
        .Select(item => new KeyValuePair<string, string>(
            item.Activity.Id,
            item.Activity.Id + " · " + item.Activity.Title + (progress!.Entries.GetValueOrDefault(item.Key(subject!.Id))?.Complete == true ? " ✓" : "")))
        .ToList();

    int QuestionIndex => question is null ? -1 : filtered.IndexOf(question);
    int Xp => progress is null ? 0 : ExperienceCalc.Calculate(progress);
    string DefaultSubject => InterviewCatalog.Interviews.FirstOrDefault()?.Id ?? "";

    protected override async Task OnParametersSetAsync()
    {
        if (progress is null) return;
        CancelReview();
        saveStatus = "";
        subject = InterviewCatalog.Interviews.FirstOrDefault(item => item.Id == (SubjectQuery ?? DefaultSubject))
            ?? InterviewCatalog.Interviews.FirstOrDefault();
        if (subject is null) return;
        category = CategoryQuery ?? "";
        level = LevelQuery ?? "";
        filtered = subject.Questions.Where(item =>
            (category.Length == 0 || item.Category == category) &&
            (level.Length == 0 || item.Level == level)).ToList();
        question = filtered.FirstOrDefault(item => item.Activity.Id == QuestionQuery) ??
            (QuestionQuery is null ? filtered.FirstOrDefault(item => item.Key(subject.Id) == progress.InterviewQuestion) : null) ??
            filtered.FirstOrDefault();
        if (question is not null && progress.InterviewQuestion != question.Key(subject.Id))
        {
            progress.InterviewQuestion = question.Key(subject.Id);
            MarkChanged();
            await Save(false);
        }
        selectionNotice = QuestionQuery is not null && question?.Activity.Id != QuestionQuery
            ? "سؤال درخواستی پیدا نشد؛ سؤال‌های آماده نمایش داده شدند."
            : "";
    }

    string Url(string selectedSubject, string selectedCategory = "", string selectedLevel = "", string? id = null) =>
        "/interview?subject=" + Uri.EscapeDataString(selectedSubject) +
        (selectedCategory.Length > 0 ? "&category=" + Uri.EscapeDataString(selectedCategory) : "") +
        (selectedLevel.Length > 0 ? "&level=" + Uri.EscapeDataString(selectedLevel) : "") +
        (id is not null ? "&question=" + Uri.EscapeDataString(id) : "");

    Task ChangeSubject(ChangeEventArgs e) => Go(Url(e.Value?.ToString() ?? DefaultSubject));
    Task ChangeCategory(ChangeEventArgs e) => Go(Url(subject!.Id, e.Value?.ToString() ?? "", level));
    Task ChangeLevel(ChangeEventArgs e) => Go(Url(subject!.Id, category, e.Value?.ToString() ?? ""));
    Task ChangeQuestion(ChangeEventArgs e) => Go(Url(subject!.Id, category, level, e.Value?.ToString()));
    Task ClearFilters() => Go(Url(subject!.Id));

    Task Move(int offset)
    {
        var index = QuestionIndex + offset;
        return index >= 0 && index < filtered.Count ? Go(Url(subject!.Id, category, level, filtered[index].Activity.Id)) : Task.CompletedTask;
    }

    Task AskAi()
    {
        if (question is not { } task || subject is not { } selected) return Task.CompletedTask;
        return ReviewAnswer((draft, token) => Reviewer.Get(
            task.Activity,
            draft,
            token,
            technology: selected.Title,
            template: "interview"));
    }
}
