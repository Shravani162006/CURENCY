from flask import Flask, render_template, Response, jsonify
import cv2
from ultralytics import YOLO
from collections import Counter

app = Flask(__name__)

# ------------------ MODEL ------------------
model = YOLO("best_currency_v2.pt")

# ------------------ CAMERA ------------------
camera = cv2.VideoCapture(0)
camera.set(cv2.CAP_PROP_FRAME_WIDTH, 640)
camera.set(cv2.CAP_PROP_FRAME_HEIGHT, 480)

# Store latest detected notes
latest_notes = []

# ------------------ FRAME GENERATOR ------------------
def generate_frames():
    global latest_notes

    while True:
        success, frame = camera.read()
        if not success:
            break

        results = model(
            frame,
            conf=0.70,
            iou=0.5
        )

        detected_notes = []

        for r in results:
            if r.boxes is None:
                continue
            for box in r.boxes:
                cls = int(box.cls[0])
                label = model.names[cls]
                detected_notes.append(label)

        # Save latest notes (unique + sorted)
        if detected_notes:
            latest_notes = sorted(set(detected_notes), key=lambda x: int(x))
        else:
            latest_notes = []

        # ------------------ STREAM ------------------
        annotated = results[0].plot()
        ret, buffer = cv2.imencode(".jpg", annotated)
        frame = buffer.tobytes()

        yield (
            b"--frame\r\n"
            b"Content-Type: image/jpeg\r\n\r\n" + frame + b"\r\n"
        )

# ------------------ ROUTES ------------------
@app.route("/")
def index():
    return render_template("index.html")

@app.route("/video_feed")
def video_feed():
    return Response(
        generate_frames(),
        mimetype="multipart/x-mixed-replace; boundary=frame",
    )

# NEW: API to send detected notes to JavaScript
@app.route("/get_notes")
def get_notes():
    global latest_notes
    return jsonify({"notes": latest_notes})


# ------------------ MAIN ------------------
if __name__ == "__main__":
    app.run(host="0.0.0.0", port=5000, debug=False)
