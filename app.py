import os

try:
    from flask import Flask, jsonify, render_template, request
    from PIL import UnidentifiedImageError
    from object_detector import detect_objects
    from vision_core import analyze_image
except ModuleNotFoundError as error:
    missing_package = error.name
    raise SystemExit(
        f"Missing package: {missing_package}. Run: pip install -r requirements.txt"
    ) from error


ALLOWED_EXTENSIONS = {"jpg", "jpeg", "png", "webp", "bmp"}
MAX_UPLOAD_BYTES = 8 * 1024 * 1024


def create_app():
    app = Flask(__name__)
    app.config["MAX_CONTENT_LENGTH"] = MAX_UPLOAD_BYTES

    @app.get("/")
    def index():
        return render_template("index.html")

    @app.get("/objects")
    def objects():
        return render_template("objects.html")

    @app.post("/api/analyze")
    def analyze():
        uploaded_file = request.files.get("image")
        if uploaded_file is None or uploaded_file.filename == "":
            return jsonify({"error": "Upload an image file named image."}), 400

        extension = uploaded_file.filename.rsplit(".", 1)[-1].lower()
        if extension not in ALLOWED_EXTENSIONS:
            return jsonify({"error": "Supported formats: jpg, jpeg, png, webp, bmp."}), 400

        try:
            result = analyze_image(uploaded_file.read())
        except UnidentifiedImageError:
            return jsonify({"error": "The uploaded file is not a valid image."}), 400

        return jsonify(result)

    @app.post("/api/detect")
    def detect():
        uploaded_file = request.files.get("image")
        if uploaded_file is None or uploaded_file.filename == "":
            return jsonify({"error": "Upload an image file named image."}), 400

        extension = uploaded_file.filename.rsplit(".", 1)[-1].lower()
        if extension not in ALLOWED_EXTENSIONS:
            return jsonify({"error": "Supported formats: jpg, jpeg, png, webp, bmp."}), 400

        try:
            result = detect_objects(uploaded_file.read())
        except UnidentifiedImageError:
            return jsonify({"error": "The uploaded file is not a valid image."}), 400

        return jsonify(result)

    @app.get("/health")
    def health():
        return jsonify({"status": "ok"})

    return app


app = create_app()


if __name__ == "__main__":
    port = int(os.environ.get("PORT", "5000"))
    app.run(host="0.0.0.0", port=port, debug=True)
