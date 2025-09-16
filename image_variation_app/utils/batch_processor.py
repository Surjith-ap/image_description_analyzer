import asyncio
import time
import uuid
from datetime import datetime
from enum import Enum
from dataclasses import dataclass, asdict
from typing import List, Dict, Optional, Callable
import json
import os

class JobStatus(Enum):
    PENDING = "pending"
    RUNNING = "running"
    COMPLETED = "completed"
    FAILED = "failed"
    CANCELLED = "cancelled"

@dataclass
class BatchJob:
    """Represents a batch processing job."""
    id: str
    image_path: str
    prompts: List[str]
    status: JobStatus
    created_at: datetime
    started_at: Optional[datetime] = None
    completed_at: Optional[datetime] = None
    progress: int = 0
    total_items: int = 0
    results: List[Dict] = None
    error_message: Optional[str] = None
    
    def __post_init__(self):
        if self.results is None:
            self.results = []
        self.total_items = len(self.prompts)

class BatchProcessor:
    """Advanced batch processing engine for image variations."""
    
    def __init__(self, ai_client, max_concurrent_jobs=3, max_retries=3):
        self.ai_client = ai_client
        self.max_concurrent_jobs = max_concurrent_jobs
        self.max_retries = max_retries
        self.jobs: Dict[str, BatchJob] = {}
        self.active_jobs: Dict[str, asyncio.Task] = {}
        self.job_queue: List[str] = []
        self.progress_callbacks: Dict[str, Callable] = {}
        
        # Persistence
        self.jobs_file = 'batch_jobs.json'
        self.load_jobs()
    
    def create_job(self, image_path: str, prompts: List[str]) -> str:
        """Create a new batch processing job."""
        job_id = str(uuid.uuid4())
        
        job = BatchJob(
            id=job_id,
            image_path=image_path,
            prompts=prompts,
            status=JobStatus.PENDING,
            created_at=datetime.now()
        )
        
        self.jobs[job_id] = job
        self.job_queue.append(job_id)
        self.save_jobs()
        
        return job_id
    
    def start_job(self, job_id: str, progress_callback: Optional[Callable] = None) -> bool:
        """Start processing a job."""
        if job_id not in self.jobs:
            return False
        
        job = self.jobs[job_id]
        if job.status != JobStatus.PENDING:
            return False
        
        # Check if we have capacity
        if len(self.active_jobs) >= self.max_concurrent_jobs:
            return False
        
        # Set progress callback
        if progress_callback:
            self.progress_callbacks[job_id] = progress_callback
        
        # Start the job
        job.status = JobStatus.RUNNING
        job.started_at = datetime.now()
        
        # Create async task
        task = asyncio.create_task(self._process_job(job_id))
        self.active_jobs[job_id] = task
        
        self.save_jobs()
        return True
    
    async def _process_job(self, job_id: str):
        """Process a batch job asynchronously."""
        job = self.jobs[job_id]
        
        try:
            for i, prompt in enumerate(job.prompts):
                if job.status == JobStatus.CANCELLED:
                    break
                
                # Process single variation with retry logic
                result = await self._process_single_variation(
                    job.image_path, 
                    prompt, 
                    max_retries=self.max_retries
                )
                
                job.results.append(result)
                job.progress = i + 1
                
                # Call progress callback
                if job_id in self.progress_callbacks:
                    try:
                        self.progress_callbacks[job_id](job.progress, job.total_items, result)
                    except Exception as e:
                        print(f"Progress callback error: {e}")
                
                # Save progress
                self.save_jobs()
                
                # Small delay to prevent API rate limiting
                await asyncio.sleep(0.5)
            
            # Mark as completed
            if job.status != JobStatus.CANCELLED:
                job.status = JobStatus.COMPLETED
                job.completed_at = datetime.now()
            
        except Exception as e:
            job.status = JobStatus.FAILED
            job.error_message = str(e)
            job.completed_at = datetime.now()
        
        finally:
            # Clean up
            if job_id in self.active_jobs:
                del self.active_jobs[job_id]
            if job_id in self.progress_callbacks:
                del self.progress_callbacks[job_id]
            
            self.save_jobs()
    
    async def _process_single_variation(self, image_path: str, prompt: str, max_retries: int = 3) -> Dict:
        """Process a single variation with retry logic."""
        last_error = None
        
        for attempt in range(max_retries):
            try:
                result = self.ai_client.generate_image_variation(image_path, prompt)
                
                if result.get('success'):
                    return {
                        'prompt': prompt,
                        'success': True,
                        'description': result.get('description', ''),
                        'attempt': attempt + 1,
                        'processed_at': datetime.now().isoformat()
                    }
                else:
                    last_error = result.get('error', 'Unknown error')
                    
            except Exception as e:
                last_error = str(e)
            
            # Wait before retry (exponential backoff)
            if attempt < max_retries - 1:
                await asyncio.sleep(2 ** attempt)
        
        return {
            'prompt': prompt,
            'success': False,
            'error': last_error,
            'attempts': max_retries,
            'failed_at': datetime.now().isoformat()
        }
    
    def get_job_status(self, job_id: str) -> Optional[Dict]:
        """Get current status of a job."""
        if job_id not in self.jobs:
            return None
        
        job = self.jobs[job_id]
        return {
            'id': job.id,
            'status': job.status.value,
            'progress': job.progress,
            'total_items': job.total_items,
            'created_at': job.created_at.isoformat(),
            'started_at': job.started_at.isoformat() if job.started_at else None,
            'completed_at': job.completed_at.isoformat() if job.completed_at else None,
            'results_count': len(job.results),
            'error_message': job.error_message
        }
    
    def get_job_results(self, job_id: str) -> Optional[List[Dict]]:
        """Get results of a completed job."""
        if job_id not in self.jobs:
            return None
        
        return self.jobs[job_id].results
    
    def cancel_job(self, job_id: str) -> bool:
        """Cancel a running job."""
        if job_id not in self.jobs:
            return False
        
        job = self.jobs[job_id]
        
        if job.status == JobStatus.RUNNING:
            job.status = JobStatus.CANCELLED
            
            # Cancel the task if it's running
            if job_id in self.active_jobs:
                self.active_jobs[job_id].cancel()
            
            self.save_jobs()
            return True
        
        return False
    
    def cleanup_old_jobs(self, days: int = 7):
        """Clean up jobs older than specified days."""
        cutoff_date = datetime.now() - timedelta(days=days)
        
        jobs_to_remove = []
        for job_id, job in self.jobs.items():
            if job.created_at < cutoff_date and job.status in [JobStatus.COMPLETED, JobStatus.FAILED, JobStatus.CANCELLED]:
                jobs_to_remove.append(job_id)
        
        for job_id in jobs_to_remove:
            del self.jobs[job_id]
        
        if jobs_to_remove:
            self.save_jobs()
        
        return len(jobs_to_remove)
    
    def get_queue_status(self) -> Dict:
        """Get overall queue status."""
        status_counts = {}
        for status in JobStatus:
            status_counts[status.value] = 0
        
        for job in self.jobs.values():
            status_counts[job.status.value] += 1
        
        return {
            'total_jobs': len(self.jobs),
            'active_jobs': len(self.active_jobs),
            'queue_length': len(self.job_queue),
            'status_breakdown': status_counts
        }
    
    def save_jobs(self):
        """Save jobs to file for persistence."""
        try:
            jobs_data = {}
            for job_id, job in self.jobs.items():
                job_dict = asdict(job)
                # Convert datetime objects to ISO strings
                for field in ['created_at', 'started_at', 'completed_at']:
                    if job_dict[field]:
                        job_dict[field] = job_dict[field].isoformat()
                # Convert enum to string
                job_dict['status'] = job.status.value
                jobs_data[job_id] = job_dict
            
            with open(self.jobs_file, 'w') as f:
                json.dump(jobs_data, f, indent=2, default=str)
        except Exception as e:
            print(f"Failed to save jobs: {e}")
    
    def load_jobs(self):
        """Load jobs from file."""
        if not os.path.exists(self.jobs_file):
            return
        
        try:
            with open(self.jobs_file, 'r') as f:
                jobs_data = json.load(f)
            
            for job_id, job_dict in jobs_data.items():
                # Convert ISO strings back to datetime objects
                for field in ['created_at', 'started_at', 'completed_at']:
                    if job_dict[field]:
                        job_dict[field] = datetime.fromisoformat(job_dict[field])
                
                # Convert string back to enum
                job_dict['status'] = JobStatus(job_dict['status'])
                
                # Create job object
                job = BatchJob(**job_dict)
                self.jobs[job_id] = job
                
                # Reset running jobs to pending (they were interrupted)
                if job.status == JobStatus.RUNNING:
                    job.status = JobStatus.PENDING
                    self.job_queue.append(job_id)
        
        except Exception as e:
            print(f"Failed to load jobs: {e}")
            self.jobs = {}