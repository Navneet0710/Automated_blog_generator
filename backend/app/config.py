import os
from pathlib import Path
from dotenv import load_dotenv

# Load environment variables
load_dotenv()

BASE_DIR = Path(__file__).resolve().parent.parent

# Backend settings
HOST = os.getenv("HOST", "127.0.0.1")
PORT = int(os.getenv("PORT", "8000"))

# Groq API Key
GROQ_API_KEY = os.getenv("GROQ_API_KEY", "")

# Directory settings
# Default to ../frontend/public/posts relative to the backend root directory
FRONTEND_POSTS_DIR = os.getenv("FRONTEND_POSTS_DIR", "../frontend/public/posts")
POSTS_PATH = (BASE_DIR / FRONTEND_POSTS_DIR).resolve()

# Scheduling
SCHEDULER_INTERVAL_HOURS = int(os.getenv("SCHEDULER_INTERVAL_HOURS", "24"))

# Seed topics for autonomous generation if LLM topic generator needs inspiration
DEFAULT_TOPICS = [
    "Large Language Models optimization and quantization techniques",
    "State space models vs Transformers: Mamba and beyond",
    "Retrieval-Augmented Generation (RAG) advanced architectures",
    "Agentic workflows and multi-agent collaboration with LangGraph",
    "Vector databases and high-dimensional semantic search indexing",
    "Fine-tuning techniques: LoRA, QLoRA, and Parameter-Efficient Fine-Tuning",
    "AI safety, alignment, and Reinforcement Learning from Human Feedback (RLHF)",
    "Small Language Models (SLMs) running locally on edge devices",
    "Mixture of Experts (MoE) neural network architecture deep dive",
    "Graph Neural Networks (GNNs) and knowledge graphs in modern AI"
]
