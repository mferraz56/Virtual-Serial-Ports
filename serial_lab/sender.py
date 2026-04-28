from __future__ import annotations

import argparse
import itertools
import time
from pathlib import Path

from serial_lab.common import (
    add_serial_arguments,
    build_hex_payload,
    build_text_payload,
    decode_escapes,
    emit_frame,
    open_log_file,
    open_serial_port,
    settings_from_args,
)


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(description="Send mock payloads to a serial port")
    add_serial_arguments(parser)
    parser.add_argument("--encoding", default="utf-8", help="Text encoding for message payloads")
    parser.add_argument("--errors", default="strict", help="Encoding error policy")
    parser.add_argument("--message", help="Single message to transmit")
    parser.add_argument("--file", help="File with one payload per line")
    parser.add_argument("--hex", action="store_true", help="Treat payloads as hexadecimal bytes")
    parser.add_argument("--suffix", default="", help=r"Suffix appended to every payload, for example \r\n")
    parser.add_argument("--repeat", type=int, default=1, help="How many times to send the full payload set, 0 means forever")
    parser.add_argument("--interval", type=float, default=1.0, help="Seconds between payloads")
    parser.add_argument("--log-file", help="Optional file to append the TX log")
    return parser


def load_payload_definitions(args: argparse.Namespace) -> list[str]:
    if args.message:
        return [args.message]
    if args.file:
        lines = Path(args.file).read_text(encoding="utf-8").splitlines()
        payloads = [line for line in lines if line.strip()]
        if payloads:
            return payloads
    raise SystemExit("Provide --message or --file with at least one payload.")


def payload_from_definition(payload_definition: str, args: argparse.Namespace, suffix: str) -> bytes:
    if args.hex:
        return build_hex_payload(payload_definition, suffix, args.encoding, args.errors)
    return build_text_payload(payload_definition, args.encoding, args.errors, suffix)


def main() -> None:
    parser = build_parser()
    args = parser.parse_args()
    payload_definitions = load_payload_definitions(args)
    suffix = decode_escapes(args.suffix)
    settings = settings_from_args(args)
    log_handle = open_log_file(args.log_file)
    cycles = itertools.repeat(payload_definitions) if args.repeat == 0 else range(args.repeat)

    try:
        with open_serial_port(args.port, settings) as connection:
            for cycle_index in cycles:
                note_prefix = f"cycle={cycle_index + 1}" if isinstance(cycle_index, int) else "cycle=inf"
                for payload_index, payload_definition in enumerate(payload_definitions, start=1):
                    payload = payload_from_definition(payload_definition, args, suffix)
                    connection.write(payload)
                    connection.flush()
                    emit_frame(
                        "TX",
                        args.port,
                        payload,
                        args.encoding,
                        "replace",
                        note=f"{note_prefix} payload={payload_index}",
                        log_handle=log_handle,
                    )
                    time.sleep(args.interval)
    except KeyboardInterrupt:
        print("Sender interrupted by user.")
    finally:
        if log_handle is not None:
            log_handle.close()


if __name__ == "__main__":
    main()