#!/usr/bin/env bash
# One-shot deployment script for AI School Intelligence.
# Usage:  ./deploy.sh   (run on the server after `git pull`)

set -euo pipefail

cd "$(dirname "$0")"

echo "=== Loading env ==="
if [ ! -f .env ]; then
  echo "ERROR: .env missing. Copy .env.example to .env and edit values."
  exit 1
fi
set -a; source .env; set +a

echo "=== Building images ==="
docker compose build

echo "=== Starting stack ==="
docker compose up -d

echo "=== Migrating + seeding ==="
docker compose exec web python manage.py migrate --noinput
docker compose exec web python manage.py seed_data

echo "=== Collecting static ==="
docker compose exec web python manage.py collectstatic --noinput

echo "=== Status ==="
docker compose ps

echo
echo "App is running at http://$(hostname -I | awk '{print $1}'):8000/login/"
echo "Admin: admin@aischool.in / admin123 (change password immediately)"
