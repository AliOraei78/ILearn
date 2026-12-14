using Npgsql;
using static ILearn.Infrastructure.Server.Shared.SqlReaderHelpers;

namespace ILearn.Infrastructure.Curriculum;

/// <summary>Loads the normalized curriculum relational projection into an immutable snapshot.</summary>
static class AcademyReader
{
    internal sealed record AcademyData(
        IReadOnlyList<Course> Courses,
        IReadOnlyList<Lesson> Lessons,
        IReadOnlyDictionary<string, StudyQuestion[][]>? Assessments);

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
            Summary: r.GetString(3)), ct);

        var courses = courseRows
            .Select(c => new Course(c.Id, c.Title, c.DisplayTitle, c.Summary))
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

        var sessions = (await ReadNext(rows, r =>
            (Chapter: r.GetString(0), Session: MapSession(r)), ct))
            .ToLookup(r => r.Chapter, r => r.Session, StringComparer.Ordinal);

        foreach (var chapter in chapters)
        {
            chapter.Prerequisites = prerequisites[chapter.Id].ToArray();
            chapter.Sessions = sessions[chapter.Id].ToArray();
        }

        var jobReadyRows = (await ReadNext(rows, r => (
            ChapterId: r.GetString(0),
            IsPrimer: r.GetBoolean(1),
            ProblemSolved: r.GetString(2),
            WhenNotToUse: r.GetString(3),
            PrereqsNote: r.GetString(4),
            ReviewSummary: r.GetString(5),
            RedFlags: r.GetFieldValue<string[]>(6),
            ScenarioTitle: r.GetString(7),
            MainQuestion: r.GetString(8),
            Code: r.GetString(9),
            ModelAnswer: r.GetString(10),
            FollowUps: r.GetFieldValue<string[]>(11),
            CoreQuestion: r.GetString(12),
            BigPicture: r.GetString(13),
            BriefingEstimatedMinutes: r.GetInt32(14),
            InterviewEstimatedMinutes: r.GetInt32(15),
            UsesModularFlow: r.GetBoolean(16)), ct))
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
            Item: new InterviewRubricItem(
                r.GetString(2),
                r.GetInt32(3),
                r.GetString(4),
                NullableInt32(r, 5),
                NullableString(r, 6))), ct))
            .ToLookup(r => (r.ChapterId, r.ScenarioOrder), r => r.Item);

        var labRows = await ReadNext(rows, r => (
            ChapterId: r.GetString(0),
            Id: r.GetString(1),
            SortOrder: r.GetInt32(2),
            Title: r.GetString(3),
            LabTier: Enum.Parse<LabTier>(r.GetString(4), ignoreCase: true),
            LabArchetype: Enum.Parse<LabArchetype>(r.GetString(5), ignoreCase: true),
            EstimatedMinutes: r.GetInt32(6),
            IsolatedModulePath: r.GetString(7),
            RequiredPackagesAndSetup: r.GetString(8),
            InitialExperimentCode: NullableString(r, 9),
            PredictPrompt: r.GetString(10),
            HowToRunAndObserve: r.GetString(11),
            ExpectedInitialOutput: r.GetString(12),
            FixOrNextMissionAndAcceptanceCriteria: r.GetString(13),
            InterviewTrapHandsOnTest: NullableString(r, 14),
            AntiPatternAndWhenNotToUse: NullableString(r, 15),
            FailureModeAndEdgeCase: NullableString(r, 16),
            TradeoffAndTestabilityCheck: NullableString(r, 17),
            ReferenceSolutionSpoiler: r.GetString(18),
            ReadmeLogTemplate: r.GetString(19)), ct);

        var labLessons = (await ReadNext(rows, r => (LabId: r.GetString(0), LessonResumeIndex: r.GetInt32(1)), ct))
            .ToLookup(r => r.LabId, r => r.LessonResumeIndex, StringComparer.Ordinal);

        var labsByChapter = labRows
            .Select(l => (
                l.ChapterId,
                Lab: new PracticalLab(
                    l.Id,
                    l.SortOrder,
                    l.Title,
                    l.LabTier,
                    l.LabArchetype,
                    l.EstimatedMinutes,
                    [.. labLessons[l.Id]],
                    l.IsolatedModulePath,
                    l.RequiredPackagesAndSetup,
                    l.InitialExperimentCode,
                    l.PredictPrompt,
                    l.HowToRunAndObserve,
                    l.ExpectedInitialOutput,
                    l.FixOrNextMissionAndAcceptanceCriteria,
                    l.InterviewTrapHandsOnTest,
                    l.AntiPatternAndWhenNotToUse,
                    l.FailureModeAndEdgeCase,
                    l.TradeoffAndTestabilityCheck,
                    l.ReferenceSolutionSpoiler,
                    l.ReadmeLogTemplate)))
            .ToLookup(r => r.ChapterId, r => r.Lab, StringComparer.Ordinal);

        foreach (var chapter in chapters)
        {
            chapter.PracticalLabs = labsByChapter[chapter.Id].ToArray();
            if (jobReadyRows.TryGetValue(chapter.Id, out var jr))
            {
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
                    jr.RedFlags, challenge, additional.Length > 0 ? additional : null,
                    jr.CoreQuestion, jr.BigPicture, jr.BriefingEstimatedMinutes, jr.InterviewEstimatedMinutes,
                    jr.UsesModularFlow);
            }
        }

        return new AcademyData(courses, chapters, null);
    }

    static LessonSession MapSession(NpgsqlDataReader row) => new()
    {
        ResumeIndex = row.GetInt32(1),
        Title = row.GetString(2),
        Goal = row.GetString(3),
        Text = row.GetString(4),
        CommonMistake = row.GetString(5),
        Practice = row.IsDBNull(6) ? null : new LessonPractice(row.GetString(6), row.GetString(7), row.GetBoolean(8)),
        SessionType = Enum.Parse<StudySessionType>(row.GetString(9), ignoreCase: true),
        EstimatedMinutes = row.GetInt32(10),
        IsDeprecated = row.GetBoolean(11)
    };

    const string SelectSql = """
        SELECT id, title, display_title, summary FROM curriculum_courses ORDER BY sort_order;
        SELECT chapter.id, chapter.course_id, chapter.title, chapter.summary, phase.number, phase.title,
               chapter.topics, chapter.objective, chapter.example, chapter.example_output
          FROM curriculum_chapters chapter
          JOIN curriculum_phases phase
            ON phase.course_id = chapter.course_id AND phase.number = chapter.phase_number
         ORDER BY chapter.sort_order;
        SELECT chapter_id, prerequisite_id FROM curriculum_chapter_prerequisites ORDER BY chapter_id, sort_order;
        SELECT chapter_id, resume_index, title, goal, body, common_mistake,
               practice_prompt, practice_criteria, show_with_activity,
               session_type, estimated_minutes, is_deprecated
          FROM curriculum_sessions
         ORDER BY chapter_id, sort_order;
        SELECT chapter_id, is_foundation_primer, problem_solved, when_not_to_use, essential_prereqs_note,
               review_deep_summary, red_flags,
               interview_scenario_title, interview_main_question, interview_code, interview_model_answer, interview_follow_ups,
               core_question, big_picture, briefing_estimated_minutes, interview_estimated_minutes, uses_modular_flow
          FROM curriculum_chapter_job_ready
         ORDER BY chapter_id;
        SELECT chapter_id, scenario_order, scenario_title, main_question, code, model_answer, follow_ups
          FROM curriculum_chapter_interview_scenarios
         ORDER BY chapter_id, scenario_order;
        SELECT chapter_id, scenario_order, criterion, weight, red_flag_hint,
               linked_lesson_resume_index, linked_lab_id
          FROM curriculum_chapter_interview_rubric
         ORDER BY chapter_id, scenario_order, sort_order;
        SELECT chapter_id, id, sort_order, title, lab_tier, lab_archetype, estimated_minutes,
               isolated_module_path, required_packages_and_setup, initial_experiment_code,
               predict_prompt, how_to_run_and_observe, expected_initial_output,
               fix_or_next_mission_and_acceptance_criteria, interview_trap_hands_on_test,
               anti_pattern_and_when_not_to_use, failure_mode_and_edge_case,
               tradeoff_and_testability_check, reference_solution_spoiler, readme_log_template
          FROM curriculum_practical_labs
         ORDER BY chapter_id, sort_order;
        SELECT lab_id, lesson_resume_index
          FROM curriculum_practical_lab_lessons
         ORDER BY lab_id, lesson_resume_index;
        """;
}
