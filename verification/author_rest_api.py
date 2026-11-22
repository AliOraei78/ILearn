"""Build the REST API lessons from the authored phase files."""
import importlib
import json
from pathlib import Path
from legacy_content import LEGACY_AUTHORING, LEGACY_CONTENT, use_legacy_authoring

from author_csharp_v2 import solution

ROOT = Path(__file__).resolve().parents[1]
PHASES = (
    "HTTP و اولین API",
    "میزبانی، مسیر و ورودی",
    "قرارداد و عملیات روی منابع",
    "سرویس، داده و هم‌زمانی",
    "امنیت API",
    "قرارداد عمومی، کلاینت و آزمون",
    "کارایی و بهره‌برداری",
    "پروژهٔ کتابخانه",
)


def challenge(game, hint, explanation):
    return dict(game, Hint=hint, Explanation=explanation, Solution=solution(game) + "\n\n" + explanation)


def session(title, goal, text, language, example, observation, mistake, quiz, practice, game):
    question, options, correct, feedback = quiz
    task, criteria = practice
    return dict(Title=title, Goal=goal, Text=f"{text}\n\n```{language}\n{example.strip()}\n```\n{observation}",
                CommonMistake=mistake, Question=question, Options=options, CorrectOption=correct,
                Feedback=feedback, Practice=dict(Prompt=task, Criteria=criteria), ActivityIds=[game["Id"]]), game


def workshop(title, prompt, code, criteria, hint, explanation, *, files=None):
    activity = dict(Id="workshop", Kind="workshop", Title=title, Prompt=prompt, AnswerFormat="code",
                    SolutionCode=code.strip(), Explanation=criteria, Hint=hint,
                    Solution=explanation)
    if files:
        activity["ReferenceFiles"] = {path: source.strip() for path, source in files.items()}
    return activity


def unit(number, phase, title, topics, objective, summary, sessions, task, *, prerequisites=None):
    sessions, games = map(list, zip(*sessions))
    assert len({g["Id"] for g in games}) == len(games), title
    sessions[-1]["ActivityIds"].append(task["Id"])
    return dict(Id=f"API{number:03}", Title=title, Phase=phase, PhaseTitle=PHASES[phase - 1],
                Prerequisites=prerequisites if prerequisites is not None else [f"API{number - 1:03}"],
                Topics=topics, Objective=objective, Summary=summary, Sessions=sessions, Activities=[*games, task])


if __name__ == "__main__":
    use_legacy_authoring()
    lessons = []
    for path in sorted((LEGACY_AUTHORING / "rest_api_content").glob("phase*.py")):
        lessons.extend(importlib.import_module(f"rest_api_content.{path.stem}").LESSONS)
    assert [lesson["Id"] for lesson in lessons] == [f"API{i:03}" for i in range(1, len(lessons) + 1)]
    assert lessons and all(lesson["Phase"] <= len(PHASES) for lesson in lessons)
    LEGACY_CONTENT.mkdir(parents=True, exist_ok=True)
    (LEGACY_CONTENT / "rest-api.json").write_text(json.dumps(lessons, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
