import io
import zipfile

from balaji import rag, storage
from balaji.capabilities import load, memory, scopedfs
from balaji.inference_types import Cancellation
from balaji.mcp import dispatcher, state


def test_incremental_index_sync(tmp_path):
    root = tmp_path / "docs"
    root.mkdir()
    scopedfs.approve_root(str(root))
    memory.approve_index(str(root))
    note = root / "resume.md"
    note.write_text("Rust developer")
    private = root / ".env"
    private.write_text("private key")
    assert memory.sync({}, Cancellation()).data["indexed"] == 1
    assert rag.retrieve("Rust developer")
    assert memory.sync({}, Cancellation()).data["unchanged"] == 1
    note.write_text("Python designer")
    assert memory.sync({}, Cancellation()).data["indexed"] == 1
    assert not rag.retrieve("Rust developer")
    assert rag.retrieve("Python designer")
    note.unlink()
    assert memory.sync({}, Cancellation()).data["removed"] == 1
    assert not rag.retrieve("Python designer")


def test_memory_crud_duplicate_expiry():
    load()
    caller = state.local_caller("memory-test")
    approve = lambda *_: True
    first = dispatcher.invoke("memory__create", {"fact": "Likes Python"}, caller, approval=approve)
    second = dispatcher.invoke("memory__create", {"fact": "Likes Python"}, caller, approval=approve)
    assert first.ok and second.ok and first.data == second.data
    identifier = first.data["id"]
    result = dispatcher.invoke("memory__update", {"id": identifier, "fact": "Likes SQLite"}, caller, approval=approve)
    assert result.ok and memory.recall({"query": "SQLite"}, Cancellation()).data["memories"]
    assert dispatcher.invoke("memory__delete", {"id": identifier}, caller, approval=approve).ok
    assert not storage.notes()
    storage.add_note("Expired fixture", expires_at=1)
    assert not storage.notes()
    memory.purge_expired()


def test_docx_xlsx_and_csv_ingestion():
    for filename, member, xml, query in (
        (
            "sample.docx",
            "word/document.xml",
            '<w:document xmlns:w="w"><w:p><w:r><w:t>Orchids</w:t></w:r></w:p></w:document>',
            "Orchids",
        ),
        (
            "sample.xlsx",
            "xl/worksheets/sheet1.xml",
            '<worksheet><row><c t="inlineStr"><is><t>Lavender</t></is></c></row></worksheet>',
            "Lavender",
        ),
    ):
        file = io.BytesIO()
        with zipfile.ZipFile(file, "w") as archive:
            archive.writestr(member, xml)
        rag.ingest_bytes(filename, file.getvalue())
        assert rag.retrieve(query)
    rag.ingest_bytes("sample.csv", b"name,value\nrose,5")
    assert rag.retrieve("rose")
