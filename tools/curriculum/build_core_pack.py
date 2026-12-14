"""Build the clean curriculum-study.pack from the ordered COURSE_REGISTRY."""
import gzip
import json
from pathlib import Path
import sys

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
PACK_PATH = ROOT / "artifacts" / "curriculum-study.pack"


def _load_course_builders():
    """Import active course builders in standard learner order."""
    specs = [
        ("dev-foundations", "build_dev_foundations", "build_dev_foundations"),
        ("csharp-core", "build_and_merge_csharp_live", "build_csharp_core"),
        ("rest-api-core", "build_and_merge_rest_api_core", "build_rest_api_core"),
    ]
    builders = []
    for folder, module_name, fn_name in specs:
        course_dir = str(HERE / folder)
        if course_dir not in sys.path:
            sys.path.insert(0, course_dir)
        mod = __import__(module_name)
        builders.append((folder, getattr(mod, fn_name)))
    return builders


def _count_scenarios(lessons: list[dict]) -> int:
    total = 0
    for lesson in lessons:
        jr = lesson.get("JobReady") or {}
        if jr.get("Interview"):
            total += 1
        total += len(jr.get("AdditionalInterviews") or [])
    return total


def main() -> None:
    courses: list[dict] = []
    lessons: list[dict] = []
    study_assess: dict = {}
    course_stats: list[str] = []

    for course_id, builder_fn in _load_course_builders():
        course, course_lessons, course_assess = builder_fn()
        assert course["Id"] == course_id, f"Builder returned {course['Id']}, expected {course_id}"
        courses.append(course)
        lessons.extend(course_lessons)
        study_assess.update(course_assess)
        course_stats.append(
            f"{course_id}="
            f"{len(course_lessons)}ch/{sum(len(l['Sessions']) for l in course_lessons)}s/"
            f"{sum(len(l.get('PracticalLabs') or []) for l in course_lessons)}l/"
            f"{_count_scenarios(course_lessons)}iv"
        )

    total_sessions = sum(len(l["Sessions"]) for l in lessons)
    total_scenarios = _count_scenarios(lessons)
    total_placements = sum(len(c.get("PlacementQuestions") or []) for c in courses)
    total_labs = sum(len(l.get("PracticalLabs") or []) for l in lessons)
    total_assessments = sum(len(q) for v in study_assess.values() for q in v)

    expected_by_course = {
        "dev-foundations": (1, 4, 2, 1),
        "csharp-core": (27, 65, 79, 71),
        "rest-api-core": (25, 58, 55, 65),
    }
    assert [c["Id"] for c in courses] == list(expected_by_course.keys()), f"Unexpected course order: {[c['Id'] for c in courses]}"
    assert len(lessons) == sum(v[0] for v in expected_by_course.values()), f"Unexpected total lessons: {len(lessons)}"
    assert total_sessions == sum(v[1] for v in expected_by_course.values()), f"Unexpected total sessions: {total_sessions}"
    assert total_labs == sum(v[2] for v in expected_by_course.values()), f"Unexpected total labs: {total_labs}"
    assert total_scenarios == sum(v[3] for v in expected_by_course.values()), f"Unexpected total scenarios: {total_scenarios}"
    assert total_placements == 0, f"Expected 0 placement questions in Modular v4, got {total_placements}"
    assert total_assessments == 0, f"Expected 0 MCQ assessments in Modular v4, got {total_assessments}"
    assert all((l.get("JobReady") or {}).get("UsesModularFlow") for l in lessons), "All lessons must use Modular v4"

    PACK_PATH.parent.mkdir(parents=True, exist_ok=True)
    pack = {
        "Version": 5,
        "Content": {
            "Courses": courses,
            "Lessons": lessons,
        },
    }
    with gzip.open(PACK_PATH, "wb") as f:
        f.write(json.dumps(pack, ensure_ascii=False, separators=(",", ":")).encode("utf-8"))

    print(
        f"CORE PACK v5 BUILT CLEANLY: Courses={len(courses)}, Lessons={len(lessons)}, "
        f"Sessions={total_sessions}, PracticalLabs={total_labs}, "
        f"InterviewScenarios={total_scenarios} ({', '.join(course_stats)}), "
        f"Placements={total_placements}, Assessments={total_assessments}"
    )

    if "--skip-compile" not in sys.argv:
        import verify_labs_isolated
        verify_labs_isolated.verify_pack(PACK_PATH, run_runtime_tests="--compile-only" not in sys.argv)


if __name__ == "__main__":
    main()
