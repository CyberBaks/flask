import time
from flask import Flask, request, jsonify
from flask.views import MethodView

from models import Session, Ad, init_db
from errors import HttpError, register_error_handlers
import sqlalchemy

RETRY_COUNT = 10
RETRY_DELAY = 1

def create_app():
    app = Flask(__name__)
    register_error_handlers(app)

    for attempt in range(RETRY_COUNT):
        try:
            init_db()
            break
        except Exception:
            if attempt == RETRY_COUNT - 1:
                raise
            time.sleep(RETRY_DELAY)

    @app.before_request
    def open_session():
        request.session = Session()

    @app.teardown_request
    def close_session(exc):
        try:
            request.session.close()
        except Exception:
            pass

    def validate_payload(data: dict, partial=False):
        if not isinstance(data, dict):
            raise HttpError(400, "JSON object required")
        required = ["title", "description", "owner"]
        if not partial:
            missing = [f for f in required if f not in data or not isinstance(data[f], str) or not data[f].strip()]
            if missing:
                raise HttpError(400, f"Missing or invalid fields: {', '.join(missing)}")
        else:
            if not any(field in data for field in required):
                raise HttpError(400, "At least one of title, description or owner must be provided for update")
        for k in required:
            if k in data and isinstance(data[k], str):
                data[k] = data[k].strip()

    def get_ad_or_404(ad_id: int):
        ad = request.session.get(Ad, ad_id)
        if ad is None:
            raise HttpError(404, "Ad not found")
        return ad

    class AdView(MethodView):
        def post(self):
            data = request.get_json(silent=True)
            if data is None:
                raise HttpError(400, "Request body must be JSON")
            validate_payload(data)
            ad = Ad(title=data["title"], description=data["description"], owner=data["owner"])
            request.session.add(ad)
            try:
                request.session.commit()
            except sqlalchemy.exc.IntegrityError:
                request.session.rollback()
                raise HttpError(409, "Unable to create ad due to integrity error")
            return jsonify(ad.dict), 201

        def get(self, ad_id):
            ad = get_ad_or_404(ad_id)
            return jsonify(ad.dict)

        def patch(self, ad_id):
            ad = get_ad_or_404(ad_id)
            data = request.get_json(silent=True)
            if data is None:
                raise HttpError(400, "Request body must be JSON")
            validate_payload(data, partial=True)
            if "title" in data:
                ad.title = data["title"]
            if "description" in data:
                ad.description = data["description"]
            if "owner" in data:
                ad.owner = data["owner"]
            try:
                request.session.commit()
            except sqlalchemy.exc.IntegrityError:
                request.session.rollback()
                raise HttpError(409, "Conflict updating ad")
            return jsonify(ad.dict)

        def delete(self, ad_id):
            ad = get_ad_or_404(ad_id)
            request.session.delete(ad)
            request.session.commit()
            return jsonify({"status": "deleted", "id": ad_id})

    ad_view = AdView.as_view("ad_api")
    app.add_url_rule("/api", view_func=ad_view, methods=["POST"])
    app.add_url_rule("/api/<int:ad_id>", view_func=ad_view, methods=["GET", "PATCH", "DELETE"])

    return app

if __name__ == "__main__":
    app = create_app()
    app.run(host="0.0.0.0", debug=False)
