"""
ble_compat.py -- macOS CoreBluetooth compatibility helpers for pyDroidDepot / bleak.

Import this ONLY inside BLE worker processes (kyber_core BLE child,
claim_worker, claim_connect_worker, activation_worker), never at top level in
the Mainframe server or Whisper/audio process.

What this handles:
1. pyDroidDepot's DroidConnection.connect() sends the initial handshake bytes
   (22 20 01) to hardcoded GATT handle 0x000d. On macOS CoreBluetooth, if handle
   0x000d is not found on a peripheral, bleak raises
   BleakCharacteristicNotFoundError / BleakError. This patch intercepts that
   exact handshake write and falls back to the command characteristic UUID
   (09b600b1-3e42-41fc-b474-e9c0c8f0c801).
2. Human-readable macOS Bluetooth permission / power-state error formatting.
"""

import sys

_HANDSHAKE_HANDLE = 0x000D
_PATCHED_ATTR = "_kyber_macos_patched"


def _is_not_found_error(exc: Exception) -> bool:
    name = type(exc).__name__.lower()
    msg = str(exc).lower()
    return "notfound" in name or "not found" in msg or "characteristic" in msg


def patch_droid_connection_for_macos() -> None:
    """Idempotently patch BleakClient.write_gatt_char on macOS so
    pyDroidDepot's handshake write to handle 0x000d falls back to
    DroidBluetoothCharacteristics.DroidCommandCharacteristic if unavailable."""
    if sys.platform != "darwin":
        return

    from bleak import BleakClient
    from droiddepot.protocol import DroidBluetoothCharacteristics

    if getattr(BleakClient, _PATCHED_ATTR, False):
        return

    orig_write = BleakClient.write_gatt_char

    async def _macos_write_gatt_char(self, char_specifier, data, response=None):
        kwargs = {} if response is None else {"response": response}
        try:
            return await orig_write(self, char_specifier, data, **kwargs)
        except Exception as exc:
            if char_specifier == _HANDSHAKE_HANDLE and _is_not_found_error(exc):
                fallback_uuid = DroidBluetoothCharacteristics.DroidCommandCharacteristic
                print(
                    f"[BLE] CoreBluetooth handle 0x{_HANDSHAKE_HANDLE:04x} unavailable; "
                    f"retrying handshake via UUID {fallback_uuid}",
                    flush=True,
                )
                return await orig_write(self, fallback_uuid, data, **kwargs)
            raise

    BleakClient.write_gatt_char = _macos_write_gatt_char
    setattr(BleakClient, _PATCHED_ATTR, True)


def format_ble_error(exc: Exception) -> str:
    """Append an actionable macOS hint for common CoreBluetooth errors."""
    msg = str(exc) or type(exc).__name__
    if sys.platform != "darwin":
        return msg
    lower = msg.lower()
    if any(
        token in lower
        for token in (
            "unauthorized",
            "permission",
            "powered off",
            "power off",
            "bluetooth is turned off",
            "cbmanagerstate",
        )
    ):
        return (
            f"{msg} (Check System Settings -> Privacy & Security -> Bluetooth "
            "and make sure Bluetooth is enabled.)"
        )
    return msg
