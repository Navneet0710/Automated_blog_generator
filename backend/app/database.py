import os
import json
from pathlib import Path
from datetime import datetime
from typing import List, Dict, Any
from .config import POSTS_PATH

# Ensure directory structure exists
def ensure_posts_directory():
    if not POSTS_PATH.exists():
        POSTS_PATH.mkdir(parents=True, exist_ok=True)
    
    # Initialize posts.json catalog if not exists
    catalog_path = POSTS_PATH / "posts.json"
    if not catalog_path.exists():
        with open(catalog_path, "w", encoding="utf-8") as f:
            json.dump([], f, indent=2)

def get_posts_catalog() -> List[Dict[str, Any]]:
    ensure_posts_directory()
    catalog_path = POSTS_PATH / "posts.json"
    try:
        with open(catalog_path, "r", encoding="utf-8") as f:
            return json.load(f)
    except Exception as e:
        print(f"Error reading posts catalog: {e}")
        return []

def save_posts_catalog(catalog: List[Dict[str, Any]]):
    ensure_posts_directory()
    catalog_path = POSTS_PATH / "posts.json"
    try:
        with open(catalog_path, "w", encoding="utf-8") as f:
            json.dump(catalog, f, indent=2)
    except Exception as e:
        print(f"Error saving posts catalog: {e}")

def save_article(metadata: Dict[str, Any], markdown_content: str) -> Dict[str, Any]:
    ensure_posts_directory()
    
    slug = metadata.get("slug")
    if not slug:
        # Create fallback slug from title
        title = metadata.get("title", "untitled")
        slug = title.lower().replace(" ", "-").replace(":", "").replace("?", "").replace("/", "")
        metadata["slug"] = slug
        
    if not metadata.get("date"):
        metadata["date"] = datetime.now().isoformat()
        
    filename = f"{slug}.md"
    file_path = POSTS_PATH / filename
    
    # Write the markdown file (with YAML-like frontmatter)
    frontmatter = "---\n"
    for k, v in metadata.items():
        if isinstance(v, list):
            frontmatter += f"{k}: {json.dumps(v)}\n"
        else:
            frontmatter += f"{k}: {v}\n"
    frontmatter += "---\n\n"
    
    try:
        with open(file_path, "w", encoding="utf-8") as f:
            f.write(frontmatter + markdown_content)
    except Exception as e:
        print(f"Error writing markdown file: {e}")
        raise e
        
    # Update catalog
    catalog = get_posts_catalog()
    
    # Remove existing entry if it's an update
    catalog = [post for post in catalog if post.get("slug") != slug]
    
    # Add new metadata to catalog
    catalog_entry = {
        "slug": slug,
        "title": metadata.get("title"),
        "summary": metadata.get("summary", metadata.get("description", "")),
        "date": metadata.get("date"),
        "tags": metadata.get("tags", []),
        "readingTime": metadata.get("readingTime", "5 min read"),
        "wordCount": metadata.get("wordCount", 0),
        "filename": filename
    }
    
    # Add to front (newest first)
    catalog.insert(0, catalog_entry)
    save_posts_catalog(catalog)
    
    return catalog_entry
