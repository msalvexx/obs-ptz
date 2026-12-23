"""Covers the speed of ptz_move_abs: PTZDevice::move_abs() hands it to the
driver, a VISCA camera is sent it in its pan/tilt command and the Virtual PTZ
camera takes as long as the distance at that speed. A device says which axes
honor it with the "<axis>_abs_speed" features.
"""

import pytest

from test_virtual_ptz import move, state_of, virtual_cam, wait_for_position  # noqa: F401

VISCA_BACKENDS = ["visca-tcp", "visca-udp", "visca-serial"]


def features(world, device, tmp_path):
    return state_of(world, device, tmp_path)["features"]


@pytest.mark.parametrize("backend", VISCA_BACKENDS)
def test_visca_sends_the_speed_it_is_given(obs_world, backend, tmp_path):
    device = obs_world.device_names[backend]
    has = features(obs_world, device, tmp_path)
    assert has.get("pan_abs_speed") and has.get("tilt_abs_speed")
    assert not has.get("zoom_abs_speed")

    obs_world.call_proc(device, "ptz_move_abs", {"pan": 0.3, "tilt": 0.0, "speed": 0.5})
    half = obs_world.wait_for_state(lambda s: s["visca_abs_speeds"] not in (None, [15, 15]))["visca_abs_speeds"]
    obs_world.call_proc(device, "ptz_move_abs", {"pan": 0.2, "tilt": 0.0, "speed": 1.0})
    full = obs_world.wait_for_state(lambda s: s["visca_abs_speeds"] not in (None, half))["visca_abs_speeds"]
    assert full[0] > half[0] > 0 and full[1] > half[1] > 0
    assert half == [pytest.approx(full[0] / 2, abs=1), pytest.approx(full[1] / 2, abs=1)]

    # without one, what was always sent
    obs_world.move_device(device, mode="abs", pan=0.1, tilt=0.0)
    obs_world.wait_for_state(lambda s: s["visca_abs_speeds"] == [15, 15])


def test_virtual_takes_longer_at_a_lower_speed(obs_world, virtual_cam, tmp_path):
    has = features(obs_world, virtual_cam, tmp_path)
    assert has.get("pan_abs_speed") and has.get("tilt_abs_speed") and has.get("zoom_abs_speed")
    move(obs_world, virtual_cam, zoom=1.0)
    wait_for_position(obs_world, virtual_cam, tmp_path, zoom=1.0)

    # 0.6 pan units, at 0.5 * 0.5 / 4 a second: 14 s
    obs_world.call_proc(virtual_cam, "ptz_move_abs", {"pan": 0.6, "tilt": 0.0, "speed": 0.5})

    with pytest.raises(Exception):
        wait_for_position(obs_world, virtual_cam, tmp_path, pan=0.6, timeout=4)
    assert 0 < state_of(obs_world, virtual_cam, tmp_path)["pan"] < 0.3
    obs_world.call_proc(virtual_cam, "ptz_move_abs", {"pan": 0.6, "tilt": 0.0})
    wait_for_position(obs_world, virtual_cam, tmp_path, pan=0.6, timeout=4)
