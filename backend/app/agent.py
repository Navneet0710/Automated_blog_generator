import os
import json
import time
from typing import List, Dict, Any, TypedDict, Callable
from pathlib import Path
from datetime import datetime
from groq import Groq
from langgraph.graph import StateGraph, END

try:
    from .config import GROQ_API_KEY, DEFAULT_TOPICS
    from .database import save_article, get_posts_catalog
except ImportError:
    import sys
    sys.path.append(os.path.dirname(os.path.abspath(__file__)))
    from config import GROQ_API_KEY, DEFAULT_TOPICS
    from database import save_article, get_posts_catalog

# Define state structure
class AgentState(TypedDict):
    topic: str
    outline: List[Dict[str, Any]]
    current_section_index: int
    sections: List[Dict[str, Any]]
    full_markdown: str
    metadata: Dict[str, Any]
    logs: List[str]
    status: str

# Shared log accumulator to stream to frontend
active_logs = []

def add_agent_log(message: str):
    timestamp = datetime.now().strftime("%H:%M:%S")
    log_line = f"[{timestamp}] {message}"
    print(log_line)
    active_logs.append(log_line)

def get_current_logs() -> List[str]:
    return active_logs

def clear_logs():
    active_logs.clear()

# ----------------- LLM Helper Functions -----------------

def call_llm(system_prompt: str, user_prompt: str, custom_key: str = None) -> str:
    key = custom_key or GROQ_API_KEY
    if not key:
        raise ValueError("Groq API Key is not set.")
    
    client = Groq(api_key=key)
    try:
        response = client.chat.completions.create(
            messages=[
                {"role": "system", "content": system_prompt},
                {"role": "user", "content": user_prompt}
            ],
            model="llama3-70b-8192",
            temperature=0.2,
            max_tokens=4000
        )
        return response.choices[0].message.content
    except Exception as e:
        add_agent_log(f"LLM Call error: {e}")
        raise e

# ----------------- Simulated Writing Engine (Fallback) -----------------

SIMULATED_ARTICLES = {
    "Large Language Models optimization and quantization techniques": {
        "outline": [
            {"title": "Introduction to Model Quantization", "keywords": "compression, FP16, INT8, weights, activation"},
            {"title": "Deep Dive: Post-Training Quantization (PTQ)", "keywords": "calibration, quantization error, zero-point"},
            {"title": "Quantization-Aware Training (QAT)", "keywords": "backpropagation, straight-through estimator, fine-tuning"},
            {"title": "Advanced Techniques: AWQ and GPTQ", "keywords": "activation-aware, low-rank, matrix multiplication"},
            {"title": "Hardware Acceleration & Practical Summary", "keywords": "TensorRT, llama.cpp, CPU execution, speedups"}
        ],
        "sections": [
            "## Introduction to Model Quantization\n\nLarge Language Models (LLMs) have revolutionized natural language understanding, but their massive memory footprints pose significant deployment challenges. Model quantization is the process of mapping high-precision floating-point weights (typically FP32 or FP16) to lower-precision formats (like INT8, INT4, or even 2-bit weights). This reduction dramatically decreases the RAM required for model serving, enabling models that previously required multiple graphics cards to run on consumer hardware.\n\nMathematically, quantizing a value $x$ from a range $[x_{min}, x_{max}]$ into an integer range $[q_{min}, q_{max}]$ is defined as:\n\n$$q = \\text{round}\\left(\\frac{x}{S}\\right) + Z$$\n\nWhere $S$ is the scale factor and $Z$ is the zero-point mapping. By storing weights in INT4/INT8 formats, we reduce memory bandwidth bottlenecks, which are often the primary limiting factor in LLM inference speed.",
            "## Deep Dive: Post-Training Quantization (PTQ)\n\nPost-Training Quantization (PTQ) is a highly efficient technique that quantizes a pre-trained model's weights and activations without retraining. The process requires a small calibration dataset to measure the typical range of activation values during inference.\n\n| Precision | Weight size (Billions) | Memory (GB) | Relative Accuracy |\n|-----------|------------------------|-------------|-------------------|\n| FP16      | 70B                    | 140 GB      | 100.0%            |\n| INT8      | 70B                    | 70 GB       | ~99.5%            |\n| INT4      | 70B                    | 35 GB       | ~98.2%            |\n\nPTQ methods focus on minimizing the quantization error. While weights are static, activations depend on the input. Calibration sets help determine the optimal scaling factor $S$ to prevent clipping outliers.",
            "## Quantization-Aware Training (QAT)\n\nQuantization-Aware Training (QAT) simulates quantization errors during the training or fine-tuning phase. This allows the network's weights to adapt to the precision loss, maintaining high accuracy even at ultra-low bit widths (e.g., INT4 or INT3).\n\n```python\n# PyTorch pseudocode for simulating quantization error\nclass QuantizedLinear(nn.Module):\n    def __init__(self, in_features, out_features):\n        super().__init__()\n        self.weight = nn.Parameter(torch.randn(out_features, in_features))\n        \n    def forward(self, x):\n        # Simulate quantization error in forward pass\n        q_weight = quantize_and_dequantize(self.weight)\n        return F.linear(x, q_weight)\n```\n\nDuring backpropagation, we use the Straight-Through Estimator (STE) to pass gradients past the non-differentiable rounding operations, optimizing weights to be highly quantization-resilient.",
            "## Advanced Techniques: AWQ and GPTQ\n\nTwo state-of-the-art quantization algorithms dominate modern deployments: **GPTQ** (Generalized Post-Training Quantization) and **AWQ** (Activation-aware Weight Quantization).\n\n1. **GPTQ**: Formulated as a second-order optimization problem. It updates weights column-by-column by solving an inverse Hessian matrix, allowing 4-bit quantization with virtually zero perplexity loss.\n2. **AWQ**: Observes that not all weights are created equal. By analyzing activation distributions, AWQ identifies the top 1% of 'salient' weights that contribute most to accuracy and protects them from heavy quantization, leaving them in higher precision while aggressively compressing the rest.",
            "## Hardware Acceleration & Practical Summary\n\nQuantized models run highly efficiently on modern hardware. Frameworks like `llama.cpp` use custom SIMD matrix-multiplication kernels to speed up quantized INT4 execution on standard CPUs, Apple Silicon, and NVIDIA GPUs. \n\nDeployment of quantized models translates directly to massive cost savings in cloud infrastructure, opening the door for hyper-scalable edge-based AI assistants."
        ],
        "tags": ["LLMs", "Quantization", "Model Optimization", "Deep Learning"],
        "summary": "An in-depth exploration of model compression techniques for large language models, explaining the mechanics of INT8, INT4, AWQ, and GPTQ."
    },
    "State space models vs Transformers: Mamba and beyond": {
        "outline": [
            {"title": "The Quadratic Bottleneck of Transformers", "keywords": "attention mechanism, computation complexity, context window"},
            {"title": "Introduction to State Space Models (SSMs)", "keywords": "differential equations, discretization, linear time complexity"},
            {"title": "Mamba: Selective State Space Models", "keywords": "input-dependent selection, hardware-aware algorithm, scan operation"},
            {"title": "Comparison: Performance, Context, and Speed", "keywords": "linear scaling, benchmark tests, memory footprint"},
            {"title": "The Future: Hybrid Architectures", "keywords": "SSM-Transformer hybrid, Jamba, long-context reasoning"}
        ],
        "sections": [
            "## The Quadratic Bottleneck of Transformers\n\nThe standard Transformer architecture, powered by Multi-Head Attention, scales quadratically $\\mathcal{O}(L^2)$ in compute and memory requirements with respect to the sequence length $L$. As the context window grows, the Key-Value (KV) cache becomes an immense memory bottleneck. This quadratic growth makes processing document-length inputs, high-resolution media, or long chat histories extremely costly and slow.",
            "## Introduction to State Space Models (SSMs)\n\nState Space Models (SSMs) offer a linear-time alternative $\\mathcal{O}(L)$ for sequence modeling. Derived from control theory, continuous state space models map a 1D input signal $u(t)$ to an output $y(t)$ through a latent state $h(t)$:\n\n$$h'(t) = Ah(t) + Bu(t)$$\n$$y(t) = Ch(t) + Du(t)$$\n\nThrough discretization, these matrices are converted to discrete parameters $(\\bar{A}, \\bar{B})$, allowing the model to be computed either as a recurrence (for fast step-by-step inference) or as a convolution (for parallel training).",
            "## Mamba: Selective State Space Models\n\nMamba introduces **Selective SSMs**, which solve a core limitation of standard SSMs: the inability to select or filter out irrelevant information. Mamba makes the transition matrices $(\\bar{A}, \\bar{B}, C)$ functions of the input. This introduces input-dependent selection while utilizing a custom, hardware-aware associative scan algorithm that computes linear recurrence efficiently directly in SRAM, bypassing GPU HBM bottlenecks.",
            "## Comparison: Performance, Context, and Speed\n\n```text\nTransformer vs Mamba Inference Scaling:\n\nAttention Compute (Transformer):  [####|####|####|####] -> O(N^2) \nSelective Scan (Mamba):         [#|#|#|#]             -> O(N) linear!\n```\n\nMamba models achieve faster token generation speeds and lower memory usage compared to Transformers at scale. At sequence lengths exceeding 8k tokens, Mamba displays multiple fold speed improvements while consuming significantly less memory since it does not require a KV cache.",
            "## The Future: Hybrid Architectures\n\nRather than completely replacing Transformers, the future lies in hybrid architectures like Jamba, which interleave Transformer attention layers (for high-dimensional logic retrieval) and Mamba selective layers (for long-context modeling and fast state update). This combination delivers the best of both worlds: high reasoning accuracy and linear-time scaling."
        ],
        "tags": ["Mamba", "Transformers", "SSM", "Deep Learning"],
        "summary": "A comprehensive analysis comparing Transformers and Selective State Space Models (Mamba), exploring linear-time sequence modeling and hardware acceleration."
    }
}

def generate_simulated_article(topic: str) -> Dict[str, Any]:
    # Match topic or fall back to default
    matched_topic = None
    for k in SIMULATED_ARTICLES.keys():
        if k.lower() in topic.lower() or topic.lower() in k.lower():
            matched_topic = k
            break
            
    if not matched_topic:
        # Pick first one as fallback
        matched_topic = list(SIMULATED_ARTICLES.keys())[0]
        
    data = SIMULATED_ARTICLES[matched_topic]
    
    # Simulate a slow process with logs
    add_agent_log(f"SIMULATION MODE: Selecting topic: '{matched_topic}'")
    time.sleep(0.5)
    
    add_agent_log("SIMULATION MODE: Researching and designing outline...")
    time.sleep(0.5)
    
    sections_list = []
    for i, section in enumerate(data["outline"]):
        sec_title = section["title"]
        add_agent_log(f"SIMULATION MODE: Writing Section {i+1}/{len(data['outline'])}: '{sec_title}'")
        time.sleep(0.4)
        sections_list.append({
            "title": sec_title,
            "content": data["sections"][i]
        })
        
    add_agent_log("SIMULATION MODE: Formatting article and computing SEO metadata...")
    time.sleep(0.5)
    
    full_markdown = ""
    for sec in sections_list:
        full_markdown += f"# {sec['title']}\n\n" if not sec['content'].startswith("##") else ""
        full_markdown += sec["content"] + "\n\n"
        
    word_count = len(full_markdown.split())
    reading_time = max(1, round(word_count / 200))
    
    metadata = {
        "title": matched_topic,
        "summary": data["summary"],
        "tags": data["tags"],
        "date": datetime.now().isoformat(),
        "readingTime": f"{reading_time} min read",
        "wordCount": word_count,
        "slug": matched_topic.lower().replace(" ", "-").replace(":", "").replace("?", "").replace("/", "")
    }
    
    return {
        "metadata": metadata,
        "markdown": full_markdown,
        "outline": data["outline"],
        "sections": sections_list
    }

# ----------------- LangGraph Node Implementations -----------------

def select_topic_node(state: AgentState) -> Dict[str, Any]:
    add_agent_log("--- Node: Select Topic ---")
    state["status"] = "select_topic"
    
    # If a topic was pre-specified, use it
    if state.get("topic"):
        add_agent_log(f"Using pre-specified topic: {state['topic']}")
        return {"topic": state["topic"], "logs": get_current_logs(), "status": "select_topic"}
        
    key = os.getenv("GROQ_API_KEY", "")
    if not key:
        # Simulation Mode
        sim_topic = list(SIMULATED_ARTICLES.keys())[int(time.time()) % len(SIMULATED_ARTICLES)]
        add_agent_log(f"Simulation picked topic: {sim_topic}")
        return {"topic": sim_topic, "logs": get_current_logs(), "status": "select_topic"}
        
    # Real LLM selection
    try:
        catalog = get_posts_catalog()
        existing_titles = [post.get("title", "") for post in catalog]
        
        system_prompt = "You are an AI research director. Your task is to select a single, highly technical, trending topic in Machine Learning, AI, or LLM engineering."
        user_prompt = f"Review these seed ideas:\n{json.dumps(DEFAULT_TOPICS)}\n\nAlready written articles:\n{json.dumps(existing_titles)}\n\nGenerate one fresh, deep-dive topic. Output only the topic string, no extra commentary."
        
        selected_topic = call_llm(system_prompt, user_prompt, custom_key=key).strip().strip('"')
        add_agent_log(f"AI selected topic: {selected_topic}")
        return {"topic": selected_topic, "logs": get_current_logs(), "status": "select_topic"}
    except Exception as e:
        add_agent_log(f"Failed to generate topic via LLM, falling back to seed topic: {DEFAULT_TOPICS[0]}")
        return {"topic": DEFAULT_TOPICS[0], "logs": get_current_logs(), "status": "select_topic"}

def research_outline_node(state: AgentState) -> Dict[str, Any]:
    add_agent_log("--- Node: Research Outline ---")
    state["status"] = "research_outline"
    topic = state["topic"]
    
    key = os.getenv("GROQ_API_KEY", "")
    if not key:
        # Simulation mode
        sim_data = generate_simulated_article(topic)
        add_agent_log(f"Simulated outline generated with {len(sim_data['outline'])} sections.")
        return {
            "outline": sim_data["outline"], 
            "current_section_index": 0, 
            "sections": [],
            "logs": get_current_logs(),
            "status": "research_outline"
        }
        
    # Real LLM generation
    try:
        system_prompt = (
            "You are a technical editor. Given a topic, output a JSON array representing the article outline. "
            "Each element in the array must be an object with keys 'title' and 'keywords'."
        )
        user_prompt = (
            f"Topic: {topic}\n\n"
            "Create a structured, 4 to 5 section outline for a deep-dive, professional technical article. "
            "Ensure the topics go deep into code, equations, or structural architecture. "
            "Output valid JSON ONLY. Format: [{\"title\": \"Section Title\", \"keywords\": \"keyword1, keyword2\"}]"
        )
        
        response_text = call_llm(system_prompt, user_prompt, custom_key=key).strip()
        # Parse JSON
        if "```json" in response_text:
            response_text = response_text.split("```json")[1].split("```")[0].strip()
        elif "```" in response_text:
            response_text = response_text.split("```")[1].split("```")[0].strip()
            
        outline = json.loads(response_text)
        add_agent_log(f"Generated outline: {json.dumps(outline)}")
        return {
            "outline": outline,
            "current_section_index": 0,
            "sections": [],
            "logs": get_current_logs(),
            "status": "research_outline"
        }
    except Exception as e:
        add_agent_log(f"Error outline generation: {e}. Falling back to default.")
        sim_data = generate_simulated_article(topic)
        return {
            "outline": sim_data["outline"],
            "current_section_index": 0,
            "sections": [],
            "logs": get_current_logs(),
            "status": "research_outline"
        }

def write_sections_node(state: AgentState) -> Dict[str, Any]:
    idx = state["current_section_index"]
    outline = state["outline"]
    section_info = outline[idx]
    topic = state["topic"]
    
    add_agent_log(f"--- Node: Write Section {idx+1}/{len(outline)}: {section_info['title']} ---")
    state["status"] = "write_sections"
    
    key = os.getenv("GROQ_API_KEY", "")
    if not key:
        # Simulation mode
        sim_data = generate_simulated_article(topic)
        # Find simulated section corresponding to this index
        sim_sec = sim_data["sections"][idx] if idx < len(sim_data["sections"]) else {"title": section_info["title"], "content": f"## {section_info['title']}\n\nContent for {section_info['title']}"}
        
        new_sections = list(state.get("sections", []))
        new_sections.append(sim_sec)
        
        return {
            "sections": new_sections,
            "current_section_index": idx + 1,
            "logs": get_current_logs(),
            "status": "write_sections"
        }
        
    # Real LLM generation
    try:
        # Accumulate previous sections as context
        previous_text = ""
        for sec in state.get("sections", []):
            previous_text += f"## {sec['title']}\n{sec['content']}\n\n"
            
        system_prompt = (
            "You are an expert AI staff engineer and technical writer. Write in a clear, authoritative, "
            "deeply technical tone. Provide code snippets, equations, markdown tables, and comprehensive text. "
            "Do not write introductory or concluding meta-sentences like 'In this section, we will...'"
        )
        
        user_prompt = (
            f"We are writing a comprehensive, deep-dive article about: '{topic}'.\n\n"
            f"Here is the outline of the entire article:\n{json.dumps(outline)}\n\n"
            f"Sections written so far:\n{previous_text}\n"
            f"--- CURRENT TASK ---\n"
            f"Write the content for the section titled: '{section_info['title']}' using the keywords: '{section_info['keywords']}'.\n"
            "Go into heavy technical detail. Provide concrete code blocks (Python/JS/Rust/etc.) or mathematical proofs in Markdown format where appropriate. "
            "Aim for 300 to 500 words for this section. Output only the section content, starting directly with the text."
        )
        
        content = call_llm(system_prompt, user_prompt, custom_key=key).strip()
        
        new_sections = list(state.get("sections", []))
        new_sections.append({
            "title": section_info["title"],
            "content": content
        })
        
        add_agent_log(f"Successfully wrote section: '{section_info['title']}'")
        return {
            "sections": new_sections,
            "current_section_index": idx + 1,
            "logs": get_current_logs(),
            "status": "write_sections"
        }
    except Exception as e:
        add_agent_log(f"Error writing section {idx+1}: {e}")
        # Simulation fallback
        sim_data = generate_simulated_article(topic)
        sim_sec = sim_data["sections"][idx] if idx < len(sim_data["sections"]) else {"title": section_info["title"], "content": f"## {section_info['title']}\n\nContent fallback."}
        
        new_sections = list(state.get("sections", []))
        new_sections.append(sim_sec)
        return {
            "sections": new_sections,
            "current_section_index": idx + 1,
            "logs": get_current_logs(),
            "status": "write_sections"
        }

def should_continue_writing(state: AgentState) -> str:
    idx = state["current_section_index"]
    outline = state["outline"]
    if idx < len(outline):
        return "continue"
    return "finish"

def review_format_node(state: AgentState) -> Dict[str, Any]:
    add_agent_log("--- Node: Review & Format ---")
    state["status"] = "review_format"
    topic = state["topic"]
    sections = state["sections"]
    
    key = os.getenv("GROQ_API_KEY", "")
    if not key:
        # Simulation Mode
        sim_data = generate_simulated_article(topic)
        add_agent_log("Simulation: Complete formatting and reviews passed.")
        return {
            "full_markdown": sim_data["markdown"],
            "metadata": sim_data["metadata"],
            "logs": get_current_logs(),
            "status": "review_format"
        }
        
    # Real LLM generation
    try:
        # Assemble raw markdown
        raw_markdown = ""
        for sec in sections:
            # Ensure proper headers
            if not sec["content"].startswith("#"):
                raw_markdown += f"## {sec['title']}\n\n{sec['content']}\n\n"
            else:
                raw_markdown += f"{sec['content']}\n\n"
                
        system_prompt = (
            "You are an editor-in-chief. Your task is to review the complete article, optimize the wording, "
            "fix any broken markdown format, clean up code snippets, and output a valid JSON containing "
            "compelling SEO metadata and the final polished markdown."
        )
        user_prompt = (
            f"Original Article Content:\n{raw_markdown}\n\n"
            "Review this text. Output a JSON object with four keys:\n"
            "1. 'title': A punchy, SEO-optimized title.\n"
            "2. 'summary': A 2-sentence metadata description of the post.\n"
            "3. 'tags': List of 3 to 4 string tags.\n"
            "4. 'markdown': The complete, polished markdown text of the article.\n"
            "Ensure the output is strictly valid JSON."
        )
        
        response_text = call_llm(system_prompt, user_prompt, custom_key=key).strip()
        if "```json" in response_text:
            response_text = response_text.split("```json")[1].split("```")[0].strip()
        elif "```" in response_text:
            response_text = response_text.split("```")[1].split("```")[0].strip()
            
        reviewed_data = json.loads(response_text)
        
        # Calculate stats
        word_count = len(reviewed_data["markdown"].split())
        reading_time = max(1, round(word_count / 200))
        
        metadata = {
            "title": reviewed_data.get("title", topic),
            "summary": reviewed_data.get("summary", "Deep dive technical article."),
            "tags": reviewed_data.get("tags", ["AI", "Tech"]),
            "date": datetime.now().isoformat(),
            "readingTime": f"{reading_time} min read",
            "wordCount": word_count,
            "slug": topic.lower().replace(" ", "-").replace(":", "").replace("?", "").replace("/", "")
        }
        
        add_agent_log("Polished review successfully compiled!")
        return {
            "full_markdown": reviewed_data["markdown"],
            "metadata": metadata,
            "logs": get_current_logs(),
            "status": "review_format"
        }
    except Exception as e:
        add_agent_log(f"Error reviewing article: {e}. Outputting default markdown format.")
        # Create basic fallback assembly
        raw_markdown = ""
        for sec in sections:
            raw_markdown += f"## {sec['title']}\n\n{sec['content']}\n\n"
        word_count = len(raw_markdown.split())
        reading_time = max(1, round(word_count / 200))
        
        metadata = {
            "title": topic,
            "summary": f"A comprehensive look at {topic}.",
            "tags": ["Machine Learning", "Artificial Intelligence"],
            "date": datetime.now().isoformat(),
            "readingTime": f"{reading_time} min read",
            "wordCount": word_count,
            "slug": topic.lower().replace(" ", "-").replace(":", "").replace("?", "").replace("/", "")
        }
        return {
            "full_markdown": raw_markdown,
            "metadata": metadata,
            "logs": get_current_logs(),
            "status": "review_format"
        }

def publish_node(state: AgentState) -> Dict[str, Any]:
    add_agent_log("--- Node: Publish Article ---")
    state["status"] = "publish"
    
    metadata = state["metadata"]
    markdown = state["full_markdown"]
    
    try:
        catalog_entry = save_article(metadata, markdown)
        add_agent_log(f"Article '{metadata['title']}' published successfully!")
        add_agent_log(f"Saved file: posts/{catalog_entry['filename']}")
        return {"status": "completed", "logs": get_current_logs()}
    except Exception as e:
        add_agent_log(f"Error during publication node: {e}")
        return {"status": "failed", "logs": get_current_logs()}

# ----------------- Build and Compile Graph -----------------

def create_workflow_graph():
    workflow = StateGraph(AgentState)
    
    # Register Nodes
    workflow.add_node("select_topic", select_topic_node)
    workflow.add_node("research_outline", research_outline_node)
    workflow.add_node("write_sections", write_sections_node)
    workflow.add_node("review_format", review_format_node)
    workflow.add_node("publish", publish_node)
    
    # Design Transitions
    workflow.set_entry_point("select_topic")
    workflow.add_edge("select_topic", "research_outline")
    workflow.add_edge("research_outline", "write_sections")
    
    # Loop on sections writing
    workflow.add_conditional_edges(
        "write_sections",
        should_continue_writing,
        {
            "continue": "write_sections",
            "finish": "review_format"
        }
    )
    
    workflow.add_edge("review_format", "publish")
    workflow.add_edge("publish", END)
    
    return workflow.compile()

# Thread-safe global compiler
agent_app = create_workflow_graph()

def run_agent(topic: str = None) -> Dict[str, Any]:
    clear_logs()
    add_agent_log("Initializing autonomous writing run...")
    
    initial_state = {
        "topic": topic,
        "outline": [],
        "current_section_index": 0,
        "sections": [],
        "full_markdown": "",
        "metadata": {},
        "logs": [],
        "status": "starting"
    }
    
    result = agent_app.invoke(initial_state)
    return result

# Command Line interface for GitHub Actions running
if __name__ == "__main__":
    import argparse
    parser = argparse.ArgumentParser(description="BlogBoard CLI Article Writer")
    parser.add_argument("--topic", type=str, default=None, help="The topic to write about")
    args = parser.parse_args()
    
    print("Starting BlogBoard Autonomous Writer...")
    res = run_agent(topic=args.topic)
    print("Execution complete. Status:", res.get("status"))
