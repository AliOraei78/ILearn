"""Build PostgreSQL lessons and collect executable reference cases."""
import argparse
import importlib
import json
import sys
from pathlib import Path
from legacy_content import LEGACY_AUTHORING, LEGACY_CONTENT, use_legacy_authoring

from author_rest_api import workshop
from author_sql import result, teaching_session, unit as assemble_unit

HERE = Path(__file__).resolve().parent
CONTENT = LEGACY_AUTHORING / "postgresql_content"
FIXTURE = (CONTENT / "library.sql").read_text(encoding="utf-8").strip()
PHASES = ("اتصال و مدل", "پرس‌وجو و نوشتن", "هم‌زمانی", "کارایی و بهره‌برداری", "برنامه‌نویسی و تحویل")
PHASE_SIZES = (6, 7, 4, 6, 4)
CHECKS = []


def check(source, expected=None, *, setup="", contains=(), error=None, verify=None):
    CHECKS.append((source, expected, setup, contains, error, verify))
    return source.strip()


def session(title, goal, text, source, expected, mistake, quiz, practice, game, *,
            setup="", contains=(), observation=None, show_setup=True):
    source = check(source, expected, setup=setup, contains=contains)
    if setup and show_setup:
        source = setup.strip() + "\n\n" + source
    if observation is None:
        observation = f"\n\n```output\n{result(expected)}\n```"
    return teaching_session(title, goal, text, source, observation, mistake, quiz, practice, game)


def task(title, prompt, source, expected, criteria, hint, explanation, *,
         setup="", contains=(), show_setup=True, files=None):
    source = check(source, expected, setup=setup, contains=contains)
    activity = workshop(title, prompt, source, criteria, hint, explanation, files=files)
    if setup and show_setup:
        activity["Code"] = setup.strip()
    return activity


def unit(number, *args):
    return assemble_unit(number, *args, id_prefix="PG", id_width=2, phase_names=PHASES,
                         prerequisites=["SQL036"] if number == 1 else None)


def load():
    use_legacy_authoring()
    lessons = [lesson for phase in range(1, 6)
               for lesson in importlib.import_module(f"postgresql_content.phase{phase:02}").LESSONS]
    assert [lesson["Id"] for lesson in lessons] == [f"PG{i:02}" for i in range(1, 28)]
    assert [lesson["Phase"] for lesson in lessons] == [
        phase for phase, size in enumerate(PHASE_SIZES, 1) for _ in range(size)
    ]
    for collection, keys in (([s for lesson in lessons for s in lesson["Sessions"]], ("Title", "Question", "Text")),
                             ([a for lesson in lessons for a in lesson["Activities"]], ("Title", "Prompt"))):
        for key in keys:
            assert len(collection) == len({item[key] for item in collection}), key
    return lessons


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--check", action="store_true", help="compare with the bundled JSON")
    args = parser.parse_args()
    lessons = load()
    LEGACY_CONTENT.mkdir(parents=True, exist_ok=True)
    output = LEGACY_CONTENT / "postgresql.json"
    payload = json.dumps(lessons, ensure_ascii=False, indent=2) + "\n"
    if args.check:
        assert output.read_text(encoding="utf-8") == payload, "Regenerate the PostgreSQL curriculum."
    else:
        output.write_text(payload, encoding="utf-8", newline="\n")
    print(f"PASS {len(lessons)} PostgreSQL units and {len(CHECKS)} collected reference cases")


if __name__ == "__main__":
    sys.modules["author_postgresql"] = sys.modules[__name__]
    main()
