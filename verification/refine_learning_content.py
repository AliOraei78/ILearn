"""Apply reviewed authoring changes to the current study curriculum pack."""

import argparse
from collections import Counter
import gzip
import json
from pathlib import Path
import re
from tempfile import NamedTemporaryFile

from revise_study_content import AUTHORING, load_pack, overlaps


def read_authoring(name):
    return json.loads((AUTHORING / name).read_text(encoding="utf-8"))


def apply_preparation(content, chapters, counts):
    text = (AUTHORING / "code-room-preparation.md").read_text(encoding="utf-8")
    _, *sections = re.split(r"^## ([a-z0-9-]+)\n", text, flags=re.M)
    samples = {sample["Activity"]["Id"]: sample for sample in content["CodeRoomSamples"]}
    examples = {key: value.strip() for key, value in zip(sections[::2], sections[1::2], strict=True)}
    if len(sections) != 2 * len(examples) or examples.keys() != samples.keys():
        raise ValueError("Every standalone code room exercise must have one worked example")
    for key, example in examples.items():
        if samples[key].get("Preparation") != example:
            samples[key]["Preparation"] = example
            counts["code room examples"] += 1

    targets = {}
    for row in (AUTHORING / "interview-preparation.txt").read_text(encoding="utf-8").splitlines():
        question_id, target = row.split()
        chapter_id, part = target.split("/")
        if question_id in targets or not any(section["ResumeIndex"] == int(part) for section in chapters[chapter_id]["Sessions"]):
            raise ValueError(f"Invalid interview preparation for {question_id}: {target}")
        targets[question_id] = {"ChapterId": chapter_id, "ResumeIndex": int(part)}
    questions = {question["Activity"]["Id"]: question for subject in content["Interviews"] for question in subject["Questions"]}
    if targets.keys() - questions.keys():
        raise ValueError("Interview preparation targets unknown questions")
    for key, question in questions.items():
        target = targets[key] if key in targets else targets[key.partition("-")[0]]
        if question.get("Preparation") != target:
            question["Preparation"] = target
            counts["interview lesson links"] += 1


def apply_changes(content):
    chapters = {chapter["Id"]: chapter for chapter in content["Lessons"]}
    activities = {f"{chapter['Id']}/{activity['Id']}": activity
                  for chapter in chapters.values() for activity in chapter["Activities"]}
    counts = Counter()

    for key, fields in read_authoring("guided-corrections.json").items():
        activity = activities[key]
        for field, edit in fields.items():
            if activity[field] == edit["after"]:
                continue
            if activity[field] != edit["before"]:
                raise ValueError(f"Guided exercise {key}/{field} differs from the reviewed source")
            activity[field] = edit["after"]
            counts["guided fields"] += 1

    for chapter_id, parts in read_authoring("worked-example-corrections.json").items():
        sections = {str(part["ResumeIndex"]): part for part in chapters[chapter_id]["Sessions"]}
        for part_id, edits in parts.items():
            part = sections[part_id]
            for edit in edits:
                before, after = edit["expected"], edit["replacement"]
                if part["Text"].count(after) == 1:
                    continue
                if not before or not after or part["Text"].count(before) != 1:
                    raise ValueError(f"Lesson example {chapter_id}/{part_id} differs from the reviewed source")
                part["Text"] = part["Text"].replace(before, after, 1)
                counts["example edits"] += 1

    for change in read_authoring("assessment-corrections.json"):
        chapter, variant, position = (change[field] for field in ("chapter", "variant", "question"))
        questions = content["StudyAssessments"][chapter][variant]
        before, after = change["before"], change["after"].copy()
        if after["Skill"] != before["Skill"]:
            raise ValueError(f"Assessment {chapter}/{variant}/{position} changes the targeted skill")
        minimum_version = before.get("ContentVersion", 0)
        if any(before.get(field) != after.get(field) for field in ("Prompt", "Options")):
            minimum_version += 1
        version = after.get("ContentVersion", minimum_version)
        if version < minimum_version:
            raise ValueError(f"Assessment {chapter}/{variant}/{position} regresses its content version")
        if version:
            after["ContentVersion"] = version
        if questions[position] == after:
            continue
        if questions[position] != before:
            raise ValueError(f"Assessment {chapter}/{variant}/{position} differs from the reviewed source")
        questions[position] = after
        counts["assessment questions"] += 1

    apply_preparation(content, chapters, counts)
    if duplicates := overlaps(content):
        raise ValueError(f"Example code is repeated in a question: {sorted(duplicates)}")
    return counts


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("source", type=Path)
    parser.add_argument("target", type=Path)
    args = parser.parse_args()
    if args.source.resolve() == args.target.resolve():
        parser.error("Write the revision to a separate pack.")
    pack = load_pack(args.source)
    counts = apply_changes(pack["Content"])
    raw = json.dumps(pack, ensure_ascii=False, separators=(",", ":")).encode("utf-8")
    stream = NamedTemporaryFile(dir=args.target.parent, delete=False)
    temporary = Path(stream.name)
    try:
        with stream:
            stream.write(gzip.compress(raw, mtime=0))
        temporary.replace(args.target)
    finally:
        temporary.unlink(missing_ok=True)
    print(", ".join(f"{count} {label}" for label, count in counts.items()) or "All edits already present.")


if __name__ == "__main__":
    main()
