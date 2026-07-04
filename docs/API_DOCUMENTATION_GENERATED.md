# Generated Content API — Postman-friendly endpoints

This document describes two new endpoints added to the StudyPal content API that allow you to fetch generated content directly (without database writes). Both are safe to call from Postman or similar tools. They read the local generated file `generated_content/full_generation_from_parsed.json` and return JSON responses.

## 1) Units summary endpoint

GET /generated/units-summary

Query parameters:
- `subject_name` (string, required) — Subject name (for logging and future use).
- `user_id` (string, optional) — Your user id; it will be echoed in the response so you can correlate Postman requests.

Description:
- Returns a compact summary of the units and topic counts in the generated content.
- Does not write to the database or modify files.

Success response (200):
```json
{
  "success": true,
  "message": "Units summary",
  "user_id": "your_user_id",
  "subject_name": "Mathematical Methods",
  "total_units": 4,
  "total_topics": 12,
  "units": [
    {"name": "Unit 1: Surds, algebra, functions and probability", "topic_count": 5},
    {"name": "Unit 2: Calculus and further functions", "topic_count": 5},
    {"name": "Unit 3: Further calculus and introduction to statistics", "topic_count": 1},
    {"name": "Unit 4: Further calculus, trigonometry and statistics", "topic_count": 1}
  ]
}
```

If no generated file exists the endpoint returns a valid empty summary (200).

Example Postman GET URL (local):
```
http://127.0.0.1:8000/generated/units-summary?subject_name=Mathematical%20Methods&user_id=akton
```

Example Postman GET URL (requested host):
```
http://10.10.7.82:8001/genrated-units-topics?subject_name=Mathematical%20Methods&user_id=akton
```

---

## 2) Full generated JSON for user

GET /generated/full-for-user

Query parameters:
- `user_id` (string, required) — Your user id; it will be echoed and attached to the response payload as `_requested_by_user_id`.

Description:
- Returns the full `generated_content/full_generation_from_parsed.json` content as JSON.
- No DB writes or file modifications are performed.

Success response (200):
- The response body is exactly the parsed JSON content of the file, with the extra top-level key `_requested_by_user_id` added for tracking.

Example Postman GET URL (local):
```
http://127.0.0.1:8000/generated/full-for-user?user_id=akton
```

Example Postman GET URL (requested host):
```
http://10.10.7.82:8001/generate-content?user_id=akton
```

If the generated file is not found, the endpoint returns a 404.

---

## POST endpoints (send request body)

1) POST /generate-content (full generation)

URL (example):
```
http://10.10.7.82:8001/generate-content
```

Body (JSON):
```json
{
  "subject_name": "Mathematical Methods",
  "subject_description": "Senior Mathematical Methods syllabus and resources for comprehensive content generation.",
  "curriculum": "C:\\AK PROJECTS\\UPLOAD FILE STUDY PAL\\snr_maths_methods_25_syll.pdf",
  "notes": [
    "C:\\AK PROJECTS\\UPLOAD FILE STUDY PAL\\math books\\Casio Units 1-2 problems.pdf",
    "C:\\AK PROJECTS\\UPLOAD FILE STUDY PAL\\math books\\Casio Units 3-4 problems.pdf"
  ],
  "exam_papers": []
}
```

Description: runs the full content generation and returns the generated flashcards/quizzes/notes in JSON. The server will NOT write this to the database; the response contains the generated content.

2) POST /generate-units-topics (units/topics only)

URL (example):
```
http://10.10.7.82:8001/generate-units-topics
```

Body: same as the POST /generate-content body shown above.

Description: forces diagnostic-only extraction and returns only the cleaned units and topics (counts and arrays). No DB writes.


## Notes

- Both endpoints assume your API server is running from the project root and that the `generated_content/full_generation_from_parsed.json` file exists (created by `scripts/generate_from_parsed_curriculum.py`).
- They are intentionally lightweight and safe for repeated calls from Postman.
- If you want these endpoints to trigger generation on-demand (instead of serving the existing file), I can add a POST variant that accepts the same body as `/generate-content` and returns generated JSON without DB writes.

---

If you'd like, I can also:
- Add an API key header check for these endpoints,
- Expose them under the `/api` router (e.g., `/api/generated/...`) to match the rest of your API structure,
- Add example Postman collections (JSON) for import.
