"""Descriptor-relative filesystem operations confined to explicitly approved roots."""

from __future__ import annotations

import ctypes
import errno
import os
import stat
from collections.abc import Iterator
from contextlib import contextmanager
from pathlib import Path

from balaji import config
from balaji.inference_types import Cancellation
from balaji.mcp.sdk import register_native
from balaji.mcp.types import Outcome, ToolError

DIR_FLAGS = os.O_RDONLY | os.O_DIRECTORY | os.O_NOFOLLOW | os.O_CLOEXEC
FILE_FLAGS = os.O_NOFOLLOW | os.O_CLOEXEC | os.O_NONBLOCK
MAX_BYTES = 5 * 1024 * 1024
SENSITIVE = {".ssh", ".gnupg", ".aws", ".azure", ".kube", ".config", ".local", ".git", ".env", "secrets", "credentials"}


def sensitive(path: Path) -> bool:
    return any(
        part.casefold() in SENSITIVE
        or part.casefold().startswith((".env.", "id_rsa", "id_ed25519"))
        or Path(part).suffix.casefold() in {".pem", ".key", ".p12", ".kdbx"}
        for part in path.parts
    )


def approve_root(value: str) -> str:
    root = Path(value).expanduser().resolve(strict=True)
    if not root.is_dir() or root in {Path("/"), Path.home(), Path("/home"), Path("/tmp")} or sensitive(root):
        raise ValueError("Choose a specific non-sensitive directory rather than a whole home or system root.")
    if any(
        root.is_relative_to(Path(path)) for path in ("/etc", "/proc", "/sys", "/dev", "/run", "/root", "/usr", "/var")
    ):
        raise ValueError("System directories cannot be approved.")
    settings = config.load_settings()
    if str(root) not in settings.file_roots:
        settings.file_roots.append(str(root))
        config.save_settings(settings)
    return str(root)


def scoped(value: str) -> tuple[Path, tuple[str, ...]]:
    path = Path(value).expanduser()
    if not path.is_absolute() or ".." in path.parts or sensitive(path):
        raise ToolError("filesystem_scope_denied", "denied")
    protected = ("/etc", "/proc", "/sys", "/dev", "/run", "/root", "/usr", "/var")
    roots = sorted(
        (Path(root) for root in config.load_settings().file_roots), key=lambda root: len(root.parts), reverse=True
    )
    roots = [
        root
        for root in roots
        if root.is_absolute()
        and ".." not in root.parts
        and not sensitive(root)
        and root not in {Path("/"), Path.home(), Path("/home"), Path("/tmp")}
        and not any(root.is_relative_to(Path(directory)) for directory in protected)
    ]
    for root in roots:
        if path.is_relative_to(root):
            return root, path.relative_to(root).parts
    raise ToolError("filesystem_scope_denied", "denied")


@contextmanager
def directory(path: Path) -> Iterator[int]:
    """Walk from the filesystem root using O_NOFOLLOW at every component."""
    fd = os.open("/", DIR_FLAGS)
    try:
        for part in path.parts[1:]:
            child = os.open(part, DIR_FLAGS, dir_fd=fd)
            os.close(fd)
            fd = child
        yield fd
    finally:
        os.close(fd)


@contextmanager
def parent(value: str) -> Iterator[tuple[int, str]]:
    root, parts = scoped(value)
    if not parts:
        raise ToolError("filesystem_root_protected", "denied")
    with directory(root.joinpath(*parts[:-1])) as fd:
        yield fd, parts[-1]


def read_bytes(value: str, limit: int = MAX_BYTES) -> bytes:
    with parent(value) as (fd, name):
        file_fd = os.open(name, os.O_RDONLY | FILE_FLAGS, dir_fd=fd)
        with os.fdopen(file_fd, "rb") as handle:
            info = os.fstat(handle.fileno())
            if not stat.S_ISREG(info.st_mode) or info.st_nlink != 1 or info.st_size > limit:
                raise ToolError("unsupported_or_oversized_file", "denied")
            data = handle.read(limit + 1)
            if len(data) > limit:
                raise ToolError("oversized_file", "denied")
            return data


def create_bytes(value: str, data: bytes) -> None:
    if len(data) > MAX_BYTES:
        raise ToolError("oversized_file", "denied")
    with parent(value) as (fd, name):
        file_fd = os.open(name, os.O_WRONLY | os.O_CREAT | os.O_EXCL | FILE_FLAGS, 0o600, dir_fd=fd)
        try:
            with os.fdopen(file_fd, "wb") as handle:
                handle.write(data)
                handle.flush()
                os.fsync(handle.fileno())
        except BaseException:
            os.unlink(name, dir_fd=fd)
            raise


def scan(value: str, cancel: Cancellation, *, maximum: int = 5000) -> Iterator[Path]:
    root, parts = scoped(value)
    start = root.joinpath(*parts)
    count = 0
    pending = [start]
    while pending and count < maximum:
        cancel.check()
        current = pending.pop()
        with directory(current) as fd, os.scandir(fd) as entries:
            for entry in entries:
                cancel.check()
                count += 1
                if count > maximum:
                    return
                child = current / entry.name
                if sensitive(child) or entry.is_symlink() or entry.name.startswith("."):
                    continue
                if entry.is_dir(follow_symlinks=False):
                    pending.append(child)
                elif entry.is_file(follow_symlinks=False):
                    yield child


def search(args: dict, cancel: Cancellation) -> Outcome:
    matches = []
    query = args["query"].casefold()
    roots = [args["directory"]] if args.get("directory") else config.load_settings().file_roots
    for root in roots:
        for path in scan(root, cancel):
            if args.get("extension") and path.suffix.casefold() != "." + args["extension"]:
                continue
            if (
                (args.get("all_terms") and all(term in path.name.casefold() for term in query.split()))
                or query in path.name.casefold()
                or (" " in query and query in path.name.casefold().replace("-", " ").replace("_", " "))
            ):
                matches.append(str(path))
                if len(matches) >= 30:
                    break
        if len(matches) >= 30:
            break
    return Outcome("success", "\n".join(matches) or "No matching files in approved directories.", {"paths": matches})


def read(args: dict, cancel: Cancellation) -> Outcome:
    cancel.check()
    content = read_bytes(args["path"], 32768).decode("utf-8", errors="strict")
    return Outcome("success", content, {"text": content})


def create(args: dict, cancel: Cancellation) -> Outcome:
    cancel.check()
    create_bytes(args["path"], args["content"].encode())
    return Outcome("success", f"Created {args['path']}", {"path": args["path"]})


def mkdir(args: dict, cancel: Cancellation) -> Outcome:
    cancel.check()
    with parent(args["path"]) as (fd, name):
        os.mkdir(name, mode=0o700, dir_fd=fd)
    return Outcome("success", f"Created folder {args['path']}", {"path": args["path"]})


def move(args: dict, cancel: Cancellation) -> Outcome:
    cancel.check()
    with parent(args["source"]) as (source_fd, source), parent(args["destination"]) as (target_fd, target):
        info = os.stat(source, dir_fd=source_fd, follow_symlinks=False)
        if not (stat.S_ISREG(info.st_mode) and info.st_nlink == 1 or stat.S_ISDIR(info.st_mode)):
            raise ToolError("unsupported_file_type", "denied")
        libc = ctypes.CDLL(None, use_errno=True)
        rename = getattr(libc, "renameat2", None)
        if rename is None:
            raise ToolError("atomic_rename_unavailable")
        if rename(source_fd, os.fsencode(source), target_fd, os.fsencode(target), 1) != 0:
            code = ctypes.get_errno()
            if code == errno.EXDEV:
                raise ToolError("cross_filesystem_move_unavailable")
            raise OSError(code, os.strerror(code))
        return Outcome("success", f"Moved to {args['destination']}", {"inode": info.st_ino, "device": info.st_dev})


def verify_move(args: dict, result: Outcome, cancel: Cancellation) -> bool:
    cancel.check()
    with parent(args["destination"]) as (fd, name):
        info = os.stat(name, dir_fd=fd, follow_symlinks=False)
        data = result.data or {}
        return info.st_ino == data.get("inode") and info.st_dev == data.get("device")


def verify_dir(args: dict, result: Outcome, cancel: Cancellation) -> bool:
    cancel.check()
    root, parts = scoped(args["path"])
    with directory(root.joinpath(*parts)):
        return True


def schema(properties: dict, required: list[str] | None = None) -> dict:
    return {
        "type": "object",
        "properties": properties,
        "required": required if required is not None else list(properties),
        "additionalProperties": False,
    }


PATH = {"type": "string", "minLength": 1, "maxLength": 4096}
TEXT = {"type": "string", "maxLength": 12000}


def register() -> None:
    for name, handler, fields, required, verifier, write, words in (
        (
            "find_files",
            search,
            {
                "directory": PATH,
                "all_terms": {"type": "boolean"},
                "extension": {"type": "string", "enum": ["pdf", "docx", "txt", "md"]},
                "query": {"type": "string", "minLength": 1, "maxLength": 200},
            },
            ["query"],
            None,
            False,
            ("find file", "search files", "resume"),
        ),
        (
            "read_file",
            read,
            {"path": PATH},
            None,
            lambda a, r, c: read_bytes(a["path"], 32768).decode() == (r.data or {}).get("text"),
            False,
            ("read file",),
        ),
        (
            "create_file",
            create,
            {"path": PATH, "content": TEXT},
            None,
            lambda a, r, c: read_bytes(a["path"]) == a["content"].encode(),
            True,
            ("create file", "write file"),
        ),
        ("create_folder", mkdir, {"path": PATH}, None, verify_dir, True, ("create folder", "directory")),
        (
            "move_file",
            move,
            {"source": PATH, "destination": PATH},
            None,
            verify_move,
            True,
            ("move file", "rename file"),
        ),
    ):
        register_native(
            namespace="files",
            name=name,
            description=name.replace("_", " ") + " within approved directories",
            version="1",
            input_schema=schema(fields, required),
            output_schema={"type": "object"},
            permission="filesystem.write" if write else "filesystem.read",
            handler=handler,
            verifier=verifier,
            read=not write,
            risk="MEDIUM" if write else "HIGH",
            side_effect="reversible" if write else "read",
            platforms=("linux",),
            capabilities=words,
        )
