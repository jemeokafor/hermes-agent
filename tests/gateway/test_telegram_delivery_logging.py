"""Regression coverage for Telegram outbound delivery trace logging."""

import logging
from types import SimpleNamespace
from unittest.mock import AsyncMock, MagicMock

import pytest

from gateway.config import PlatformConfig
from gateway.platforms.telegram import TelegramAdapter


def _message(message_id: int | str) -> SimpleNamespace:
    return SimpleNamespace(message_id=message_id)


@pytest.mark.asyncio
async def test_send_logs_single_chunk_message_id(caplog):
    adapter = TelegramAdapter(PlatformConfig(enabled=True, token="fake-token"))
    bot = MagicMock()
    bot.send_message = AsyncMock(return_value=_message(901))
    adapter._bot = bot

    with caplog.at_level(logging.INFO):
        result = await adapter.send("123", "plain outbound reply")

    assert result.success is True
    assert result.raw_response["chunk_count"] == 1
    records = [
        record.message
        for record in caplog.records
        if "telegram_outbound_delivery" in record.message and "op=send phase=chunk" in record.message
    ]
    assert len(records) == 1
    assert "chunk=1/1" in records[0]
    assert "message_id=901" in records[0]
    assert "parse_mode=MarkdownV2" in records[0]


@pytest.mark.asyncio
async def test_send_logs_split_chunk_ids(caplog):
    adapter = TelegramAdapter(PlatformConfig(enabled=True, token="fake-token"))
    object.__setattr__(adapter, "MAX_MESSAGE_LENGTH", 80)
    bot = MagicMock()
    next_id = {"value": 1000}

    async def _fake_send(**_kwargs):
        next_id["value"] += 1
        return _message(next_id["value"])

    bot.send_message = AsyncMock(side_effect=_fake_send)
    adapter._bot = bot

    content = ("**bold** chunk content " * 12).strip()
    with caplog.at_level(logging.INFO):
        result = await adapter.send("123", content)

    assert result.success is True
    assert result.raw_response["chunk_count"] > 1
    records = [
        record.message
        for record in caplog.records
        if "telegram_outbound_delivery" in record.message and "op=send phase=chunk" in record.message
    ]
    assert len(records) == result.raw_response["chunk_count"]
    assert "chunk=1/" in records[0]
    assert "message_id=1001" in records[0]
    assert f"chunk={result.raw_response['chunk_count']}/{result.raw_response['chunk_count']}" in records[-1]
    assert f"message_id={result.raw_response['message_ids'][-1]}" in records[-1]


@pytest.mark.asyncio
async def test_edit_overflow_logs_edit_and_continuation_ids(caplog):
    adapter = TelegramAdapter(PlatformConfig(enabled=True, token="fake-token"))
    bot = MagicMock()
    bot.edit_message_text = AsyncMock(return_value=True)
    next_id = {"value": 201}

    async def _fake_send(**_kwargs):
        next_id["value"] += 1
        return _message(next_id["value"])

    bot.send_message = AsyncMock(side_effect=_fake_send)
    adapter._bot = bot
    object.__setattr__(adapter, "MAX_MESSAGE_LENGTH", 160)

    with caplog.at_level(logging.INFO):
        result = await adapter._edit_overflow_split(
            "12345", "201", "word " * 120, finalize=False, metadata={"thread_id": "77"}
        )

    assert result.success is True
    records = [
        record.message
        for record in caplog.records
        if "telegram_outbound_delivery" in record.message and "op=edit_overflow" in record.message
    ]
    assert records
    assert "phase=edit" in records[0]
    assert "chunk=1/" in records[0]
    assert "message_id=201" in records[0]

    continuation_records = [message for message in records if "phase=continuation" in message]
    assert len(continuation_records) == len(result.continuation_message_ids)
    assert f"message_id={result.continuation_message_ids[0]}" in continuation_records[0]
    assert "requested_thread_id=77" in continuation_records[0]
