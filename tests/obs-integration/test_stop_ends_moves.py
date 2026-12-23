"""Covers ptz_stop on a camera that is on its way to a position: PTZDevice::stop()
has to end the move even though no axis is being driven at a speed, so it can't
send only the speeds that changed.

Driven over obs-websocket against the shared ptzsim, with its moves slowed down.
"""

import time

import pytest

BACKENDS = ["visca-tcp", "visca-udp", "visca-serial", "onvif"]


@pytest.mark.parametrize("backend", BACKENDS)
def test_stop_ends_an_absolute_move(obs_world, backend, tmp_path):
    device = obs_world.device_names[backend]
    out = tmp_path / "state.json"
    obs_world.move_device(device, mode="abs", pan=-0.8, tilt=0.0)
    obs_world.wait_for_device_state(device, out, lambda r: r["state"].get("pan", 0) < -0.75, timeout=15)
    # ptzsim's own units, which are not the device's: only compared with itself
    start = obs_world.state()["pan"]
    obs_world.set_move_time(8)
    try:
        obs_world.move_device(device, mode="abs", pan=0.8, tilt=0.0)
        obs_world.wait_for_state(lambda s: s["pan"] > start + 0.1, timeout=10)

        obs_world.call_proc(device, "ptz_stop")

        time.sleep(1.0)
        halted = obs_world.state()["pan"]
        time.sleep(1.0)
        assert obs_world.state()["pan"] == pytest.approx(halted, abs=0.01)
        assert halted < -start - 0.1
    finally:
        obs_world.set_move_time(0)
