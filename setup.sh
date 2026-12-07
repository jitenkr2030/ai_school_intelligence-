#!/usr/bin/env bash
# Local setup for AI School Intelligence
# Run after extracting the zip: ./setup.sh
set -euo pipefail
cd "$(dirname "$0")"

echo "=== AI School Intelligence — Local Setup ==="
echo

if ! command -v python3 &>/dev/null; then
  echo "ERROR: python3 not found. Install Python 3.10+ first."
  exit 1
fi

echo "=== Python version ==="
python3 --version

echo
echo "=== Creating virtual environment (.venv) ==="
python3 -m venv .venv
# shellcheck disable=SC1091
source .venv/bin/activate

echo
echo "=== Upgrading pip ==="
pip install --upgrade pip

echo
echo "=== Installing dependencies (this may take 2-3 minutes) ==="
pip install -r requirements.txt

echo
echo "=== Running migrations ==="
python manage.py migrate

echo
echo "=== Seeding demo data (1 school, 50 students, 15 employees, etc.) ==="
python manage.py seed_data

echo
echo "=== Collecting static files ==="
python manage.py collectstatic --noinput

echo
echo "================================================================"
echo "  Setup complete!"
echo "================================================================"
echo
echo "Demo logins:"
echo "  SaaS Super Admin:  admin@aischool.in / admin123"
echo "  Principal:          principal@greenwood.edu.in / principal123"
echo "  Accountant:         accounts@greenwood.edu.in / accounts123"
echo "  Teacher:            teacher1@greenwood.edu.in / teacher123"
echo "  Parent:             parent1@greenwood.edu.in / parent123"
echo "  Student:            student1@greenwood.edu.in / student123"
echo "  Transport Manager:  transport@greenwood.edu.in / transport123"
echo "  Security Officer:   security@greenwood.edu.in / security123"
echo "  (Full list in README.md)"
echo
echo "To start the dev server:"
echo "  source .venv/bin/activate"
echo "  python manage.py runserver 0.0.0.0:8765"
echo
echo "Then open: http://127.0.0.1:8765/login/"
echo
echo "To re-seed demo data later:"
echo "  python manage.py seed_data --reset"
