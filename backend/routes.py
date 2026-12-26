import re

from flask import Blueprint, jsonify, request
from flask_jwt_extended import create_access_token, get_jwt_identity, jwt_required
from werkzeug.security import check_password_hash, generate_password_hash

from ai import AIError, generate_reply
from models import STATUSES, Business, Enquiry, Faq, User, db, utcnow

api = Blueprint("api", __name__)

EMAIL_RE = re.compile(r"^[^@\s]+@[^@\s]+\.[^@\s]+$")
TONES = ("friendly", "formal")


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
    return jsonify(token=create_access_token(identity=str(user.id))), 201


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
