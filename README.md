# Date Guesser

A Home Assistant integration that turns spoken Dutch into a date and time, for voice commands such as
"herinner me **morgen om half 4** aan de vuilnis".

```yaml
action: date_guesser.guess
data:
  text: "over 2 weken op dinsdag"
response_variable: when
# when.datetime     2026-12-15T13:00:00+01:00
# when.date         2026-12-15
# when.time         13:00
# when.description  dinsdag 15 december om 13:00
```

## What it understands

| Said | Means |
|---|---|
| `om 4 uur`, `om 10 uur` | today 16:00, today 10:00 |
| `half 4`, `kwart voor 6`, `5 over half 8`, `20 voor 4` | 15:30, 17:45, 19:35, 15:40 |
| `4 februari om half 4`, `20 juli 2024 om ...` | that date |
| `over 3 uur`, `over een kwartier`, `over anderhalf uur`, `over 3,5 uur` | from now |
| `over 2 dagen`, `over 3 weken`, `over 2 weken op dinsdag` | days and weeks from now |
| `vrijdag`, `donderdag om half 4` | the next such day, today included |
| `vanavond`, `vanmiddag`, `deze nacht om 3 uur` | today |
| `morgen`, `morgen avond`, `overmorgen om 3 uur` | tomorrow, the day after |
| `volgende week`, `volgende week donderdag` | next week (Monday without a day) |

Conventions: no time given means 13:00; ochtend 09:00, middag 13:00, avond 19:00, nacht 03:00.
Hours 1 to 5 mean the afternoon unless nacht or ochtend is said, 6 to 8 unless ochtend is said.
Durations in hours and minutes count real time, so they stay right across a daylight saving change.

## Install

In Home Assistant: Settings → Marketplace → ⋮ → Custom repositories, add
`https://github.com/alexkramer98/hass-date-guesser` as an Integration, install **Date Guesser**, restart,
and add it under Settings → Devices & services.

## Release

Bump `version` in `manifest.json`, then tag and publish a release; Marketplace offers it as an update.

```sh
git tag v1.0.1 && git push --tags && gh release create v1.0.1 --generate-notes
```

## Develop

```sh
python3 -m venv .venv && .venv/bin/pip install pytest
.venv/bin/pytest
```

The parser (`guesser.py`) has no Home Assistant imports, so the tests run without it.
