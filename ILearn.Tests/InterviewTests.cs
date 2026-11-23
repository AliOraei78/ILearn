using System.Net;
using System.Text;
using System.Text.Json;
using Microsoft.Extensions.Configuration;

namespace ILearn.Tests;

public sealed class InterviewTests
{
    static CurriculumSnapshot Load() => CurriculumFixture.Load();

    [Fact]
    public void InterviewSubjectsPreserveSourcesPreparationLinksAndUniquePrompts()
    {
        var content = Load();
        Assert.NotEmpty(content.Interviews);
        foreach (var bank in content.Interviews)
        {
            Assert.NotEmpty(bank.SelectionNote);
            Assert.True(DateOnly.TryParseExact(bank.ReviewedOn, "yyyy-MM-dd", out _));
            Assert.Equal(bank.Questions.Count, bank.Questions.Select(q => q.Activity.Id).Distinct().Count());
            Assert.Equal(bank.Questions.Count, bank.Questions.Select(q => q.Activity.Prompt).Distinct().Count());
            Assert.All(bank.Questions, question =>
            {
                var activity = question.Activity;
                Assert.Equal("explain", activity.Kind);
                Assert.NotEmpty(activity.Solution);
                Assert.Equal("text", activity.AnswerFormat);
                Assert.Equal(activity.Solution, activity.Explanation);
                Assert.NotEmpty(activity.Hint);
                Assert.Empty(activity.Answers);
                Assert.Empty(activity.Options);
                Assert.All(question.SourceIds, id => Assert.Contains(bank.Sources, source => source.Id == id));
                var references = bank.Sources.Where(source => question.SourceIds.Contains(source.Id)).ToList();
                Assert.Contains(references, source => source.Role == "selection" && new Uri(source.Url).Scheme == Uri.UriSchemeHttps);
                Assert.Contains(references, source => source.Role == "verification" && new Uri(source.Url).Scheme == Uri.UriSchemeHttps);
                if (question.Preparation is { } prep)
                    Assert.Contains(content.Lessons, l => l.Id == prep.ChapterId);
            });
        }
    }

    [Fact]
    public void InterviewDraftVerdictAndSelectionSurviveWithoutChangingOtherWork()
    {
        var content = Load();
        var calc = new ExperienceCalculator(content, content);
        var question = content.Interviews[0].Questions[0];
        var progress = new Progress
        {
            Lesson = "R002",
            Position = 2,
            CodeRoomExercise = "code-room/csharp/R001/workshop",
            InterviewQuestion = question.Key("csharp")
        };
        progress.Entries["csharp/R002/order-flow"] = new Entry { Draft = "academy" };
        progress.Entries[progress.CodeRoomExercise] = new Entry { Draft = "room" };
        progress.Entries[progress.InterviewQuestion] = new Entry { Draft = "مصاحبه", Complete = true, Source = "بررسی مدل", Feedback = "درست؛ 100٪" };

        var restored = JsonSerializer.Deserialize<Progress>(JsonSerializer.Serialize(progress))!;
        Assert.Equal($"interview/csharp/{question.Activity.Id}", restored.InterviewQuestion);
        Assert.Equal("مصاحبه", restored.Entries[restored.InterviewQuestion].Draft);
        Assert.True(restored.Entries[restored.InterviewQuestion].Complete);
        Assert.Equal("درست؛ 100٪", restored.Entries[restored.InterviewQuestion].Feedback);
        Assert.Equal("academy", restored.Entries["csharp/R002/order-flow"].Draft);
        Assert.Equal("room", restored.Entries[restored.CodeRoomExercise].Draft);
        Assert.Equal("R002", restored.Lesson);
        Assert.Equal(2, restored.Position);
        Assert.Equal(0, calc.Calculate(restored));
        Assert.Empty(JsonSerializer.Deserialize<Progress>("""{"Lesson":"R001","Entries":{}}""")!.InterviewQuestion);
    }

    [Fact]
    public async Task EveryInterviewReviewReceivesItsOwnQuestionRubricAndReference()
    {
        var handler = new CaptureHandler();
        var config = new ConfigurationBuilder().AddInMemoryCollection(new Dictionary<string, string?> { ["OpenRouter:ApiKey"] = "interview-fixture" }).Build();
        var reviewer = new Reviewer(new HttpClient(handler), config);
        var questions = Load().Interviews.SelectMany(s => s.Questions.Select(q => (Subject: s, Question: q))).ToArray();

        foreach (var (subject, question) in questions)
        {
            var activity = question.Activity;
            var review = await reviewer.Get(activity, "پاسخ داوطلب", CancellationToken.None, technology: subject.Title, template: "interview");
            Assert.True(review.sufficient);
            using var body = JsonDocument.Parse(handler.Body);
            using var context = JsonDocument.Parse(body.RootElement.GetProperty("messages")[1].GetProperty("content").GetString()!);
            var data = context.RootElement;
            Assert.Equal(activity.Id, data.GetProperty("activityId").GetString());
            Assert.Equal(activity.Prompt, data.GetProperty("question").GetString());
            Assert.Equal(activity.Code, data.GetProperty("code").GetString());
            Assert.Equal(activity.Explanation, data.GetProperty("rubric").GetString());
            Assert.Equal(activity.Solution, data.GetProperty("referenceAnswer").GetString());
            Assert.Equal("پاسخ داوطلب", data.GetProperty("studentAnswer").GetString());
            Assert.Equal("interview", data.GetProperty("template").GetString());
            Assert.Contains("مصاحبهٔ تشریحی", data.GetProperty("templateDescription").GetString());
        }
        Assert.Equal(questions.Length, handler.Calls);
    }

    sealed class CaptureHandler : HttpMessageHandler
    {
        public string Body = "";
        public int Calls;

        protected override async Task<HttpResponseMessage> SendAsync(HttpRequestMessage request, CancellationToken ct)
        {
            Calls++;
            Body = await request.Content!.ReadAsStringAsync(ct);
            return new(HttpStatusCode.OK)
            {
                Content = new StringContent(
                    JsonSerializer.Serialize(new { choices = new[] { new { message = new { content = JsonSerializer.Serialize(new Review(100, "پاسخ با معیار سازگار است.", [], "ادامه بده.")) } } } }),
                    Encoding.UTF8,
                    "application/json")
            };
        }
    }
}
