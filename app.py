"""
Competitor Intelligence Agent — AI Demo
Give it a company name → agent autonomously researches company, competitors, pricing,
hiring signals, and news → generates a full competitive analysis report.
"""

import json
import time
import re
import streamlit as st
import requests
import pandas as pd
from datetime import datetime

st.set_page_config(page_title="Competitor Intel Agent", page_icon="🕵️", layout="wide", initial_sidebar_state="expanded")

st.markdown("""
<style>
    .main { padding-top: 1rem; }
    .stApp { background: linear-gradient(180deg, #0f172a 0%, #1e293b 100%); }
    h1, h2, h3 { color: #f1f5f9 !important; }
    p, li, span { color: #cbd5e1 !important; }
    .result-card {
        background: rgba(30, 41, 59, 0.8);
        border: 1px solid rgba(139, 92, 246, 0.3);
        border-radius: 12px;
        padding: 1.5rem;
        margin-bottom: 1rem;
    }
    [data-testid="stMetricValue"] { color: #a78bfa !important; font-size: 1.5rem !important; }
    [data-testid="stMetricLabel"] { color: #94a3b8 !important; }
    section[data-testid="stSidebar"] { background: #0f172a !important; }
    .stButton > button {
        background: linear-gradient(135deg, #8b5cf6, #7c3aed) !important;
        color: white !important; border: none !important;
        padding: 0.6rem 2rem !important; font-weight: 600 !important;
        border-radius: 8px !important; width: 100%;
    }
    .stButton > button:hover { background: linear-gradient(135deg, #7c3aed, #6d28d9) !important; }
    .agent-step {
        background: rgba(139, 92, 246, 0.08);
        border-left: 3px solid rgba(139, 92, 246, 0.5);
        border-radius: 0 8px 8px 0;
        padding: 0.75rem 1rem;
        margin-bottom: 0.5rem;
        font-size: 0.9rem;
    }
    .agent-think { border-left-color: #f59e0b !important; }
    .agent-act { border-left-color: #8b5cf6 !important; }
    .agent-result { border-left-color: #10b981 !important; }
</style>
""", unsafe_allow_html=True)


def get_key(name, sidebar_value):
    if sidebar_value:
        return sidebar_value
    try:
        return st.secrets[name]
    except Exception:
        return ""


def perplexity_search(query, api_key):
    """Single Perplexity search — the agent's research tool."""
    url = "https://api.perplexity.ai/chat/completions"
    headers = {"Authorization": f"Bearer {api_key}", "Content-Type": "application/json"}
    payload = {
        "model": "sonar",
        "messages": [
            {"role": "system", "content": "You are a business research analyst. Return detailed, factual information. No markdown fences. Do NOT include citation numbers like [1][2]."},
            {"role": "user", "content": query},
        ],
        "temperature": 0.1,
    }
    try:
        resp = requests.post(url, headers=headers, json=payload, timeout=30)
        resp.raise_for_status()
        content = resp.json()["choices"][0]["message"]["content"].strip()
        return re.sub(r'\[\d+\]', '', content)
    except Exception as e:
        return f"Search failed: {str(e)}"


def agent_decide_next_step(company_name, research_so_far, steps_taken, api_key):
    """Claude decides what to research next — this is the agent brain."""
    url = "https://api.anthropic.com/v1/messages"
    headers = {"x-api-key": api_key, "anthropic-version": "2023-06-01", "Content-Type": "application/json"}

    available_tools = [
        "SEARCH_COMPANY: Get company overview, size, funding, products",
        "SEARCH_COMPETITORS: Find main competitors and how they compare",
        "SEARCH_PRICING: Find pricing models and plans for the company and competitors",
        "SEARCH_HIRING: Check current hiring activity and what roles they are filling",
        "SEARCH_NEWS: Find recent news, launches, partnerships, funding rounds",
        "SEARCH_TECH_STACK: Find their technology stack and engineering blog posts",
        "SEARCH_REVIEWS: Find customer reviews, complaints, and sentiment",
        "GENERATE_REPORT: Compile all research into a final competitive analysis report (use this ONLY when you have enough data)"
    ]

    prompt = f"""You are a competitive intelligence agent researching '{company_name}'.

TOOLS AVAILABLE:
{chr(10).join(available_tools)}

RESEARCH COLLECTED SO FAR:
{json.dumps(research_so_far, indent=2) if research_so_far else "Nothing yet — this is the first step."}

STEPS ALREADY TAKEN: {', '.join(steps_taken) if steps_taken else 'None'}

RULES:
- You MUST gather data from at least 3 different tools before generating the report
- Pick the most logical next tool based on what you already know and what's missing
- If you have data from 4+ tools, you SHOULD choose GENERATE_REPORT
- Do NOT use more than 5 tools — prioritize the most important ones
- Explain your reasoning briefly

Return ONLY this JSON (no fences):
{{"thinking": "Brief reasoning about what to do next", "next_tool": "TOOL_NAME", "search_query": "The specific search query to use (only for SEARCH_ tools, leave empty for GENERATE_REPORT)"}}"""

    payload = {"model": "claude-haiku-4-5-20251001", "max_tokens": 512, "messages": [{"role": "user", "content": prompt}], "temperature": 0.2}
    try:
        resp = requests.post(url, headers=headers, json=payload, timeout=20)
        resp.raise_for_status()
        content = resp.json()["content"][0]["text"].strip()
        if content.startswith("```"):
            content = content.split("\n", 1)[1]
        if content.endswith("```"):
            content = content[:-3]
        content = content.strip()
        if content.startswith("json"):
            content = content[4:].strip()
        return json.loads(content)
    except Exception as e:
        return {"thinking": "Fallback — generating report with available data", "next_tool": "GENERATE_REPORT", "search_query": ""}


def generate_final_report(company_name, research_data, api_key):
    """Claude compiles all research into a structured report."""
    url = "https://api.anthropic.com/v1/messages"
    headers = {"x-api-key": api_key, "anthropic-version": "2023-06-01", "Content-Type": "application/json"}

    prompt = f"""You are a competitive intelligence analyst. Compile this research into a structured report for '{company_name}'.

RESEARCH DATA:
{json.dumps(research_data, indent=2)}

Write a comprehensive competitive analysis report with these sections:
1. COMPANY OVERVIEW — what they do, size, funding, market position
2. COMPETITIVE LANDSCAPE — who are the main competitors and how they compare
3. PRICING ANALYSIS — how their pricing compares to competitors (if data available)
4. HIRING & GROWTH SIGNALS — what their hiring says about their strategy
5. RECENT DEVELOPMENTS — news, launches, partnerships
6. TECHNOLOGY — their stack and technical approach (if data available)
7. CUSTOMER SENTIMENT — reviews, complaints, strengths (if data available)
8. STRATEGIC INSIGHTS — 3-5 key takeaways and recommendations

Return ONLY this JSON (no fences):
{{
    "company_overview": "...",
    "competitive_landscape": "...",
    "pricing_analysis": "...",
    "hiring_signals": "...",
    "recent_developments": "...",
    "technology": "...",
    "customer_sentiment": "...",
    "strategic_insights": ["insight 1", "insight 2", "insight 3", "insight 4", "insight 5"],
    "competitors": ["competitor 1", "competitor 2", "competitor 3"],
    "risk_level": "Low/Medium/High",
    "growth_trajectory": "Declining/Stable/Growing/Rapid Growth"
}}"""

    payload = {"model": "claude-haiku-4-5-20251001", "max_tokens": 4096, "messages": [{"role": "user", "content": prompt}], "temperature": 0.2}
    try:
        resp = requests.post(url, headers=headers, json=payload, timeout=45)
        resp.raise_for_status()
        content = resp.json()["content"][0]["text"].strip()
        if content.startswith("```"):
            content = content.split("\n", 1)[1]
        if content.endswith("```"):
            content = content[:-3]
        content = content.strip()
        if content.startswith("json"):
            content = content[4:].strip()
        return json.loads(content)
    except Exception as e:
        return {"error": f"Report generation failed: {str(e)}"}


def demo_agent_run():
    """Demo data for testing without API keys."""
    steps = [
        {"type": "think", "text": "Starting research on Notion. First, I need a company overview."},
        {"type": "act", "tool": "SEARCH_COMPANY", "query": "Notion company overview funding size"},
        {"type": "result", "text": "Notion is a productivity SaaS company founded in 2013. $10B+ valuation, ~1,300 employees..."},
        {"type": "think", "text": "Good overview. Now I need to find competitors."},
        {"type": "act", "tool": "SEARCH_COMPETITORS", "query": "Notion main competitors comparison"},
        {"type": "result", "text": "Main competitors: Coda, ClickUp, Confluence (Atlassian), Monday.com, Obsidian..."},
        {"type": "think", "text": "Have company + competitors. Need pricing data to compare."},
        {"type": "act", "tool": "SEARCH_PRICING", "query": "Notion pricing plans vs competitors"},
        {"type": "result", "text": "Notion: Free/$10/$15 per user/month. ClickUp: Free/$7/$12. Confluence: Free/$6.05/$11.55..."},
        {"type": "think", "text": "Good pricing comparison. Let me check hiring to understand growth direction."},
        {"type": "act", "tool": "SEARCH_HIRING", "query": "Notion current job openings hiring 2026"},
        {"type": "result", "text": "15+ open roles, heavy focus on AI/ML engineers, enterprise sales, and platform team..."},
        {"type": "think", "text": "Have 4 data points. Enough to generate a comprehensive report."},
        {"type": "act", "tool": "GENERATE_REPORT", "query": ""},
    ]
    report = {
        "company_overview": "[Demo] Notion is a $10B+ productivity SaaS company serving 100M+ users globally. Founded in 2013 in San Francisco. This is demo data — add API keys for real analysis.",
        "competitive_landscape": "[Demo] Main competitors are ClickUp, Coda, Confluence, and Monday.com. Notion leads in design and flexibility but faces pressure from ClickUp on pricing.",
        "pricing_analysis": "[Demo] Notion's $10-15/user/month pricing is mid-range. ClickUp undercuts at $7-12. Confluence is slightly cheaper. Notion justifies premium through AI features.",
        "hiring_signals": "[Demo] Heavy AI/ML hiring suggests doubling down on Notion AI. Enterprise sales hiring indicates push upmarket. Platform hiring suggests API ecosystem play.",
        "recent_developments": "[Demo] Launched Notion AI, expanded to enterprise tier, acquired Automate.io for workflow automation.",
        "technology": "[Demo] React frontend, Node.js backend, AWS infrastructure, custom block-based editor.",
        "customer_sentiment": "[Demo] Strong positive sentiment for flexibility and design. Complaints about performance with large databases and mobile experience.",
        "strategic_insights": [
            "[Demo] Notion is betting big on AI as a differentiator",
            "[Demo] Enterprise push is their next growth vector",
            "[Demo] ClickUp is the most aggressive pricing competitor",
            "[Demo] Platform/API strategy could create ecosystem lock-in",
            "[Demo] Mobile experience is a vulnerability competitors can exploit"
        ],
        "competitors": ["ClickUp", "Coda", "Confluence"],
        "risk_level": "Medium",
        "growth_trajectory": "Rapid Growth",
    }
    return steps, report


# ─── Sidebar ───
with st.sidebar:
    st.markdown("## 🕵️ Competitor Intel Agent")
    st.markdown("---")

    has_secrets = False
    try:
        has_secrets = bool(st.secrets["PERPLEXITY_API_KEY"]) and bool(st.secrets["CLAUDE_API_KEY"])
    except Exception:
        pass

    if has_secrets:
        sidebar_perplexity = ""
        sidebar_claude = ""
        demo_mode = False
    else:
        sidebar_perplexity = st.text_input("Perplexity API Key", type="password")
        sidebar_claude = st.text_input("Claude API Key", type="password")
        demo_mode = not (bool(sidebar_perplexity) and bool(sidebar_claude))

    st.markdown("---")
    st.markdown("### 🤖 How The Agent Works")
    st.caption("1. You give it a company name")
    st.caption("2. AI decides what to research first")
    st.caption("3. Searches, reads results, thinks about what's missing")
    st.caption("4. Picks next research tool autonomously")
    st.caption("5. Repeats until it has enough data")
    st.caption("6. Generates a full competitive analysis report")
    st.markdown("---")
    st.caption("This is an AI agent — it decides its own research path, not a fixed pipeline.")
    st.markdown("---")
    st.markdown("<div style='text-align:center;color:#475569;font-size:0.8rem;'>Powered by Perplexity AI + Claude</div>", unsafe_allow_html=True)


# ─── Main ───
st.markdown(
    "<h1 style='text-align:center;margin-bottom:0;'>🕵️ Competitor Intelligence Agent</h1>"
    "<p style='text-align:center;color:#a78bfa !important;font-size:1.1rem;margin-top:0.25rem;'>"
    "Give it a company name → AI agent autonomously researches and builds a competitive analysis</p>",
    unsafe_allow_html=True)

st.markdown("")

col_input, col_btn = st.columns([4, 1])
with col_input:
    company_name = st.text_input("Company name", placeholder="e.g. Notion, Stripe, Figma, HubSpot...", label_visibility="collapsed")
with col_btn:
    st.markdown("<div style='height:0.1rem'></div>", unsafe_allow_html=True)
    run_btn = st.button("🕵️ Investigate")


# ─── Execute ───
if run_btn and company_name.strip():
    company_name = company_name.strip()
    start_time = time.time()

    # Agent thinking log
    agent_log = st.container()

    if demo_mode:
        with st.status(f"🕵️ Agent investigating **{company_name}**...", expanded=True) as status:
            steps, report = demo_agent_run()
            for step in steps:
                if step["type"] == "think":
                    st.markdown(f"<div class='agent-step agent-think'>🧠 <strong>Thinking:</strong> {step['text']}</div>", unsafe_allow_html=True)
                    time.sleep(0.8)
                elif step["type"] == "act":
                    st.markdown(f"<div class='agent-step agent-act'>🔧 <strong>Using tool:</strong> {step['tool']} → \"{step['query']}\"</div>", unsafe_allow_html=True)
                    time.sleep(0.5)
                elif step["type"] == "result":
                    st.markdown(f"<div class='agent-step agent-result'>✅ <strong>Found:</strong> {step['text'][:150]}...</div>", unsafe_allow_html=True)
                    time.sleep(0.6)
            elapsed = time.time() - start_time
            status.update(label=f"✅ Investigation complete in {elapsed:.1f}s", state="complete", expanded=False)
    else:
        perplexity_key = get_key("PERPLEXITY_API_KEY", sidebar_perplexity)
        claude_key = get_key("CLAUDE_API_KEY", sidebar_claude)

        research_data = {}
        steps_taken = []
        max_steps = 6
        report = None

        with st.status(f"🕵️ Agent investigating **{company_name}**...", expanded=True) as status:
            for step_num in range(max_steps):
                # Agent decides next action
                decision = agent_decide_next_step(company_name, research_data, steps_taken, claude_key)

                thinking = decision.get("thinking", "Analyzing...")
                next_tool = decision.get("next_tool", "GENERATE_REPORT")
                search_query = decision.get("search_query", "")

                # Show thinking
                st.markdown(f"<div class='agent-step agent-think'>🧠 <strong>Step {step_num + 1} — Thinking:</strong> {thinking}</div>", unsafe_allow_html=True)

                if next_tool == "GENERATE_REPORT":
                    st.markdown(f"<div class='agent-step agent-act'>📊 <strong>Generating final report...</strong></div>", unsafe_allow_html=True)
                    report = generate_final_report(company_name, research_data, claude_key)
                    steps_taken.append("GENERATE_REPORT")
                    break
                else:
                    # Execute search
                    st.markdown(f"<div class='agent-step agent-act'>🔧 <strong>{next_tool}:</strong> \"{search_query}\"</div>", unsafe_allow_html=True)
                    result = perplexity_search(search_query, perplexity_key)
                    research_data[next_tool] = result
                    steps_taken.append(next_tool)

                    # Show truncated result
                    preview = result[:200] + "..." if len(result) > 200 else result
                    st.markdown(f"<div class='agent-step agent-result'>✅ <strong>Found:</strong> {preview}</div>", unsafe_allow_html=True)

            # If max steps reached without report
            if report is None:
                st.markdown(f"<div class='agent-step agent-act'>📊 <strong>Max steps reached — generating report...</strong></div>", unsafe_allow_html=True)
                report = generate_final_report(company_name, research_data, claude_key)

            elapsed = time.time() - start_time
            status.update(label=f"✅ Investigation complete in {elapsed:.1f}s — {len(steps_taken)} steps", state="complete", expanded=False)

    # ─── Report Display ───
    if report and "error" not in report:
        st.markdown("")

        # Metrics
        m1, m2, m3, m4 = st.columns(4)
        m1.metric("⏱️ Time", f"{elapsed:.1f}s")
        m2.metric("🔍 Research Steps", len(steps_taken) if not demo_mode else 5)
        m3.metric("📈 Growth", report.get("growth_trajectory", "N/A"))
        m4.metric("⚠️ Risk Level", report.get("risk_level", "N/A"))

        st.markdown("")

        # Company Overview
        st.markdown(
            f'<div class="result-card">'
            f'<h3>🏢 Company Overview</h3>'
            f'<p>{report.get("company_overview", "N/A")}</p>'
            f'</div>', unsafe_allow_html=True)

        # Two columns
        left, right = st.columns(2)

        with left:
            st.markdown(
                f'<div class="result-card">'
                f'<h3>⚔️ Competitive Landscape</h3>'
                f'<p>{report.get("competitive_landscape", "N/A")}</p>'
                f'</div>', unsafe_allow_html=True)

            st.markdown(
                f'<div class="result-card">'
                f'<h3>💰 Pricing Analysis</h3>'
                f'<p>{report.get("pricing_analysis", "N/A")}</p>'
                f'</div>', unsafe_allow_html=True)

            st.markdown(
                f'<div class="result-card">'
                f'<h3>💻 Technology</h3>'
                f'<p>{report.get("technology", "N/A")}</p>'
                f'</div>', unsafe_allow_html=True)

        with right:
            st.markdown(
                f'<div class="result-card">'
                f'<h3>📡 Hiring & Growth Signals</h3>'
                f'<p>{report.get("hiring_signals", "N/A")}</p>'
                f'</div>', unsafe_allow_html=True)

            st.markdown(
                f'<div class="result-card">'
                f'<h3>📰 Recent Developments</h3>'
                f'<p>{report.get("recent_developments", "N/A")}</p>'
                f'</div>', unsafe_allow_html=True)

            st.markdown(
                f'<div class="result-card">'
                f'<h3>⭐ Customer Sentiment</h3>'
                f'<p>{report.get("customer_sentiment", "N/A")}</p>'
                f'</div>', unsafe_allow_html=True)

        # Strategic Insights
        st.markdown("")
        st.markdown("### 🎯 Strategic Insights")
        for i, insight in enumerate(report.get("strategic_insights", []), 1):
            st.markdown(f"**{i}.** {insight}")

        # Competitors
        competitors = report.get("competitors", [])
        if competitors:
            st.markdown("")
            st.markdown("### ⚔️ Key Competitors")
            st.markdown(" · ".join(f"**{c}**" for c in competitors))

        # Download
        st.markdown("")
        st.markdown("---")
        dl1, dl2 = st.columns(2)
        with dl1:
            full_report = {
                "company": company_name,
                "report": report,
                "steps_taken": steps_taken if not demo_mode else ["SEARCH_COMPANY", "SEARCH_COMPETITORS", "SEARCH_PRICING", "SEARCH_HIRING", "GENERATE_REPORT"],
                "generated_at": datetime.now().isoformat(),
            }
            st.download_button(
                "📥 Download Full Report (JSON)",
                data=json.dumps(full_report, indent=2),
                file_name=f"competitor_intel_{company_name.lower().replace(' ', '_')}_{datetime.now().strftime('%Y%m%d')}.json",
                mime="application/json",
            )
        with dl2:
            # Markdown report
            md_report = f"# Competitive Intelligence Report: {company_name}\n\n"
            md_report += f"## Company Overview\n{report.get('company_overview', 'N/A')}\n\n"
            md_report += f"## Competitive Landscape\n{report.get('competitive_landscape', 'N/A')}\n\n"
            md_report += f"## Pricing Analysis\n{report.get('pricing_analysis', 'N/A')}\n\n"
            md_report += f"## Hiring & Growth Signals\n{report.get('hiring_signals', 'N/A')}\n\n"
            md_report += f"## Recent Developments\n{report.get('recent_developments', 'N/A')}\n\n"
            md_report += f"## Technology\n{report.get('technology', 'N/A')}\n\n"
            md_report += f"## Customer Sentiment\n{report.get('customer_sentiment', 'N/A')}\n\n"
            md_report += f"## Strategic Insights\n"
            for i, insight in enumerate(report.get("strategic_insights", []), 1):
                md_report += f"{i}. {insight}\n"
            md_report += f"\n---\n*Generated by Competitor Intelligence Agent · {datetime.now().strftime('%Y-%m-%d')}*"

            st.download_button(
                "📥 Download Report (Markdown)",
                data=md_report,
                file_name=f"competitor_intel_{company_name.lower().replace(' ', '_')}_{datetime.now().strftime('%Y%m%d')}.md",
                mime="text/markdown",
            )

        st.markdown(
            f"<p style='text-align:center;margin-top:2rem;color:#64748b !important;font-size:0.8rem;'>"
            f"Agent completed {len(steps_taken) if not demo_mode else 5} autonomous research steps in {elapsed:.1f}s"
            f"<br>⚠️ AI-generated analysis — verify key data points before making business decisions.</p>",
            unsafe_allow_html=True)

    elif report:
        st.error(f"Report generation failed: {report.get('error', 'Unknown error')}")

elif run_btn:
    st.warning("Please enter a company name.")
