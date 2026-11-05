import itertools
from flask import Flask, jsonify, request, abort

app = Flask(__name__)

notes = []
note_ids = itertools.count(1)


def find_note(note_id):
    return next((n for n in notes if n["id"] == note_id), None)


@app.get("/")
def index():
    return "<h1>Гостевая книга</h1>"


@app.get("/notes")
def list_notes():
    target_author = request.args.get("author")
    limit = request.args.get("limit", 10)
    offset = request.args.get("offset", 0)

    try:
        offset = int(offset)
        if offset < 0:
            return jsonify(error="offset must be positive"), 400
    except (ValueError, TypeError):
        return jsonify(error="offset must be integer"), 400

    try:
        limit = int(limit)
        if limit < 1:
            return jsonify(error="Limit must be positive."), 400
        elif limit > 100:
            return jsonify(error="Limit must be less than 100."), 400
    except (ValueError, TypeError):
        return jsonify(error="Limit must be an integer."), 400

    filtred = notes

    if target_author:
        filtred = [n for n in notes if n.get("author") == target_author]

    return jsonify(filtred[offset:offset + limit])


@app.post("/notes")
def create_note():
    data = request.get_json(silent=True)
    if not isinstance(data, dict):
        return jsonify(error="JSON object required"), 400

    text = data.get("text")
    author = data.get("author")

    if not isinstance(text, str) or not text.strip():
        return jsonify(error="field 'text' (non-empty string) is required"), 400

    if not isinstance(author, str) or not author.strip():
        return jsonify(error="field 'author' (non-empty string) is required"), 400

    note = {"id": next(note_ids),
            "text": data["text"].strip(),
            "author": author.strip()
            }
    notes.append(note)
    return jsonify(note), 201


@app.get("/notes/<int:note_id>")
def get_note(note_id):
    note = find_note(note_id)
    if note is None:
        abort(404)
    return jsonify(note)


@app.put("/notes/<int:note_id>")
def upgrade_note(note_id):
    note = find_note(note_id)
    if note is None:
        abort(404)
    data = request.get_json(silent=True)

    if not isinstance(data, dict):
        return jsonify(error="JSON object required"), 400

    text = data.get("text")
    author = data.get("author")

    if not isinstance(text, str) or not text.strip():
        return jsonify(error="field 'text' (non-empty string) is required"), 400

    if not isinstance(author, str) or not author.strip():
        return jsonify(error="field 'author' (non-empty string) is required"), 400

    note["text"] = text.strip()
    note["author"] = author.strip()
    return jsonify(note), 200


@app.patch("/notes/<int:note_id>")
def update_note(note_id):
    note = find_note(note_id)
    if note is None:
        abort(404)
    data = request.get_json(silent=True)

    if not isinstance(data, dict):
        return jsonify(error="JSON object required"), 400
    author = None
    text = None

    if "text" in data:
        text = data.get("text")
        if not isinstance(text, str) or not text.strip():
            return jsonify(error="field 'text' (non-empty string) is required"), 400
        note["text"] = text.strip()

    if "author" in data:
        author = data.get("author")
        if not isinstance(author, str) or not author.strip():
            return jsonify(error="field 'author' (non-empty string) is required"), 400
        note["author"] = author.strip()

    if not author and not text:
        return jsonify(error="field 'author' (non-empty string) is required"), 400

    return jsonify(note), 200


@app.delete("/notes/<int:note_id>")
def delete_note(note_id):
    note = find_note(note_id)
    if note is None:
        abort(404)
    notes.remove(note)
    return "", 204


@app.errorhandler(404)
def not_found(error):
    return jsonify(error="not found"), 404


@app.errorhandler(405)
def method_not_allowed(error):
    return jsonify(error="method not allowed"), 405


if __name__ == "__main__":
    app.run(debug=True)