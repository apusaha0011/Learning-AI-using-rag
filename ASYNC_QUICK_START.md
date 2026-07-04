# QUICK START - Async Server Usage 🚀

## START SERVER (with auto-reload)
```powershell
.\start_dev_server.ps1
```
✅ Server restarts automatically when you edit code!

---

## OPTION 1: SYNC (Wait for result)
**Use when**: Testing, small requests

```http
POST http://10.10.7.82:8001/generate-content
Content-Type: application/json

{
  "subject_name": "Mathematical Methods",
  "curriculum": "syllabus.pdf",
  "notes": ["book1.pdf"]
}
```
⏱️ Waits 2-5 minutes, returns complete result

---

## OPTION 2: ASYNC (Immediate response) ⭐ RECOMMENDED
**Use when**: Large requests, production, multiple users

### Step 1: Submit Job
```http
POST http://10.10.7.82:8001/generate-content-async

{
  "subject_name": "Mathematical Methods",
  "curriculum": "C:\\AK PROJECTS\\syllabus.pdf",
  "notes": [
    "C:\\AK PROJECTS\\book1.pdf",
    "C:\\AK PROJECTS\\book2.pdf"
  ]
}
```

**Response** (immediate!):
```json
{
  "job_id": "abc-123",
  "status_url": "/job-status/abc-123",
  "result_url": "/job-result/abc-123"
}
```

### Step 2: Check Progress
```http
GET http://10.10.7.82:8001/job-status/abc-123
```

**Response**:
```json
{
  "status": "processing",
  "progress": 45,
  "current_step": "Generating flashcards...",
  "processed_topics": 12,
  "total_topics": 27
}
```

### Step 3: Get Result (when progress=100%)
```http
GET http://10.10.7.82:8001/job-result/abc-123
```

**Response**: Full generated content!

---

## USEFUL ENDPOINTS

### Check Active Jobs
```http
GET http://10.10.7.82:8001/jobs/active
```

### Cancel Job
```http
DELETE http://10.10.7.82:8001/job/abc-123
```

### Cleanup Old Jobs
```http
POST http://10.10.7.82:8001/jobs/cleanup?max_age_hours=24
```

---

## KEY FEATURES

✅ **Auto-Reload**: Edit code → Save → Server restarts automatically  
✅ **Async**: Submit job → Get job_id instantly → Check progress later  
✅ **Concurrent**: Handles 3 requests simultaneously  
✅ **Progress**: Real-time status updates  
✅ **Professional**: Production-ready architecture  

---

## FULL REQUEST EXAMPLE

```json
{
  "subject_name": "Mathematical Methods",
  "subject_description": "VCE Mathematical Methods Units 1-4",
  "curriculum": "C:\\AK PROJECTS\\UPLOAD FILE STUDY PAL\\snr_maths_methods_25_syll.pdf",
  "notes": [
    "C:\\AK PROJECTS\\UPLOAD FILE STUDY PAL\\math books\\Jacaranda Maths Methods - 11.pdf",
    "C:\\AK PROJECTS\\UPLOAD FILE STUDY PAL\\math books\\Math Methods Year 11 Cambridge.pdf",
    "C:\\AK PROJECTS\\UPLOAD FILE STUDY PAL\\math books\\Derivative of a function questions.pdf"
  ],
  "exam_papers": [
    "C:\\AK PROJECTS\\UPLOAD FILE STUDY PAL\\snr_maths_methods_24_ea_p1_mc_question.pdf",
    "C:\\AK PROJECTS\\UPLOAD FILE STUDY PAL\\snr_maths_methods_24_ea_p2_question_response.pdf"
  ],
  "generation_config": {
    "flashcards_per_topic": 15,
    "quiz_questions_per_topic": 20,
    "generate_notes": true,
    "generate_flashcards": true,
    "generate_quizzes": true
  }
}
```

---

## WHAT CHANGED

**Before**: One request at a time, manual restart  
**After**: 3 concurrent requests, auto-reload, async processing  

🚀 **YOUR SERVER IS NOW PROFESSIONAL!**
