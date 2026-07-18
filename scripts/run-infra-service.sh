#!/bin/sh

set -eu

service_name=${1:-}
case "$service_name" in
  postgres | redis) ;;
  *)
    echo "usage: $0 <postgres|redis>" >&2
    exit 2
    ;;
esac

stop_service() {
  docker compose stop "$service_name" >/dev/null 2>&1 || true
}

trap stop_service EXIT HUP INT TERM

docker compose up --detach --wait "$service_name"
docker compose logs --follow "$service_name"
