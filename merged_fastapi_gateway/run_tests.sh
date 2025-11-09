#!/usr/bin/env bash

set -euo pipefail

echo "Running gateway test suite"

export PYTHONPATH="$(pwd)/..:${PYTHONPATH:-}"

pytest tests -q "$@"
