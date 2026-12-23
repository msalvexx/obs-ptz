"""Covers ptz_moved, which a device signals for each call that moves or stops
its camera, with the name the caller gave, so that a controller can tell other
people's moves from its own.
"""

import pytest

from test_websocket_events import forget_events, ptz_events
from test_websocket_api import VENDOR, device

ALL_AXES = {"pan", "tilt", "zoom", "focus"}


@pytest.fixture
def camera(obs_world):
    uuid = device(obs_world, "visca-tcp")
    obs_world.ws.vendor(VENDOR, "ptz_stop", {"device": uuid})
    forget_events(obs_world)
    yield uuid
    obs_world.ws.vendor(VENDOR, "ptz_stop", {"device": uuid})


def announced(obs_world, camera, proc, **args):
    """What ptz_moved said of one call, as [(caller, axes), ...]"""
    forget_events(obs_world)
    obs_world.ws.vendor(VENDOR, proc, {"device": camera, **args})
    return [(e["eventData"]["caller"], set(e["eventData"]["axes"]))
            for e in ptz_events(obs_world, settle=0.5)
            if e["eventType"] == "ptz_moved" and e["eventData"]["device"] == camera]


@pytest.mark.parametrize("proc,args,axes", [
    ("ptz_move", {"pan": 0.2}, {"pan"}),
    ("ptz_move", {"focus": 0.2}, {"focus"}),
    ("ptz_move_abs", {"pan": 0.1, "tilt": 0.0}, {"pan", "tilt"}),
    ("ptz_move_abs", {"zoom": 0.1}, {"zoom"}),
    ("ptz_move_rel", {"pan": 0.05}, {"pan"}),
    ("ptz_home_recall", {}, {"pan", "tilt", "zoom"}),
    ("ptz_stop", {}, ALL_AXES),
])
def test_a_move_is_announced_with_its_caller(obs_world, camera, proc, args, axes):
    assert announced(obs_world, camera, proc, caller="me", **args) == [("me", axes)]


def test_a_move_with_no_name_is_announced_with_an_empty_one(obs_world, camera):
    assert announced(obs_world, camera, "ptz_move", pan=0.2) == [("", {"pan"})]


def test_an_idle_speed_of_nothing_is_not_announced(obs_world, camera):
    assert announced(obs_world, camera, "ptz_move", pan=0.0, tilt=0.0, zoom=0.0) == []


def test_a_speed_of_nothing_that_stops_an_axis_is_announced(obs_world, camera):
    obs_world.ws.vendor(VENDOR, "ptz_move", {"device": camera, "pan": 0.2})
    assert announced(obs_world, camera, "ptz_move", pan=0.0, tilt=0.0) == [("", {"pan"})]


def test_a_preset_recall_is_announced(obs_world, camera):
    obs_world.record_preset_signals(obs_world.device_names["visca-tcp"])
    preset = obs_world.create_preset(obs_world.device_names["visca-tcp"], "there", store="camera")
    try:
        assert announced(obs_world, camera, "ptz_preset_recall", id=preset, caller="me") == [
            ("me", {"pan", "tilt", "zoom"})]
        assert announced(obs_world, camera, "ptz_preset_recall", id="camera:999") == []
    finally:
        obs_world.ws.vendor(VENDOR, "ptz_preset_delete", {"device": camera, "id": preset})


@pytest.mark.parametrize("proc,args", [
    ("ptz_preset_save", {"id": "camera:999"}),
    ("ptz_request_state", {"state": {"focus_af_enabled": True}}),
])
def test_what_moves_nothing_is_not_announced(obs_world, camera, proc, args):
    assert announced(obs_world, camera, proc, **args) == []
