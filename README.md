# CLI Alarm Clock

This small Python project is a CLI alarm clock designed for interview. It emphasizes clear design, simple implementation, and easy demonstration.

**Files**
- `alarm_cli.py`: Main CLI program
- `alarms.json`: Persistent alarm store (created automatically)

**Design & decisions**
- CLI-only: quick to implement and easy to demo during a screen recorded walkthrough.
- Persistence: lightweight JSON file (`alarms.json`) — no database required.
- Notifications: uses `winsound.MessageBeep` on Windows; falls back to terminal bell otherwise.
- Simple UX: add/list/remove/start. Start runs a foreground monitor that prints and beeps when alarms fire. Users can press Enter to dismiss or `s`+Enter to snooze 5 minutes.

Usage examples

Add an alarm for today at 07:30 (if 07:30 already passed, schedules tomorrow):

```
python alarm_cli.py add --time 07:30 --label "Morning"
```

Add an alarm in 10 minutes:

```
python alarm_cli.py add --in 10 --label "Tea"
```

List alarms:

```
python alarm_cli.py list
```

Remove an alarm:

```
python alarm_cli.py remove 1
```

Start monitoring (keeps running):

```
python alarm_cli.py start
```