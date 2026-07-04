"""
Async Job Manager for Content Generation
Handles background processing and concurrent request handling
"""
import asyncio
import uuid
from datetime import datetime
from typing import Dict, Any, Optional
from enum import Enum
import json
import logging

logger = logging.getLogger(__name__)

class JobStatus(str, Enum):
    QUEUED = "queued"
    PROCESSING = "processing"
    COMPLETED = "completed"
    FAILED = "failed"
    CANCELLED = "cancelled"

class ContentGenerationJob:
    def __init__(self, job_id: str, request_data: Dict[str, Any]):
        self.job_id = job_id
        self.request_data = request_data
        self.status = JobStatus.QUEUED
        self.progress = 0  # 0-100%
        self.current_step = "Initializing..."
        self.result = None
        self.error = None
        self.created_at = datetime.now()
        self.started_at = None
        self.completed_at = None
        self.total_topics = 0
        self.processed_topics = 0
        
    def to_dict(self) -> Dict[str, Any]:
        return {
            "job_id": self.job_id,
            "status": self.status.value,
            "progress": self.progress,
            "current_step": self.current_step,
            "created_at": self.created_at.isoformat(),
            "started_at": self.started_at.isoformat() if self.started_at else None,
            "completed_at": self.completed_at.isoformat() if self.completed_at else None,
            "total_topics": self.total_topics,
            "processed_topics": self.processed_topics,
            "has_result": self.result is not None,
            "error": self.error
        }

class AsyncJobManager:
    def __init__(self, max_concurrent_jobs: int = 3):
        """
        Initialize async job manager
        
        Args:
            max_concurrent_jobs: Maximum number of jobs to process simultaneously
        """
        self.jobs: Dict[str, ContentGenerationJob] = {}
        self.max_concurrent_jobs = max_concurrent_jobs
        self.active_jobs = 0
        self.job_queue = asyncio.Queue()
        self._processing_task = None
        
    async def start(self):
        """Start the job processor"""
        if self._processing_task is None:
            self._processing_task = asyncio.create_task(self._process_jobs())
            logger.info(f"🚀 Async job manager started (max concurrent: {self.max_concurrent_jobs})")
    
    async def stop(self):
        """Stop the job processor"""
        if self._processing_task:
            self._processing_task.cancel()
            try:
                await self._processing_task
            except asyncio.CancelledError:
                pass
            logger.info("⏹️ Async job manager stopped")
    
    def create_job(self, request_data: Dict[str, Any]) -> str:
        """
        Create a new job and add to queue
        
        Returns:
            job_id: Unique job identifier
        """
        job_id = str(uuid.uuid4())
        job = ContentGenerationJob(job_id, request_data)
        self.jobs[job_id] = job
        
        # Add to queue for processing
        asyncio.create_task(self.job_queue.put(job_id))
        
        logger.info(f"📝 Created job {job_id} for subject: {request_data.get('subject_name', 'Unknown')}")
        return job_id
    
    def get_job(self, job_id: str) -> Optional[ContentGenerationJob]:
        """Get job by ID"""
        return self.jobs.get(job_id)
    
    def get_job_status(self, job_id: str) -> Optional[Dict[str, Any]]:
        """Get job status as dict"""
        job = self.get_job(job_id)
        return job.to_dict() if job else None
    
    def get_job_result(self, job_id: str) -> Optional[Any]:
        """Get job result if completed"""
        job = self.get_job(job_id)
        if job and job.status == JobStatus.COMPLETED:
            return job.result
        return None
    
    async def _process_jobs(self):
        """Background task that processes jobs from queue"""
        while True:
            try:
                # Wait for a job to be available
                job_id = await self.job_queue.get()
                
                # Wait if max concurrent jobs reached
                while self.active_jobs >= self.max_concurrent_jobs:
                    await asyncio.sleep(0.5)
                
                # Process job in background
                asyncio.create_task(self._execute_job(job_id))
                
            except asyncio.CancelledError:
                break
            except Exception as e:
                logger.error(f"Error in job processor: {e}")
    
    async def _execute_job(self, job_id: str):
        """Execute a single job"""
        job = self.jobs.get(job_id)
        if not job:
            return
        
        self.active_jobs += 1
        job.status = JobStatus.PROCESSING
        job.started_at = datetime.now()
        
        try:
            logger.info(f"▶️ Processing job {job_id}")
            
            # Import the main generation function
            import sys
            import os
            sys.path.append(os.path.dirname(os.path.dirname(os.path.dirname(__file__))))
            
            # Import request/response models
            from content_generation_api import ContentGenerationRequest, generate_educational_content
            
            # Convert dict to request model
            request = ContentGenerationRequest(**job.request_data)
            
            # Update progress tracking
            original_logger_info = logger.info
            
            def progress_logger(message):
                """Intercept logs to track progress"""
                if "Processing unit:" in message:
                    job.current_step = message
                elif "Processing topic:" in message or "Generating" in message:
                    job.current_step = message
                    # Estimate progress based on logs (rough approximation)
                    if job.total_topics > 0:
                        job.processed_topics += 1
                        job.progress = min(95, int((job.processed_topics / job.total_topics * 100)))
                original_logger_info(message)
            
            # Temporarily override logger
            logger.info = progress_logger
            
            # Execute the actual content generation
            result = await generate_educational_content(request)
            
            # Restore logger
            logger.info = original_logger_info
            
            job.result = result.dict() if hasattr(result, 'dict') else result
            job.status = JobStatus.COMPLETED
            job.progress = 100
            job.current_step = "Completed successfully"
            job.completed_at = datetime.now()
            
            logger.info(f"✅ Job {job_id} completed successfully")
            
        except Exception as e:
            logger.error(f"❌ Job {job_id} failed: {e}")
            job.status = JobStatus.FAILED
            job.error = str(e)
            job.completed_at = datetime.now()
        
        finally:
            self.active_jobs -= 1
    
    def cancel_job(self, job_id: str) -> bool:
        """Cancel a job"""
        job = self.get_job(job_id)
        if job and job.status in [JobStatus.QUEUED, JobStatus.PROCESSING]:
            job.status = JobStatus.CANCELLED
            job.completed_at = datetime.now()
            logger.info(f"🚫 Job {job_id} cancelled")
            return True
        return False
    
    def cleanup_old_jobs(self, max_age_hours: int = 24):
        """Remove old completed/failed jobs"""
        now = datetime.now()
        to_remove = []
        
        for job_id, job in self.jobs.items():
            if job.status in [JobStatus.COMPLETED, JobStatus.FAILED, JobStatus.CANCELLED]:
                if job.completed_at:
                    age = (now - job.completed_at).total_seconds() / 3600
                    if age > max_age_hours:
                        to_remove.append(job_id)
        
        for job_id in to_remove:
            del self.jobs[job_id]
        
        if to_remove:
            logger.info(f"🧹 Cleaned up {len(to_remove)} old jobs")

# Global job manager instance
job_manager = AsyncJobManager(max_concurrent_jobs=3)
