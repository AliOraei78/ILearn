"""Apply the reviewed transfer exercises and worked examples to a study pack."""
import argparse
import gzip
import json
import re
from collections import defaultdict
from pathlib import Path


AUTHORING = Path(__file__).resolve().parent / "study-content"
SECTION = re.compile(r"^## (\w+)/(\d+) (append|replace)\n\n", re.M)
FENCE = re.compile(r"^```([^\n]*)\n(.*?)^```$", re.M | re.S)
NON_PROGRAMS = {"output", "text", "json", "xml", "ini"}


def load_pack(path):
    with gzip.open(path, "rt", encoding="utf-8") as file:
        pack = json.load(file)
    assert pack["Version"] == 1 and pack["Content"]["UsesStudyRoutine"]
    return pack


def exercises():
    result = {}
    for row in (AUTHORING / "transfer-exercises.txt").read_text(encoding="utf-8").splitlines():
        target, title, prompt, hint, correct, first, second, solution = row.split(" | ")
        chapter_id, _, activity_id = target.partition("/")
        key = (chapter_id, activity_id or "observe")
        assert key not in result and all((title, prompt, hint, solution)), target
        options = [correct, first, second] if correct else []
        assert len(set(options)) == len(options) and all(options), target
        assert options or not (first or second), target
        result[key] = (title, prompt, hint, options, solution)
    return result


def sections():
    text = (AUTHORING / "teaching-revisions.md").read_text(encoding="utf-8")
    matches = list(SECTION.finditer(text))
    result = {}
    for index, match in enumerate(matches):
        lesson, resume_index, operation = match.groups()
        key = (lesson, int(resume_index))
        end = matches[index + 1].start() if index + 1 < len(matches) else len(text)
        assert key not in result, key
        body, marker, practice = text[match.end():end].strip().partition("\n\n### تمرین\n\n")
        prompt, rubric, criteria = practice.partition("\n\n### معیار بررسی\n\n")
        assert not marker or (prompt and rubric and criteria), key
        result[key] = (operation, body, (prompt, criteria) if marker else None)
    return result


def normalize_code(code):
    return "\n".join(line.strip() for line in code.splitlines() if line.strip())


def combined_code(content):
    occurrences = defaultdict(list)

    def record(source, context, raw=False):
        blocks = [("", source)] if raw else FENCE.findall(source)
        for language, code in blocks:
            if code.strip() and language not in NON_PROGRAMS:
                occurrences[normalize_code(code)].append(context)

    for chapter in content["Lessons"]:
        chapter_id = chapter["Id"]
        record(chapter.get("Example", ""), (chapter_id, "lesson", "chapter"), raw=True)
        for part in chapter["Sessions"]:
            resume = str(part["ResumeIndex"])
            record(part["Text"], (chapter_id, "lesson", resume))
            if practice := part.get("Practice"):
                record(practice["Prompt"], (chapter_id, "part practice", resume))
        for activity in chapter["Activities"]:
            key = (chapter_id, "guided", activity["Id"])
            record(activity.get("Code", ""), key, raw=True)
            record(activity["Prompt"], key)
        for index, variant in enumerate(content["StudyAssessments"][chapter_id]):
            for number, question in enumerate(variant):
                record(question["Prompt"], (chapter_id, "assessment", f"{index}/{number}"))
    return occurrences


def overlaps(content):
    return {
        tuple(locations)
        for locations in combined_code(content).values()
        if any(kind == "lesson" for _, kind, _ in locations)
        and any(kind != "lesson" for _, kind, _ in locations)
    }


def revise(content):
    transfer = exercises()
    teaching = sections()
    assessments = json.loads((AUTHORING / "assessment-revisions.json").read_text(encoding="utf-8"))
    chapters = {chapter["Id"]: chapter for chapter in content["Lessons"]}
    for (chapter_id, activity_id), (title, prompt, hint, options, solution) in transfer.items():
        activity, = (item for item in chapters[chapter_id]["Activities"] if item["Id"] == activity_id)
        assert activity["Kind"] == ("choice" if options else "explain") and not activity["Multiple"], (chapter_id, activity_id)
        assert len(options) == len(activity["Options"]), (chapter_id, activity_id)
        if options:
            correct, *options = options
            options.insert(int(activity["Answers"][0]), correct)
        if activity["Prompt"] == prompt:
            assert (activity["Title"], activity["Options"], activity["Solution"]) == (title, options, solution)
            continue
        assert not activity["SolutionCode"] and not activity["ReferenceFiles"], (chapter_id, activity_id)
        activity.update(Title=title, Prompt=prompt, Code="", Options=options, Hint=hint, OptionHints=[],
                        Solution=solution, Explanation=solution, ContentVersion=activity["ContentVersion"] + 1)

    for (chapter_id, index), (operation, body, practice) in teaching.items():
        part, = (part for part in chapters[chapter_id]["Sessions"] if part["ResumeIndex"] == index)
        if operation == "replace":
            part["Text"] = body
        elif not part["Text"].endswith(body):
            part["Text"] += "\n\n" + body
        if practice:
            part["Practice"].update(Prompt=practice[0], Criteria=practice[1])

    for chapter_id, variant in assessments.items():
        bank = content["StudyAssessments"][chapter_id]
        assert [q["Skill"] for q in variant] == [q["Skill"] for q in bank[0]], chapter_id
        if variant in bank:
            continue
        assert not {q["Prompt"] for q in variant}.intersection(q["Prompt"] for v in bank for q in v), chapter_id
        bank.append(variant)

    return len(transfer), len(teaching), sum(map(len, assessments.values()))


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("source", type=Path)
    parser.add_argument("target", type=Path)
    args = parser.parse_args()
    if args.source.resolve() == args.target.resolve():
        parser.error("Write the revision to a separate pack.")
    pack = load_pack(args.source)
    content = pack["Content"]
    before = overlaps(content)
    exercises_count, sessions_count, questions_count = revise(content)
    remaining = overlaps(content)
    assert not remaining, sorted(remaining)
    raw = json.dumps(pack, ensure_ascii=False, separators=(",", ":")).encode("utf-8")
    args.target.write_bytes(gzip.compress(raw, mtime=0))
    print(f"Revised {exercises_count} exercises and {sessions_count} lesson sections. "
          f"Added {questions_count} assessment questions. Removed {len(before)} exact code overlaps.")


if __name__ == "__main__":
    main()
