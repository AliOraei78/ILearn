using ILearn.Infrastructure.Curriculum;
using Npgsql;
using static ILearn.ContentTool.BatchRowHelpers;

namespace ILearn.ContentTool;

static class AcademyWriter
{
    public static void AppendCore(NpgsqlBatch batch, CurriculumSnapshot content)
    {
        AddRows(batch, "curriculum_courses", "id, sort_order, title, display_title, summary",
            content.Courses.Select((course, index) => new
            {
                id = course.Id,
                sort_order = index,
                title = course.Title,
                display_title = course.DisplayTitle,
                summary = course.Summary ?? ""
            }));

        AddRows(batch, "curriculum_phases", "course_id, number, title",
            content.Lessons
                .Select(chapter => new { course_id = chapter.Subject, number = chapter.Phase, title = chapter.PhaseTitle })
                .Distinct());

        AddRows(batch, "curriculum_chapters",
            "id, course_id, phase_number, sort_order, title, summary, topics, objective, example, example_output",
            content.Lessons.Select((chapter, index) => new
            {
                id = chapter.Id,
                course_id = chapter.Subject,
                phase_number = chapter.Phase,
                sort_order = index,
                title = chapter.Title,
                summary = chapter.Summary ?? "",
                topics = chapter.Topics ?? "",
                objective = chapter.Objective ?? "",
                example = chapter.Example ?? "",
                example_output = chapter.ExampleOutput ?? ""
            }));

        AddRows(batch, "curriculum_chapter_prerequisites", "chapter_id, prerequisite_id, sort_order",
            content.Lessons.SelectMany(chapter => chapter.Prerequisites.Select((id, index) => new
            {
                chapter_id = chapter.Id,
                prerequisite_id = id,
                sort_order = index
            })));

        AddRows(batch, "curriculum_sessions",
            "chapter_id, resume_index, sort_order, session_type, estimated_minutes, is_deprecated, title, goal, body, common_mistake, practice_prompt, practice_criteria, show_with_activity",
            content.Lessons.SelectMany(chapter => chapter.Sessions.Select((session, index) => new
            {
                chapter_id = chapter.Id,
                resume_index = chapter.GetSessionResumeIndex(index),
                sort_order = index,
                session_type = session.SessionType.ToString(),
                estimated_minutes = session.EstimatedMinutes,
                is_deprecated = session.IsDeprecated,
                title = session.Title,
                goal = session.Goal,
                body = session.Text,
                common_mistake = session.CommonMistake,
                practice_prompt = session.Practice?.Prompt,
                practice_criteria = session.Practice?.Criteria,
                show_with_activity = session.Practice?.ShowWithActivity
            })));
    }

    public static void AppendLabsAndJobReady(NpgsqlBatch batch, CurriculumSnapshot content)
    {
        AddRows(batch, "curriculum_practical_labs",
            "id, chapter_id, sort_order, title, lab_tier, lab_archetype, estimated_minutes, " +
            "isolated_module_path, required_packages_and_setup, initial_experiment_code, " +
            "predict_prompt, how_to_run_and_observe, expected_initial_output, " +
            "fix_or_next_mission_and_acceptance_criteria, interview_trap_hands_on_test, " +
            "anti_pattern_and_when_not_to_use, failure_mode_and_edge_case, " +
            "tradeoff_and_testability_check, reference_solution_spoiler, readme_log_template",
            content.Lessons.SelectMany(c => c.PracticalLabs.Select(lab => new
            {
                id = lab.Id,
                chapter_id = c.Id,
                sort_order = lab.SortOrder,
                title = lab.Title,
                lab_tier = lab.LabTier.ToString(),
                lab_archetype = lab.LabArchetype.ToString(),
                estimated_minutes = lab.EstimatedMinutes,
                isolated_module_path = lab.IsolatedModulePath,
                required_packages_and_setup = lab.RequiredPackagesAndSetup,
                initial_experiment_code = string.IsNullOrWhiteSpace(lab.InitialExperimentCode) ? null : lab.InitialExperimentCode,
                predict_prompt = lab.PredictPrompt,
                how_to_run_and_observe = lab.HowToRunAndObserve,
                expected_initial_output = lab.ExpectedInitialOutput,
                fix_or_next_mission_and_acceptance_criteria = lab.FixOrNextMissionAndAcceptanceCriteria,
                interview_trap_hands_on_test = string.IsNullOrWhiteSpace(lab.InterviewTrapHandsOnTest) ? null : lab.InterviewTrapHandsOnTest,
                anti_pattern_and_when_not_to_use = string.IsNullOrWhiteSpace(lab.AntiPatternAndWhenNotToUse) ? null : lab.AntiPatternAndWhenNotToUse,
                failure_mode_and_edge_case = string.IsNullOrWhiteSpace(lab.FailureModeAndEdgeCase) ? null : lab.FailureModeAndEdgeCase,
                tradeoff_and_testability_check = string.IsNullOrWhiteSpace(lab.TradeoffAndTestabilityCheck) ? null : lab.TradeoffAndTestabilityCheck,
                reference_solution_spoiler = lab.ReferenceSolutionSpoiler,
                readme_log_template = lab.ReadmeLogTemplate
            })));

        AddRows(batch, "curriculum_practical_lab_lessons",
            "lab_id, chapter_id, lesson_resume_index",
            content.Lessons.SelectMany(c => c.PracticalLabs.SelectMany(lab =>
                lab.LinkedLessonResumeIndices.Select(idx => new
                {
                    lab_id = lab.Id,
                    chapter_id = c.Id,
                    lesson_resume_index = idx
                }))));

        AddRows(batch, "curriculum_chapter_job_ready",
            "chapter_id, is_foundation_primer, problem_solved, when_not_to_use, essential_prereqs_note, " +
            "review_deep_summary, red_flags, " +
            "interview_scenario_title, interview_main_question, interview_code, interview_model_answer, interview_follow_ups, " +
            "core_question, big_picture, briefing_estimated_minutes, interview_estimated_minutes, uses_modular_flow",
            content.Lessons.Where(c => c.JobReady is not null).Select(c =>
            {
                var jr = c.JobReady!;
                var iv = jr.Interview;
                return new
                {
                    chapter_id = c.Id,
                    is_foundation_primer = jr.IsFoundationPrimer,
                    problem_solved = jr.ProblemSolved,
                    when_not_to_use = jr.WhenNotToUse,
                    essential_prereqs_note = jr.EssentialPrerequisitesNote ?? "",
                    review_deep_summary = jr.ReviewDeepSummary,
                    red_flags = jr.RedFlags ?? [],
                    interview_scenario_title = iv?.ScenarioTitle ?? "",
                    interview_main_question = iv?.MainQuestion ?? "",
                    interview_code = iv?.Code ?? "",
                    interview_model_answer = iv?.ModelAnswer ?? "",
                    interview_follow_ups = iv?.FollowUps ?? [],
                    core_question = jr.CoreQuestion ?? "",
                    big_picture = jr.BigPicture ?? "",
                    briefing_estimated_minutes = jr.BriefingEstimatedMinutes,
                    interview_estimated_minutes = jr.InterviewEstimatedMinutes,
                    uses_modular_flow = jr.UsesModularFlow
                };
            }));

        AddRows(batch, "curriculum_chapter_interview_scenarios",
            "chapter_id, scenario_order, scenario_title, main_question, code, model_answer, follow_ups",
            content.Lessons.Where(c => c.JobReady?.AdditionalInterviews is { Length: > 0 }).SelectMany(c =>
                c.JobReady!.AdditionalInterviews!.Select((iv, idx) => new
                {
                    chapter_id = c.Id,
                    scenario_order = idx + 1,
                    scenario_title = iv.ScenarioTitle,
                    main_question = iv.MainQuestion,
                    code = iv.Code ?? "",
                    model_answer = iv.ModelAnswer,
                    follow_ups = iv.FollowUps
                })));

        AddRows(batch, "curriculum_chapter_interview_rubric",
            "chapter_id, scenario_order, sort_order, criterion, weight, red_flag_hint, linked_lesson_resume_index, linked_lab_id",
            content.Lessons.Where(c => c.JobReady is not null).SelectMany(c =>
                c.JobReady!.AllInterviews.SelectMany((iv, scenarioOrder) =>
                    iv.Rubric.Select((r, idx) => new
                    {
                        chapter_id = c.Id,
                        scenario_order = c.JobReady.Interview is not null ? scenarioOrder : scenarioOrder + 1,
                        sort_order = idx,
                        criterion = r.Criterion,
                        weight = r.Weight,
                        red_flag_hint = r.RedFlagHint ?? "",
                        linked_lesson_resume_index = r.LinkedLessonResumeIndex,
                        linked_lab_id = string.IsNullOrWhiteSpace(r.LinkedLabId) ? null : r.LinkedLabId
                    }))));
    }
}
