from arm_customs_stats.parsers.inline import parse_notes
from arm_customs_stats.translations import Translator


def test_notes_keep_misspelled_december_and_audit_every_row():
    item = {
        "id": 838,
        "type_id": 12,
        "desc_hy": """
        <table>
          <tr><td>Դեկտեմեր</td><td>Հայտարարատուների կողմից էլեկտրոնային հայտարարագրման համակարգի միջոցով հարցաթերթեր չեն լրացվել։</td></tr>
          <tr><td>Հունվար</td><td>Հայտարարատուների կողմից էլեկտրոնային հայտարարագրման համակարգի միջոցով հարցաթերթեր չեն լրացվել։</td></tr>
        </table>
        """,
    }
    audit = []

    rows = parse_notes(item, 2025, Translator(), audit)

    assert [row["month"] for row in rows] == [12, 1]
    assert len(audit) == 2
    assert all(row["status"] == "OK" for row in audit)


def test_notes_audit_unrecognized_month_instead_of_silent_drop():
    item = {"id": 1, "type_id": 12, "desc_hy": "<table><tr><td>Unknown</td><td>Note</td></tr></table>"}
    audit = []

    rows = parse_notes(item, 2025, Translator(), audit)

    assert rows == []
    assert len(audit) == 1
    assert audit[0]["status"] == "FAIL"
    assert "month" in audit[0]["reason"]
