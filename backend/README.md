# Replio (backend)

AI-powered customer reply assistant for small businesses. This is the Flask API.

## Run it

1. In XAMPP, start Apache and MySQL, then create an empty database called `replio` in phpMyAdmin.
2. `python -m venv venv`, activate it, then `pip install -r requirements.txt`.
3. Copy `.env.example` to `.env` and set `JWT_SECRET_KEY` to a long random string.
4. `python app.py` (tables are created automatically). Check `http://localhost:5000/api/health`.
5. `python -m pytest` runs the tests (they use a temporary in-memory database).

## AI modes

- `AI_MOCK_MODE=true` (default): replies come from a built-in offline mock, so you can build and test with no internet or API key.
- `AI_MOCK_MODE=false`: set `OPENROUTER_API_KEY` and `OPENROUTER_MODEL` in `.env` to use the real model.

## How a reply works

1. The customer message is matched against the business's FAQs (simple keyword retrieval, no model training).
2. The AI answers only from the business details and the matched FAQs. It is told never to invent details.
3. If the answer is missing, the enquiry is **Flagged** with a polite holding reply.
4. The owner adds the answer (`/answer`). It is saved to the FAQs, so similar enquiries are answered next time.
5. Drafts are **Pending** until the owner reviews/edits and marks them **Answered**.

## Endpoints

| Method | Path | Notes |
|---|---|---|
| POST | /api/auth/register | email, password (8+ chars), business_name |
| POST | /api/auth/login | returns a token; send it as `Authorization: Bearer <token>` |
| GET/PUT | /api/business | name, type, hours, contact, tone (friendly/formal) |
| GET/POST | /api/faqs | the business knowledge base |
| PUT/DELETE | /api/faqs/<id> | owner's own FAQs only |
| POST | /api/enquiries | `customer_message`; saves it and drafts a reply |
| GET | /api/enquiries | optional `?status=Pending/Answered/Flagged` |
| GET/PATCH | /api/enquiries/<id> | PATCH: edit `reply`, set `status` to "Answered" |
| POST | /api/enquiries/<id>/answer | owner's `answer` (+ optional reworded `question`), saved to the FAQs |
| POST | /api/enquiries/<id>/regenerate | draft the reply again (e.g. after the AI was unavailable) |
| GET | /api/dashboard | enquiry counts by status |

Passwords are hashed, every query is scoped to the logged-in owner, and secrets live in `.env` (git-ignored).
