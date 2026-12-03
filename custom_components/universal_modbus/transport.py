"""HA owns the shared connection; this integration never opens a port."""
from modbus_connection import ModbusSerialParams

def connection_params(data):
    return ModbusSerialParams(device=data["device"], baudrate=data["baudrate"],
                             bytesize=data["bytesize"], parity=data["parity"],
                             stopbits=data["stopbits"], framer="rtu")

def device_identity(data):
    # Stable for link-setting changes, distinct for each slave; use by-id paths.
    return f"{data['device']}:{data['unit_id']}"
