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
- If drafting says "The AI service is unavailable", run `python check_ai.py`. It calls OpenRouter with your settings and prints the exact problem. The backend terminal also logs the reason.

## Email verification

New owners get a verification email (link valid for 24 hours). Until they verify, they can set up their business and FAQs but cannot draft replies, which stops fake sign-ups from using up your AI credits.

- `EMAIL_MODE=console` (default): the email, including the link, is printed in the backend terminal. Works offline and is ideal for demos.
- `EMAIL_MODE=smtp`: sends real emails. Fill in `SMTP_HOST`, `SMTP_PORT`, `SMTP_USER`, `SMTP_PASSWORD` (for Gmail, use an app password) and set `FRONTEND_URL` to where the frontend runs.

**Upgrading an existing database:** this version added a column to `users`. Easiest in development: drop the `replio` tables in phpMyAdmin and restart the app (it recreates them). To keep your data instead, run:

```sql
ALTER TABLE users ADD COLUMN email_verified TINYINT(1) NOT NULL DEFAULT 0;
UPDATE users SET email_verified = 1;  -- marks your existing test accounts as verified
```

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
| GET | /api/auth/me | email and whether it is verified |
| POST | /api/auth/verify-email | `token` from the emailed link |
| POST | /api/auth/resend-verification | 60-second cooldown between emails |
| POST | /api/auth/change-password | `current_password`, `new_password` (other logged-in devices stay signed in until their token expires) |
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
