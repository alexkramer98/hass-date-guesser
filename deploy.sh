#!/usr/bin/env bash
# Runs the tests, copies the integration into the Home Assistant container and restarts it.
set -euo pipefail
cd "$(dirname "$0")"

HOST="${HASS_HOST:-192.168.2.100}"
CONTAINER="${HASS_CONTAINER:-hass}"

.venv/bin/pytest -q

tar -C custom_components --exclude=__pycache__ -cf - date_guesser |
  ssh "$HOST" "docker exec -i $CONTAINER sh -c 'rm -rf /config/custom_components/date_guesser && tar -xf - -C /config/custom_components'"

ssh "$HOST" "docker restart $CONTAINER >/dev/null"
echo "Deployed to $CONTAINER on $HOST; Home Assistant is restarting."
