"""Count same-skill prompt similarity and check fenced numeric SQLite answers."""
import argparse
import re
import sqlite3
from collections import Counter
from difflib import SequenceMatcher
from itertools import combinations
from pathlib import Path

from revise_study_content import FENCE, load_pack


LITERAL = re.compile(r'''"(?:\\.|[^"\\])*"|'[^'\n]*'|«[^»]*»''')
NUMBER = re.compile(r"\d+")
TOKEN = re.compile(r"\w+|[^\w\s]")
ROW_COUNT_REQUEST = "آخرین SELECT چند ردیف برمی‌گردونه؟"


def prompt_shape(prompt):
    return " ".join(NUMBER.sub("0", LITERAL.sub("LITERAL", prompt)).split())


def authorize(action, argument, _, _schema, _trigger):
    if action in {sqlite3.SQLITE_ATTACH, sqlite3.SQLITE_DETACH}:
        return sqlite3.SQLITE_DENY
    if action == sqlite3.SQLITE_PRAGMA and argument.lower() != "foreign_keys":
        return sqlite3.SQLITE_DENY
    return sqlite3.SQLITE_OK


def sqlite_answer(source, count_rows):
    with sqlite3.connect(":memory:", isolation_level=None) as database:
        database.set_authorizer(authorize)
        rows = []
        statement = ""
        for character in source:
            statement += character
            if character == ";" and sqlite3.complete_statement(statement):
                result = database.execute(statement)
                if result.description:
                    rows = result.fetchall()
                statement = ""
        if statement.strip():
            raise ValueError("Unfinished SQLite statement in assessment")
    return str(len(rows)) if count_rows else ",".join(str(value) for row in rows for value in row)


def count_reuse(group, counts):
    shapes = [prompt_shape(question["Prompt"]) for question in group]
    repeated = Counter(shapes)
    counts["literal_template_members"] += sum(total for total in repeated.values() if total > 1)
    counts["literal_template_groups"] += sum(total > 1 for total in repeated.values())
    counts["independent_literal_members"] += sum(repeated[shape] > 1 for shape in shapes[2:])

    tokens = [TOKEN.findall(shape) for shape in shapes]
    similar = set()
    for (first, a), (second, b) in combinations(enumerate(tokens), 2):
        if SequenceMatcher(a=a, b=b, autojunk=False).ratio() >= 0.9:
            similar.update((first, second))
    counts["similar_members"] += len(similar)
    counts["similar_skills"] += bool(similar)


def audit(content):
    for course in content["Courses"]:
        course_id = course["Id"]
        counts = Counter()
        prompts = set()
        for lesson in content["Lessons"]:
            if lesson["CourseId"] != course_id:
                continue
            chapter = lesson["Id"]
            variants = content["StudyAssessments"][chapter]
            counts["chapters"] += 1
            counts["variants"] += len(variants)
            for group in zip(*variants, strict=True):
                count_reuse(group, counts)
            for variant, test in enumerate(variants):
                # StudyCatalog reserves the first two variants for practice and recovery.
                if variant >= 2:
                    counts["independent_variants"] += 1
                    counts["independent_all_choices"] += all(item.get("Options") is not None for item in test)
                for question, item in enumerate(test):
                    prompt = item["Prompt"]
                    counts["questions"] += 1
                    prompts.add(prompt)
                    if item.get("Options") is not None:
                        counts["choices"] += 1
                        continue
                    counts["numeric"] += 1
                    if "," in item["Answer"]:
                        counts["multipart"] += 1
                        counts["missing_comma_instructions"] += "ویرگول" not in prompt.split("```", 1)[0]
                    if course_id != "sql-fundamentals":
                        continue
                    programs = [source for language, source in FENCE.findall(prompt) if language == "sql"]
                    if not programs:
                        continue
                    source, = programs
                    key = chapter, variant, question
                    actual = sqlite_answer(source, ROW_COUNT_REQUEST in prompt.split("```", 1)[0])
                    if actual != item["Answer"]:
                        raise ValueError(f"{key}: SQLite gave {actual!r}, stored key is {item['Answer']!r}")
                    counts["executed_sqlite_questions"] += 1
        counts["distinct_prompts"] = len(prompts)
        yield course_id, counts


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("pack", type=Path)
    args = parser.parse_args()
    for course, counts in audit(load_pack(args.pack)["Content"]):
        print(course)
        for key in ("chapters", "variants", "independent_variants", "independent_all_choices",
                    "questions", "distinct_prompts", "choices", "numeric",
                    "multipart", "missing_comma_instructions", "literal_template_members", "literal_template_groups",
                    "independent_literal_members",
                    "similar_members", "similar_skills", "executed_sqlite_questions"):
            print(f"  {key}: {counts[key]}")


if __name__ == "__main__":
    main()
