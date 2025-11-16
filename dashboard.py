import streamlit as st
import pandas as pd
import requests
import time
from datetime import datetime, timedelta
import plotly.graph_objects as go
import plotly.express as px
from typing import Optional, Dict, Tuple
from db import DB

# Configuration
st.set_page_config(
    page_title="AI Cost Control Center",
    layout="wide",
    initial_sidebar_state="collapsed",
    page_icon="🤖"
)

DB_PATH = 'requests.db'
API_URL = "http://127.0.0.1:8000/api/v1/chat"

# Advanced CSS with animations and modern design
st.markdown("""
    <style>
    /* Global Styles */
    @import url('https://fonts.googleapis.com/css2?family=Inter:wght@300;400;600;700&display=swap');
    
    * {
        font-family: 'Inter', sans-serif;
    }
    
    /* Animated gradient background */
    .main {
        background: linear-gradient(-45deg, #0f1419, #1a1f2e, #0f1419, #1e2936);
        background-size: 400% 400%;
        animation: gradientShift 15s ease infinite;
    }
    
    @keyframes gradientShift {
        0% { background-position: 0% 50%; }
        50% { background-position: 100% 50%; }
        100% { background-position: 0% 50%; }
    }
    
    /* Header styling */
    .dashboard-header {
        background: linear-gradient(135deg, #667eea 0%, #764ba2 100%);
        padding: 2rem;
        border-radius: 15px;
        margin-bottom: 2rem;
        box-shadow: 0 8px 32px rgba(102, 126, 234, 0.3);
        animation: slideDown 0.6s ease-out;
    }
    
    @keyframes slideDown {
        from { transform: translateY(-50px); opacity: 0; }
        to { transform: translateY(0); opacity: 1; }
    }
    
    .dashboard-title {
        font-size: 3rem;
        font-weight: 700;
        color: white;
        margin: 0;
        text-shadow: 2px 2px 4px rgba(0,0,0,0.3);
    }
    
    .dashboard-subtitle {
        font-size: 1.2rem;
        color: rgba(255,255,255,0.9);
        margin-top: 0.5rem;
    }
    
    /* Metric cards with glass morphism */
    .metric-card {
        background: rgba(255, 255, 255, 0.05);
        backdrop-filter: blur(10px);
        border: 1px solid rgba(255, 255, 255, 0.1);
        border-radius: 15px;
        padding: 1.5rem;
        transition: all 0.3s ease;
        animation: fadeIn 0.8s ease-out;
        height: 100%;
    }
    
    .metric-card h4 {
        margin-top: 0 !important;
        margin-bottom: 1rem !important;
        padding-bottom: 0.5rem;
        border-bottom: 1px solid rgba(255, 255, 255, 0.1);
        color: white !important;
    }
    
    .metric-card:hover {
        transform: translateY(-5px);
        box-shadow: 0 12px 24px rgba(102, 126, 234, 0.2);
        background: rgba(255, 255, 255, 0.08);
    }
    
    @keyframes fadeIn {
        from { opacity: 0; transform: scale(0.95); }
        to { opacity: 1; transform: scale(1); }
    }
    
    /* Chat interface styling */
    .chat-container {
        background: rgba(255, 255, 255, 0.03);
        backdrop-filter: blur(10px);
        border: 1px solid rgba(255, 255, 255, 0.1);
        border-radius: 15px;
        padding: 1.5rem;
        margin: 1rem 0;
        animation: slideRight 0.6s ease-out;
    }
    
    @keyframes slideRight {
        from { transform: translateX(-50px); opacity: 0; }
        to { transform: translateX(0); opacity: 1; }
    }
    
    .message-bubble {
        background: linear-gradient(135deg, #667eea 0%, #764ba2 100%);
        padding: 1rem 1.5rem;
        border-radius: 20px 20px 5px 20px;
        margin: 1rem 0;
        color: white;
        animation: messageSlide 0.4s ease-out;
        box-shadow: 0 4px 12px rgba(102, 126, 234, 0.3);
    }
    
    @keyframes messageSlide {
        from { transform: translateX(-20px); opacity: 0; }
        to { transform: translateX(0); opacity: 1; }
    }
    
    .response-bubble {
        background: rgba(255, 255, 255, 0.05);
        border: 1px solid rgba(255, 255, 255, 0.1);
        padding: 1rem 1.5rem;
        border-radius: 20px 20px 20px 5px;
        margin: 1rem 0;
        animation: messageSlide 0.5s ease-out;
    }
    
    /* Status indicators with pulse animation */
    .status-indicator {
        display: inline-block;
        width: 12px;
        height: 12px;
        border-radius: 50%;
        margin-right: 8px;
        animation: pulse 2s ease-in-out infinite;
    }
    
    .status-success { background: #10b981; }
    .status-warning { background: #f59e0b; }
    .status-error { background: #ef4444; }
    
    @keyframes pulse {
        0%, 100% { opacity: 1; transform: scale(1); }
        50% { opacity: 0.7; transform: scale(1.1); }
    }
    
    /* Loading animation */
    .loading-spinner {
        border: 3px solid rgba(255, 255, 255, 0.1);
        border-top: 3px solid #667eea;
        border-radius: 50%;
        width: 40px;
        height: 40px;
        animation: spin 1s linear infinite;
        margin: 20px auto;
    }
    
    @keyframes spin {
        0% { transform: rotate(0deg); }
        100% { transform: rotate(360deg); }
    }
    
    /* Chart containers */
    .chart-container {
        background: rgba(255, 255, 255, 0.03);
        backdrop-filter: blur(10px);
        border: 1px solid rgba(255, 255, 255, 0.1);
        border-radius: 15px;
        padding: 1.5rem;
        margin: 1rem 0;
        animation: fadeIn 1s ease-out;
    }
    
    /* Routing path visualization */
    .routing-step {
        background: rgba(102, 126, 234, 0.1);
        border-left: 4px solid #667eea;
        padding: 1rem;
        margin: 0.5rem 0;
        border-radius: 0 8px 8px 0;
        animation: slideRight 0.5s ease-out;
        transition: all 0.3s ease;
    }
    
    .routing-step:hover {
        background: rgba(102, 126, 234, 0.2);
        transform: translateX(5px);
    }
    
    /* Input styling */
    .stTextArea textarea, .stTextInput input {
        background: rgba(255, 255, 255, 0.05) !important;
        border: 1px solid rgba(255, 255, 255, 0.1) !important;
        border-radius: 10px !important;
        color: white !important;
        transition: all 0.3s ease !important;
    }
    
    .stTextArea textarea:focus, .stTextInput input:focus {
        border-color: #667eea !important;
        box-shadow: 0 0 0 2px rgba(102, 126, 234, 0.2) !important;
    }
    
    /* Button styling */
    .stButton button {
        background: linear-gradient(135deg, #667eea 0%, #764ba2 100%) !important;
        border: none !important;
        border-radius: 10px !important;
        padding: 0.75rem 2rem !important;
        font-weight: 600 !important;
        transition: all 0.3s ease !important;
        box-shadow: 0 4px 12px rgba(102, 126, 234, 0.3) !important;
    }
    
    .stButton button:hover {
        transform: translateY(-2px) !important;
        box-shadow: 0 6px 16px rgba(102, 126, 234, 0.4) !important;
    }
    
    /* Tabs styling - FIXED */
    .stTabs [data-baseweb="tab-list"] {
        gap: 12px !important;
        background: rgba(255, 255, 255, 0.03);
        padding: 0.75rem !important;
        border-radius: 10px;
    }
    
    .stTabs [data-baseweb="tab"] {
        background: transparent;
        border-radius: 8px;
        color: rgba(255, 255, 255, 0.6);
        font-weight: 600;
        padding: 0.75rem 1.5rem !important;
        margin: 0 !important;
    }
    
    .stTabs [aria-selected="true"] {
        background: linear-gradient(135deg, #667eea 0%, #764ba2 100%);
        color: white;
    }
    
    /* Metric value styling */
    [data-testid="stMetricValue"] {
        font-size: 2rem !important;
        font-weight: 700 !important;
        color: white !important;
    }
    
    /* DataFrame styling */
    .dataframe {
        background: rgba(255, 255, 255, 0.03) !important;
        border-radius: 10px !important;
    }
    
    /* Scrollbar styling */
    ::-webkit-scrollbar {
        width: 8px;
        height: 8px;
    }
    
    ::-webkit-scrollbar-track {
        background: rgba(255, 255, 255, 0.05);
    }
    
    ::-webkit-scrollbar-thumb {
        background: rgba(102, 126, 234, 0.5);
        border-radius: 4px;
    }
    
    ::-webkit-scrollbar-thumb:hover {
        background: rgba(102, 126, 234, 0.7);
    }
    
    /* Success/Error messages */
    .stSuccess, .stError, .stWarning, .stInfo {
        border-radius: 10px !important;
        animation: fadeIn 0.5s ease-out !important;
    }
    
    /* Real-time indicator */
    .live-indicator {
        display: inline-flex;
        align-items: center;
        gap: 8px;
        padding: 0.5rem 1rem;
        background: rgba(16, 185, 129, 0.1);
        border: 1px solid rgba(16, 185, 129, 0.3);
        border-radius: 20px;
        font-weight: 600;
        color: #10b981;
    }
    
    .live-dot {
        width: 8px;
        height: 8px;
        background: #10b981;
        border-radius: 50%;
        animation: pulse 2s ease-in-out infinite;
    }
    
    /* Section headers */
    .section-header {
        color: white !important;
        font-size: 1.5rem !important;
        font-weight: 600 !important;
        margin-bottom: 1rem !important;
        padding-bottom: 0.5rem !important;
        border-bottom: 2px solid rgba(102, 126, 234, 0.3) !important;
    }
    </style>
""", unsafe_allow_html=True)


@st.cache_data(ttl=3)
def load_requests(limit: int = 1000) -> pd.DataFrame:
    """Load requests from database with caching."""
    try:
        db = DB(DB_PATH)
        rows = db.fetch_all(limit)
        
        if not rows:
            return pd.DataFrame()
        
        df = pd.DataFrame(rows)
        
        # Normalize decision JSON
        df['model'] = df['decision'].apply(lambda d: d.get('model') if isinstance(d, dict) else None)
        df['task'] = df['decision'].apply(lambda d: d.get('task') if isinstance(d, dict) else None)
        df['confidence'] = df['decision'].apply(lambda d: d.get('confidence') if isinstance(d, dict) else None)
        
        # Add timestamp for time-series analysis
        if 'timestamp' in df.columns:
            df['datetime'] = pd.to_datetime(df['timestamp'], unit='s')
        
        return df
    except Exception as e:
        st.error(f"⚠️ Database error: {e}")
        return pd.DataFrame()


def call_api(prompt: str, user_id: str = 'streamlit_user') -> Tuple[Optional[Dict], Optional[int]]:
    """Call the chat API and return response with latency."""
    payload = {"user_id": user_id, "prompt": prompt, "metadata": {}}
    
    try:
        t0 = time.time()
        resp = requests.post(API_URL, json=payload, timeout=30)
        t1 = time.time()
        latency = int((t1 - t0) * 1000)
        
        resp.raise_for_status()
        return resp.json(), latency
    except requests.exceptions.Timeout:
        return {"error": "Request timed out"}, None
    except requests.exceptions.ConnectionError:
        return {"error": f"Could not connect to {API_URL}"}, None
    except Exception as e:
        return {"error": str(e)}, None


def create_gauge_chart(value: float, title: str, max_val: float = 100, color: str = "#667eea"):
    """Create a gauge chart for metrics."""
    fig = go.Figure(go.Indicator(
        mode="gauge+number+delta",
        value=value,
        domain={'x': [0, 1], 'y': [0, 1]},
        title={'text': title, 'font': {'size': 16, 'color': 'white'}},
        delta={'reference': max_val * 0.7},
        gauge={
            'axis': {'range': [None, max_val], 'tickcolor': 'white'},
            'bar': {'color': color},
            'bgcolor': 'rgba(255,255,255,0.1)',
            'borderwidth': 2,
            'bordercolor': 'rgba(255,255,255,0.2)',
            'steps': [
                {'range': [0, max_val * 0.5], 'color': 'rgba(102, 126, 234, 0.2)'},
                {'range': [max_val * 0.5, max_val * 0.75], 'color': 'rgba(102, 126, 234, 0.3)'},
                {'range': [max_val * 0.75, max_val], 'color': 'rgba(102, 126, 234, 0.4)'}
            ],
            'threshold': {
                'line': {'color': '#ef4444', 'width': 4},
                'thickness': 0.75,
                'value': max_val * 0.9
            }
        }
    ))
    
    fig.update_layout(
        paper_bgcolor='rgba(0,0,0,0)',
        plot_bgcolor='rgba(0,0,0,0)',
        font={'color': 'white', 'family': 'Inter'},
        height=250,
        margin=dict(l=20, r=20, t=50, b=20)
    )
    
    return fig


def create_model_distribution_chart(df: pd.DataFrame):
    """Create an animated donut chart for model distribution."""
    if 'model' not in df.columns:
        return None
    
    model_counts = df['model'].value_counts()
    
    fig = go.Figure(data=[go.Pie(
        labels=model_counts.index,
        values=model_counts.values,
        hole=0.5,
        marker=dict(
            colors=['#667eea', '#764ba2', '#f59e0b', '#10b981', '#ef4444'],
            line=dict(color='rgba(255,255,255,0.2)', width=2)
        ),
        textinfo='label+percent',
        textfont=dict(size=14, color='white'),
        hovertemplate='<b>%{label}</b><br>Count: %{value}<br>Percentage: %{percent}<extra></extra>'
    )])
    
    fig.update_layout(
        title={'text': '🤖 Model Distribution', 'font': {'size': 20, 'color': 'white'}, 'x': 0.5},
        paper_bgcolor='rgba(0,0,0,0)',
        plot_bgcolor='rgba(0,0,0,0)',
        font={'color': 'white', 'family': 'Inter'},
        height=400,
        showlegend=True,
        legend=dict(bgcolor='rgba(255,255,255,0.05)', bordercolor='rgba(255,255,255,0.1)', borderwidth=1)
    )
    
    return fig


def create_latency_timeline(df: pd.DataFrame):
    """Create an interactive latency timeline."""
    if 'datetime' not in df.columns or 'latency_ms' not in df.columns:
        return None
    
    fig = go.Figure()
    
    # Add latency line
    fig.add_trace(go.Scatter(
        x=df['datetime'],
        y=df['latency_ms'],
        mode='lines+markers',
        name='Latency',
        line=dict(color='#667eea', width=2),
        marker=dict(size=6, color='#764ba2'),
        fill='tozeroy',
        fillcolor='rgba(102, 126, 234, 0.2)',
        hovertemplate='<b>Time:</b> %{x}<br><b>Latency:</b> %{y} ms<extra></extra>'
    ))
    
    # Add average line
    avg_latency = df['latency_ms'].mean()
    fig.add_hline(
        y=avg_latency,
        line_dash="dash",
        line_color="#f59e0b",
        annotation_text=f"Avg: {avg_latency:.0f}ms",
        annotation_position="right"
    )
    
    fig.update_layout(
        title={'text': '⚡ Latency Over Time', 'font': {'size': 20, 'color': 'white'}, 'x': 0.5},
        xaxis_title='Time',
        yaxis_title='Latency (ms)',
        paper_bgcolor='rgba(0,0,0,0)',
        plot_bgcolor='rgba(0,0,0,0)',
        font={'color': 'white', 'family': 'Inter'},
        height=400,
        hovermode='x unified',
        xaxis=dict(gridcolor='rgba(255,255,255,0.1)'),
        yaxis=dict(gridcolor='rgba(255,255,255,0.1)')
    )
    
    return fig


def create_cost_chart(df: pd.DataFrame):
    """Create cumulative cost chart."""
    if 'datetime' not in df.columns or 'cost_estimate' not in df.columns:
        return None
    
    df_sorted = df.sort_values('datetime')
    df_sorted['cumulative_cost'] = df_sorted['cost_estimate'].cumsum()
    
    fig = go.Figure()
    
    fig.add_trace(go.Scatter(
        x=df_sorted['datetime'],
        y=df_sorted['cumulative_cost'],
        mode='lines',
        name='Cumulative Cost',
        line=dict(color='#10b981', width=3),
        fill='tozeroy',
        fillcolor='rgba(16, 185, 129, 0.2)',
        hovertemplate='<b>Time:</b> %{x}<br><b>Cost:</b> $%{y:.6f}<extra></extra>'
    ))
    
    fig.update_layout(
        title={'text': '💰 Cumulative Cost', 'font': {'size': 20, 'color': 'white'}, 'x': 0.5},
        xaxis_title='Time',
        yaxis_title='Cost (USD)',
        paper_bgcolor='rgba(0,0,0,0)',
        plot_bgcolor='rgba(0,0,0,0)',
        font={'color': 'white', 'family': 'Inter'},
        height=400,
        hovermode='x unified',
        xaxis=dict(gridcolor='rgba(255,255,255,0.1)'),
        yaxis=dict(gridcolor='rgba(255,255,255,0.1)')
    )
    
    return fig


def create_heatmap(df: pd.DataFrame):
    """Create task-model heatmap."""
    if 'task' not in df.columns or 'model' not in df.columns:
        return None
    
    heat_data = pd.crosstab(df['task'].fillna('unknown'), df['model'].fillna('unknown'))
    
    fig = go.Figure(data=go.Heatmap(
        z=heat_data.values,
        x=heat_data.columns,
        y=heat_data.index,
        colorscale='Viridis',
        hovertemplate='<b>Task:</b> %{y}<br><b>Model:</b> %{x}<br><b>Count:</b> %{z}<extra></extra>'
    ))
    
    fig.update_layout(
        title={'text': '🎯 Task × Model Heatmap', 'font': {'size': 20, 'color': 'white'}, 'x': 0.5},
        paper_bgcolor='rgba(0,0,0,0)',
        plot_bgcolor='rgba(0,0,0,0)',
        font={'color': 'white', 'family': 'Inter'},
        height=400,
        xaxis=dict(side='bottom'),
        yaxis=dict(side='left')
    )
    
    return fig


def main():
    """Main application."""
    
    # Header
    st.markdown("""
        <div class="dashboard-header">
            <h1 class="dashboard-title">🤖 AI Cost Control Center</h1>
            <p class="dashboard-subtitle">Real-time monitoring, routing intelligence, and cost optimization</p>
            <div class="live-indicator">
                <div class="live-dot"></div>
                <span>LIVE</span>
            </div>
        </div>
    """, unsafe_allow_html=True)
    
    # Load data
    df = load_requests(500)
    
    # Top KPIs Row
    col1, col2, col3, col4, col5 = st.columns(5)
    
    total_requests = len(df) if not df.empty else 0
    unique_models = df['model'].nunique() if not df.empty and 'model' in df.columns else 0
    avg_latency = int(df['latency_ms'].mean()) if not df.empty and 'latency_ms' in df.columns else 0
    total_cost = df['cost_estimate'].sum() if not df.empty and 'cost_estimate' in df.columns else 0.0
    avg_confidence = df['confidence'].mean() if not df.empty and 'confidence' in df.columns else 0.0
    
    with col1:
        st.metric("📊 Total Requests", f"{total_requests:,}", delta="Live")
    with col2:
        st.metric("🤖 Active Models", unique_models)
    with col3:
        st.metric("⚡ Avg Latency", f"{avg_latency}ms")
    with col4:
        st.metric("💰 Total Cost", f"${total_cost:.6f}")
    with col5:
        st.metric("🎯 Avg Confidence", f"{avg_confidence:.2f}")
    
    st.markdown("---")
    
    # Main tabs
    tab1, tab2, tab3, tab4 = st.tabs(["💬 Live Chat", "📊 Analytics", "📈 Performance", "🔍 Deep Dive"])
    
    with tab1:
        st.markdown('<h3 class="section-header">🗣️ Interactive Testing Console</h3>', unsafe_allow_html=True)
        
        col_left, col_right = st.columns([1, 1])
        
        with col_left:
            st.markdown('<div class="chat-container">', unsafe_allow_html=True)
            
            with st.form("chat_form", clear_on_submit=False):
                user_id = st.text_input("👤 User ID", value="iKartik")
                user_prompt = st.text_area(
                    "💭 Enter your prompt",
                    height=150,
                    placeholder="Type your message here... (e.g., 'Explain quantum computing')"
                )
                
                col_btn1, col_btn2, col_btn3 = st.columns([1, 1, 1])
                with col_btn1:
                    send_btn = st.form_submit_button("🚀 Send", use_container_width=True)
                with col_btn2:
                    random_btn = st.form_submit_button("🎲 Random Test", use_container_width=True)
                with col_btn3:
                    clear_btn = st.form_submit_button("🔄 Clear", use_container_width=True)
            
            st.markdown('</div>', unsafe_allow_html=True)
            
            # Handle random test button
            if random_btn:
                test_prompts = [
                # Simple Queries (should route to CHEAP model - phi-3-mini)
                "Hi",
                "Hello there",
                "Thanks",
                "Good morning",
                "What's up?",
                
                # Factual Questions (should route to MEDIUM model - llama-3-8b)
                "What is machine learning?",
                "Who invented the telephone?",
                "When was Python created?",
                "Where is the Eiffel Tower?",
                "What is the capital of Japan?",
                
                # Code-Related (should route to MEDIUM model - llama-3-8b)
                "Write a function to reverse a string",
                "def fibonacci(n): # complete this function",
                "How do I sort an array in JavaScript?",
                "Debug this code: print('hello world')",
                "Create a Python class for a bank account",
                "Explain how to use npm packages",
                "Write a SQL query to find duplicates",
                
                # Complex Reasoning (should route to EXPENSIVE model - gemini-2.5)
                "Explain blockchain in simple terms",
                "How does photosynthesis work?",
                "Compare and contrast democracy and autocracy",
                "Why is the sky blue? Explain the physics behind it",
                "Analyze the economic impact of artificial intelligence",
                "Evaluate the pros and cons of renewable energy",
                "Explain how neural networks learn from data",
                "What are the philosophical implications of consciousness?",
                
                # Creative Writing (should route to EXPENSIVE model - gemini-2.5)
                "Write a haiku about AI",
                "Compose a short story about time travel",
                "Create a poem about the ocean",
                "Write a creative advertisement for a coffee shop",
                "Generate a fictional dialogue between Einstein and Newton",
                "Write lyrics for a song about friendship",
                
                # Mathematical/Analytical (should route to MEDIUM model - llama-3-8b)
                "Calculate 127 * 43",
                "Solve for x: 2x + 5 = 15",
                "What is the derivative of x^3?",
                "Find the area of a circle with radius 7",
                "Prove the Pythagorean theorem",
                
                # Summarization (should route to CHEAP model - phi-3-mini)
                "Summarize the main points",
                "Give me a brief overview",
                "TLDR version please",
                "Briefly explain this concept",
                
                # Sensitive Data (should route to EXPENSIVE model - gemini-2.5)
                "My password is secure123",
                "Store this API key for me",
                "Here's my credit card number",
                
                # General/Advice (should route to MEDIUM model - llama-3-8b)
                "What are the benefits of meditation?",
                "How can I improve my productivity?",
                "What are good habits for healthy living?",
                "Tips for learning a new language",
                
                # Long Complex Prompts (should route to EXPENSIVE model - gemini-2.5)
                "Explain the complete history of the internet from ARPANET to modern social media, including key technological breakthroughs and societal impacts"
            ]
                import random
                user_prompt = random.choice(test_prompts)
                send_btn = True
            
            if send_btn and user_prompt and user_prompt.strip():
                with st.spinner("🔄 Processing your request..."):
                    data, client_latency = call_api(user_prompt, user_id)
                
                if data and 'error' not in data:
                    st.markdown('<div class="message-bubble">📤 <strong>You:</strong> ' + user_prompt + '</div>', unsafe_allow_html=True)
                    
                    meta = data.get('meta', {})
                    response_text = data.get('response', '')
                    
                    st.markdown('<div class="response-bubble">🤖 <strong>Assistant:</strong> ' + response_text + '</div>', unsafe_allow_html=True)
                    
                    # Refresh data
                    st.cache_data.clear()
                else:
                    st.error(f"❌ Error: {data.get('error', 'Unknown error')}")
        
        with col_right:
            if 'send_btn' in locals() and send_btn and user_prompt and user_prompt.strip() and data and 'error' not in data:
                st.markdown('<h3 class="section-header">🔀 Routing Intelligence</h3>', unsafe_allow_html=True)
                
                meta = data.get('meta', {})
                
                # Routing metrics
                metric_col1, metric_col2, metric_col3 = st.columns(3)
                metric_col1.metric("🎯 Model", meta.get('model', '—'))
                metric_col2.metric("📋 Task", meta.get('task', '—'))
                metric_col3.metric("✅ Confidence", f"{meta.get('confidence', 0):.2f}")
                
                # Routing path visualization
                st.markdown('<div class="chart-container"><h4 style="margin-top: 0; margin-bottom: 0; color: white;">🛤️ Request Lifecycle</h4>', unsafe_allow_html=True)
                st.markdown(f"""
                <div class="routing-step">
                    <strong>1️⃣ Gateway Reception</strong><br>
                    <span style="opacity: 0.8;">Request received and validated</span>
                </div>
                <div class="routing-step">
                    <strong>2️⃣ Router Analysis</strong><br>
                    <span style="opacity: 0.8;">Policy: {meta.get('policy_version', 'default')}</span>
                </div>
                <div class="routing-step">
                    <strong>3️⃣ Model Selection</strong><br>
                    <span style="opacity: 0.8;">Selected: <strong>{meta.get('model', 'unknown')}</strong> (confidence: {meta.get('confidence', 0):.2f})</span>
                </div>
                <div class="routing-step">
                    <strong>4️⃣ Inference Execution</strong><br>
                    <span style="opacity: 0.8;">Latency: <strong>{client_latency}ms</strong></span>
                </div>
                <div class="routing-step">
                    <strong>5️⃣ Response Delivered</strong><br>
                    <span style="opacity: 0.8;">Status: <span class="status-indicator status-success"></span>Success</span>
                </div>
                """, unsafe_allow_html=True)
                st.markdown('</div>', unsafe_allow_html=True)
                
                # Metadata expander
                with st.expander("🔍 View Raw Metadata"):
                    st.json(meta)
    
    with tab2:
        st.markdown('<h3 class="section-header">📊 Real-Time Analytics Dashboard</h3>', unsafe_allow_html=True)
        
        if df.empty:
            st.info("📭 No data available yet. Start chatting to generate analytics!")
        else:
            # Charts row 1
            chart_col1, chart_col2 = st.columns(2)
            
            with chart_col1:
                st.markdown('<div class="chart-container"><h4 style="margin-top: -1; margin-bottom: -1; color: white;">🤖 Model Distribution</h4>', unsafe_allow_html=True)
                fig_model = create_model_distribution_chart(df)
                if fig_model:
                    st.plotly_chart(fig_model, use_container_width=True, config={'displayModeBar': False})
                st.markdown('</div>', unsafe_allow_html=True)
            
            with chart_col2:
                st.markdown('<div class="chart-container"><h4 style="margin-top: 0; margin-bottom: 0; color: white;">📊 Gauge Metrics</h4>', unsafe_allow_html=True)
                # Gauge charts
                gauge_col1, gauge_col2 = st.columns(2)
                with gauge_col1:
                    fig_latency_gauge = create_gauge_chart(avg_latency, "Avg Latency", 1000, "#667eea")
                    st.plotly_chart(fig_latency_gauge, use_container_width=True, config={'displayModeBar': False})
                with gauge_col2:
                    fig_confidence_gauge = create_gauge_chart(avg_confidence * 100, "Avg Confidence", 100, "#10b981")
                    st.plotly_chart(fig_confidence_gauge, use_container_width=True, config={'displayModeBar': False})
                st.markdown('</div>', unsafe_allow_html=True)
            
            # Charts row 2
            chart_col3, chart_col4 = st.columns(2)
            
            with chart_col3:
                st.markdown('<div class="chart-container"><h4 style="margin-top: 0; margin-bottom: 0; color: white;">⚡ Latency Over Time</h4>', unsafe_allow_html=True)
                fig_latency = create_latency_timeline(df)
                if fig_latency:
                    st.plotly_chart(fig_latency, use_container_width=True, config={'displayModeBar': False})
                st.markdown('</div>', unsafe_allow_html=True)
            
            with chart_col4:
                st.markdown('<div class="chart-container"><h4 style="margin-top: 0; margin-bottom: 0; color: white;">💰 Cumulative Cost</h4>', unsafe_allow_html=True)
                fig_cost = create_cost_chart(df)
                if fig_cost:
                    st.plotly_chart(fig_cost, use_container_width=True, config={'displayModeBar': False})
                st.markdown('</div>', unsafe_allow_html=True)
            
            # Heatmap
            st.markdown('<div class="chart-container"><h4 style="margin-top: 0; margin-bottom: 0; color: white;">🎯 Task × Model Heatmap</h4>', unsafe_allow_html=True)
            fig_heatmap = create_heatmap(df)
            if fig_heatmap:
                st.plotly_chart(fig_heatmap, use_container_width=True, config={'displayModeBar': False})
            st.markdown('</div>', unsafe_allow_html=True)
    
    with tab3:
        st.markdown('<h3 class="section-header">📈 Performance Metrics & Insights</h3>', unsafe_allow_html=True)
        
        if df.empty:
            st.info("📭 No performance data available yet.")
        else:
            # Performance summary
            perf_col1, perf_col2, perf_col3, perf_col4 = st.columns(4)
            
            with perf_col1:
                with st.container():
                    st.markdown('<div class="chart-container"><h4 style="margin-top: 0; margin-bottom: 0; color: white;">⚡ Latency Stats</h4>', unsafe_allow_html=True)
                    if 'latency_ms' in df.columns:
                        st.metric("Min", f"{df['latency_ms'].min():.0f}ms")
                        st.metric("Max", f"{df['latency_ms'].max():.0f}ms")
                        st.metric("P50", f"{df['latency_ms'].quantile(0.5):.0f}ms")
                        st.metric("P95", f"{df['latency_ms'].quantile(0.95):.0f}ms")
                        st.metric("P99", f"{df['latency_ms'].quantile(0.99):.0f}ms")
                    st.markdown('</div>', unsafe_allow_html=True)
            
            with perf_col2:
                with st.container():
                    st.markdown('<div class="chart-container"><h4 style="margin-top: 0; margin-bottom: 0; color: white;">💰 Cost Breakdown</h4>', unsafe_allow_html=True)
                    if 'cost_estimate' in df.columns and 'model' in df.columns:
                        cost_by_model = df.groupby('model')['cost_estimate'].sum().sort_values(ascending=False)
                        for model, cost in cost_by_model.items():
                            st.metric(str(model), f"${cost:.6f}")
                    st.markdown('</div>', unsafe_allow_html=True)
            
            with perf_col3:
                with st.container():
                    st.markdown('<div class="chart-container"><h4 style="margin-top: 0; margin-bottom: 0; color: white;">🎯 Rout Confidence</h4>', unsafe_allow_html=True)
                    if 'confidence' in df.columns:
                        high_conf = (df['confidence'] >= 0.8).sum()
                        med_conf = ((df['confidence'] >= 0.5) & (df['confidence'] < 0.8)).sum()
                        low_conf = (df['confidence'] < 0.5).sum()
                        
                        st.metric("High (≥0.8)", f"{high_conf} ({high_conf/len(df)*100:.1f}%)")
                        st.metric("Medium (0.5-0.8)", f"{med_conf} ({med_conf/len(df)*100:.1f}%)")
                        st.metric("Low (<0.5)", f"{low_conf} ({low_conf/len(df)*100:.1f}%)")
                    st.markdown('</div>', unsafe_allow_html=True)
            
            with perf_col4:
                with st.container():
                    st.markdown('<div class="chart-container"><h4 style="margin-top: 0; margin-bottom: 0; color: white;">📊 Request Volume</h4>', unsafe_allow_html=True)
                    if 'datetime' in df.columns:
                        now = datetime.now()
                        last_hour = (df['datetime'] > (now - timedelta(hours=1))).sum()
                        last_5min = (df['datetime'] > (now - timedelta(minutes=5))).sum()
                        
                        st.metric("Last Hour", f"{last_hour}")
                        st.metric("Last 5 Min", f"{last_5min}")
                        st.metric("Req/Min (avg)", f"{last_hour/60:.1f}")
                    st.markdown('</div>', unsafe_allow_html=True)
            
            st.markdown("---")
            
            # ... rest of tab3
            
            # Detailed performance charts
            perf_chart_col1, perf_chart_col2 = st.columns(2)
            
            with perf_chart_col1:
                st.markdown('<div class="chart-container"><h4 style="margin-top: 0; margin-bottom: 0; color: white;">⚡ Latency Distribution by Model</h4>', unsafe_allow_html=True)
                if 'latency_ms' in df.columns and 'model' in df.columns:
                    fig = px.box(
                        df,
                        x='model',
                        y='latency_ms',
                        color='model',
                        title='Latency Distribution by Model'
                    )
                    fig.update_layout(
                        paper_bgcolor='rgba(0,0,0,0)',
                        plot_bgcolor='rgba(0,0,0,0)',
                        font={'color': 'white', 'family': 'Inter'},
                        showlegend=False,
                        xaxis=dict(gridcolor='rgba(255,255,255,0.1)'),
                        yaxis=dict(gridcolor='rgba(255,255,255,0.1)')
                    )
                    st.plotly_chart(fig, use_container_width=True, config={'displayModeBar': False})
                st.markdown('</div>', unsafe_allow_html=True)
            
            with perf_chart_col2:
                st.markdown('<div class="chart-container"><h4 style="margin-top: 0; margin-bottom: 0; color: white;">🎯 Confidence Score Distribution</h4>', unsafe_allow_html=True)
                if 'confidence' in df.columns:
                    fig = px.histogram(
                        df,
                        x='confidence',
                        nbins=20,
                        title='Confidence Score Distribution'
                    )
                    fig.update_layout(
                        paper_bgcolor='rgba(0,0,0,0)',
                        plot_bgcolor='rgba(0,0,0,0)',
                        font={'color': 'white', 'family': 'Inter'},
                        xaxis=dict(gridcolor='rgba(255,255,255,0.1)'),
                        yaxis=dict(gridcolor='rgba(255,255,255,0.1)')
                    )
                    st.plotly_chart(fig, use_container_width=True, config={'displayModeBar': False})
                st.markdown('</div>', unsafe_allow_html=True)
    
    with tab4:
        st.markdown('<h3 class="section-header">🔍 Deep Dive Analysis</h3>', unsafe_allow_html=True)
        
        if df.empty:
            st.info("📭 No data available for analysis.")
        else:
            # Filters
            st.markdown("#### 🔧 Filters")
            filter_col1, filter_col2, filter_col3 = st.columns(3)
            
            with filter_col1:
                selected_model = 'All'
                if 'model' in df.columns:
                    models = ['All'] + list(df['model'].dropna().unique())
                    selected_model = st.selectbox("Filter by Model", models)
            
            with filter_col2:
                selected_task = 'All'
                if 'task' in df.columns:
                    tasks = ['All'] + list(df['task'].dropna().unique())
                    selected_task = st.selectbox("Filter by Task", tasks)
            
            with filter_col3:
                time_range = st.selectbox("Time Range", ["Last Hour", "Last 6 Hours", "Last 24 Hours", "All Time"])
            
            # Apply filters
            filtered_df = df.copy()
            
            if selected_model != 'All':
                filtered_df = filtered_df[filtered_df['model'] == selected_model]
            
            if selected_task != 'All':
                filtered_df = filtered_df[filtered_df['task'] == selected_task]
            
            if 'datetime' in filtered_df.columns:
                now = datetime.now()
                if time_range == "Last Hour":
                    filtered_df = filtered_df[filtered_df['datetime'] > (now - timedelta(hours=1))]
                elif time_range == "Last 6 Hours":
                    filtered_df = filtered_df[filtered_df['datetime'] > (now - timedelta(hours=6))]
                elif time_range == "Last 24 Hours":
                    filtered_df = filtered_df[filtered_df['datetime'] > (now - timedelta(hours=24))]
            
            st.markdown(f"#### 📊 Showing {len(filtered_df)} of {len(df)} requests")
            
            # Detailed table with search
            st.markdown("#### 🔎 Request Log")
            search_query = st.text_input("🔍 Search prompts", placeholder="Search by keyword...")
            
            if search_query:
                filtered_df = filtered_df[filtered_df['prompt'].str.contains(search_query, case=False, na=False)]
            
            # Display columns selection
            all_cols = list(filtered_df.columns)
            default_cols = ['id', 'user_id', 'prompt', 'model', 'task', 'confidence', 'latency_ms', 'cost_estimate']
            display_cols = [col for col in default_cols if col in all_cols]
            
            st.dataframe(
                filtered_df[display_cols],
                use_container_width=True,
                height=500
            )
            
            # Export options
            st.markdown("#### 💾 Export Data")
            export_col1, export_col2, export_col3 = st.columns(3)
            
            with export_col1:
                csv = filtered_df.to_csv(index=False)
                st.download_button(
                    label="📥 Download CSV",
                    data=csv,
                    file_name=f"cost_control_data_{datetime.now().strftime('%Y%m%d_%H%M%S')}.csv",
                    mime="text/csv",
                    use_container_width=True
                )
            
            with export_col2:
                json_data = filtered_df.to_json(orient='records', indent=2)
                st.download_button(
                    label="📥 Download JSON",
                    data=json_data,
                    file_name=f"cost_control_data_{datetime.now().strftime('%Y%m%d_%H%M%S')}.json",
                    mime="application/json",
                    use_container_width=True
                )
            
            with export_col3:
                if st.button("🔄 Refresh Data", use_container_width=True):
                    st.cache_data.clear()
                    st.rerun()
    
    # Footer with auto-refresh
    st.markdown("---")
    footer_col1, footer_col2, footer_col3 = st.columns([2, 1, 1])
    
    with footer_col1:
        st.markdown("""
            <div style="padding: 1rem; background: rgba(255,255,255,0.03); border-radius: 10px;">
                <strong>💡 Pro Tip:</strong> This dashboard auto-refreshes every 3 seconds. 
                For production, integrate with Prometheus + Grafana for enterprise-grade monitoring.
            </div>
        """, unsafe_allow_html=True)
    
    with footer_col2:
        st.markdown(f"""
            <div style="text-align: center; padding: 1rem; background: rgba(255,255,255,0.03); border-radius: 10px;">
                <strong>🕐 Last Updated</strong><br>
                {datetime.now().strftime('%H:%M:%S')}
            </div>
        """, unsafe_allow_html=True)
    
    with footer_col3:
        st.markdown(f"""
            <div style="text-align: center; padding: 1rem; background: rgba(255,255,255,0.03); border-radius: 10px;">
                <strong>📡 Status</strong><br>
                <span class="status-indicator status-success"></span> Online
            </div>
        """, unsafe_allow_html=True)


if __name__ == "__main__":
    main()