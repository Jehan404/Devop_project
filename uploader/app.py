from flask import Flask, request, render_template, Response, abort, jsonify
from hdfs import InsecureClient
from hdfs.util import HdfsError
from werkzeug.utils import secure_filename
import os
import fnmatch
import mimetypes
import re
from prometheus_flask_exporter import PrometheusMetrics

app = Flask(__name__)
metrics = PrometheusMetrics(app)

# HDFS Configuration
hdfs_url = os.getenv("HDFS_URL", "http://namenode:9870")
hdfs_user = os.getenv("HDFS_USER", "hdfs")
base_dir = os.getenv("HDFS_BASE_DIR", "/citizen_records")

client = InsecureClient(hdfs_url, user=hdfs_user)

ALLOWED_SEGMENT_RE = re.compile(r"^[A-Za-z0-9_-]+$")
ALLOWED_FILENAME_RE = re.compile(r"^[A-Za-z0-9_.-]+$")


def sanitize_segment(value, label):
    if not value:
        return None, f"{label} is required."
    value = value.strip()
    if not ALLOWED_SEGMENT_RE.match(value):
        return None, f"{label} must use letters, numbers, dash, or underscore only."
    return value, None


def is_safe_filename(value):
    return bool(value) and ALLOWED_FILENAME_RE.match(value)


def json_request():
    return request.headers.get("X-Requested-With") == "XMLHttpRequest"


def list_states():
    states = []
    if client.status(base_dir, strict=False):
        for name, info in client.list(base_dir, status=True):
            if info.get("type") == "DIRECTORY":
                states.append(name)
    return sorted(states)


def count_total_files(states):
    total = 0
    for state in states:
        state_dir = f"{base_dir}/{state}"
        for name, info in client.list(state_dir, status=True):
            if info.get("type") == "FILE":
                total += 1
    return total

@app.route("/", methods=["GET"])
def index():
    stats = {"states": 0, "files": 0}
    error = None

    try:
        states = list_states()
        stats["states"] = len(states)
        stats["files"] = count_total_files(states)
    except HdfsError:
        error = "Unable to reach HDFS right now. Try again in a moment."

    return render_template("index.html", stats=stats, error=error)


@app.route("/upload", methods=["GET", "POST"])
def upload():
    message = None
    error = None
    state = ""
    citizen_id = ""

    if request.method == "POST":
        state, state_error = sanitize_segment(request.form.get("state"), "State")
        citizen_id, id_error = sanitize_segment(request.form.get("citizen_id"), "Citizen ID")
        file = request.files.get("file")

        if state_error or id_error:
            error = state_error or id_error
        elif not file or not file.filename:
            error = "Please select a file to upload."
        else:
            safe_name = secure_filename(file.filename)
            if not is_safe_filename(safe_name):
                error = "The file name is not allowed."
            else:
                hdfs_path = f"{base_dir}/{state}/{citizen_id}_{safe_name}"
                try:
                    client.makedirs(f"{base_dir}/{state}")
                    with client.write(hdfs_path, overwrite=True) as writer:
                        writer.write(file.read())
                    message = f"File uploaded to {hdfs_path}"
                except HdfsError:
                    error = "Upload failed due to HDFS permissions or connectivity."

        if json_request():
            status = 200 if message else 400
            return jsonify({"ok": bool(message), "message": message or error}), status

    return render_template(
        "upload.html",
        message=message,
        error=error,
        state=state or "",
        citizen_id=citizen_id or "",
    )


@app.route("/search", methods=["GET", "POST"])
def search():
    files = None
    error = None
    state = ""
    citizen_id = ""

    if request.method == "POST":
        state, state_error = sanitize_segment(request.form.get("state"), "State")
        citizen_id, id_error = sanitize_segment(request.form.get("citizen_id"), "Citizen ID")

        if state_error or id_error:
            error = state_error or id_error
        else:
            user_dir = f"{base_dir}/{state}"
            files = []
            try:
                if client.status(user_dir, strict=False):
                    for name, info in client.list(user_dir, status=True):
                        if info.get("type") == "FILE" and fnmatch.fnmatch(
                            name, f"{citizen_id}_*"
                        ):
                            files.append(name)
            except HdfsError:
                error = "Search failed due to HDFS permissions or connectivity."

    return render_template(
        "search.html",
        files=files,
        error=error,
        state=state,
        citizen_id=citizen_id,
    )


# ✅ New route: stream file from HDFS
@app.route("/view/<state>/<filename>")
def view_file(state, filename):
    if not ALLOWED_SEGMENT_RE.match(state) or not is_safe_filename(filename):
        abort(400, description="Invalid path")

    hdfs_path = f"{base_dir}/{state}/{filename}"
    if not client.status(hdfs_path, strict=False):
        abort(404, description="File not found")

    def generate():
        with client.read(hdfs_path) as reader:
            for chunk in reader:
                yield chunk

    mimetype, _ = mimetypes.guess_type(filename)
    return Response(
        generate(),
        mimetype=mimetype or "application/octet-stream",
        headers={"Content-Disposition": f'inline; filename="{filename}"'},
    )


if __name__ == "__main__":
    app.run(host="0.0.0.0", port=5000)
