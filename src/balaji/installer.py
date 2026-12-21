"""Explicitly approved, verified Linux Ollama archive installation without elevation."""

from __future__ import annotations

import hashlib
import json
import platform
import re
import tarfile
import tempfile
from collections.abc import Callable
from dataclasses import dataclass
from http.client import HTTPException
from pathlib import Path
from urllib import request
from urllib.parse import urlsplit

from . import config
from .hardware import free_disk

RELEASE_URL = "https://api.github.com/repos/ollama/ollama/releases/latest"
PUBLIC_HOSTS = {
    "api.github.com",
    "github.com",
    "release-assets.githubusercontent.com",
    "objects.githubusercontent.com",
    "github-releases.githubusercontent.com",
    "registry.ollama.ai",
    "huggingface.co",
    "us.aws.cdn.hf.co",
    "cas-bridge.xethub.hf.co",
    "cdn-lfs.hf.co",
    "cdn-lfs-us-1.hf.co",
}


class InstallError(RuntimeError):
    pass


class PublicRedirect(request.HTTPRedirectHandler):
    def redirect_request(self, req, fp, code, msg, headers, newurl):
        parsed = urlsplit(newurl)
        if (
            parsed.scheme != "https"
            or parsed.hostname not in PUBLIC_HOSTS
            or parsed.username is not None
            or parsed.port not in (None, 443)
        ):
            raise InstallError("The download redirected outside the approved public hosts.")
        return super().redirect_request(req, fp, code, msg, headers, newurl)


def _open_public(url: str, headers: dict | None = None, timeout: int = 90):
    parsed = urlsplit(url)
    if (
        parsed.scheme != "https"
        or parsed.hostname not in PUBLIC_HOSTS
        or parsed.username is not None
        or parsed.port not in (None, 443)
    ):
        raise InstallError("Unapproved download origin.")
    req = request.Request(url, headers={"User-Agent": "Balaji-AI-setup", **(headers or {})})
    return request.build_opener(request.ProxyHandler({}), PublicRedirect()).open(req, timeout=timeout)


@dataclass(frozen=True)
class Release:
    version: str
    url: str
    size: int
    sha256: str


def supported() -> bool:
    return platform.system() == "Linux" and platform.machine().lower() in {"x86_64", "amd64", "aarch64", "arm64"}


def release_info() -> Release:
    if not supported():
        raise InstallError("Automatic Ollama installation is supported on Linux x86-64 and ARM64.")
    arch = "amd64" if platform.machine().lower() in {"x86_64", "amd64"} else "arm64"
    name = f"ollama-linux-{arch}.tar.zst"
    try:
        with _open_public(RELEASE_URL, timeout=8) as response:
            metadata = json.load(response)
        asset = next(item for item in metadata["assets"] if item["name"] == name)
        version = metadata["tag_name"]
        digest = asset["digest"].removeprefix("sha256:")
        url = asset["browser_download_url"]
        size = int(asset["size"])
        if (
            not re.fullmatch(r"v[0-9]+\.[0-9]+\.[0-9]+", version)
            or not re.fullmatch(r"[a-f0-9]{64}", digest)
            or not url.startswith(f"https://github.com/ollama/ollama/releases/download/{version}/")
            or size <= 0
        ):
            raise ValueError("invalid release metadata")
        return Release(version, url, size, digest)
    except (OSError, ValueError, TypeError, KeyError, StopIteration, AttributeError) as exc:
        raise InstallError(
            "Could not retrieve a checksummed stable Ollama release. Check connectivity and retry setup."
        ) from exc


def check_registry_manifest(model_name: str, expected_digest: str) -> None:
    from .model_registry import catalog

    tag = model_name.partition(":")[2]
    try:
        with _open_public(
            catalog().registry + tag, {"Accept": "application/vnd.docker.distribution.manifest.v2+json"}, timeout=10
        ) as response:
            actual = hashlib.sha256(response.read(1024 * 1024)).hexdigest()
    except (OSError, HTTPException) as exc:
        raise InstallError("The public model registry is unreachable. Retry when connected.") from exc
    if actual != expected_digest:
        raise InstallError("The upstream model manifest changed. Update the reviewed model catalog before downloading.")


def digest_file(path: Path) -> str:
    with path.open("rb") as handle:
        return hashlib.file_digest(handle, "sha256").hexdigest()


def download(release: Release, destination: Path, progress: Callable[[str], None]) -> None:
    offset = destination.stat().st_size if destination.exists() else 0
    if offset == release.size:
        if digest_file(destination) == release.sha256:
            return
        destination.unlink()
        offset = 0
    if offset > release.size:
        destination.unlink()
        offset = 0
    headers = {"Range": f"bytes={offset}-"} if offset else {}
    try:
        with _open_public(release.url, headers) as response:
            resumed = offset > 0 and response.status == 206
            if resumed and not response.headers.get("Content-Range", "").startswith(f"bytes {offset}-"):
                raise InstallError("The server returned an unexpected download range. Retry setup.")
            if not resumed:
                offset = 0
            last_percent = -1
            with destination.open("ab" if resumed else "wb") as handle:
                while block := response.read(1024 * 1024):
                    offset += len(block)
                    if offset > release.size:
                        raise InstallError("Archive exceeds the declared download size.")
                    handle.write(block)
                    percent = offset * 100 // release.size
                    if percent != last_percent:
                        progress(f"{release.version} {percent}%")
                        last_percent = percent
    except (OSError, HTTPException) as exc:
        raise InstallError(f"Download interrupted ({exc}). Re-run balaji setup to resume.") from exc
    if offset != release.size:
        raise InstallError("Archive download is incomplete. Re-run setup to resume.")
    if digest_file(destination) != release.sha256:
        destination.unlink()
        raise InstallError("Archive checksum mismatch. The download was discarded.")


def install(release: Release, progress: Callable[[str], None]) -> Path:
    if not supported():
        raise InstallError("Automatic installation is unavailable on this platform.")
    # Linux-only installer; flock releases even after an interrupted setup.
    import fcntl

    import zstandard

    root = config.DATA_DIR / "runtime"
    config.private_directory(root)
    target = root / f"ollama-{release.version}"
    binary = target / "bin" / "ollama"
    with (root / "install.lock").open("a") as lock:
        try:
            fcntl.flock(lock, fcntl.LOCK_EX | fcntl.LOCK_NB)
        except BlockingIOError as exc:
            raise InstallError("Another Balaji setup is installing Ollama.") from exc
        if binary.is_file():
            return binary
        if free_disk(root) < release.size * 4:
            raise InstallError("Insufficient disk space for the archive and extracted runtime.")
        archive = root / f"{release.sha256}.tar.zst.part"
        download(release, archive, progress)
        progress("Verified archive checksum. Extracting local runtime.")
        with tempfile.TemporaryDirectory(prefix="ollama-", dir=root) as staging:
            directory = Path(staging) / "runtime"
            directory.mkdir()
            try:
                with (
                    archive.open("rb") as source,
                    zstandard.ZstdDecompressor().stream_reader(source) as stream,
                    tarfile.open(fileobj=stream, mode="r|") as package,
                ):
                    total = 0
                    for member in package:
                        total += member.size
                        if total > release.size * 4:
                            raise InstallError("Archive expanded beyond the storage estimate.")
                        package.extract(member, directory, filter="data")
                candidate = directory / "bin" / "ollama"
                if not candidate.is_file() or not candidate.stat().st_mode & 0o100:
                    raise InstallError("The verified release did not contain an executable Ollama binary.")
                directory.rename(target)
            except (OSError, tarfile.TarError, zstandard.ZstdError) as exc:
                raise InstallError("Could not extract the verified Ollama archive.") from exc
        archive.unlink(missing_ok=True)
        return binary
