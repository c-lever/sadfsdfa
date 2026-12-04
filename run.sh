#!/usr/bin/env bash
set -euo pipefail

if [ ! -d .venv ]; then
  echo "cначала запустите ./setup.sh"
  exit 1
fi

source .venv/bin/activate

python src/manage.py migrate --noinput
echo "API:      http://localhost:${PORT:-8000}/api/"
echo "Swagger:  http://localhost:${PORT:-8000}/api/docs/"
python src/manage.py runserver 0.0.0.0:${PORT:-8000}
