from pathlib import Path


def test_build_web_ui_installs_dev_dependencies(monkeypatch, tmp_path):
    from hermes_cli.main import _build_web_ui

    (tmp_path / "package.json").write_text('{"name":"web"}', encoding="utf-8")

    calls = []

    class Result:
        def __init__(self, returncode=0):
            self.returncode = returncode

    def fake_run(cmd, cwd=None, capture_output=None, env=None):
        calls.append({"cmd": cmd, "cwd": cwd, "capture_output": capture_output, "env": env})
        return Result(0)

    monkeypatch.setattr("shutil.which", lambda name: "/usr/bin/npm" if name == "npm" else None)
    monkeypatch.setattr("subprocess.run", fake_run)

    assert _build_web_ui(tmp_path, fatal=True) is True
    assert calls[0]["cmd"] == ["/usr/bin/npm", "install", "--include=dev", "--silent"]
    assert calls[0]["env"]["NPM_CONFIG_PRODUCTION"] == "false"
    assert calls[0]["env"]["NODE_ENV"] == "development"
