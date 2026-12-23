from schema_gen import ReleaseNote

def test_valid_schema():
    note = ReleaseNote(
        title="Release 1.0",
        audience="developer",
        summary="This release improves workspace project management and makes status details easier to review.",
        changes=["Added project filters", "Improved status visibility"],
        breaking=False,
        citations=["DOC-01"],
    )
    assert note.audience == "developer"
