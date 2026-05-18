# Vision Lab

A small deployable computer vision web app built from scratch in Python.

It accepts an uploaded image and returns:

- brightness, contrast, saturation, and edge-density metrics
- dominant color swatches
- simple region detection using a hand-written Sobel edge detector and connected components
- a web UI plus a JSON API

## Run locally

```bash
python -m venv .venv
.venv\Scripts\activate
pip install -r requirements.txt
python app.py
```

Open `http://localhost:5000`.

Object detection page:

```text
http://localhost:5000/objects
```

## API

```bash
curl -F "image=@photo.jpg" http://localhost:5000/api/analyze
```

Object detection API:

```bash
curl -F "image=@photo.jpg" http://localhost:5000/api/detect
```

## Deploy with Docker

```bash
docker build -t vision-lab .
docker run -p 5000:5000 vision-lab
```

## Health check

```bash
curl http://localhost:5000/health
```
