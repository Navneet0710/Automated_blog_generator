import os
import json
import threading
from typing import Dict, Any, List
from fastapi import FastAPI, BackgroundTasks, HTTPException, Response
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel
from apscheduler.schedulers.background import BackgroundScheduler
from .config import HOST, PORT, GROQ_API_KEY, SCHEDULER_INTERVAL_HOURS, BASE_DIR, DEFAULT_TOPICS
from .database import get_posts_catalog, save_posts_catalog, POSTS_PATH
from .agent import run_agent, get_current_logs, clear_logs, add_agent_log

app = FastAPI(title="BlogBoard AI Generator Backend")

# Enable CORS for the Vite React frontend
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Global generation state tracking
generation_state = {
    "isRunning": False,
    "currentTopic": "",
    "currentNode": "idle", # select_topic, research_outline, write_sections, review_format, publish, completed, failed
    "percent": 0,
    "error": None,
    "lastRun": None
}

# Lock for state updates
state_lock = threading.Lock()

# Request schemas
class GenerateRequest(BaseModel):
    topic: str = None

class SettingsRequest(BaseModel):
    groqApiKey: str
    intervalHours: int = 24
    topics: List[str] = None

# Background runner thread function
def execute_agent_workflow(topic: str = None):
    global generation_state
    
    with state_lock:
        generation_state["isRunning"] = True
        generation_state["currentTopic"] = topic or "Autonomous Topic Selection"
        generation_state["currentNode"] = "select_topic"
        generation_state["percent"] = 10
        generation_state["error"] = None
        
    try:
        # Run the agent
        # We will poll the logs and status inside this thread to update progress
        def progress_updater():
            while True:
                with state_lock:
                    if not generation_state["isRunning"]:
                        break
                    # Deduce node from agent status if available
                    # For simplicity, we interpolate percent based on logs or steps
                    logs = get_current_logs()
                    if logs:
                        last_log = logs[-1]
                        if "Select Topic" in last_log:
                            generation_state["currentNode"] = "select_topic"
                            generation_state["percent"] = 20
                        elif "Research Outline" in last_log:
                            generation_state["currentNode"] = "research_outline"
                            generation_state["percent"] = 40
                        elif "Write Section" in last_log:
                            generation_state["currentNode"] = "write_sections"
                            # Calculate write progression
                            try:
                                parts = last_log.split("Write Section ")[1].split(":")[0].split("/")
                                current_sec = int(parts[0])
                                total_sec = int(parts[1])
                                generation_state["percent"] = 40 + int((current_sec / total_sec) * 40)
                            except:
                                generation_state["percent"] = 60
                        elif "Review & Format" in last_log:
                            generation_state["currentNode"] = "review_format"
                            generation_state["percent"] = 90
                        elif "Publish" in last_log:
                            generation_state["currentNode"] = "publish"
                            generation_state["percent"] = 95
                            
                threading.Event().wait(0.5)

        # Start status tracker helper thread
        tracker = threading.Thread(target=progress_updater, daemon=True)
        tracker.start()
        
        result = run_agent(topic=topic)
        
        with state_lock:
            generation_state["isRunning"] = False
            generation_state["currentNode"] = "completed"
            generation_state["percent"] = 100
            generation_state["lastRun"] = datetime_string()
            
    except Exception as e:
        with state_lock:
            generation_state["isRunning"] = False
            generation_state["currentNode"] = "failed"
            generation_state["percent"] = 0
            generation_state["error"] = str(e)
            generation_state["lastRun"] = datetime_string()
        print(f"Error in background generation: {e}")

def datetime_string():
    from datetime import datetime
    return datetime.now().isoformat()

# ----------------- API Routes -----------------

@app.get("/api/articles")
def read_articles():
    return get_posts_catalog()

@app.get("/api/articles/{slug}")
def read_article_markdown(slug: str):
    filename = f"{slug}.md"
    file_path = POSTS_PATH / filename
    if not file_path.exists():
        raise HTTPException(status_code=404, detail="Article markdown file not found")
        
    try:
        with open(file_path, "r", encoding="utf-8") as f:
            content = f.read()
        return {"content": content}
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Error reading file: {str(e)}")

@app.delete("/api/articles/{slug}")
def delete_article(slug: str):
    filename = f"{slug}.md"
    file_path = POSTS_PATH / filename
    
    # Remove file
    if file_path.exists():
        try:
            os.remove(file_path)
        except Exception as e:
            raise HTTPException(status_code=500, detail=f"Failed to delete article file: {str(e)}")
            
    # Update posts catalog
    catalog = get_posts_catalog()
    new_catalog = [post for post in catalog if post.get("slug") != slug]
    save_posts_catalog(new_catalog)
    return {"message": f"Article {slug} deleted successfully"}

@app.post("/api/generate")
def start_generation(req: GenerateRequest, background_tasks: BackgroundTasks):
    global generation_state
    
    if generation_state["isRunning"]:
        raise HTTPException(status_code=400, detail="A generation workflow is already in progress.")
        
    background_tasks.add_task(execute_agent_workflow, req.topic)
    return {"message": "Autonomous article generation started."}

@app.get("/api/status")
def get_status():
    with state_lock:
        return {
            **generation_state,
            "logs": get_current_logs()
        }

@app.get("/api/settings")
def get_settings():
    return {
        "groqApiKey": os.getenv("GROQ_API_KEY", ""),
        "intervalHours": int(os.getenv("SCHEDULER_INTERVAL_HOURS", "24")),
        "topics": DEFAULT_TOPICS,
        "isApiKeyConfigured": bool(os.getenv("GROQ_API_KEY", ""))
    }

@app.post("/api/settings")
def update_settings(req: SettingsRequest):
    # Dynamically update env variables in RAM
    os.environ["GROQ_API_KEY"] = req.groqApiKey
    os.environ["SCHEDULER_INTERVAL_HOURS"] = str(req.intervalHours)
    
    # Save back to .env file for persistence
    env_path = BASE_DIR / ".env"
    try:
        with open(env_path, "w", encoding="utf-8") as f:
            f.write(f"GROQ_API_KEY={req.groqApiKey}\n")
            f.write(f"SCHEDULER_INTERVAL_HOURS={req.intervalHours}\n")
            f.write(f"FRONTEND_POSTS_DIR=../frontend/public/posts\n")
    except Exception as e:
        print(f"Failed to persist .env settings: {e}")
        
    # Reconfigure APScheduler job
    reschedule_autonomous_job(req.intervalHours)
    
    return {"message": "Settings updated successfully."}

# ----------------- Scheduler Setup -----------------

scheduler = BackgroundScheduler()

def run_scheduled_job():
    if not generation_state["isRunning"]:
        add_agent_log("Scheduler: Triggering autonomous article generation run...")
        execute_agent_workflow()

def reschedule_autonomous_job(hours: int):
    # Remove existing jobs
    scheduler.remove_all_jobs()
    # Add new job
    scheduler.add_job(
        run_scheduled_job,
        "interval",
        hours=hours,
        id="autonomous_article_writer"
    )
    add_agent_log(f"Scheduler: Job scheduled to run every {hours} hours.")

@app.on_event("startup")
def startup_event():
    # Setup posts folder initial files
    from .database import ensure_posts_directory
    ensure_posts_directory()
    
    # Load and configure scheduling
    interval = int(os.getenv("SCHEDULER_INTERVAL_HOURS", "24"))
    reschedule_autonomous_job(interval)
    scheduler.start()
    print(f"BlogBoard API Server started on http://{HOST}:{PORT}")

@app.on_event("shutdown")
def shutdown_event():
    scheduler.shutdown()
