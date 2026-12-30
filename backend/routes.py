import os
import re
import time

from flask import Blueprint, current_app, jsonify, request
from flask_jwt_extended import create_access_token, get_jwt_identity, jwt_required
from itsdangerous import BadSignature, SignatureExpired, URLSafeTimedSerializer
from werkzeug.security import check_password_hash, generate_password_hash

from ai import AIError, generate_reply
from mailer import MailError, send_email
from models import STATUSES, Business, Enquiry, Faq, User, db, utcnow

api = Blueprint("api", __name__)

EMAIL_RE = re.compile(r"^[^@\s]+@[^@\s]+\.[^@\s]+$")
TONES = ("friendly", "formal")
VERIFY_MAX_AGE = 60 * 60 * 24  # verification links last 24 hours


def error(message, status=400):
    return jsonify(error=message), status


def text_field(data, key, max_len, required=False):
    """Return a cleaned string from the JSON body, or None if missing/invalid."""
    value = data.get(key)
    if not isinstance(value, str):
        return None
    value = value.strip()
    if required and not value:
        return None
    return value[:max_len]


def current_business():
    """The logged-in owner's business. Every query below filters by this,
    so one owner can never read or change another owner's data."""
    user_id = int(get_jwt_identity())
    return Business.query.filter_by(user_id=user_id).first_or_404()


def current_user():
    return db.get_or_404(User, int(get_jwt_identity()))


def require_verified_email():
    """AI calls cost money, so only owners with a verified email may use them.
    Returns an error response to send back, or None if the owner is verified."""
    if not current_user().email_verified:
        return error("Please verify your email before drafting replies. Check your inbox for the link.", 403)
    return None


def _serializer():
    return URLSafeTimedSerializer(current_app.config["JWT_SECRET_KEY"], salt="verify-email")


def verification_token(user):
    return _serializer().dumps({"uid": user.id, "email": user.email})


def cooldown_left(user):
    sent = current_app.extensions.setdefault("verification_sent", {})
    wait = current_app.config.get("VERIFICATION_COOLDOWN_SECONDS", 60)
    return max(0, int(sent.get(user.id, 0) + wait - time.time()))


def send_verification_email(user):
    base = os.getenv("FRONTEND_URL", "http://localhost:3000").rstrip("/")
    link = f"{base}/verify?token={verification_token(user)}"
    send_email(
        user.email,
        "Verify your Replio email",
        "Hi,\n\nPlease confirm your email address to start using Replio:\n\n"
        f"{link}\n\nThis link expires in 24 hours. If you did not create a Replio account, "
        "you can ignore this email.",
    )
    current_app.extensions.setdefault("verification_sent", {})[user.id] = time.time()


@api.get("/health")
def health():
    return jsonify(status="ok")


# ---------- Auth ----------

@api.post("/auth/register")
def register():
    data = request.get_json(silent=True) or {}
    email = (text_field(data, "email", 255) or "").lower()
    password = data.get("password") if isinstance(data.get("password"), str) else ""
    business_name = text_field(data, "business_name", 150, required=True)

    if not EMAIL_RE.match(email):
        return error("A valid email is required.")
    if len(password) < 8:
        return error("Password must be at least 8 characters.")
    if not business_name:
        return error("Business name is required.")
    if User.query.filter_by(email=email).first():
        return error("That email is already registered.", 409)

    user = User(email=email, password_hash=generate_password_hash(password))
    db.session.add(user)
    db.session.flush()
    db.session.add(Business(user_id=user.id, name=business_name))
    db.session.commit()

    result = {"token": create_access_token(identity=str(user.id)), "email_verified": False}
    try:
        send_verification_email(user)
    except MailError:
        result["warning"] = "Account created, but the verification email could not be sent. Use Resend."
    return jsonify(result), 201


@api.post("/auth/login")
def login():
    data = request.get_json(silent=True) or {}
    email = (text_field(data, "email", 255) or "").lower()
    password = data.get("password") if isinstance(data.get("password"), str) else ""

    user = User.query.filter_by(email=email).first()
    # Same message for both failures so attackers can't discover which emails exist.
    if not user or not check_password_hash(user.password_hash, password):
        return error("Invalid email or password.", 401)
    return jsonify(token=create_access_token(identity=str(user.id)))


@api.get("/auth/me")
@jwt_required()
def me():
    user = current_user()
    return jsonify(email=user.email, email_verified=user.email_verified)


@api.post("/auth/verify-email")
def verify_email():
    data = request.get_json(silent=True) or {}
    token = data.get("token")
    if not isinstance(token, str) or not token:
        return error("Verification token is required.")
    try:
        payload = _serializer().loads(token, max_age=VERIFY_MAX_AGE)
    except SignatureExpired:
        return error("This verification link has expired. Log in and request a new one.")
    except BadSignature:
        return error("This verification link is not valid.")

    user = db.session.get(User, payload.get("uid")) if isinstance(payload, dict) else None
    if not user or user.email != payload.get("email"):
        return error("This verification link is not valid.")
    user.email_verified = True
    db.session.commit()
    return jsonify(message="Email verified.", email_verified=True)


@api.post("/auth/resend-verification")
@jwt_required()
def resend_verification():
    user = current_user()
    if user.email_verified:
        return error("Your email is already verified.", 409)
    wait = cooldown_left(user)
    if wait:
        return error(f"Please wait {wait} seconds before requesting another email.", 429)
    try:
        send_verification_email(user)
    except MailError as exc:
        return error(str(exc), 503)
    return jsonify(message="Verification email sent. Check your inbox.")


@api.post("/auth/change-password")
@jwt_required()
def change_password():
    user = current_user()
    data = request.get_json(silent=True) or {}
    current = data.get("current_password") if isinstance(data.get("current_password"), str) else ""
    new = data.get("new_password") if isinstance(data.get("new_password"), str) else ""

    # 400, not 401: the frontend treats 401 as an expired session and logs out.
    if not check_password_hash(user.password_hash, current):
        return error("Current password is incorrect.")
    if len(new) < 8:
        return error("New password must be at least 8 characters.")
    if new == current:
        return error("Choose a password different from your current one.")
    user.password_hash = generate_password_hash(new)
    db.session.commit()
    return jsonify(message="Password updated.")


# ---------- Business profile ----------

@api.get("/business")
@jwt_required()
def get_business():
    return jsonify(current_business().to_dict())


@api.put("/business")
@jwt_required()
def update_business():
    business = current_business()
    data = request.get_json(silent=True) or {}

    name = text_field(data, "name", 150)
    if name is not None:
        if not name:
            return error("Business name cannot be empty.")
        business.name = name
    for key, max_len in (("type", 100), ("hours", 255), ("contact", 255)):
        value = text_field(data, key, max_len)
        if value is not None:
            setattr(business, key, value)
    if "tone" in data:
        if data["tone"] not in TONES:
            return error("Tone must be one of: " + ", ".join(TONES) + ".")
        business.tone = data["tone"]

    db.session.commit()
    return jsonify(business.to_dict())


# ---------- FAQs / knowledge base ----------

@api.get("/faqs")
@jwt_required()
def list_faqs():
    faqs = Faq.query.filter_by(business_id=current_business().id).order_by(Faq.id).all()
    return jsonify([f.to_dict() for f in faqs])


@api.post("/faqs")
@jwt_required()
def create_faq():
    data = request.get_json(silent=True) or {}
    question = text_field(data, "question", 500, required=True)
    answer = text_field(data, "answer", 2000, required=True)
    if not question or not answer:
        return error("Both question and answer are required.")

    faq = Faq(business_id=current_business().id, question=question, answer=answer)
    db.session.add(faq)
    db.session.commit()
    return jsonify(faq.to_dict()), 201


@api.put("/faqs/<int:faq_id>")
@jwt_required()
def update_faq(faq_id):
    faq = Faq.query.filter_by(id=faq_id, business_id=current_business().id).first_or_404()
    data = request.get_json(silent=True) or {}

    question = text_field(data, "question", 500)
    answer = text_field(data, "answer", 2000)
    if question is not None:
        if not question:
            return error("Question cannot be empty.")
        faq.question = question
    if answer is not None:
        if not answer:
            return error("Answer cannot be empty.")
        faq.answer = answer

    db.session.commit()
    return jsonify(faq.to_dict())


@api.delete("/faqs/<int:faq_id>")
@jwt_required()
def delete_faq(faq_id):
    faq = Faq.query.filter_by(id=faq_id, business_id=current_business().id).first_or_404()
    db.session.delete(faq)
    db.session.commit()
    return "", 204


# ---------- Enquiries ----------

@api.get("/enquiries")
@jwt_required()
def list_enquiries():
    query = Enquiry.query.filter_by(business_id=current_business().id)
    status = request.args.get("status")
    if status:
        if status not in STATUSES:
            return error("Status must be one of: " + ", ".join(STATUSES) + ".")
        query = query.filter_by(status=status)
    enquiries = query.order_by(Enquiry.created_at.desc()).all()
    return jsonify([e.to_dict() for e in enquiries])


def get_enquiry(enquiry_id):
    return Enquiry.query.filter_by(id=enquiry_id, business_id=current_business().id).first_or_404()


def draft_reply(business, enquiry):
    """Ask the AI for a reply. Flagged = the owner must supply the answer."""
    faqs = Faq.query.filter_by(business_id=business.id).all()
    result = generate_reply(business, enquiry.customer_message, faqs)
    enquiry.ai_reply = result["reply"]
    enquiry.status = "Flagged" if result["needs_owner"] else "Pending"
    enquiry.resolved_at = None


def enquiry_json(enquiry, warning=None):
    data = enquiry.to_dict()
    if warning:
        data["warning"] = warning
    return data


@api.post("/enquiries")
@jwt_required()
def create_enquiry():
    blocked = require_verified_email()
    if blocked:
        return blocked
    business = current_business()
    data = request.get_json(silent=True) or {}
    message = text_field(data, "customer_message", 2000, required=True)
    if not message:
        return error("customer_message is required.")

    enquiry = Enquiry(business_id=business.id, customer_message=message)
    db.session.add(enquiry)
    db.session.commit()  # saved first, so a failed AI call never loses the enquiry

    warning = None
    try:
        draft_reply(business, enquiry)
        db.session.commit()
    except AIError as exc:
        warning = f"{exc} The enquiry was saved as Pending; try regenerating later."
    return jsonify(enquiry_json(enquiry, warning)), 201


@api.get("/enquiries/<int:enquiry_id>")
@jwt_required()
def read_enquiry(enquiry_id):
    return jsonify(get_enquiry(enquiry_id).to_dict())


@api.patch("/enquiries/<int:enquiry_id>")
@jwt_required()
def update_enquiry(enquiry_id):
    """Owner reviews/edits the reply and can mark it Answered."""
    enquiry = get_enquiry(enquiry_id)
    data = request.get_json(silent=True) or {}

    reply = text_field(data, "reply", 4000)
    if reply is not None:
        if not reply:
            return error("Reply cannot be empty.")
        enquiry.ai_reply = reply
    if "status" in data:
        if data["status"] != "Answered":
            return error('Status can only be set to "Answered".')
        if not enquiry.ai_reply:
            return error("Add a reply before marking this as answered.")
        enquiry.status = "Answered"
        enquiry.resolved_at = utcnow()

    db.session.commit()
    return jsonify(enquiry.to_dict())


@api.post("/enquiries/<int:enquiry_id>/regenerate")
@jwt_required()
def regenerate_enquiry(enquiry_id):
    blocked = require_verified_email()
    if blocked:
        return blocked
    enquiry = get_enquiry(enquiry_id)
    if enquiry.status == "Answered":
        return error("This enquiry is already answered.", 409)
    try:
        draft_reply(current_business(), enquiry)
    except AIError as exc:
        return error(str(exc), 503)
    db.session.commit()
    return jsonify(enquiry.to_dict())


@api.post("/enquiries/<int:enquiry_id>/answer")
@jwt_required()
def answer_enquiry(enquiry_id):
    """Owner supplies the missing answer. It is saved to the FAQ so similar
    enquiries are answered automatically later."""
    blocked = require_verified_email()
    if blocked:
        return blocked
    business = current_business()
    enquiry = get_enquiry(enquiry_id)
    if enquiry.status == "Answered":
        return error("This enquiry is already answered.", 409)

    data = request.get_json(silent=True) or {}
    answer = text_field(data, "answer", 2000, required=True)
    if not answer:
        return error("answer is required.")
    # The owner can reword the customer's message into a general question.
    question = text_field(data, "question", 500) or enquiry.customer_message[:500]

    db.session.add(Faq(business_id=business.id, question=question, answer=answer, source="flagged"))
    db.session.commit()

    warning = None
    try:
        draft_reply(business, enquiry)
        db.session.commit()
    except AIError as exc:
        warning = f"The answer was saved to your FAQs, but {exc} Try regenerating later."
    return jsonify(enquiry_json(enquiry, warning)), 201


@api.get("/dashboard")
@jwt_required()
def dashboard():
    rows = (
        db.session.query(Enquiry.status, db.func.count(Enquiry.id))
        .filter(Enquiry.business_id == current_business().id)
        .group_by(Enquiry.status)
        .all()
    )
    counts = dict(rows)
    by_status = {status: counts.get(status, 0) for status in STATUSES}
    return jsonify(total=sum(by_status.values()), by_status=by_status)
