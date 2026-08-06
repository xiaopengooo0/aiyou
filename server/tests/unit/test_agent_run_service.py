from services.agent_run_service import _redact_input


def test_agent_tool_input_redacts_nested_credentials() -> None:
    value = _redact_input({
        "query": "川西",
        "headers": {"authorization": "Bearer secret"},
        "items": [{"api_key": "key", "city": "成都"}],
    })

    assert value["query"] == "川西"
    assert value["headers"]["authorization"] == "[REDACTED]"
    assert value["items"][0]["api_key"] == "[REDACTED]"
