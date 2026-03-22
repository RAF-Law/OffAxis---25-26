#!/usr/bin/env sh
set -e

echo "[entrypoint] migrate"
python manage.py migrate --noinput

echo "[entrypoint] collectstatic"
python manage.py collectstatic --noinput


SEED_CHECK="${SEED_CHECK:-from django.contrib.auth import get_user_model; import sys; sys.exit(0 if get_user_model().objects.exists() else 1)}"

if python manage.py shell -c "$SEED_CHECK"; then
    echo "[entrypoint] seed detected -> skip populate"
else
    echo "[entrypoint] no seed detected -> running populate_db.py"
    python populate_db.py
fi

exec gunicorn SH28.wsgi:application \
  --bind 0.0.0.0:${PORT:-8000} \
  --workers 3 \
  --threads 2 \
  --timeout 60 \
  --access-logfile - \
  --error-logfile - \
  --log-level info