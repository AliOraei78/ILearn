"""Build the clean Core-only curriculum-study.pack from scratch (csharp-core + rest-api-core)."""
import gzip
import json
from pathlib import Path
import sys

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
PACK_PATH = ROOT / "artifacts" / "curriculum-study.pack"


def _load_modules():
    cs_dir = str(HERE / "csharp-core")
    rest_dir = str(HERE / "rest-api-core")
    for path in (rest_dir, cs_dir):
        if path not in sys.path:
            sys.path.insert(0, path)

    import build_and_merge_csharp_live
    import build_and_merge_rest_api_core
    return build_and_merge_csharp_live, build_and_merge_rest_api_core


def _count_scenarios(lessons: list[dict]) -> int:
    total = 0
    for lesson in lessons:
        jr = lesson.get("JobReady") or {}
        if jr.get("Interview"):
            total += 1
        total += len(jr.get("AdditionalInterviews") or [])
    return total


def main() -> None:
    cs_builder, rest_builder = _load_modules()
    cs_course, cs_lessons, cs_assess = cs_builder.build_csharp_core()
    rest_course, rest_lessons, rest_assess = rest_builder.build_rest_api_core()

    lessons = cs_lessons + rest_lessons
    courses = [cs_course, rest_course]
    study_assess = {**cs_assess, **rest_assess}

    total_sessions = sum(len(l["Sessions"]) for l in lessons)
    total_scenarios = _count_scenarios(lessons)
    total_placements = sum(len(c.get("PlacementQuestions") or []) for c in courses)

    assert len(courses) == 2, f"Expected 2 courses, got {len(courses)}"
    assert len(lessons) == 50, f"Expected 50 lessons, got {len(lessons)}"
    assert total_sessions == 119, f"Expected 119 sessions, got {total_sessions}"
    assert total_scenarios == 130, f"Expected 130 scenarios, got {total_scenarios}"
    assert total_placements == 24, f"Expected 24 placement questions, got {total_placements}"

    PACK_PATH.parent.mkdir(parents=True, exist_ok=True)
    pack = {
        "Version": 4,
        "Content": {
            "Courses": courses,
            "Lessons": lessons,
            "StudyAssessments": study_assess,
        },
    }
    with gzip.open(PACK_PATH, "wb") as f:
        f.write(json.dumps(pack, ensure_ascii=False, separators=(",", ":")).encode("utf-8"))

    cs_sessions = sum(len(l["Sessions"]) for l in cs_lessons)
    rest_sessions = sum(len(l["Sessions"]) for l in rest_lessons)
    print(
        f"CORE PACK BUILT CLEANLY: Courses={len(courses)}, Lessons={len(lessons)}, "
        f"Sessions={total_sessions} (csharp={cs_sessions}, rest-api={rest_sessions}), "
        f"InterviewScenarios={total_scenarios} (csharp={_count_scenarios(cs_lessons)}, rest-api={_count_scenarios(rest_lessons)}), "
        f"Placements={total_placements}, Assessments={sum(len(q) for v in study_assess.values() for q in v)}"
    )


if __name__ == "__main__":
    main()
