using System.Collections.ObjectModel;
using Npgsql;
using static ILearn.Infrastructure.Curriculum.SqlReaderHelpers;

namespace ILearn.Infrastructure.Curriculum;

static class AcademyReader
{
    internal sealed record AcademyData(
        IReadOnlyList<Course> Courses,
        IReadOnlyList<Lesson> Lessons,
        IReadOnlyDictionary<string, StudyQuestion[][]> Assessments,
        IReadOnlyDictionary<string, int> RetiredXp);

    public static async Task<AcademyData> ReadAsync(
        NpgsqlConnection connection,
        NpgsqlTransaction transaction,
        CancellationToken ct)
    {
        await using var command = new NpgsqlCommand(SelectSql, connection, transaction);
        await using var rows = await command.ExecuteReaderAsync(ct);

        var courseRows = await ReadRows(rows, r => (
            Id: r.GetString(0),
            Title: r.GetString(1),
            DisplayTitle: r.GetString(2),
            Summary: r.GetString(3),
            Track: r.GetString(4)), ct);

        var placementRows = (await ReadNext(rows, r => (
            CourseId: r.GetString(0),
            Question: new CoursePlacementQuestion(
                r.GetString(1),
                r.GetString(2),
                r.GetString(3),
                r.GetFieldValue<string[]>(4),
                r.GetFieldValue<string[]>(5),
                r.GetInt32(6),
                r.GetString(7),
                NullableString(r, 8))), ct))
            .ToLookup(r => r.CourseId, r => r.Question, StringComparer.Ordinal);

        var courses = courseRows
            .Select(c =>
            {
                var placements = placementRows[c.Id].ToArray();
                return new Course(c.Id, c.Title, c.DisplayTitle, c.Summary, c.Track, placements.Length > 0 ? placements : null);
            })
            .ToArray();

        var chapters = await ReadNext(rows, r => new Lesson
        {
            Id = r.GetString(0),
            CourseId = r.GetString(1),
            Title = r.GetString(2),
            Summary = r.GetString(3),
            Phase = r.GetInt32(4),
            PhaseTitle = r.GetString(5),
            Topics = r.GetString(6),
            Objective = r.GetString(7),
            Example = r.GetString(8),
            ExampleOutput = r.GetString(9)
        }, ct);

        var prerequisites = (await ReadNext(rows, r => (Chapter: r.GetString(0), Prerequisite: r.GetString(1)), ct))
            .ToLookup(r => r.Chapter, r => r.Prerequisite, StringComparer.Ordinal);

        var activityFiles = (await ReadNext(rows, r =>
            (Key: (r.GetString(0), r.GetString(1)), Path: r.GetString(2), Content: r.GetString(3)), ct))
            .ToLookup(r => r.Key);

        var activities = (await ReadNext(rows, r =>
            (Chapter: r.GetString(0), Activity: MapActivity(r, activityFiles)), ct))
            .ToLookup(r => r.Chapter, r => r.Activity, StringComparer.Ordinal);

        var sessionActivities = (await ReadNext(rows, r =>
            ((r.GetString(0), r.GetInt32(1)), r.GetString(2)), ct))
            .ToLookup(r => r.Item1, r => r.Item2);

        var sessions = (await ReadNext(rows, r =>
            (Chapter: r.GetString(0), Session: MapSession(r, sessionActivities)), ct))
            .ToLookup(r => r.Chapter, r => r.Session, StringComparer.Ordinal);

        foreach (var chapter in chapters)
        {
            chapter.Prerequisites = prerequisites[chapter.Id].ToArray();
            chapter.Activities = activities[chapter.Id].ToList();
            chapter.Sessions = sessions[chapter.Id].ToArray();
        }

        var questions = await ReadNext(rows, r => (
            Chapter: r.GetString(0),
            Variant: r.GetInt32(1),
            Question: new StudyQuestion(
                r.GetString(2), r.GetString(3), r.GetString(4), r.GetString(5),
                NullableStringArray(r, 6))
            {
                ContentVersion = r.GetInt32(7),
                Kind = NullableString(r, 8),
                Code = NullableString(r, 9),
                AcceptedAnswers = NullableStringArray(r, 10),
                OptionHints = NullableStringArray(r, 11),
                Placeholder = NullableString(r, 12)
            }), ct);

        var assessments = questions
            .GroupBy(r => r.Chapter, StringComparer.Ordinal)
            .ToDictionary(
                chapter => chapter.Key,
                chapter => chapter.GroupBy(r => r.Variant)
                    .Select(variant => variant.Select(r => r.Question).ToArray())
                    .ToArray(),
                StringComparer.Ordinal);

        var retired = await ReadNext(rows, r => (Key: r.GetString(0), Xp: r.GetInt32(1)), ct);
        var retiredDict = retired.ToDictionary(r => r.Key, r => r.Xp, StringComparer.Ordinal);

        var jobReadyRows = (await ReadNext(rows, r => (
            ChapterId: r.GetString(0),
            IsPrimer: r.GetBoolean(1),
            ProblemSolved: r.GetString(2),
            WhenNotToUse: r.GetString(3),
            PrereqsNote: r.GetString(4),
            ReviewSummary: r.GetString(5),
            RedFlags: r.GetFieldValue<string[]>(6),
            Checklist: r.GetFieldValue<string[]>(7),
            ScenarioTitle: r.GetString(8),
            MainQuestion: r.GetString(9),
            Code: r.GetString(10),
            ModelAnswer: r.GetString(11),
            FollowUps: r.GetFieldValue<string[]>(12)), ct))
            .ToDictionary(r => r.ChapterId, StringComparer.Ordinal);

        var extraScenarios = (await ReadNext(rows, r => (
            ChapterId: r.GetString(0),
            ScenarioOrder: r.GetInt32(1),
            ScenarioTitle: r.GetString(2),
            MainQuestion: r.GetString(3),
            Code: r.GetString(4),
            ModelAnswer: r.GetString(5),
            FollowUps: r.GetFieldValue<string[]>(6)), ct))
            .ToLookup(r => r.ChapterId, StringComparer.Ordinal);

        var rubricRows = (await ReadNext(rows, r => (
            ChapterId: r.GetString(0),
            ScenarioOrder: r.GetInt32(1),
            Item: new InterviewRubricItem(r.GetString(2), r.GetInt32(3), r.GetString(4))), ct))
            .ToLookup(r => (r.ChapterId, r.ScenarioOrder), r => r.Item);

        foreach (var chapter in chapters)
        {
            if (!jobReadyRows.TryGetValue(chapter.Id, out var jr)) continue;
            var primaryRubric = rubricRows[(chapter.Id, 0)].ToArray();
            var challenge = string.IsNullOrWhiteSpace(jr.MainQuestion)
                ? null
                : new InterviewChallenge(jr.ScenarioTitle, jr.MainQuestion, jr.Code, jr.FollowUps, jr.ModelAnswer, primaryRubric);
            var additional = extraScenarios[chapter.Id]
                .Select(s => new InterviewChallenge(
                    s.ScenarioTitle,
                    s.MainQuestion,
                    s.Code,
                    s.FollowUps,
                    s.ModelAnswer,
                    rubricRows[(chapter.Id, s.ScenarioOrder)].ToArray()))
                .ToArray();
            chapter.JobReady = new JobReadyModuleMeta(
                jr.IsPrimer, jr.ProblemSolved, jr.WhenNotToUse, jr.PrereqsNote, jr.ReviewSummary,
                jr.RedFlags, jr.Checklist, challenge, additional.Length > 0 ? additional : null);
        }

        return new AcademyData(
            courses,
            chapters,
            new ReadOnlyDictionary<string, StudyQuestion[][]>(assessments),
            new ReadOnlyDictionary<string, int>(retiredDict));
    }

    static Activity MapActivity(NpgsqlDataReader row, ILookup<(string, string), ((string, string) Key, string Path, string Content)> files)
    {
        var chapterId = row.GetString(0);
        var activityId = row.GetString(1);
        var refFiles = new Dictionary<string, string>(StringComparer.Ordinal);
        foreach (var file in files[(chapterId, activityId)])
            refFiles[file.Path] = file.Content;

        return new Activity
        {
            Id = activityId,
            ContentVersion = row.GetInt32(2),
            Kind = row.GetString(3),
            Title = row.GetString(4),
            Prompt = row.GetString(5),
            Code = row.GetString(6),
            AnswerFormat = row.GetString(7),
            Options = row.GetFieldValue<string[]>(8),
            OptionHints = row.GetFieldValue<string[]>(9),
            Rows = row.GetFieldValue<string[]>(10),
            Answers = row.GetFieldValue<string[]>(11),
            AcceptedAnswers = row.GetFieldValue<string[]>(12),
            RubricCriteria = row.GetFieldValue<string[]>(13),
            CodeRoomTemplate = NullableString(row, 14),
            Placeholder = NullableString(row, 15),
            Explanation = row.GetString(16),
            Hint = row.GetString(17),
            Solution = row.GetString(18),
            SolutionCode = row.GetString(19),
            Multiple = row.GetBoolean(20),
            ReferenceFiles = refFiles
        };
    }

    static LessonSession MapSession(NpgsqlDataReader row, ILookup<(string, int), string> activities) => new()
    {
        ResumeIndex = row.GetInt32(1),
        Title = row.GetString(2),
        Goal = row.GetString(3),
        Text = row.GetString(4),
        CommonMistake = row.GetString(5),
        ActivityIds = activities[(row.GetString(0), row.GetInt32(1))].ToArray(),
        Practice = row.IsDBNull(6) ? null : new LessonPractice(row.GetString(6), row.GetString(7), row.GetBoolean(8))
    };

    const string SelectSql = """
        SELECT id, title, display_title, summary, track FROM curriculum_courses ORDER BY sort_order;
        SELECT course_id, skill, prompt, code, options, option_hints, answer_index, feedback, recommended_topic_id
          FROM curriculum_course_placements
         ORDER BY course_id, sort_order;
        SELECT chapter.id, chapter.course_id, chapter.title, chapter.summary, phase.number, phase.title,
               chapter.topics, chapter.objective, chapter.example, chapter.example_output
          FROM curriculum_chapters chapter
          JOIN curriculum_phases phase
            ON phase.course_id = chapter.course_id AND phase.number = chapter.phase_number
         ORDER BY chapter.sort_order;
        SELECT chapter_id, prerequisite_id FROM curriculum_chapter_prerequisites ORDER BY chapter_id, sort_order;
        SELECT chapter_id, activity_id, file_path, content
          FROM curriculum_activity_files
         ORDER BY chapter_id, activity_id, sort_order;
        SELECT chapter_id, id, content_version, kind, title, prompt, code, answer_format,
               options, option_hints, rows, answers, accepted_answers, rubric_criteria,
               code_room_template, placeholder, explanation, hint, solution, solution_code, multiple
          FROM curriculum_activities
         ORDER BY chapter_id, sort_order;
        SELECT chapter_id, resume_index, activity_id
          FROM curriculum_session_activities
         ORDER BY chapter_id, resume_index, sort_order;
        SELECT chapter_id, resume_index, title, goal, body, common_mistake,
               practice_prompt, practice_criteria, show_with_activity
          FROM curriculum_sessions
         ORDER BY chapter_id, sort_order;
        SELECT chapter_id, variant_order, skill, prompt, answer, feedback, options, content_version,
               kind, code, accepted_answers, option_hints, placeholder
          FROM curriculum_assessment_questions
         ORDER BY chapter_id, variant_order, question_order;
        SELECT activity_key, xp FROM curriculum_retired_xp ORDER BY activity_key;
        SELECT chapter_id, is_foundation_primer, problem_solved, when_not_to_use, essential_prereqs_note,
               review_deep_summary, red_flags, project_checklist,
               interview_scenario_title, interview_main_question, interview_code, interview_model_answer, interview_follow_ups
          FROM curriculum_chapter_job_ready
         ORDER BY chapter_id;
        SELECT chapter_id, scenario_order, scenario_title, main_question, code, model_answer, follow_ups
          FROM curriculum_chapter_interview_scenarios
         ORDER BY chapter_id, scenario_order;
        SELECT chapter_id, scenario_order, criterion, weight, red_flag_hint
          FROM curriculum_chapter_interview_rubric
         ORDER BY chapter_id, scenario_order, sort_order;
        """;
}
