REST_PHASE_TITLES = {
    0: "بیگ‌پیکچر HTTP و اولین REST API در .NET 10",
    1: "فاز ۱: قرارداد HTTP، طراحی REST، DTO، اعتبارسنجی و مدیریت خطا",
    2: "فاز ۲: پایپ‌لاین ASP.NET Core، مسیریابی، مدل‌بایندینگ، داده و کارهای زمان‌بر",
    3: "فاز ۳: امنیت API، احراز هویت/دسترسی، CORS، محدودسازی نرخ و OWASP API Top 10",
    4: "فاز ۴: کش، تاب‌آوری شبکه، تست یکپارچگی، مشاهده‌پذیری و آماده‌سازی Production",
}


def session(
    title: str,
    goal: str,
    text: str,
    example_code: str,
    expected_output: str,
    common_mistake: str,
    practice_prompt: str,
    practice_criteria: str,
    activity_ids: list[str],
    resume_index: int = 0,
    lang: str = "csharp",
    example2_intro: str = "",
    example2_code: str = "",
    expected2_output: str = "",
    after_text: str = "",
):
    body = text.strip()
    if example_code:
        body += f"\n\n```{lang}\n{example_code.strip()}\n```"
        if expected_output:
            body += f"\n\n```output\n{expected_output.strip()}\n```"
    if example2_intro:
        body += f"\n\n{example2_intro.strip()}"
    if example2_code:
        body += f"\n\n```{lang}\n{example2_code.strip()}\n```"
        if expected2_output:
            body += f"\n\n```output\n{expected2_output.strip()}\n```"
    if after_text:
        body += f"\n\n{after_text.strip()}"
    return {
        "ResumeIndex": resume_index,
        "Title": title,
        "Goal": goal,
        "Text": body,
        "CommonMistake": common_mistake,
        "Practice": {
            "Prompt": practice_prompt,
            "Criteria": practice_criteria,
            "ShowWithActivity": True,
        },
        "ActivityIds": activity_ids,
    }


def choice_act(
    act_id: str,
    title: str,
    prompt: str,
    options: list[str],
    correct_indices: list[int],
    option_hints: list[str],
    hint: str,
    explanation: str,
    code: str = "",
    multiple: bool = False,
):
    sol_lines = [options[i] for i in correct_indices]
    sol = "\n".join(sol_lines) + "\n\n" + explanation
    return {
        "Id": act_id,
        "ContentVersion": 0,
        "Title": title,
        "Kind": "choice",
        "Prompt": prompt,
        "Code": code.strip() if code else "",
        "AnswerFormat": "",
        "Options": options,
        "OptionHints": option_hints,
        "Rows": [],
        "Answers": [str(i) for i in correct_indices],
        "AcceptedAnswers": [],
        "RubricCriteria": [],
        "Clues": [],
        "Explanation": explanation,
        "Hint": hint,
        "Solution": sol,
        "SolutionCode": "",
        "ReferenceFiles": {},
        "Multiple": multiple,
    }


def explain_act(
    act_id: str,
    title: str,
    prompt: str,
    rubric: list[str],
    placeholder: str,
    hint: str,
    explanation: str,
    solution: str,
    code: str = "",
):
    return {
        "Id": act_id,
        "ContentVersion": 0,
        "Title": title,
        "Kind": "explain",
        "Prompt": prompt,
        "Code": code.strip() if code else "",
        "AnswerFormat": "text",
        "Options": [],
        "OptionHints": [],
        "Rows": [],
        "Answers": [],
        "AcceptedAnswers": [],
        "RubricCriteria": rubric,
        "Clues": [],
        "Placeholder": placeholder,
        "Explanation": explanation,
        "Hint": hint,
        "Solution": solution,
        "SolutionCode": "",
        "ReferenceFiles": {},
        "Multiple": False,
    }


def workshop_act(
    title: str,
    prompt: str,
    solution_code: str,
    explanation: str,
    hint: str,
    solution: str,
    rubric: list[str],
    placeholder: str = "کد یا تحلیل API خودت را اینجا بنویس",
    code: str = "",
    files: dict[str, str] | None = None,
    act_id: str = "workshop",
):
    return {
        "Id": act_id,
        "ContentVersion": 0,
        "Title": title,
        "Kind": "workshop",
        "Prompt": prompt,
        "Code": code.strip() if code else "",
        "AnswerFormat": "code",
        "Options": [],
        "OptionHints": [],
        "Rows": [],
        "Answers": [],
        "AcceptedAnswers": [],
        "RubricCriteria": rubric,
        "Clues": [],
        "Placeholder": placeholder,
        "Explanation": explanation,
        "Hint": hint,
        "Solution": solution,
        "SolutionCode": solution_code.strip(),
        "ReferenceFiles": files or {},
        "Multiple": False,
    }


def rubric_item(criterion: str, weight: int, red_flag_hint: str = ""):
    return {
        "Criterion": criterion,
        "Weight": weight,
        "RedFlagHint": red_flag_hint,
    }


def interview_challenge(
    scenario_title: str,
    main_question: str,
    code: str,
    follow_ups: list[str],
    model_answer: str,
    rubric: list[dict],
):
    return {
        "ScenarioTitle": scenario_title,
        "MainQuestion": main_question,
        "Code": code.strip() if code else "",
        "FollowUps": follow_ups,
        "ModelAnswer": model_answer.strip(),
        "Rubric": rubric,
    }


def job_ready_meta(
    problem_solved: str,
    when_not_to_use: str,
    prerequisites_note: str,
    review_deep_summary: str,
    red_flags: list[str],
    project_checklist: list[str],
    interview: dict | None = None,
    is_primer: bool = False,
    additional_interviews: list[dict] | None = None,
):
    return {
        "IsFoundationPrimer": is_primer,
        "ProblemSolved": problem_solved.strip(),
        "WhenNotToUse": when_not_to_use.strip(),
        "EssentialPrerequisitesNote": prerequisites_note.strip(),
        "ReviewDeepSummary": review_deep_summary.strip(),
        "RedFlags": red_flags,
        "ProjectChecklist": project_checklist,
        "Interview": interview,
        "AdditionalInterviews": additional_interviews or [],
    }


def ra_unit(
    num: int,
    phase: int,
    title: str,
    topics: str,
    objective: str,
    summary: str,
    sessions: list[dict],
    activities: list[dict],
    job_ready: dict,
    prerequisites: list[str] | None = None,
    example: str = "",
    example_output: str = "",
):
    cid = f"RAJ{num:02d}"
    if prerequisites is None:
        prerequisites = [] if num == 0 else [f"RAJ{num - 1:02d}"]
    for idx, s in enumerate(sessions):
        s["ResumeIndex"] = idx
    return {
        "Id": cid,
        "Title": title,
        "Summary": summary,
        "Phase": phase,
        "PhaseTitle": REST_PHASE_TITLES[phase],
        "Prerequisites": prerequisites,
        "Topics": topics,
        "Objective": objective,
        "Example": example.strip() if example else "",
        "ExampleOutput": example_output.strip() if example_output else "",
        "Sessions": sessions,
        "Activities": activities,
        "CourseId": "rest-api-core",
        "Archived": False,
        "JobReady": job_ready,
    }


def q_choice(skill: str, prompt: str, options: list[str], answer_idx: int, feedback: str, option_hints: list[str], code: str | None = None):
    d = {
        "Skill": skill,
        "Kind": "choice",
        "Prompt": prompt,
        "Answer": str(answer_idx),
        "Feedback": feedback,
        "Options": options,
        "OptionHints": option_hints,
    }
    if code is not None:
        d["Code"] = code
    return d


def q_blank(skill: str, prompt: str, code: str, answer: str, feedback: str, placeholder: str, accepted: list[str] | None = None):
    d = {
        "Skill": skill,
        "Kind": "code-blank",
        "Prompt": prompt,
        "Code": code,
        "Answer": answer,
        "Feedback": feedback,
        "Placeholder": placeholder,
    }
    if accepted:
        d["AcceptedAnswers"] = accepted
    return d


def q_bug(skill: str, prompt: str, code: str, line: int, feedback: str):
    return {
        "Skill": skill,
        "Kind": "bug-line",
        "Prompt": prompt,
        "Code": code.strip() if code else "",
        "Answer": str(line),
        "Feedback": feedback,
    }


def q_fix(skill: str, prompt: str, code: str, answer: str, feedback: str, placeholder: str, accepted: list[str] | None = None):
    d = {
        "Skill": skill,
        "Kind": "code-fix",
        "Prompt": prompt,
        "Code": code,
        "Answer": answer,
        "Feedback": feedback,
        "Placeholder": placeholder,
    }
    if accepted:
        d["AcceptedAnswers"] = accepted
    return d


def q_text(skill: str, prompt: str, answer: str, feedback: str, placeholder: str, accepted: list[str] | None = None, code: str | None = None):
    d = {
        "Skill": skill,
        "Kind": "text",
        "Prompt": prompt,
        "Answer": answer,
        "Feedback": feedback,
        "Placeholder": placeholder,
    }
    if accepted:
        d["AcceptedAnswers"] = accepted
    if code is not None:
        d["Code"] = code
    return d


def q_multi_choice(
    skill: str,
    prompt: str,
    options: list[str],
    answer_indices: list[int],
    feedback: str,
    option_hints: list[str] | None = None,
    code: str | None = None,
):
    ordered = sorted(answer_indices)
    d = {
        "Skill": skill,
        "Kind": "multi-choice",
        "Prompt": prompt,
        "Answer": ",".join(str(i) for i in ordered),
        "Feedback": feedback,
        "Options": options,
    }
    if option_hints is not None:
        d["OptionHints"] = option_hints
    if code is not None:
        d["Code"] = code
    return d


def q_order(
    skill: str,
    prompt: str,
    options: list[str],
    correct_order: list[int],
    feedback: str,
    accepted_orders: list[str] | None = None,
):
    d = {
        "Skill": skill,
        "Kind": "order",
        "Prompt": prompt,
        "Options": options,
        "Answer": ",".join(str(i) for i in correct_order),
        "Feedback": feedback,
    }
    if accepted_orders:
        d["AcceptedAnswers"] = accepted_orders
    return d


def fill_blank_act(
    act_id: str,
    title: str,
    prompt: str,
    code: str,
    solution: str,
    accepted: list[str],
    placeholder: str,
    hint: str,
    explanation: str,
    answer_format: str = "code",
):
    return {
        "Id": act_id,
        "ContentVersion": 0,
        "Title": title,
        "Kind": "fill-blank",
        "Prompt": prompt,
        "Code": code.strip() if code else "",
        "AnswerFormat": answer_format,
        "Options": [],
        "OptionHints": [],
        "Rows": [],
        "Answers": [],
        "AcceptedAnswers": accepted,
        "RubricCriteria": [],
        "Placeholder": placeholder,
        "Explanation": explanation,
        "Hint": hint,
        "Solution": solution,
        "SolutionCode": solution if answer_format == "code" else "",
        "ReferenceFiles": {},
        "Multiple": False,
    }


def bug_line_act(
    act_id: str,
    title: str,
    prompt: str,
    code: str,
    bug_line: int,
    hint: str,
    explanation: str,
    solution: str,
    answer_format: str = "code",
):
    return {
        "Id": act_id,
        "ContentVersion": 0,
        "Title": title,
        "Kind": "bug-line",
        "Prompt": prompt,
        "Code": code.strip() if code else "",
        "AnswerFormat": answer_format,
        "Options": [],
        "OptionHints": [],
        "Rows": [],
        "Answers": [str(bug_line)],
        "AcceptedAnswers": [],
        "RubricCriteria": [],
        "Explanation": explanation,
        "Hint": hint,
        "Solution": solution,
        "SolutionCode": "",
        "ReferenceFiles": {},
        "Multiple": False,
    }


def order_act(
    act_id: str,
    title: str,
    prompt: str,
    options: list[str],
    correct_order: list[int],
    hint: str,
    explanation: str,
    accepted_orders: list[str] | None = None,
):
    sol = "\n".join(options[i] for i in correct_order) + "\n\n" + explanation
    return {
        "Id": act_id,
        "ContentVersion": 0,
        "Title": title,
        "Kind": "order",
        "Prompt": prompt,
        "Code": "",
        "AnswerFormat": "",
        "Options": options,
        "OptionHints": [],
        "Rows": [],
        "Answers": [str(i) for i in correct_order],
        "AcceptedAnswers": accepted_orders or [],
        "RubricCriteria": [],
        "Explanation": explanation,
        "Hint": hint,
        "Solution": sol,
        "SolutionCode": "",
        "ReferenceFiles": {},
        "Multiple": False,
    }


def match_act(
    act_id: str,
    title: str,
    prompt: str,
    rows: list[str],
    options: list[str],
    mapping: list[int],
    hint: str,
    explanation: str,
):
    pairs = [f"{r}:{o}" for r, o in enumerate(mapping)]
    sol = "\n".join(f"{rows[r]}: {options[o]}" for r, o in enumerate(mapping)) + "\n\n" + explanation
    return {
        "Id": act_id,
        "ContentVersion": 0,
        "Title": title,
        "Kind": "match",
        "Prompt": prompt,
        "Code": "",
        "AnswerFormat": "",
        "Options": options,
        "OptionHints": [],
        "Rows": rows,
        "Answers": pairs,
        "AcceptedAnswers": [],
        "RubricCriteria": [],
        "Explanation": explanation,
        "Hint": hint,
        "Solution": sol,
        "SolutionCode": "",
        "ReferenceFiles": {},
        "Multiple": False,
    }


def repair_act(
    act_id: str,
    title: str,
    prompt: str,
    code: str,
    solution_code: str,
    rubric: list[str],
    placeholder: str,
    hint: str,
    explanation: str,
    solution: str,
    accepted: list[str] | None = None,
    answer_format: str = "code",
):
    return {
        "Id": act_id,
        "ContentVersion": 0,
        "Title": title,
        "Kind": "repair",
        "Prompt": prompt,
        "Code": code.strip() if code else "",
        "AnswerFormat": answer_format,
        "Options": [],
        "OptionHints": [],
        "Rows": [],
        "Answers": [],
        "AcceptedAnswers": accepted or [],
        "RubricCriteria": rubric,
        "Placeholder": placeholder,
        "Explanation": explanation,
        "Hint": hint,
        "Solution": solution,
        "SolutionCode": solution_code.strip(),
        "ReferenceFiles": {},
        "Multiple": False,
    }
