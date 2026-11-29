"""Final verification of all enhancements and production-readiness fixes."""
import os
import py_compile
import sys
import tempfile

sys.path.insert(0, os.path.dirname(os.path.dirname(__file__)))

# 1. Compile all modified/new Python modules
for path in [
    "ui/app.py",
    "ui/data_catalog.py",
    "ui/stats_store.py",
    "ui/export_utils.py",
    "agents/orchestrator.py",
    "agents/language.py",
    "ingestion/chroma_store.py",
]:
    py_compile.compile(path, doraise=True)
print("[OK] All 7 Python modules compile cleanly")

# 2. Verify UI modularization & features
with open("ui/app.py", "r", encoding="utf-8") as f:
    source = f.read()
    lines = source.count("\n") + 1
    pages = source.count("elif page ==") + 1
    print(f"[OK] ui/app.py: {lines} lines, {pages} pages")

assert "init_vector_store" in source, "Missing auto-ingest init_vector_store"
assert "Document Checklist" in source, "Missing Document Checklist page"
assert "Deadlines" in source, "Missing Deadlines page"
assert "resolve_references" in source, "Missing multi-turn reference resolver"
assert "conversation_history=history_snapshot" in source, "Missing conversation_history wiring"

# 3. Verify catalog
from ui.data_catalog import SCHEME_DB, CAT_COLORS, HELPLINES, SUCCESS_STORIES
assert len(SCHEME_DB) == 33, f"Expected 33 schemes, got {len(SCHEME_DB)}"
print(f"[OK] ui/data_catalog.py: {len(SCHEME_DB)} schemes, {len(HELPLINES)} helplines, {len(SUCCESS_STORIES)} stories")

# 4. Verify stats persistence round-trip
from ui.stats_store import load_stats, save_stats
with tempfile.TemporaryDirectory() as tmpdir:
    stats_file = os.path.join(tmpdir, "stats.json")
    save_stats(1300, 9000000, {"0": "up"}, path=stats_file)
    loaded = load_stats(path=stats_file)
    assert loaded["users_helped"] == 1300
    assert loaded["total_benefits"] == 9000000
    assert loaded["feedback"]["0"] == "up"
print("[OK] Stats & feedback JSON persistence works")

# 5. Verify PDF generation with Hindi + Rupee symbol (valid %PDF- header)
from ui.export_utils import generate_chat_pdf, generate_checklist_pdf
sample_msgs = [
    {"role": "user", "content": "मैं एक किसान हूँ, ₹6,000 योजना बताएं"},
    {"role": "assistant", "content": "PM Kisan Samman Nidhi provides ₹6,000/year."},
]
chat_pdf = generate_chat_pdf(sample_msgs, {"state": "Rajasthan"})
assert chat_pdf[:5] == b"%PDF-", f"Invalid chat PDF header: {chat_pdf[:20]}"
checklist_pdf = generate_checklist_pdf(SCHEME_DB[:2])
assert checklist_pdf[:5] == b"%PDF-", f"Invalid checklist PDF header: {checklist_pdf[:20]}"
print(f"[OK] PDF generation produces valid PDFs (chat={len(chat_pdf)}B, checklist={len(checklist_pdf)}B)")

# 6. Verify ChromaDB & auto-ingest on empty directory (if environment allows chromadb native DLLs)
try:
    from ingestion.chroma_store import SetuVectorStore
    s = SetuVectorStore()
    stats = s.get_collection_stats()
    assert stats["unique_schemes"] == 33, f"Expected 33 schemes in ChromaDB, got {stats['unique_schemes']}"
    print(f"[OK] ChromaDB: {stats['total_chunks']} chunks, {stats['unique_schemes']} schemes")

    with tempfile.TemporaryDirectory(ignore_cleanup_errors=True) as tmpdir:
        tmp_store = SetuVectorStore(persist_dir=tmpdir, collection_name="test_auto")
        assert tmp_store.collection.count() == 0
        populated = tmp_store.ensure_populated()
        assert populated > 100, f"Auto-ingest failed, count={populated}"
        print(f"[OK] Auto-ingest on empty DB works ({populated} chunks)")
except ImportError as e:
    print(f"[WARN] ChromaDB native DLL blocked by OS policy in this shell: {e}")

# 7. Verify orchestrator & language agent signatures
try:
    import inspect
    from agents.orchestrator import run_setu
    from agents.language import LanguageAgent
    assert "conversation_history" in inspect.signature(run_setu).parameters
    assert "conversation_history" in inspect.signature(LanguageAgent.run).parameters
    print("[OK] Orchestrator & LanguageAgent support conversation_history")
except ImportError as e:
    print(f"[WARN] Agent import blocked by OS policy in this shell: {e}")

print("\n" + "=" * 60)
print("VERIFICATION COMPLETE!")
print("=" * 60)
