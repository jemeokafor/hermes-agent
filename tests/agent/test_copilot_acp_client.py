from agent.copilot_acp_client import CopilotACPClient, _build_spawn_env, _split_model_and_thinking


def test_split_model_and_thinking_preserves_cloud_suffix_and_extracts_thinking():
    assert _split_model_and_thinking("ollama/qwen3-coder-next:cloud:xhigh") == (
        "ollama/qwen3-coder-next:cloud",
        "xhigh",
    )
    assert _split_model_and_thinking("openai-codex/gpt-5.4") == ("openai-codex/gpt-5.4", None)
    assert _split_model_and_thinking("") == (None, None)


def test_build_spawn_env_applies_wrapper_and_model_hints(monkeypatch):
    monkeypatch.setenv("HERMES_PI_ACP_PI_COMMAND", "/tmp/hermes-pi-wrapper")
    env = _build_spawn_env("ollama/qwen3-coder-next:cloud:xhigh")

    assert env["PI_ACP_PI_COMMAND"] == "/tmp/hermes-pi-wrapper"
    assert env["HERMES_PI_MODEL_ID"] == "ollama/qwen3-coder-next:cloud"
    assert env["HERMES_PI_THINKING_LEVEL"] == "xhigh"
    assert env["HERMES_PI_REQUESTED_MODEL"] == "ollama/qwen3-coder-next:cloud:xhigh"


def test_copilot_acp_client_prefers_workspace_env_for_cwd(monkeypatch, tmp_path):
    monkeypatch.delenv("TERMINAL_CWD", raising=False)
    monkeypatch.setenv("MESSAGING_CWD", str(tmp_path))
    client = CopilotACPClient(command="pi-acp", args=[])
    assert client._acp_cwd == str(tmp_path.resolve())
