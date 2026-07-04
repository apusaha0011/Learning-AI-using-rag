import requests
from pymongo import MongoClient
import time

import os

API_BASE = "http://localhost:8000"

def check_environment():
    """Check if required environment variables are set"""
    if not os.getenv('OPENAI_API_KEY'):
        print("⚠️  Warning: OPENAI_API_KEY environment variable not set.")
        print("   AI content generation may use fallback content instead of OpenAI.")
        return False
    else:
        print("✅ OpenAI API key found in environment")
        return True

def check_server_connection():
    """Check if the FastAPI server is running"""
    try:
        response = requests.get(f"{API_BASE}/docs", timeout=5)
        if response.status_code == 200:
            print("✅ FastAPI server is running")
            return True
    except requests.exceptions.RequestException:
        pass
    
    print("❌ FastAPI server is not responding")
    print("   Please start the server with: uvicorn main:app --reload")
    return False

def safe_request(method, url, **kwargs):
    """Make a safe HTTP request with error handling"""
    try:
        if method.lower() == 'get':
            response = requests.get(url, timeout=10, **kwargs)
        elif method.lower() == 'post':
            response = requests.post(url, timeout=30, **kwargs)
        else:
            raise ValueError(f"Unsupported method: {method}")
        
        return response.json()
    except requests.exceptions.ConnectionError:
        print(f"❌ Connection lost to server at {url}")
        print("   The FastAPI server may have stopped. Please restart it.")
        return {"error": "connection_lost"}
    except requests.exceptions.Timeout:
        print(f"⏱️  Request timeout for {url}")
        return {"error": "timeout"}
    except requests.exceptions.RequestException as e:
        print(f"❌ Request error for {url}: {e}")
        return {"error": str(e)}
    except Exception as e:
        print(f"❌ Unexpected error: {e}")
        return {"error": str(e)}

def upload_document(file_path, metadata):
    print("Uploading document...")
    files = {'file': open(file_path, 'rb')}
    result = safe_request('post', f"{API_BASE}/admin/upload", files=files, data=metadata)
    if "error" in result:
        print(f"Upload failed: {result['error']}")
        return result
    print("Upload response:", result)
    return result

def check_vector_db_status(subject_id):
    print("Checking vector DB status...")
    result = safe_request('get', f"{API_BASE}/admin/vector-db-status/{subject_id}")
    if "error" in result:
        print(f"Vector DB status check failed: {result['error']}")
        return result
    print("Vector DB status:", result)
    return result

def trigger_content_generation(subject_name, class_id, file_type="curriculum"):
    print("Triggering content generation...")
    payload = {
        "subject_name": subject_name,
        "class_id": class_id,
        "questions_per_topic": 20,
        "flashcards_per_topic": 15,
        "difficulty_level": "mixed",
        "additional_context": ""
    }
    result = safe_request('post', f"{API_BASE}/admin/generate-complete-content", data=payload)
    if "error" in result:
        print(f"Content generation failed: {result['error']}")
        return result
    print("Content generation response:", result)
    return result

def check_generation_status(subject_id):
    print("Checking generation status...")
    result = safe_request('get', f"{API_BASE}/admin/content-generation-status/{subject_id}")
    if "error" in result:
        print(f"Status check failed: {result['error']}")
        return result
    print("Generation status:", result)
    return result

def get_all_content(subject_id):
    print("Retrieving all generated content...")
    result = safe_request('get', f"{API_BASE}/admin/subject-complete-content/{subject_id}")
    if "error" in result:
        print(f"Content retrieval failed: {result['error']}")
        return result
    print("All content response:", result)
    return result

def main():
    # Check environment setup
    print("=== StudyPal RAG Pipeline Test ===")
    check_environment()
    
    # Check server connection
    if not check_server_connection():
        print("\n❌ Cannot proceed without server connection.")
        return
    
    print()
    
    # Step 1: Get user input for dynamic values
    def get_input(prompt, default):
        value = input(f"{prompt} (default: {default}): ").strip()
        return value if value else default

    file_path = get_input("Enter curriculum file path", "sample_curriculum.txt")
    reference_book_path = get_input("Enter reference book file path", "reference_book.txt")
    class_id = get_input("Enter class ID", "grade12")
    subject_id = get_input("Enter subject ID", "math_methods")
    subject_name = get_input("Enter subject name", "Mathematical Methods")
    file_type = get_input("Enter file type", "curriculum")

    # Step 0: Ensure subject exists in MongoDB
    mongo_uri = input("Enter MongoDB connection string (default: mongodb+srv://study:studyx@mybackend.ipqua.mongodb.net/StudyPal): ") or "mongodb+srv://study:studyx@mybackend.ipqua.mongodb.net/StudyPal"
    db_name = input("Enter MongoDB database name (default: StudyPal): ") or "StudyPal"
    client = MongoClient(mongo_uri)
    db = client[db_name]
    # Insert subject if not exists
    subject_doc = db.subjects.find_one({"name": subject_name, "classId": class_id})
    if not subject_doc:
        db.subjects.insert_one({
            "name": subject_name,
            "classId": class_id,
            "description": f"{subject_name} curriculum for {class_id}",
            "createdAt": "2025-09-21T00:00:00Z"
        })
        print(f"Inserted subject '{subject_name}' for class '{class_id}' into MongoDB.")
    else:
        print(f"Subject '{subject_name}' for class '{class_id}' already exists in MongoDB.")

    metadata = {
        "class_id": class_id,
        "subject_id": subject_id,
        "file_type": file_type
    }
    upload_result = upload_document(file_path, metadata)
    if "error" in upload_result:
        print("❌ Upload failed. Cannot proceed.")
        return
    
    subject_id = upload_result.get("subject_id") or subject_id

    # Also upload reference book if provided
    if reference_book_path and reference_book_path != "reference_book.txt" or reference_book_path == "reference_book.txt":
        print("Uploading reference book...")
        ref_metadata = {
            "class_id": class_id,
            "subject_id": subject_id,
            "file_type": "reference_book"
        }
        ref_upload_result = upload_document(reference_book_path, ref_metadata)
        if "error" not in ref_upload_result:
            print("Reference book upload:", ref_upload_result)
        else:
            print(f"⚠️  Reference book upload failed: {ref_upload_result['error']}")

    # Step 2: Confirm chunking/embedding in vector DB
    vector_status = check_vector_db_status(subject_id)

    # Step 3: Trigger RAG content generation
    subject_name = upload_result.get("subject_name") or subject_name
    gen_result = trigger_content_generation(subject_name, class_id, file_type=file_type)
    
    if "error" in gen_result:
        print("❌ Content generation failed. Cannot proceed.")
        return

    # Use the actual MongoDB ObjectId for status/content polling
    actual_subject_id = gen_result.get("subject_id", subject_id)

    # Step 4: Poll for generation status
    print("\nWaiting for content generation to complete...")
    for attempt in range(24):
        status = check_generation_status(actual_subject_id)
        
        # Handle connection errors
        if "error" in status:
            if status["error"] == "connection_lost":
                print("❌ Lost connection to server. Exiting...")
                return
            elif status["error"] == "timeout":
                print("⏱️  Request timed out, retrying...")
                time.sleep(5)
                continue
            else:
                print(f"❌ Error checking status: {status['error']}")
                time.sleep(5)
                continue
        
        # Check status
        if status.get("status") == "completed":
            print("Content generation completed!")
            break
        elif status.get("status") == "in_progress":
            print("Content generation still in progress...")
        elif status.get("status") == "not_found":
            print("No generation history found yet. Waiting...")
        else:
            print(f"Unknown status: {status.get('status')}")
        
        time.sleep(5)
    else:
        print("Content generation not completed after waiting.")

    # Step 5: Retrieve all generated content
    all_content = get_all_content(actual_subject_id)
    
    # Handle retrieval errors
    if "error" in all_content:
        print(f"❌ Failed to retrieve content: {all_content['error']}")
        return

    # Step 6: Print summary
    print("\nSummary:")
    print("Topics:", len(all_content.get("topics", [])))
    
    # Count actual content items
    total_flashcards = 0
    total_quizzes = 0
    total_notes = 0
    
    for topic in all_content.get("topics", []):
        topic_flashcards = len(topic.get("flashcards", []))
        topic_quizzes = len(topic.get("quizzes", []))
        topic_notes = len(topic.get("notes", []))
        
        total_flashcards += topic_flashcards
        total_quizzes += topic_quizzes
        total_notes += topic_notes
        
        print(f"  Topic: {topic.get('name', 'Unknown')}")
        print(f"    Flashcards: {topic_flashcards}")
        print(f"    Quizzes: {topic_quizzes}")
        print(f"    Notes: {topic_notes}")
    
    print(f"\nTotal Content Generated:")
    print(f"  Flashcards: {total_flashcards}")
    print(f"  Quizzes: {total_quizzes}")
    print(f"  Notes: {total_notes}")
    print("Vector DB chunks:", vector_status.get("chunks", 0))
    
    # Check if content is actually populated
    if total_flashcards > 0 and total_quizzes > 0 and total_notes > 0:
        print("\n✅ RAG Pipeline completed successfully with all content types generated!")
    else:
        print("\n⚠️  RAG Pipeline completed but some content may be empty. Check logs for details.")

if __name__ == "__main__":
    main()