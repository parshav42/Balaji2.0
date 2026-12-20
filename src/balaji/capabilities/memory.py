"""User-controlled structured memories and incremental approved document indexing."""
from __future__ import annotations

import hashlib
import json
import time

from balaji import config, rag, storage
from balaji.inference_types import Cancellation
from balaji.mcp.sdk import register_native
from balaji.mcp.types import Outcome, ToolError
from balaji.tools import SECRET_RE

from . import scopedfs
from .formats import FORMATS


def safe_fact(text: str) -> str:
    text = text.strip()
    if not text or SECRET_RE.search(text):
        raise ToolError("sensitive_or_empty_memory", "denied")
    return text


def create(args: dict, cancel: Cancellation) -> Outcome:
    cancel.check()
    fact = safe_fact(args["fact"])
    expires = time.time() + args.get("days", config.load_settings().memory_retention_days) * 86400
    identifier = storage.add_note(fact, expires)
    return Outcome("success", f"Saved memory #{identifier}.", {"id": identifier})


def update(args: dict, cancel: Cancellation) -> Outcome:
    fact = safe_fact(args["fact"])
    cancel.check()
    with storage.connection() as db:
        changed = db.execute("UPDATE notes SET fact=?, normalized=?, updated_at=? WHERE id=? AND (expires_at IS NULL OR expires_at>?)",
                             (fact, " ".join(fact.casefold().split()), storage.now(), args["id"], time.time())).rowcount
    return Outcome("success" if changed else "failure", "Memory updated." if changed else "Memory unavailable.", {"id": args["id"]})


def delete(args: dict, cancel: Cancellation) -> Outcome:
    cancel.check()
    with storage.connection() as db:
        changed = db.execute("DELETE FROM notes WHERE id=?", (args["id"],)).rowcount
    return Outcome("success" if changed else "failure", "Memory deleted." if changed else "Memory unavailable.")


def recall(args: dict, cancel: Cancellation) -> Outcome:
    cancel.check()
    terms = set(rag.WORD_RE.findall(args["query"].casefold()))
    notes = storage.notes(limit=500)
    scored = [(len(terms & set(rag.WORD_RE.findall(row["fact"].casefold()))), row) for row in notes]
    matches = [row for score, row in sorted(scored, key=lambda item: (item[0], item[1]["id"]), reverse=True) if score > 0][:8]
    with storage.connection() as db:
        episodes = [dict(row) for row in db.execute("SELECT id,summary,session_id FROM episodes WHERE expires_at>? ORDER BY id DESC LIMIT 100", (time.time(),))]
    relevant = [row for row in episodes if terms & set(rag.WORD_RE.findall(row["summary"].casefold()))][:3]
    answer = "\n".join([*(f"#{row['id']}: {row['fact']}" for row in matches), *(f"Episode #{row['id']}: {row['summary']}" for row in relevant)])
    return Outcome("success", answer or "No relevant memories.", {"memories": matches, "episodes": relevant})


def export(args: dict, cancel: Cancellation) -> Outcome:
    cancel.check()
    purge_expired()
    with storage.connection() as db:
        records = [dict(row) for row in db.execute("SELECT id,fact,created_at,updated_at,expires_at FROM notes ORDER BY id LIMIT 5000")]
        episodes = [dict(row) for row in db.execute("SELECT * FROM episodes ORDER BY id DESC LIMIT 1000")]
    data = json.dumps({"memories": records, "episodes": episodes}, ensure_ascii=False, indent=2).encode()
    scopedfs.create_bytes(args["path"], data)
    return Outcome("success", f"Export saved to {args['path']}.", {"sha256": hashlib.sha256(data).hexdigest()})


def episode(args: dict, cancel: Cancellation) -> Outcome:
    cancel.check()
    summary = safe_fact(args["summary"])
    with storage.connection() as db:
        row = db.execute("INSERT INTO episodes(session_id,summary,created_at,expires_at) VALUES(?,?,?,?)",
                         (args["session"], summary, storage.now(), time.time()+config.load_settings().memory_retention_days*86400))
        identifier = row.lastrowid
    return Outcome("success", f"Saved episode #{identifier}.", {"id": identifier})


def purge_expired() -> None:
    with storage.connection() as db:
        db.execute("DELETE FROM notes WHERE expires_at<=?", (time.time(),))
        db.execute("DELETE FROM episodes WHERE expires_at<=?", (time.time(),))


def approve_index(value: str) -> str:
    root, parts = scopedfs.scoped(value)
    directory = root.joinpath(*parts)
    with scopedfs.directory(directory):
        pass
    settings = config.load_settings()
    if str(directory) not in settings.index_roots:
        settings.index_roots.append(str(directory))
        config.save_settings(settings)
    return str(directory)


def sync(args: dict, cancel: Cancellation) -> Outcome:
    settings = config.load_settings()
    roots = [args["root"]] if args.get("root") else settings.index_roots
    if any(root not in settings.index_roots for root in roots):
        return Outcome("denied", "Approve the exact directory for document indexing first.")
    added = unchanged = removed = skipped = 0
    for root in roots:
        for path in scopedfs.scan(root, cancel):
            if path.suffix.lower() not in FORMATS:
                continue
            if added + unchanged + skipped >= 500:
                break
            try:
                data = scopedfs.read_bytes(str(path))
                digest = hashlib.sha256(data).hexdigest()
                with storage.connection() as db:
                    prior = db.execute("SELECT digest FROM indexed_files WHERE path=?", (str(path),)).fetchone()
                if prior and prior["digest"] == digest:
                    unchanged += 1
                    continue
                chunks = rag.extract_chunks(path.name, data, cancel)
                if any(SECRET_RE.search(chunk[2]) for chunk in chunks):
                    raise ValueError("Sensitive document excluded")
            except (OSError, ValueError, ToolError):
                with storage.connection() as db:
                    db.execute("DELETE FROM documents WHERE id IN (SELECT document_id FROM indexed_files WHERE path=?)", (str(path),))
                skipped += 1
                continue
            cancel.check()
            with storage.connection() as db:
                db.execute("BEGIN IMMEDIATE")
                db.execute("DELETE FROM documents WHERE id IN (SELECT document_id FROM indexed_files WHERE path=?)", (str(path),))
                cur = db.execute("INSERT INTO documents(name,created_at) VALUES(?,?)", (path.name, storage.now()))
                db.executemany("INSERT INTO chunks(document_id,page,chunk_no,content,embedding) VALUES(?,?,?,?,?)",
                               [(cur.lastrowid, page, number, content, json.dumps(vector) if vector else None) for page, number, content, vector in chunks])
                db.execute("INSERT INTO indexed_files VALUES(?,?,?,?)", (str(path), root, digest, cur.lastrowid))
            added += 1
        with storage.connection() as db:
            known = [row["path"] for row in db.execute("SELECT path FROM indexed_files WHERE root=?", (root,))]
        for path_value in known:
            cancel.check()
            try:
                with scopedfs.parent(path_value) as (fd, name):
                    import os
                    import stat

                    info = os.stat(name, dir_fd=fd, follow_symlinks=False)
                    if not stat.S_ISREG(info.st_mode):
                        raise FileNotFoundError(path_value)
            except (FileNotFoundError, NotADirectoryError, ToolError):
                with storage.connection() as db:
                    db.execute("DELETE FROM documents WHERE id IN (SELECT document_id FROM indexed_files WHERE path=?)", (path_value,))
                removed += 1
    stats = {"indexed": added, "unchanged": unchanged, "removed": removed, "skipped": skipped}
    return Outcome("success", f"Indexed {added}, unchanged {unchanged}, removed {removed}, skipped {skipped}.", stats)


def remove_index(root: str) -> None:
    settings = config.load_settings()
    settings.index_roots = [value for value in settings.index_roots if value != root]
    config.save_settings(settings)
    with storage.connection() as db:
        db.execute("DELETE FROM documents WHERE id IN (SELECT document_id FROM indexed_files WHERE root=?)", (root,))


def register() -> None:
    from typing import Any

    number = {"type": "integer", "minimum": 1, "maximum": 2147483647}
    fact = {"type": "string", "minLength": 1, "maxLength": 500}
    path = scopedfs.PATH
    entries: list[tuple[Any, ...]] = [
        ("memory", "create", create, {"fact": fact, "days": {"type": "integer", "minimum": 1, "maximum": 3650}}, ["fact"], "memory.write", True, lambda a,r,c: any(row["id"] == (r.data or {}).get("id") for row in storage.notes(limit=500)), ("save memory",)),
        ("memory", "update", update, {"id": number, "fact": fact}, None, "memory.write", True, lambda a,r,c: any(row["id"] == a["id"] and row["fact"] == a["fact"].strip() for row in storage.notes(limit=500)), ("update memory",)),
        ("memory", "delete", delete, {"id": number}, None, "memory.write", True, lambda a,r,c: all(row["id"] != a["id"] for row in storage.notes(limit=5000)), ("delete memory", "forget memory")),
        ("memory", "recall", recall, {"query": scopedfs.TEXT}, None, "memory.read", False, None, ("recall", "relevant memory")),
        ("memory", "export", export, {"path": path}, None, "memory.read", True, lambda a,r,c: hashlib.sha256(scopedfs.read_bytes(a["path"])).hexdigest() == (r.data or {}).get("sha256"), ("export memory",)),
        ("memory", "episode", episode, {"session": {"type": "string", "maxLength": 64}, "summary": fact}, None, "memory.write", True, None, ("save episode",)),
        ("documents", "sync_index", sync, {"root": path}, [], "documents.write", True, None, ("index documents", "refresh index")),
    ]
    for namespace, name, handler, fields, required, scope, write, verify, words in entries:
        register_native(namespace=namespace, name=name, description=name.replace("_", " "), version="1", input_schema=scopedfs.schema(fields, required),
                        output_schema={"type": "object"}, permission=scope, handler=handler, verifier=verify, read=not write,
                        risk="HIGH" if name in {"delete", "export"} else "MEDIUM" if write else "LOW",
                        side_effect="irreversible" if name == "delete" else "reversible" if write else "read",
                        permissions=("filesystem.write",) if name == "export" else ("filesystem.read",) if name == "sync_index" else (),
                        capabilities=words, timeout=120 if name == "sync_index" else 12)
