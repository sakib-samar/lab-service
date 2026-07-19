from bloodwork.ranges import classify
from bloodwork.schemas import Status


def test_normal():
    assert classify("Glucose", 85, "mg/dL")[0] == Status.NORMAL


def test_elevated_marginal():
    status, low, high = classify("Calcium", 10.5, "mg/dL")
    assert status == Status.ELEVATED
    assert (low, high) == (8.8, 10.4)


def test_high_marked():
    assert classify("AST", 120, "U/L")[0] == Status.HIGH


def test_low():
    assert classify("HDL", 32, "mg/dL")[0] == Status.LOW


def test_critical():
    assert classify("Glucose", 45, "mg/dL")[0] == Status.CRITICAL
    assert classify("Potassium", 7.0, "mmol/L")[0] == Status.CRITICAL


def test_unknown_analyte():
    assert classify("Mystery Analyte", 5, "units")[0] == Status.UNKNOWN


def test_unknown_unit_no_speculative_conversion():
    assert classify("Sodium", 139, "furlongs")[0] == Status.UNKNOWN


def test_unit_conversion_glucose():
    status, low, high = classify("Glucose", 5.0, "mmol/L")  # ~90 mg/dL
    assert status == Status.NORMAL
    assert high == 99


def test_document_range_precedence():
    # Document prints a lab-specific tighter range; it wins over the table.
    status, low, high = classify("ALT", 61, "U/L", doc_low=0, doc_high=55)
    assert status in (Status.ELEVATED, Status.HIGH)
    assert high == 55


def test_alias_resolution():
    assert classify("BUN", 15, "mg/dL")[0] == Status.NORMAL
    assert classify("HbA1c", 5.5, "%")[0] == Status.NORMAL
