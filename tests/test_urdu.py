from evf.text.urdu import (
    LRI,
    PDI,
    RLM,
    contains_urdu,
    estimate_speech_seconds,
    isolate_ltr_runs,
    normalize_urdu,
    rtl_subtitle_line,
    urdu_ratio,
)


def test_contains_urdu() -> None:
    assert contains_urdu("ERPNext کیا ہے؟")
    assert not contains_urdu("What is ERPNext?")


def test_urdu_ratio_ignores_spaces_and_punctuation() -> None:
    assert urdu_ratio("سلام") == 1.0
    assert urdu_ratio("abc") == 0.0
    assert 0.3 < urdu_ratio("Sales Invoice بنائیں") < 0.6


def test_normalize_replaces_arabic_lookalikes() -> None:
    arabic_yeh_kaf = "\u0643\u064a"  # Arabic kaf + Arabic yeh
    assert normalize_urdu(arabic_yeh_kaf) == "\u06a9\u06cc"
    already_urdu = "کیا ہے"
    assert normalize_urdu(already_urdu) == already_urdu


def test_isolate_wraps_english_terms_and_numbers() -> None:
    out = isolate_ltr_runs("اب Sales Invoice میں 1,500 روپے لکھیں")
    assert f"{LRI}Sales Invoice{PDI}" in out
    assert f"{LRI}1,500{PDI}" in out
    # Urdu words stay untouched and in order.
    assert out.replace(LRI, "").replace(PDI, "") == "اب Sales Invoice میں 1,500 روپے لکھیں"


def test_isolate_is_idempotent() -> None:
    once = isolate_ltr_runs("Item Code درج کریں")
    assert isolate_ltr_runs(once) == once


def test_isolate_keeps_trailing_urdu_question_mark_outside() -> None:
    out = isolate_ltr_runs("ERPNext کیا ہے؟")
    assert out.startswith(f"{LRI}ERPNext{PDI}")
    assert out.endswith("؟")


def test_subtitle_line_starts_rtl_even_when_first_word_is_english() -> None:
    line = rtl_subtitle_line("ERPNext ایک ERP ہے")
    assert line.startswith(RLM + LRI)


def test_speech_estimate() -> None:
    assert estimate_speech_seconds(" ".join(["لفظ"] * 135)) == 60.0
