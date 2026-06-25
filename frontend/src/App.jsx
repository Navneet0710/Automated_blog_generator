import React, { useState, useEffect, useRef } from 'react';
import { 
  BookOpen, 
  Terminal, 
  Settings as SettingsIcon, 
  Play, 
  RefreshCw, 
  Trash2, 
  ArrowLeft, 
  Search, 
  Calendar, 
  Clock, 
  FileText, 
  Cpu, 
  CheckCircle,
  HelpCircle,
  Network,
  Lock,
  Sparkles
} from 'lucide-react';
import MarkdownRenderer from './components/MarkdownRenderer';

const API_BASE = 'http://127.0.0.1:8000/api';

function App() {
  const [view, setView] = useState('blog'); // 'blog' | 'dashboard'
  const [posts, setPosts] = useState([]);
  const [selectedPost, setSelectedPost] = useState(null);
  const [selectedPostContent, setSelectedPostContent] = useState('');
  
  // Dashboard states
  const [status, setStatus] = useState({
    isRunning: false,
    currentTopic: '',
    currentNode: 'idle',
    percent: 0,
    error: null,
    lastRun: null,
    logs: []
  });
  
  const [settings, setSettings] = useState({
    groqApiKey: '',
    intervalHours: 24,
    topics: [],
    isApiKeyConfigured: false
  });
  
  const [searchQuery, setSearchQuery] = useState('');
  const [selectedTag, setSelectedTag] = useState('');
  const [customTopic, setCustomTopic] = useState('');
  const [isGenerating, setIsGenerating] = useState(false);
  const [newTopicInput, setNewTopicInput] = useState('');
  
  // Terminal logs reference for autoscroll
  const terminalEndRef = useRef(null);

  // Fetch posts catalog
  const fetchPosts = async () => {
    try {
      const res = await fetch(`${API_BASE}/articles`);
      if (res.ok) {
        const data = await res.json();
        setPosts(data);
      }
    } catch (err) {
      console.error("Error fetching articles:", err);
    }
  };

  // Fetch full article content
  const fetchArticleContent = async (slug) => {
    try {
      const res = await fetch(`${API_BASE}/articles/${slug}`);
      if (res.ok) {
        const data = await res.json();
        setSelectedPostContent(data.content);
      }
    } catch (err) {
      console.error("Error fetching article details:", err);
    }
  };

  // Fetch background task status
  const fetchStatus = async () => {
    try {
      const res = await fetch(`${API_BASE}/status`);
      if (res.ok) {
        const data = await res.json();
        setStatus(data);
      }
    } catch (err) {
      console.error("Error fetching generation status:", err);
    }
  };

  // Fetch config settings
  const fetchSettings = async () => {
    try {
      const res = await fetch(`${API_BASE}/settings`);
      if (res.ok) {
        const data = await res.json();
        setSettings(data);
      }
    } catch (err) {
      console.error("Error fetching settings:", err);
    }
  };

  // On mount initial loads
  useEffect(() => {
    fetchPosts();
    fetchStatus();
    fetchSettings();
  }, []);

  // Poll status when generation is active
  useEffect(() => {
    let intervalId = null;
    if (status.isRunning || isGenerating) {
      intervalId = setInterval(() => {
        fetchStatus();
        fetchPosts(); // Refresh catalog if new files are written
      }, 1500);
    } else {
      if (intervalId) clearInterval(intervalId);
    }
    return () => {
      if (intervalId) clearInterval(intervalId);
    };
  }, [status.isRunning, isGenerating]);

  // Autoscroll terminal
  useEffect(() => {
    if (terminalEndRef.current) {
      terminalEndRef.current.scrollIntoView({ behavior: 'smooth' });
    }
  }, [status.logs]);

  // Handle manual generation trigger
  const handleTriggerGeneration = async () => {
    setIsGenerating(true);
    try {
      const res = await fetch(`${API_BASE}/generate`, {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({ topic: customTopic || null })
      });
      if (res.ok) {
        setCustomTopic('');
        fetchStatus();
      } else {
        const errData = await res.json();
        alert(errData.detail || "Failed to start generation");
      }
    } catch (err) {
      console.error("Error triggering generation:", err);
      alert("Failed to connect to backend api");
    } finally {
      setIsGenerating(false);
    }
  };

  // Handle saving configurations
  const handleSaveSettings = async (e) => {
    e.preventDefault();
    try {
      const res = await fetch(`${API_BASE}/settings`, {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({
          groqApiKey: settings.groqApiKey,
          intervalHours: parseInt(settings.intervalHours),
          topics: settings.topics
        })
      });
      if (res.ok) {
        alert("Settings saved and scheduler updated!");
        fetchSettings();
      } else {
        alert("Failed to save settings");
      }
    } catch (err) {
      console.error("Error saving settings:", err);
    }
  };

  // Handle article deletion
  const handleDeleteArticle = async (slug, e) => {
    e.stopPropagation();
    if (!confirm("Are you sure you want to delete this article?")) return;
    
    try {
      const res = await fetch(`${API_BASE}/articles/${slug}`, {
        method: 'DELETE'
      });
      if (res.ok) {
        fetchPosts();
        if (selectedPost && selectedPost.slug === slug) {
          setSelectedPost(null);
        }
      }
    } catch (err) {
      console.error("Error deleting article:", err);
    }
  };

  // Add a topic to list
  const handleAddTopic = () => {
    if (newTopicInput.trim() && !settings.topics.includes(newTopicInput.trim())) {
      setSettings({
        ...settings,
        topics: [...settings.topics, newTopicInput.trim()]
      });
      setNewTopicInput('');
    }
  };

  // Remove a topic from list
  const handleRemoveTopic = (topicToRemove) => {
    setSettings({
      ...settings,
      topics: settings.topics.filter(t => t !== topicToRemove)
    });
  };

  // Select article to read
  const handleReadArticle = (post) => {
    setSelectedPost(post);
    fetchArticleContent(post.slug);
    // Scroll to top
    window.scrollTo(0, 0);
  };

  // Back to catalog list
  const handleCloseArticle = () => {
    setSelectedPost(null);
    setSelectedPostContent('');
    fetchPosts();
  };

  // Gather unique tags
  const allTags = ['All', ...new Set(posts.flatMap(p => p.tags || []))];

  // Filtering criteria
  const filteredPosts = posts.filter(post => {
    const matchesSearch = post.title.toLowerCase().includes(searchQuery.toLowerCase()) || 
                          post.summary.toLowerCase().includes(searchQuery.toLowerCase()) ||
                          (post.tags && post.tags.some(t => t.toLowerCase().includes(searchQuery.toLowerCase())));
    const matchesTag = !selectedTag || selectedTag === 'All' || (post.tags && post.tags.includes(selectedTag));
    return matchesSearch && matchesTag;
  });

  // Reading progress scroll event
  const [scrollProgress, setScrollProgress] = useState(0);
  useEffect(() => {
    const handleScroll = () => {
      const totalHeight = document.documentElement.scrollHeight - window.innerHeight;
      if (totalHeight > 0) {
        const progress = (window.scrollY / totalHeight) * 100;
        setScrollProgress(progress);
      }
    };
    if (selectedPost) {
      window.addEventListener('scroll', handleScroll);
    }
    return () => window.removeEventListener('scroll', handleScroll);
  }, [selectedPost]);

  return (
    <div className="app-container">
      {/* Sticky reading progress bar */}
      {selectedPost && (
        <div className="reading-progress-bar" style={{ width: `${scrollProgress}%` }} />
      )}

      {/* Main Navigation Header */}
      <header className="app-header">
        <div className="header-content">
          <a href="#" className="logo-section" onClick={() => { handleCloseArticle(); setView('blog'); }}>
            <Cpu className="logo-icon" />
            <span className="logo-text">BLOGBOARD</span>
          </a>
          
          <nav className="nav-links">
            <button 
              className={`nav-btn ${view === 'blog' ? 'active' : ''}`}
              onClick={() => { handleCloseArticle(); setView('blog'); }}
            >
              <BookOpen size={16} />
              <span>READER BLOG</span>
            </button>
            <button 
              className={`nav-btn ${view === 'dashboard' ? 'active' : ''}`}
              onClick={() => setView('dashboard')}
            >
              <Terminal size={16} />
              <span>AGENT DASHBOARD</span>
            </button>
          </nav>
        </div>
      </header>

      {/* Page Body Wrap */}
      <main className="content-wrapper">
        {view === 'blog' ? (
          /* ========================================================
             1. BLOG READER VIEW
             ======================================================== */
          selectedPost ? (
            /* Full Article Viewer Mode */
            <div className="article-reader">
              <div className="reader-header">
                <button onClick={handleCloseArticle} className="back-to-feed">
                  <ArrowLeft size={16} />
                  <span>Back to Blog Feed</span>
                </button>
                <h1 className="article-title-main">{selectedPost.title}</h1>
                <div className="reader-meta">
                  <div className="reader-meta-item">
                    <Calendar size={14} />
                    <span>{new Date(selectedPost.date).toLocaleDateString(undefined, { year: 'numeric', month: 'long', day: 'numeric' })}</span>
                  </div>
                  <div className="reader-meta-item">
                    <Clock size={14} />
                    <span>{selectedPost.readingTime}</span>
                  </div>
                  <div className="reader-meta-item">
                    <FileText size={14} />
                    <span>{selectedPost.wordCount} words</span>
                  </div>
                  <div className="reader-meta-item">
                    <Cpu size={14} style={{ color: 'var(--accent-cyan)' }} />
                    <span style={{ color: 'var(--accent-cyan)' }}>BlogBoard Agent v1.0</span>
                  </div>
                </div>
              </div>

              {selectedPostContent ? (
                /* Compile Markdown Content */
                <MarkdownRenderer content={selectedPostContent.split('---').slice(2).join('---').trim() || selectedPostContent} />
              ) : (
                <div className="flex-center" style={{ minHeight: '200px' }}>
                  <RefreshCw className="logo-icon" style={{ animation: 'spin 2s infinite linear' }} />
                </div>
              )}
            </div>
          ) : (
            /* Article Listing Catalog Feed */
            <div className="blog-layout">
              {/* Search & Filters */}
              <div className="filter-panel">
                <div className="search-input-wrapper">
                  <Search className="search-icon" />
                  <input 
                    type="text" 
                    placeholder="Search technical articles..." 
                    className="search-input"
                    value={searchQuery}
                    onChange={(e) => setSearchQuery(e.target.value)}
                  />
                </div>
                <div className="tags-selector">
                  {allTags.map(tag => (
                    <button 
                      key={tag}
                      className={`filter-tag ${((!selectedTag && tag === 'All') || selectedTag === tag) ? 'active' : ''}`}
                      onClick={() => setSelectedTag(tag === 'All' ? '' : tag)}
                    >
                      {tag.toUpperCase()}
                    </button>
                  ))}
                </div>
              </div>

              {/* Articles Grid */}
              {filteredPosts.length > 0 ? (
                <div className="posts-grid">
                  {filteredPosts.map(post => (
                    <div 
                      key={post.slug} 
                      className="post-card"
                      onClick={() => handleReadArticle(post)}
                    >
                      <div className="post-meta">
                        <span>{new Date(post.date).toLocaleDateString(undefined, { month: 'short', day: 'numeric', year: 'numeric' })}</span>
                        <span>{post.readingTime}</span>
                      </div>
                      
                      <h2 className="post-title">{post.title}</h2>
                      <p className="post-summary">{post.summary}</p>
                      
                      <div className="post-footer">
                        <div className="post-tags">
                          {post.tags.slice(0, 2).map(t => (
                            <span key={t} className="post-tag">{t}</span>
                          ))}
                        </div>
                        <span className="read-more-link">
                          Read Full Article →
                        </span>
                      </div>
                      
                      {/* Delete button (Developer Utility) */}
                      <button 
                        className="post-tag" 
                        style={{ position: 'absolute', bottom: '15px', right: '15px', padding: '0.3rem', border: 'none', background: 'transparent', cursor: 'pointer' }}
                        onClick={(e) => handleDeleteArticle(post.slug, e)}
                      >
                        <Trash2 size={14} style={{ color: 'var(--text-muted)' }} onMouseOver={(e) => e.target.style.color = 'var(--accent-danger)'} onMouseOut={(e) => e.target.style.color = 'var(--text-muted)'} />
                      </button>
                    </div>
                  ))}
                </div>
              ) : (
                <div className="panel flex-center" style={{ minHeight: '300px', textAlign: 'center' }}>
                  <HelpCircle size={48} style={{ color: 'var(--text-muted)', marginBottom: '1rem' }} />
                  <h3 style={{ fontFamily: 'var(--font-title)', marginBottom: '0.5rem' }}>No Articles Found</h3>
                  <p style={{ color: 'var(--text-secondary)' }}>No articles match your filters. Run the AI agent to write some articles!</p>
                </div>
              )}
            </div>
          )
        ) : (
          /* ========================================================
             2. AGENT DASHBOARD VIEW
             ======================================================== */
          <div className="dashboard-layout">
            
            {/* Top Stats */}
            <div className="dashboard-grid">
              <div className="stat-card">
                <div className="stat-icon-wrapper cyan">
                  <FileText size={24} />
                </div>
                <div className="stat-info">
                  <span className="stat-value">{posts.length}</span>
                  <span className="stat-label">Articles Published</span>
                </div>
              </div>
              
              <div className="stat-card">
                <div className="stat-icon-wrapper purple">
                  <Terminal size={24} />
                </div>
                <div className="stat-info">
                  <span className="stat-value" style={{ fontSize: '1rem' }}>
                    {status.isRunning ? 'RUNNING' : status.currentNode.toUpperCase()}
                  </span>
                  <span className="stat-label">Agent State</span>
                </div>
              </div>

              <div className="stat-card">
                <div className="stat-icon-wrapper blue">
                  <Cpu size={24} />
                </div>
                <div className="stat-info">
                  <span className="stat-value" style={{ fontSize: '0.95rem' }}>
                    {settings.isApiKeyConfigured ? 'Groq Active' : 'Simulation Mode'}
                  </span>
                  <span className="stat-label">Inference Engine</span>
                </div>
              </div>

              <div className="stat-card">
                <div className="stat-icon-wrapper success">
                  <Clock size={24} />
                </div>
                <div className="stat-info">
                  <span className="stat-value">{settings.intervalHours}h</span>
                  <span className="stat-label">Scheduling Interval</span>
                </div>
              </div>
            </div>

            {/* Run Trigger Form */}
            <div className="panel" style={{ marginBottom: '1.5rem' }}>
              <div className="panel-title" style={{ marginBottom: '1rem' }}>
                <Sparkles />
                <span>Trigger Autonomous Generation Run</span>
              </div>
              <div style={{ display: 'flex', gap: '1rem', flexWrap: 'wrap' }}>
                <input 
                  type="text" 
                  placeholder="Enter a custom ML/AI topic (leave blank to select autonomously)..." 
                  className="form-input"
                  style={{ flex: 1, minWidth: '280px' }}
                  value={customTopic}
                  onChange={(e) => setCustomTopic(e.target.value)}
                  disabled={status.isRunning || isGenerating}
                />
                <button 
                  className="btn-primary"
                  onClick={handleTriggerGeneration}
                  disabled={status.isRunning || isGenerating}
                >
                  {status.isRunning || isGenerating ? (
                    <>
                      <RefreshCw size={16} style={{ animation: 'spin 2s infinite linear' }} />
                      <span>GENERATING...</span>
                    </>
                  ) : (
                    <>
                      <Play size={16} />
                      <span>LAUNCH WRITER AGENT</span>
                    </>
                  )}
                </button>
              </div>
              {status.isRunning && (
                <div style={{ marginTop: '1rem' }}>
                  <div style={{ display: 'flex', justifyContent: 'space-between', fontSize: '0.8rem', color: 'var(--accent-cyan)' }}>
                    <span>Running LangGraph pipeline...</span>
                    <span>{status.percent}%</span>
                  </div>
                  <div className="progress-container">
                    <div className="progress-bar" style={{ width: `${status.percent}%` }} />
                  </div>
                </div>
              )}
            </div>

            {/* Main Visualizer and logs layout */}
            <div className="panel-grid">
              
              {/* Left Column: Visualizer Chart & Active Status */}
              <div className="panel">
                <div className="panel-header">
                  <div className="panel-title">
                    <Network />
                    <span>LangGraph Pipeline Orchestration</span>
                  </div>
                  <span className="badge">Stateful Execution Graph</span>
                </div>

                <div className="graph-container">
                  <div className="graph-nodes-flow">
                    
                    {/* Node 1: select_topic */}
                    <div className={`flow-node ${status.currentNode === 'select_topic' ? 'active' : ''} ${['research_outline', 'write_sections', 'review_format', 'publish', 'completed'].includes(status.currentNode) ? 'completed' : ''}`}>
                      <div className="flow-node-index">1</div>
                      <div className="flow-node-info">
                        <div className="flow-node-name">Select Topic</div>
                        <div className="flow-node-desc">Analyze catalog & fetch trending ML subject</div>
                      </div>
                      {['research_outline', 'write_sections', 'review_format', 'publish', 'completed'].includes(status.currentNode) && <CheckCircle size={16} style={{ color: 'var(--accent-success)' }} />}
                    </div>

                    {/* Connector */}
                    <div className={`flow-connector ${status.currentNode === 'select_topic' ? 'active' : ''} ${['research_outline', 'write_sections', 'review_format', 'publish', 'completed'].includes(status.currentNode) ? 'completed' : ''}`}></div>

                    {/* Node 2: research_outline */}
                    <div className={`flow-node ${status.currentNode === 'research_outline' ? 'active' : ''} ${['write_sections', 'review_format', 'publish', 'completed'].includes(status.currentNode) ? 'completed' : ''}`}>
                      <div className="flow-node-index">2</div>
                      <div className="flow-node-info">
                        <div className="flow-node-name">Research & Outline</div>
                        <div className="flow-node-desc">Plan code examples, structures, mathematical focus</div>
                      </div>
                      {['write_sections', 'review_format', 'publish', 'completed'].includes(status.currentNode) && <CheckCircle size={16} style={{ color: 'var(--accent-success)' }} />}
                    </div>

                    {/* Connector */}
                    <div className={`flow-connector ${status.currentNode === 'research_outline' ? 'active' : ''} ${['write_sections', 'review_format', 'publish', 'completed'].includes(status.currentNode) ? 'completed' : ''}`}></div>

                    {/* Node 3: write_sections */}
                    <div className={`flow-node ${status.currentNode === 'write_sections' ? 'active' : ''} ${['review_format', 'publish', 'completed'].includes(status.currentNode) ? 'completed' : ''}`}>
                      <div className="flow-node-index">3</div>
                      <div className="flow-node-info">
                        <div className="flow-node-name">Write Sections (Loop)</div>
                        <div className="flow-node-desc">Draft subsections iteratively carrying state context</div>
                      </div>
                      {['review_format', 'publish', 'completed'].includes(status.currentNode) && <CheckCircle size={16} style={{ color: 'var(--accent-success)' }} />}
                    </div>

                    {/* Connector */}
                    <div className={`flow-connector ${status.currentNode === 'write_sections' ? 'active' : ''} ${['review_format', 'publish', 'completed'].includes(status.currentNode) ? 'completed' : ''}`}></div>

                    {/* Node 4: review_format */}
                    <div className={`flow-node ${status.currentNode === 'review_format' ? 'active' : ''} ${['publish', 'completed'].includes(status.currentNode) ? 'completed' : ''}`}>
                      <div className="flow-node-index">4</div>
                      <div className="flow-node-info">
                        <div className="flow-node-name">Review & Format</div>
                        <div className="flow-node-desc">Verify code snippets, edit wording, create SEO metadata</div>
                      </div>
                      {['publish', 'completed'].includes(status.currentNode) && <CheckCircle size={16} style={{ color: 'var(--accent-success)' }} />}
                    </div>

                    {/* Connector */}
                    <div className={`flow-connector ${status.currentNode === 'review_format' ? 'active' : ''} ${['publish', 'completed'].includes(status.currentNode) ? 'completed' : ''}`}></div>

                    {/* Node 5: publish */}
                    <div className={`flow-node ${status.currentNode === 'publish' ? 'active' : ''} ${['completed'].includes(status.currentNode) ? 'completed' : ''}`}>
                      <div className="flow-node-index">5</div>
                      <div className="flow-node-info">
                        <div className="flow-node-name">Publish Static Content</div>
                        <div className="flow-node-desc">Write markdown file and update catalog JSON index</div>
                      </div>
                      {['completed'].includes(status.currentNode) && <CheckCircle size={16} style={{ color: 'var(--accent-success)' }} />}
                    </div>

                  </div>
                </div>
              </div>

              {/* Right Column: Live Terminal Logger & Settings */}
              <div style={{ display: 'flex', flexDirection: 'column', gap: '1.5rem' }}>
                
                {/* Console Logs */}
                <div className="panel" style={{ flex: 1 }}>
                  <div className="terminal-header">
                    <div className="terminal-dots">
                      <div className="terminal-dot red" />
                      <div className="terminal-dot yellow" />
                      <div className="terminal-dot green" />
                    </div>
                    <span>Agent Execution Stream</span>
                  </div>
                  <div className="terminal-window">
                    {status.logs && status.logs.length > 0 ? (
                      status.logs.map((log, index) => {
                        let logClass = "info";
                        if (log.includes("--- Node:")) logClass = "node";
                        else if (log.includes("published successfully") || log.includes("passed")) logClass = "success";
                        else if (log.includes("error") || log.includes("failed") || log.includes("Error")) logClass = "error";
                        
                        return (
                          <div key={index} className={`log-entry ${logClass}`}>
                            {log}
                          </div>
                        );
                      })
                    ) : (
                      <div style={{ color: 'var(--text-muted)' }}>
                        System ready. Initiate launch to view telemetry.
                      </div>
                    )}
                    {status.isRunning && <span className="terminal-cursor" />}
                    <div ref={terminalEndRef} />
                  </div>
                </div>

                {/* Configurations Panel */}
                <div className="panel">
                  <div className="panel-header">
                    <div className="panel-title">
                      <SettingsIcon />
                      <span>Agent Configurations</span>
                    </div>
                  </div>

                  <form className="settings-form" onSubmit={handleSaveSettings}>
                    <div className="form-group">
                      <label style={{ display: 'flex', alignItems: 'center', gap: '0.5rem' }}>
                        <Lock size={14} style={{ color: 'var(--accent-cyan)' }} />
                        <span>Groq API Key:</span>
                      </label>
                      <input 
                        type="password" 
                        placeholder={settings.isApiKeyConfigured ? "••••••••••••••••••••" : "Paste your gsk_... key"} 
                        className="form-input"
                        value={settings.groqApiKey}
                        onChange={(e) => setSettings({ ...settings, groqApiKey: e.target.value })}
                      />
                      <span style={{ fontSize: '0.7rem', color: 'var(--text-muted)' }}>
                        Keys are saved in a local `.env` file on your system.
                      </span>
                    </div>

                    <div className="form-group">
                      <label>Autonomous Interval (Hours):</label>
                      <input 
                        type="number" 
                        min="1" 
                        max="168"
                        className="form-input"
                        value={settings.intervalHours}
                        onChange={(e) => setSettings({ ...settings, intervalHours: e.target.value })}
                      />
                      <span style={{ fontSize: '0.7rem', color: 'var(--text-muted)' }}>
                        Sets the frequency of autonomous scheduled blog writing runs.
                      </span>
                    </div>

                    <div className="form-group">
                      <label>Seed Keyword Topics List:</label>
                      <div style={{ display: 'flex', gap: '0.5rem' }}>
                        <input 
                          type="text" 
                          placeholder="e.g. AI Agents in medical diagnosis" 
                          className="form-input"
                          style={{ flex: 1 }}
                          value={newTopicInput}
                          onChange={(e) => setNewTopicInput(e.target.value)}
                        />
                        <button 
                          type="button" 
                          className="btn-secondary" 
                          style={{ padding: '0.5rem 1rem' }}
                          onClick={handleAddTopic}
                        >
                          Add
                        </button>
                      </div>
                      <div className="topic-tag-list">
                        {settings.topics && settings.topics.map(topic => (
                          <div key={topic} className="topic-tag">
                            <span>{topic}</span>
                            <button 
                              type="button" 
                              className="topic-tag-remove"
                              onClick={() => handleRemoveTopic(topic)}
                            >
                              ×
                            </button>
                          </div>
                        ))}
                      </div>
                    </div>

                    <button type="submit" className="btn-primary" style={{ marginTop: '0.5rem' }}>
                      SAVE CONFIGURATION
                    </button>
                  </form>
                </div>

              </div>
            </div>

          </div>
        )}
      </main>

      {/* Shared Footer */}
      <footer className="footer">
        <p>© 2026 BlogBoard AI. Orchestrated by LangGraph & Groq.</p>
      </footer>
    </div>
  );
}

export default App;
