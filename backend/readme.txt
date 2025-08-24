pip install django djangorestframework drf-spectacular
django-admin startproject core .
python manage.py runserver 127.0.0.1:8000

#TO CREATE A NEW APP
#REPLACE <APP NAME> WITH YOUR APP NAME
#EXAMPLE: python manage.py startapp blog
python manage.py startapp <APP NAME>

#TO UPDATE DB AFTER CHANGING MODELS
python manage.py migrate
python manage.py makemigrations

#TO CREATE A SUPERUSER
python manage.py createsuperuser

#MODEL.PY = DB QUEREIES
#VIEWS.PY = API QUERIES
#URLS.PY = API ENDPOINTS
#SERIALIZERS.PY = API RESPONSE FORMAT