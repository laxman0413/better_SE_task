#!/usr/bin/env python3
"""Simple CLI Alarm Clock

Usage:
  python alarm_cli.py add --time 07:30 --label "Morning"    # add alarm for today at 07:30
  python alarm_cli.py add --in 10 --label "Tea"             # add alarm in 10 minutes
  python alarm_cli.py list
  python alarm_cli.py remove 1
  python alarm_cli.py start

Alarms are persisted to `alarms.json` in the project folder.
"""
from __future__ import annotations

import argparse
import json
import threading
import time
from dataclasses import dataclass, asdict
from datetime import datetime, timedelta
from pathlib import Path
import sys

ALARM_STORE = Path("alarms.json")


@dataclass
class Alarm:
    id: int
    time: str  # ISO format
    label: str = ""
    repeat: str = "none"  # 'none' or 'daily'

    def due_datetime(self) -> datetime:
        return datetime.fromisoformat(self.time)


def load_alarms() -> list[Alarm]:
    if not ALARM_STORE.exists():
        return []
    raw = json.loads(ALARM_STORE.read_text())
    return [Alarm(**r) for r in raw]


def save_alarms(alarms: list[Alarm]) -> None:
    ALARM_STORE.write_text(json.dumps([asdict(a) for a in alarms], indent=2))


def next_id(alarms: list[Alarm]) -> int:
    if not alarms:
        return 1
    return max(a.id for a in alarms) + 1


def parse_time(timestr: str) -> datetime:
    # Try ISO first
    try:
        return datetime.fromisoformat(timestr)
    except Exception:
        pass
    # HH:MM -> today or tomorrow if already passed
    try:
        parts = timestr.split(":")
        if len(parts) == 2:
            hour = int(parts[0])
            minute = int(parts[1])
            now = datetime.now()
            dt = now.replace(hour=hour, minute=minute, second=0, microsecond=0)
            if dt <= now:
                dt = dt + timedelta(days=1)
            return dt
    except Exception:
        pass
    raise ValueError(f"Unrecognized time format: {timestr}")


def cmd_add(args):
    alarms = load_alarms()
    if args.in_minutes is not None:
        when = datetime.now() + timedelta(minutes=args.in_minutes)
    elif args.time is not None:
        when = parse_time(args.time)
    else:
        print("Provide either --time or --in")
        return
    alarm = Alarm(id=next_id(alarms), time=when.isoformat(timespec="minutes"), label=args.label or "")
    alarms.append(alarm)
    save_alarms(alarms)
    print(f"Added alarm {alarm.id} at {alarm.time} label='{alarm.label}'")


def cmd_list(args):
    alarms = load_alarms()
    if not alarms:
        print("No alarms set.")
        return
    now = datetime.now()
    for a in sorted(alarms, key=lambda x: x.due_datetime()):
        when = a.due_datetime()
        delta = when - now
        minutes = int(delta.total_seconds() // 60)
        print(f"{a.id}: {a.time} ({minutes} min) - {a.label}")


def cmd_remove(args):
    alarms = load_alarms()
    new = [a for a in alarms if a.id != args.id]
    if len(new) == len(alarms):
        print(f"No alarm with id {args.id}")
        return
    save_alarms(new)
    print(f"Removed alarm {args.id}")


def notify_loop(stop_event: threading.Event, label: str):
    try:
        import winsound

        def beep_once():
            winsound.MessageBeep(winsound.MB_ICONEXCLAMATION)
    except Exception:
        def beep_once():
            sys.stdout.write("\a")
            sys.stdout.flush()

    print("--- ALARM ---")
    print(label)
    print("Press Enter to dismiss, or type 's' + Enter to snooze 5 minutes.")

    # Start beeping in background
    while not stop_event.is_set():
        beep_once()
        for _ in range(10):
            if stop_event.is_set():
                break
            time.sleep(0.2)


def cmd_start(args):
    print("Starting alarm monitor. Press Ctrl-C to stop.")
    while True:
        try:
            alarms = load_alarms()
            now = datetime.now().replace(second=0, microsecond=0)
            fired = [a for a in alarms if a.due_datetime() <= now]
            for a in fired:
                stop_event = threading.Event()

                t = threading.Thread(target=notify_loop, args=(stop_event, a.label))
                t.daemon = True
                t.start()

                # wait for user input
                user = input().strip().lower()
                if user == "s":
                    # snooze 5 minutes
                    a.time = (now + timedelta(minutes=5)).isoformat(timespec="minutes")
                    print(f"Snoozed alarm {a.id} to {a.time}")
                    stop_event.set()
                else:
                    # dismiss
                    alarms = [x for x in alarms if x.id != a.id]
                    save_alarms(alarms)
                    print(f"Dismissed alarm {a.id}")
                    stop_event.set()
                t.join()
            time.sleep(1)
        except KeyboardInterrupt:
            print("Stopping monitor.")
            return


def build_parser():
    p = argparse.ArgumentParser(prog="alarm_cli.py")
    sub = p.add_subparsers(dest="cmd")

    a_add = sub.add_parser("add")
    a_add.add_argument("--time", help="Time string: HH:MM or ISO 8601")
    a_add.add_argument("--in", dest="in_minutes", type=int, help="Relative minutes from now")
    a_add.add_argument("--label", default="", help="Label for alarm")
    a_add.set_defaults(func=cmd_add)

    a_list = sub.add_parser("list")
    a_list.set_defaults(func=cmd_list)

    a_remove = sub.add_parser("remove")
    a_remove.add_argument("id", type=int)
    a_remove.set_defaults(func=cmd_remove)

    a_start = sub.add_parser("start")
    a_start.set_defaults(func=cmd_start)

    return p


def main():
    p = build_parser()
    args = p.parse_args()
    if not getattr(args, "cmd", None):
        p.print_help()
        return
    args.func(args)


if __name__ == "__main__":
    main()
