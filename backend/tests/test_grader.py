import pytest

from app.scoring.grader import score_to_grade


@pytest.mark.parametrize(
    ("score", "grade"),
    [
        (100, "A+"),
        (97, "A+"),
        (96, "A"),
        (93, "A"),
        (92, "A-"),
        (90, "A-"),
        (89, "B+"),
        (87, "B+"),
        (86, "B"),
        (83, "B"),
        (82, "B-"),
        (80, "B-"),
        (79, "C+"),
        (77, "C+"),
        (76, "C"),
        (73, "C"),
        (72, "C-"),
        (70, "C-"),
        (69, "D"),
        (60, "D"),
        (59, "F"),
        (0, "F"),
    ],
)
def test_score_to_grade_thresholds(score: int, grade: str) -> None:
    assert score_to_grade(score) == grade
