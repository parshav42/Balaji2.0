import hashlib
import io
import tarfile

import pytest

from balaji import installer


class Response(io.BytesIO):
    def __init__(self, data, status=200, headers=None):
        super().__init__(data)
        self.status = status
        self.headers = headers or {}


def asset(data):
    return installer.Release(
        "v1.2.3",
        "https://github.com/ollama/ollama/releases/download/v1.2.3/archive",
        len(data),
        hashlib.sha256(data).hexdigest(),
    )


def test_range_resume(monkeypatch, tmp_path):
    data = b"abcdefgh"
    destination = tmp_path / "archive.part"
    destination.write_bytes(data[:3])

    def open_public(url, headers):
        assert headers == {"Range": "bytes=3-"}
        return Response(data[3:], 206, {"Content-Range": "bytes 3-7/8"})

    monkeypatch.setattr(installer, "_open_public", open_public)
    installer.download(asset(data), destination, lambda _: None)
    assert destination.read_bytes() == data


def test_server_ignores_range_restarts(monkeypatch, tmp_path):
    data = b"abcdefgh"
    destination = tmp_path / "archive.part"
    destination.write_bytes(data[:2])
    monkeypatch.setattr(installer, "_open_public", lambda *_: Response(data))
    installer.download(asset(data), destination, lambda _: None)
    assert destination.read_bytes() == data


def test_partial_and_checksum_recovery(monkeypatch, tmp_path):
    data = b"abcdefgh"
    destination = tmp_path / "archive.part"
    monkeypatch.setattr(installer, "_open_public", lambda *_: Response(data[:3]))
    with pytest.raises(installer.InstallError, match="incomplete"):
        installer.download(asset(data), destination, lambda _: None)
    assert destination.read_bytes() == data[:3]
    monkeypatch.setattr(installer, "_open_public", lambda *_: Response(b"x" * len(data)))
    with pytest.raises(installer.InstallError, match="checksum"):
        installer.download(asset(data), destination, lambda _: None)
    assert not destination.exists()


@pytest.mark.skipif(not installer.supported(), reason="Linux installer")
def test_verified_archive_install_and_path_escape(monkeypatch, tmp_path):
    import zstandard

    def archive(name, content):
        body = io.BytesIO()
        with tarfile.open(fileobj=body, mode="w") as package:
            member = tarfile.TarInfo(name)
            member.mode = 0o755
            member.size = len(content)
            package.addfile(member, io.BytesIO(content))
        return zstandard.ZstdCompressor().compress(body.getvalue())

    good = archive("bin/ollama", b"#!/bin/sh\nexit 0\n")
    monkeypatch.setattr(installer, "_open_public", lambda *_: Response(good))
    binary = installer.install(asset(good), lambda _: None)
    assert binary.read_bytes().startswith(b"#!/bin/sh")
    assert binary.is_file()

    bad = archive("../escape", b"bad")
    release = asset(bad)
    release = installer.Release("v1.2.4", release.url, release.size, release.sha256)
    monkeypatch.setattr(installer, "_open_public", lambda *_: Response(bad))
    with pytest.raises(installer.InstallError, match="extract"):
        installer.install(release, lambda _: None)
    assert not list(tmp_path.rglob("escape"))


def test_model_pull_requires_actual_verified_result(monkeypatch):
    from balaji import runtime
    from balaji.model_registry import catalog

    spec = catalog().models[0]
    lines = b'{"status":"pulling","total":10,"completed":5}\n{"status":"success"}\n'
    monkeypatch.setattr(runtime, "_request", lambda *_args, **_kwargs: Response(lines))
    monkeypatch.setattr(
        runtime,
        "installed_models",
        lambda: [runtime.InstalledModel(spec.name, spec.download_bytes, spec.manifest_sha256)],
    )
    progress = []
    runtime.pull_model(spec, progress.append)
    assert progress == ["pulling (50%)", "success"]
    monkeypatch.setattr(runtime, "installed_models", list)
    with pytest.raises(runtime.RuntimeErrorLocal, match="manifest"):
        runtime.pull_model(spec, progress.append)


def test_managed_runtime_reaps_its_process(monkeypatch):
    from balaji import config, runtime

    class Process:
        terminated = False

        def poll(self):
            return 0 if self.terminated else None

        def terminate(self):
            self.terminated = True

        def wait(self, timeout=None):
            return 0

    process = Process()
    checks = iter([False, True])
    monkeypatch.setattr(runtime, "is_running", lambda: next(checks))
    monkeypatch.setattr(runtime, "binary_path", lambda _: "/local/ollama")

    def launch(command, **kwargs):
        assert command == ["/local/ollama", "serve"]
        assert kwargs["env"]["OLLAMA_NO_CLOUD"] == "1"
        assert kwargs["env"]["OLLAMA_NUM_PARALLEL"] == "1"
        return process

    monkeypatch.setattr(runtime.subprocess, "Popen", launch)
    with runtime.ollama_session(config.Settings(auto_start_ollama=True)) as ready:
        assert ready
        assert not process.terminated
    assert process.terminated
