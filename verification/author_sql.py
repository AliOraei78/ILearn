"""Build the SQL fundamentals curriculum and execute its reference cases."""
import importlib
import json
import sqlite3
import sys
from contextlib import closing
from pathlib import Path
from legacy_content import LEGACY_AUTHORING, LEGACY_CONTENT, use_legacy_authoring
from tempfile import NamedTemporaryFile

from author_rest_api import challenge, workshop

HERE = Path(__file__).resolve().parent
FIXTURE = (LEGACY_AUTHORING / "sql_content/library.sql").read_text(encoding="utf-8").strip()
PHASES = (
    "مدل و خواندن", "شکل‌دهی نتیجه", "اتصال جدول‌ها", "گزارش",
    "ترکیب پرس‌وجو", "طراحی و تغییر داده", "صحت و کارایی", "پروژهٔ کتابخانه",
)
CHECKS = []


def run_case(source, expected, *, setup="", parameters=None, error=None, plan_index=None):
    with closing(sqlite3.connect(":memory:", autocommit=True)) as db:
        db.executescript("PRAGMA foreign_keys = ON;\n" + FIXTURE + "\n" + setup)
        statement = ""
        rows = None
        try:
            for char in source:
                statement += char
                if char == ";" and sqlite3.complete_statement(statement):
                    cursor = db.execute(statement, parameters or {})
                    if cursor.description is not None:
                        rows = cursor.fetchall()
                    statement = ""
        except sqlite3.IntegrityError as failure:
            if error is None or error not in str(failure):
                raise
            if db.in_transaction:
                db.execute("ROLLBACK")
            if expected is not None:
                query, expected_rows = expected
                assert db.execute(query).fetchall() == expected_rows, (source, expected)
            return
        assert not statement.strip(), source
        assert error is None, (source, error)
        if isinstance(expected, tuple):
            query, expected = expected
            rows = db.execute(query).fetchall()
        if plan_index is not None:
            assert any(plan_index in row[-1] for row in rows), (source, rows, plan_index)
        else:
            assert rows == expected, (source, rows, expected)


def check(source, expected, **options):
    CHECKS.append((source, expected, options))
    return source.strip()


def verify_isolation():
    with NamedTemporaryFile(suffix=".db", dir=HERE.parent, delete_on_close=False) as database:
        with closing(sqlite3.connect(database.name, autocommit=True)) as writer:
            writer.executescript("PRAGMA foreign_keys = ON;\n" + FIXTURE)
            with closing(sqlite3.connect(database.name, autocommit=True)) as reader:
                query = "SELECT email FROM members WHERE id = 1"
                writer.execute("BEGIN")
                writer.execute("UPDATE members SET email = 'ava@example.test' WHERE id = 1")
                assert writer.execute(query).fetchone() == ("ava@example.test",)
                assert reader.execute(query).fetchone() == (None,)
                writer.execute("COMMIT")
                assert reader.execute(query).fetchone() == ("ava@example.test",)
        with closing(sqlite3.connect(database.name)) as reopened:
            assert reopened.execute(query).fetchone() == ("ava@example.test",)


def result(rows):
    return "\n".join(" | ".join("NULL" if x is None else str(x) for x in row) for row in rows) or "(0 rows)"


def session(title, goal, text, example, rows, mistake, quiz, practice, game, *, setup="", parameters=None,
            observation=None, plan_index=None):
    source = check(example, rows, setup=setup, parameters=parameters, plan_index=plan_index)
    if setup:
        source = setup.strip() + "\n\n" + source
    if observation is None:
        actual = rows[1] if isinstance(rows, tuple) else rows
        observation = f"\n\n```output\n{result(actual)}\n```"
    return teaching_session(title, goal, text, source, observation, mistake, quiz, practice, game)


def teaching_session(title, goal, text, source, observation, mistake, quiz, practice, game):
    question, correct, wrong1, wrong2, feedback = quiz
    task, criteria = practice
    return dict(Title=title, Goal=goal, Text=f"{text}\n\n```sql\n{source}\n```{observation}",
                CommonMistake=mistake, Question=question, Options=[correct, wrong1, wrong2], CorrectOption=0,
                Feedback=feedback, Practice=dict(Prompt=task, Criteria=criteria)), game


def choice(title, prompt, correct, wrong1, wrong2, hint, explanation, *, code=""):
    return dict(Kind="choice", Title=title, Prompt=prompt, Code=code, Options=[correct, wrong1, wrong2],
                Answers=["0"], Hint=hint, Explanation=explanation)


def slots(title, prompt, rows, options, answers, hint, explanation):
    return dict(Kind="slots", Title=title, Prompt=prompt, Rows=rows, Options=options,
                Answers=[f"{index}:{value}" for index, value in enumerate(answers)], Hint=hint, Explanation=explanation)


def order(title, prompt, options, answers, hint, explanation):
    return dict(Kind="order", Title=title, Prompt=prompt, Options=options,
                Answers=[str(value) for value in answers], Hint=hint, Explanation=explanation)


def task(title, prompt, source, expected, criteria, hint, explanation, *, setup="", parameters=None):
    source = check(source, expected, setup=setup, parameters=parameters)
    activity = workshop(title, prompt, source, criteria, hint, explanation)
    if setup:
        activity["Code"] = setup.strip()
    return activity


def unit(number, phase, title, topics, objective, summary, first, second, lab, *, prerequisites=None,
         id_prefix="SQL", id_width=3, phase_names=PHASES):
    sessions = []
    games = []
    for index, (teaching, game) in enumerate((first, second), start=1):
        shift = (number + index) % 3
        options = teaching["Options"]
        teaching["Options"] = options[shift:] + options[:shift]
        teaching["CorrectOption"] = -shift % 3
        if game["Kind"] == "choice":
            options = game["Options"]
            game["Options"] = options[shift:] + options[:shift]
            game["Answers"] = [str(-shift % 3)]
        game["Id"] = f"challenge-{index}"
        teaching["ActivityIds"] = [game["Id"]]
        sessions.append(teaching)
        games.append(challenge(game, game["Hint"], game["Explanation"]))
    sessions[-1]["ActivityIds"].append(lab["Id"])
    return dict(Id=f"{id_prefix}{number:0{id_width}}", Title=title, Topics=topics, Objective=objective, Summary=summary,
                Phase=phase, PhaseTitle=phase_names[phase - 1],
                Prerequisites=prerequisites if prerequisites is not None else [f"{id_prefix}{number - 1:0{id_width}}"],
                Sessions=sessions, Activities=[*games, lab])


def main():
    use_legacy_authoring()
    lessons = []
    for path in sorted((LEGACY_AUTHORING / "sql_content").glob("phase*.py")):
        lessons.extend(importlib.import_module(f"sql_content.{path.stem}").LESSONS)
    assert [lesson["Id"] for lesson in lessons] == [f"SQL{i:03}" for i in range(1, 37)]
    assert [len([lesson for lesson in lessons if lesson["Phase"] == phase])
            for phase in range(1, 9)] == [5, 5, 4, 5, 5, 5, 4, 3]
    for key in ("Title", "Question", "Text"):
        values = [lesson[key] for unit in lessons for lesson in unit["Sessions"]]
        assert len(values) == len(set(values)), key
    for key in ("Title", "Prompt"):
        values = [activity[key] for unit in lessons for activity in unit["Activities"]]
        assert len(values) == len(set(values)), key
    for source, expected, options in CHECKS:
        run_case(source, expected, **options)
    verify_isolation()
    LEGACY_CONTENT.mkdir(parents=True, exist_ok=True)
    output = LEGACY_CONTENT / "sql-fundamentals.json"
    payload = json.dumps(lessons, ensure_ascii=False, indent=2) + "\n"
    if "--check" in sys.argv:
        assert output.read_text(encoding="utf-8") == payload, "Regenerate the SQL curriculum."
    else:
        output.write_text(payload, encoding="utf-8", newline="\n")
    print(f"PASS {len(lessons)} units, {len(CHECKS)} SQLite reference cases and two-connection isolation ({sqlite3.sqlite_version})")


if __name__ == "__main__":
    # Phase modules import the same check registry while the script runs as __main__.
    sys.modules["author_sql"] = sys.modules[__name__]
    main()
