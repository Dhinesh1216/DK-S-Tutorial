# Aurobotix Tutorial Website

Flask based tutorial website with User/Admin login.

## Login Details

User:
- Username: user
- Password: user123

Admin:
- Username: admin
- Password: admin123

## Run Locally

```bash
pip install -r requirements.txt
python app.py
```

Open:
```text
http://127.0.0.1:5000
```

## Publish on Render

Build Command:
```bash
pip install -r requirements.txt
```

Start Command:
```bash
gunicorn app:app
```

## Project Structure

```text
app.py
requirements.txt
Procfile
templates/
static/
static/data/tutorials.json
static/images/
```

## Admin Features
- Add tutorial
- Edit tutorial
- Delete tutorial
- Add code, circuit image filename, output image filename

## User Features
- View topic list
- Open tutorial pages
- View program, code, circuit, output, components
