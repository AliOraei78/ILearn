using Microsoft.Extensions.Logging;

namespace ILearn.Features.Study;

public partial class Study
{
    async Task<bool> SavePaused()
    {
        if (activeTopic is not { } topic || Current?.ActiveSince is null) return true;
        if (!await Update((data, now) =>
        {
            var state = data.Topics[topic.Id];
            StudySessionEngine.Draft(topic, state, answers);
            SaveGuidedDrafts(topic, state);
            StudySessionEngine.Pause(state, now);
        })) return false;
        guidedDrafts.Clear();
        activeTopic = null;
        coach = null;
        return true;
    }

    async Task Start(StudyTopic topic, bool placement = false)
    {
        if (!await Update((data, now) => Sessions.Start(data, topic, today, now, placement))) return;
        activeTopic = topic;
        ResetAnswers();
        coach = null;
        view = "session";
        focusSession = true;
    }

    void ChangeGuidedResponse(string id, StudyGuidedResponse response) => guidedDrafts[id] = response;

    async Task<bool> SaveGuidedResponse(string id, StudyGuidedResponse response)
    {
        if (activeTopic is not { } topic) return false;
        var saving = Update((data, _) => GuidedResponseValidator.Record(topic, data.Topics[topic.Id], id, response));
        StateHasChanged();
        var saved = await saving;
        if (saved) guidedDrafts.Remove(id);
        StateHasChanged();
        return saved;
    }

    void SaveGuidedDrafts(StudyTopic topic, StudyTopicProgress state)
    {
        foreach (var (id, response) in guidedDrafts)
            GuidedResponseValidator.Record(topic, state, id, response);
    }

    void ResetAnswers() => answers = Enumerable.Range(0, Questions.Length)
        .Select(index => Current!.Draft.ElementAtOrDefault(index) ?? "")
        .ToArray();

    async Task Submit()
    {
        if (activeTopic is not { } topic) return;
        var questions = Questions;
        StudyAttempt? result = null;
        if (!await Update((data, now) =>
        {
            var state = data.Topics[topic.Id];
            StudySessionEngine.Draft(topic, state, answers);
            SaveGuidedDrafts(topic, state);
            result = Sessions.Submit(topic, data, today, now);
            Remember(data, now);
        })) return;
        guidedDrafts.Clear();

        notice = result switch
        {
            null when Current?.Stage == StudyStage.Lesson => "این بخش ذخیره شد. بخش بعدی درس در برنامهٔ امروز آماده است.",
            null => "آموزش انجام شد. مرحلهٔ بعد تمرین است.",
            { Passed: true, Stage: StudyStage.Recovery } when Current is { } s && !topic.CanAssess(s.Attempts.Count)
                => "تمرین اصلاحی ذخیره شد. نمونه‌های مستقل موجود برای این درس استفاده شده‌اند.",
            { Passed: true, Stage: StudyStage.Practice or StudyStage.Recovery } => "تمرین انجام شد. حالا می‌توانی سراغ آزمون مستقل بروی.",
            { Passed: true } => "تسلط تأیید شد. می‌توانی برای امروز تمام کنی یا به برنامه برگردی.",
            { Stage: StudyStage.Placement } => "برای این موضوع از آموزش شروع کن.",
            { Stage: StudyStage.Assessment or StudyStage.Review } => "مرحلهٔ بعد تمرین همین مهارت‌هاست.",
            _ => $"نیاز به تمرین بیشتر: {string.Join("، ", result.WeakSkills)}. این مهارت‌ها را در مثال تازه امتحان کن."
        };
        if (result is not null && !StudyHintProvider.AllowsHelp(result.Stage))
            notice += $" امتیاز {result.Score} از ۱۰۰.";
        if (result is not null) lastReview = (result, questions);
        if (Current?.Open == true)
        {
            ResetAnswers();
            coach = null;
            focusSession = true;
        }
        else
        {
            activeTopic = null;
            coach = null;
            SetView("today");
        }
    }

    async Task Hint()
    {
        if (activeTopic is not { } topic) return;
        await Update((data, _) =>
        {
            StudySessionEngine.Draft(topic, data.Topics[topic.Id], answers);
            StudySessionEngine.Help(topic, data.Topics[topic.Id]);
        });
    }

    async Task AskCoach()
    {
        if (activeTopic is not { } topic || Current is not { } current || !StudyHintProvider.AllowsHelp(current.Stage) || busy) return;
        var skills = string.Join("، ", Questions.Select(q => q.Skill));
        var reply = await RequestModel(topic, $"دربارهٔ {skills} یک راهنمای مفهومی کوتاه بده. از نمونهٔ دیگری استفاده کن.",
            "مربی آنلاین فعلاً در دسترس نیست. راهنمای همین درس را می‌توانی باز کنی.");
        if (reply is null) return;
        if (await Update((data, _) =>
        {
            StudySessionEngine.Draft(topic, data.Topics[topic.Id], answers);
            StudySessionEngine.Help(topic, data.Topics[topic.Id], model: true);
        })) coach = reply;
    }

    async Task<string?> RequestModel(StudyTopic topic, string request, string unavailable)
    {
        busy = true;
        error = null;
        try
        {
            return await Tutor.Reply(new(topic.Title, topic.Goal), request, [], lifetime.Token);
        }
        catch (Exception ex) when (ex is not OperationCanceledException || !lifetime.IsCancellationRequested)
        {
            Logger.LogWarning(ex, "Study coach unavailable.");
            error = unavailable;
        }
        catch (OperationCanceledException) { }
        finally { busy = false; }
        return null;
    }
}
