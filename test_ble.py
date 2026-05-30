import asyncio
import sys
from bleak import BleakScanner, BleakClient

CMD_UUID = "4f5e6d28-6d0c-4d16-a621-45a7d8d4f002"

async def main():
    if len(sys.argv) < 2:
        print("Usage: python test_ble.py <IDLE|WORKING|INTERACT|STATUS>")
        return

    cmd = sys.argv[1].upper()
    if cmd not in ("IDLE", "WORKING", "INTERACT", "STATUS"):
        print("Invalid command.")
        return

    print("Scanning for CC-Reminder...")
    device = await BleakScanner.find_device_by_name("CC-Reminder", timeout=10)

    if device is None:
        print("Device not found!")
        return

    print(f"Found: {device.name} [{device.address}]")
    print("Connecting...")

    async with BleakClient(device, timeout=20.0) as client:
        # Wait for connection to be stable
        await asyncio.sleep(0.5)

        if not client.is_connected:
            print("Connection lost during setup, retrying...")
            await client.connect()
            await asyncio.sleep(1.0)

        print(f"Connected (mtu={client.mtu_size})")

        # Force service discovery
        for service in client.services:
            for char in service.characteristics:
                if char.uuid.lower() == CMD_UUID.lower():
                    # Write immediately, no pre-read (save time before disconnect)
                    print(f"Writing {cmd} to {char.uuid}...")
                    try:
                        await client.write_gatt_char(char, cmd.encode(), response=True)
                        print("Write OK")
                    except Exception:
                        try:
                            await client.write_gatt_char(char, cmd.encode(), response=False)
                            print("Write OK (no response)")
                        except Exception as e:
                            print(f"Write failed: {e}")

                    await asyncio.sleep(0.3)
                    try:
                        val = await client.read_gatt_char(char)
                        print(f"State now: {val.decode().strip()}")
                    except Exception:
                        print("Read-back unavailable (connection may have dropped)")
                    return

        print(f"Characteristic {CMD_UUID} not found!")

asyncio.run(main())
