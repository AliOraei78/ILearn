"""Coordinator for Pass 4 surgical curriculum patches across CSJ00..CSJ24."""
import patches_pass4_p0_p2
import patches_pass4_p3_p4


def apply(course: dict, by_id: dict[str, dict], assess: dict[str, list]) -> None:
    patches_pass4_p0_p2.apply(course, by_id, assess)
    patches_pass4_p3_p4.apply(by_id, assess)
