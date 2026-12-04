#!/usr/bin/env bash
set -euo pipefail

source .venv/bin/activate

python src/manage.py test api -v 2
