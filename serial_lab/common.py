from __future__ import annotations

import argparse
import datetime as dt
from dataclasses import dataclass
from pathlib import Path
from typing import TextIO

import serial


BYTESIZE_MAP = {
    "5": serial.FIVEBITS,
    "6": serial.SIXBITS,
    "7": serial.SEVENBITS,
    "8": serial.EIGHTBITS,
}

PARITY_MAP = {
    "N": serial.PARITY_NONE,
    "E": serial.PARITY_EVEN,
    "O": serial.PARITY_ODD,
    "M": serial.PARITY_MARK,
    "S": serial.PARITY_SPACE,
}

STOPBITS_MAP = {
    "1": serial.STOPBITS_ONE,
    "1.5": serial.STOPBITS_ONE_POINT_FIVE,
    "2": serial.STOPBITS_TWO,
}


@dataclass(frozen=True)
class SerialSettings:
    baudrate: int
    bytesize: int
    parity: str
    stopbits: float
    timeout: float
    xonxoff: bool
    rtscts: bool
    dsrdtr: bool


def decode_escapes(value: str) -> str:
    return value.encode("utf-8").decode("unicode_escape")


def add_serial_arguments(parser: argparse.ArgumentParser) -> None:
    parser.add_argument("--port", required=True, help="Serial port, for example COM11")
    parser.add_argument("--baudrate", type=int, default=9600, help="Baud rate")
    parser.add_argument(
        "--bytesize",
        choices=sorted(BYTESIZE_MAP),
        default="8",
        help="Data bits",
    )
    parser.add_argument(
        "--parity",
        choices=sorted(PARITY_MAP),
        default="N",
        help="Parity",
    )
    parser.add_argument(
        "--stopbits",
        choices=sorted(STOPBITS_MAP),
        default="1",
        help="Stop bits",
    )
    parser.add_argument("--timeout", type=float, default=1.0, help="Read timeout in seconds")
    parser.add_argument("--xonxoff", action="store_true", help="Enable software flow control")
    parser.add_argument("--rtscts", action="store_true", help="Enable RTS/CTS flow control")
    parser.add_argument("--dsrdtr", action="store_true", help="Enable DSR/DTR flow control")


def settings_from_args(args: argparse.Namespace) -> SerialSettings:
    return SerialSettings(
        baudrate=args.baudrate,
        bytesize=BYTESIZE_MAP[args.bytesize],
        parity=PARITY_MAP[args.parity],
        stopbits=STOPBITS_MAP[args.stopbits],
        timeout=args.timeout,
        xonxoff=args.xonxoff,
        rtscts=args.rtscts,
        dsrdtr=args.dsrdtr,
    )


def open_serial_port(port: str, settings: SerialSettings) -> serial.Serial:
    return serial.Serial(
        port=port,
        baudrate=settings.baudrate,
        bytesize=settings.bytesize,
        parity=settings.parity,
        stopbits=settings.stopbits,
        timeout=settings.timeout,
        xonxoff=settings.xonxoff,
        rtscts=settings.rtscts,
        dsrdtr=settings.dsrdtr,
    )


def format_hex(data: bytes) -> str:
    if not data:
        return "(empty)"
    return " ".join(f"{byte:02X}" for byte in data)


def format_text(data: bytes, encoding: str, errors: str) -> str:
    return data.decode(encoding, errors=errors).encode("unicode_escape").decode("ascii")


def format_frame(direction: str, port: str, data: bytes, encoding: str, errors: str, note: str = "") -> str:
    timestamp = dt.datetime.now(dt.timezone.utc).isoformat(timespec="milliseconds")
    suffix = f" | {note}" if note else ""
    return (
        f"{timestamp} | {direction} | {port} | {len(data)} bytes"
        f" | HEX={format_hex(data)} | TEXT={format_text(data, encoding, errors)}{suffix}"
    )


def emit_frame(
    direction: str,
    port: str,
    data: bytes,
    encoding: str,
    errors: str,
    note: str = "",
    log_handle: TextIO | None = None,
) -> None:
    line = format_frame(direction, port, data, encoding, errors, note=note)
    print(line)
    if log_handle is not None:
        log_handle.write(line + "\n")
        log_handle.flush()


def open_log_file(path: str | None) -> TextIO | None:
    if not path:
        return None
    log_path = Path(path)
    log_path.parent.mkdir(parents=True, exist_ok=True)
    return log_path.open("a", encoding="utf-8")


def build_text_payload(message: str, encoding: str, errors: str, suffix: str) -> bytes:
    return (message + suffix).encode(encoding, errors=errors)


def build_hex_payload(hex_message: str, suffix: str, encoding: str, errors: str) -> bytes:
    payload = bytes.fromhex(hex_message)
    if suffix:
        payload += suffix.encode(encoding, errors=errors)
    return payload