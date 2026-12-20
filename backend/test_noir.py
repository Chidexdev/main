import json

import pytest

from noir import (
    NoirRunnerError,
    NoirRunnerResult,
    NoirRunnerTimeout,
    convert_video_hash_to_field_halves,
    run_noir_generator,
    split_hash_into_field_halves_binary,
)


def test_split_hash_into_field_halves_binary_splits_evenly():
    left, right = split_hash_into_field_halves_binary("0x0001000200030004")
    assert (left, right) == ("429496730", "429496740")


def test_convert_video_hash_to_field_halves_handles_short_hash():
    left, right = convert_video_hash_to_field_halves("ff01")
    assert (left, right) == ("255", "1")


@pytest.mark_parametrize(
    "hash_hex",
    ["", "abc", "0x", "zzzz"],
)
def test_split_hash_rejects_invalid_input(hash_hex):
    with pytest.raises(ValueError):
        split_hash_into_field_halves_binary(hash_hex)


def test_run_noir_generator_returns_parsed_json():
    calls = []

    def fake_runner(command, timeout):
        calls.append((command, timeout))
        return NoirRunnerResult(returncode=0, stdout=json.dumps({"fields": ["1", "2"]}))

    result = run_noir_generator(
        ["noir-generator", "--input", "fixture"],
        runner=fake_runner,
        timeout=12.5,
    )

    assert result == {"fields": ["1", "2"]}
    assert calls == [(["noir-generator", "--input", "fixture"], 12.5)]


def test_run_noir_generator_raises_on_non_zero_exit():
    def fake_runner(command, timeout):
        return NoirRunnerResult(returncode=2, stdout="", stderr="boom")

    with pytest.raises(NoirRunnerError, match="exited with code 2: boom"):
        run_noir_generator(["generator"], runner=fake_runner)


@pytest.mark_parametrize("stdout", ["", "  \n"])
def test_run_noir_generator_raises_on_missing_json(stdout):
    def fake_runner(command, timeout):
        return NoirRunnerResult(returncode=0, stdout=stdout)

    with pytest.raises(NoirRunnerError, match="no JSON output"):
        run_noir_generator(["generator"], runner=fake_runner)


def test_run_noir_generator_raises_on_invalid_json():
    def fake_runner(command, timeout):
        return NoirRunnerResult(returncode=0, stdout="not json")

    with pytest.raises(NoirRunnerError, match="invalid JSON"):
        run_noir_generator(["generator"], runner=fake_runner)


def test_run_noir_generator_propagates_timeout():
    def fake_runner(command, timeout):
        raise NoirRunnerTimeout("timed out")

    with pytest.raises(NoirRunnerTimeout, match="timed out"):
        run_noir_generator(["generator"], runner=fake_runner, timeout=0.01)


def test_run_noir_generator_converts_subprocess_timeout_exception():
    def fake_runner(command, timeout):
        raise subprocess.TimeoutExpired("expired")

    with pytest.raises(NoirRunnerTimeout, match="expired"):
        run_noir_generator(["generator"], runner=fake_runner)
