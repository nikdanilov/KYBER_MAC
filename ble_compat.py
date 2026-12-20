"""
ble_compat.py -- macOS CoreBluetooth compatibility helpers for pyDroidDepot / bleak.

Import this ONLY inside BLE worker processes (kyber_core BLE child,
claim_worker, claim_connect_worker, activation_worker), never at top level in
the Mainframe server or Whisper/audio process.

What this handles (verified against live Galaxy's Edge R2-D2 hardware):
1. Direct handle remapping: pyDroidDepot's DroidConnection.connect() sends the
   unlock handshake (22 20 01) to hardcoded GATT handle 0x000d. On macOS
   CoreBluetooth, DroidCommandCharacteristic lives at handle 0x000f, so handle
   0x000d is remapped directly to the command characteristic UUID
   (09b600b1-3e42-41fc-b474-e9c0c8f0c801) upfront.
2. Force write-without-response (response=False) on DroidCommandCharacteristic:
   Bleak's CoreBluetooth backend defaults to write-with-response when a
   characteristic advertises both properties, which stalls on Droid Depot
   droids. Writing without response matches the verified macOS behavior in
   r2d2.py, with a 0.15s settle pause after the 222001 unlock bytes.
3. Suppress pyDroidDepot's harmless firmware-version notification exception
   ("Possibly incomaptible droid detected...") so asyncio does not emit
   unhandled task tracebacks on every incoming droid notification.
4. Human-readable macOS Bluetooth permission / power-state error formatting.
"""

import asyncio
import sys

_HANDSHAKE_HANDLE = 0x000D
_UNLOCK_BYTES = bytes.fromhex("222001")
_PATCHED_ATTR = "_kyber_macos_patched"
_NOTIFY_PATCHED_ATTR = "_kyber_macos_notify_patched"


def patch_droid_connection_for_macos() -> None:
    """Idempotently patch bleak/pyDroidDepot for reliable macOS CoreBluetooth
    operation with Galaxy's Edge Droid Depot droids."""
    if sys.platform != "darwin":
        return

    from bleak import BleakClient
    import droiddepot.notify as droid_notify
    from droiddepot.protocol import DroidBluetoothCharacteristics

    cmd_uuid = DroidBluetoothCharacteristics.DroidCommandCharacteristic
    cmd_uuid_lower = cmd_uuid.lower()

    if not getattr(BleakClient, _PATCHED_ATTR, False):
        orig_write = BleakClient.write_gatt_char

        async def _macos_write_gatt_char(self, char_specifier, data, response=None):
            if char_specifier == _HANDSHAKE_HANDLE:
                char_specifier = cmd_uuid
            if str(char_specifier).lower() == cmd_uuid_lower:
                response = False
            kwargs = {} if response is None else {"response": response}
            result = await orig_write(self, char_specifier, data, **kwargs)
            if str(char_specifier).lower() == cmd_uuid_lower and bytes(data) == _UNLOCK_BYTES:
                await asyncio.sleep(0.15)
            return result

        BleakClient.write_gatt_char = _macos_write_gatt_char
        setattr(BleakClient, _PATCHED_ATTR, True)

    notify_cls = droid_notify.DroidNotificationProcessor
    if not getattr(notify_cls, _NOTIFY_PATCHED_ATTR, False):
        orig_handle = notify_cls.handle_incoming_message

        async def _safe_handle_incoming_message(self, sender, data):
            try:
                return await orig_handle(self, sender, data)
            except Exception as exc:
                msg = str(exc).lower()
                if "incomaptible" in msg or "firmware" in msg:
                    return None
                raise

        notify_cls.handle_incoming_message = _safe_handle_incoming_message
        setattr(notify_cls, _NOTIFY_PATCHED_ATTR, True)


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
