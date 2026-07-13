# 🕵️ Competitor Intelligence Agent

Give it a company name → AI agent autonomously researches company, competitors, pricing, hiring signals, and news → generates a full competitive analysis report.

## What Makes This an Agent (Not a Pipeline)

Unlike fixed step-by-step tools, this agent:
- Decides what to research next based on what it already found
- Picks from 7 different research tools autonomously
- Stops when it has enough data to write a complete report
- Each run may take a different research path

## Quick Start

```bash
pip install streamlit requests pandas
streamlit run app.py
```

## Stack

- Perplexity AI — real-time web research
- Claude Haiku — agent brain (decides next step) + report generation
- Streamlit — UI with live agent thinking display

Powered by Perplexity AI + Claude
