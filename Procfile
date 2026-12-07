web: gunicorn -c gunicorn.py config.wsgi:application
release: python manage.py migrate --noinput && python manage.py seed_data
