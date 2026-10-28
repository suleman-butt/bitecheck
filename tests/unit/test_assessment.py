from app.assessment import assess


def _statuses(assessment) -> dict[str, str]:
    return {result.allergen: result.status for result in assessment.results}


def test_ac_11_1_listed_allergen_is_contains() -> None:
    result = assess(["milk"], ["milk"], [], "complete")
    assert result.verdict == "contains"
    assert _statuses(result) == {"milk": "contains"}


def test_ac_11_2_trace_only_is_may_contain() -> None:
    result = assess(["nuts"], [], ["nuts"], "complete")
    assert result.verdict == "may_contain"
    assert _statuses(result) == {"nuts": "may_contain"}


def test_ac_11_3_contains_wins_over_may_contain() -> None:
    result = assess(["milk", "nuts"], ["milk"], ["nuts"], "complete")
    assert result.verdict == "contains"
    assert _statuses(result) == {"milk": "contains", "nuts": "may_contain"}


def test_ac_11_4_incomplete_data_without_findings_is_unknown() -> None:
    result = assess(["gluten"], [], [], "incomplete")
    assert result.verdict == "unknown"
    assert _statuses(result) == {"gluten": "not_listed"}


def test_ac_11_5_complete_data_without_findings_is_not_listed() -> None:
    result = assess(["gluten"], ["milk"], [], "complete")
    assert result.verdict == "not_listed"


def test_ac_11_6_known_allergen_is_reported_even_with_incomplete_data() -> None:
    result = assess(["milk"], ["milk"], [], "incomplete")
    assert result.verdict == "contains"


def test_ac_11_x_trace_wins_over_incomplete_data() -> None:
    assert assess(["nuts"], [], ["nuts"], "incomplete").verdict == "may_contain"


def test_allergen_in_both_lists_is_contains() -> None:
    assert _statuses(assess(["milk"], ["milk"], ["milk"], "complete")) == {"milk": "contains"}


def test_ac_05_2_results_follow_table_order_and_selected_keeps_request_order() -> None:
    result = assess(["milk", "nuts", "gluten"], ["milk", "nuts"], [], "complete")
    assert result.selected == ["milk", "nuts", "gluten"]
    assert [(r.allergen, r.status) for r in result.results] == [
        ("gluten", "not_listed"),
        ("milk", "contains"),
        ("nuts", "contains"),
    ]
    assert result.verdict == "contains"
