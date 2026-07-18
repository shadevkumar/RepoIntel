from repointel_api.intelligence.context_budget import retain_complete_records


def test_context_budget_retains_complete_records_without_content_ranking() -> None:
    records = [
        {"path": "first.py", "value": "a"},
        {"path": "second.py", "value": "b"},
    ]
    first_size = len('[{"path":"first.py","value":"a"}]')

    retained, truncated = retain_complete_records(
        records,
        maximum_characters=first_size,
    )

    assert retained == [records[0]]
    assert truncated is True


def test_conversation_budget_prefers_recent_complete_messages() -> None:
    history = [
        {"role": "user", "text": "old"},
        {"role": "assistant", "text": "new"},
    ]
    newest_size = len('[{"role":"assistant","text":"new"}]')

    retained, truncated = retain_complete_records(
        history,
        maximum_characters=newest_size,
        prefer_recent=True,
    )

    assert retained == [history[1]]
    assert truncated is True
