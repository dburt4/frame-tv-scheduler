import asyncio
from unittest.mock import AsyncMock, MagicMock
import pytest
from run import _rotate_with_fallback

SUNDAY_RULE = {"name": "sunday-art", "source": "sunday", "interval_minutes": 60}
DEFAULT_RULE = {"name": "default", "source": "my_photos", "interval_minutes": 60}


@pytest.mark.parametrize("loaded_sources, rotate_results, expected_ok, expect_recorded", [
    # sunday source loaded but empty, default succeeds
    (["sunday", "my_photos"], [False, True], True, True),
    # sunday source failed to initialize, default succeeds
    (["my_photos"], [True], True, True),
    # both fail: leave the active rule unrecorded so the next run retries
    (["sunday", "my_photos"], [False, False], False, False),
])
def test_fallback_records_change_on_active_rule(loaded_sources, rotate_results, expected_ok, expect_recorded):
    uploader_mod = MagicMock()
    uploader_mod.rotate_art = AsyncMock(side_effect=rotate_results)
    sources = {name: MagicMock() for name in loaded_sources}
    state = {"schedules": {}, "uploads": {}}

    ok = asyncio.run(_rotate_with_fallback(SUNDAY_RULE, DEFAULT_RULE, sources, {}, AsyncMock(), state, uploader_mod))

    assert ok is expected_ok
    sunday_state = state["schedules"].get("sunday-art", {})
    if expect_recorded:
        assert sunday_state["active_rule_name"] == "sunday-art"
        assert sunday_state["last_change_at"] is not None
    else:
        assert sunday_state.get("last_change_at") is None
