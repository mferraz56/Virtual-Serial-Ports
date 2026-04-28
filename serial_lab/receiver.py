from __future__ import annotations

import argparse
import time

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
    parser = argparse.ArgumentParser(description="Receive and log frames from a serial port")
    add_serial_arguments(parser)
    parser.add_argument("--encoding", default="utf-8", help="Text decoding for incoming bytes")
    parser.add_argument("--errors", default="replace", help="Decoding error policy")
    parser.add_argument("--mode", choices=["bytes", "line", "until"], default="bytes", help="Read strategy")
    parser.add_argument("--read-size", type=int, default=64, help="Byte count when using --mode bytes")
    parser.add_argument("--until", default="\\n", help=r"Delimiter for --mode until, for example \r\n")
    parser.add_argument("--max-reads", type=int, default=0, help="Stop after this many non-empty reads, 0 means forever")
    parser.add_argument("--idle-exit", type=float, default=0.0, help="Stop after this many idle seconds, 0 disables it")
    parser.add_argument("--ack-message", help="Optional text ACK sent back after every received frame")
    parser.add_argument("--ack-hex", help="Optional ACK sent back as hexadecimal bytes")
    parser.add_argument("--ack-suffix", default="", help=r"Suffix appended to ACK payloads, for example \r\n")
    parser.add_argument("--log-file", help="Optional file to append the RX log")
    return parser


def read_frame(connection, args: argparse.Namespace) -> bytes:
    if args.mode == "line":
        return connection.readline()
    if args.mode == "until":
        return connection.read_until(expected=decode_escapes(args.until).encode(args.encoding, errors="strict"))
    return connection.read(args.read_size)


def build_ack_payload(args: argparse.Namespace) -> bytes | None:
    suffix = decode_escapes(args.ack_suffix)
    if args.ack_hex:
        return build_hex_payload(args.ack_hex, suffix, args.encoding, "strict")
    if args.ack_message:
        return build_text_payload(args.ack_message, args.encoding, "strict", suffix)
    return None


def main() -> None:
    parser = build_parser()
    args = parser.parse_args()
    settings = settings_from_args(args)
    log_handle = open_log_file(args.log_file)
    ack_payload = build_ack_payload(args)
    read_count = 0
    last_activity = time.monotonic()

    try:
        with open_serial_port(args.port, settings) as connection:
            while True:
                data = read_frame(connection, args)
                if data:
                    read_count += 1
                    last_activity = time.monotonic()
                    emit_frame(
                        "RX",
                        args.port,
                        data,
                        args.encoding,
                        args.errors,
                        note=f"read={read_count}",
                        log_handle=log_handle,
                    )
                    if ack_payload is not None:
                        connection.write(ack_payload)
                        connection.flush()
                        emit_frame(
                            "TX",
                            args.port,
                            ack_payload,
                            args.encoding,
                            "replace",
                            note=f"ack={read_count}",
                            log_handle=log_handle,
                        )
                    if args.max_reads and read_count >= args.max_reads:
                        break
                    continue

                if args.idle_exit and time.monotonic() - last_activity >= args.idle_exit:
                    break
    except KeyboardInterrupt:
        print("Receiver interrupted by user.")
    finally:
        if log_handle is not None:
            log_handle.close()


if __name__ == "__main__":
    main()