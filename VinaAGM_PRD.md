# **Product Requirements Document (PRD): VinaAGM Agent**

**Project Name:** VinaAGM (Vietnam Annual General Meeting Insights Agent)

**Status:** In Development (V1 MVP)

**Author:** Dang Tran Nam

## **1\. Product Overview & Problem Statement**

**The Problem:** During the Vietnamese Annual General Meeting (Đại hội đồng cổ đông \- ĐHĐCĐ) season, public companies release massive, dense, and often poorly formatted PDF meeting minutes (Biên bản họp). Investors and analysts waste hours reading through these 50+ page documents just to find the Q\&A section to understand management's tone and shareholder concerns.

**The Solution:** VinaAGM is an autonomous AI agent that accepts a Vietnamese stock ticker and year. It searches the web for the official AGM minutes, uses advanced visual OCR to read the document, extracts the Q\&A, and synthesizes the management's tone into a clean, structured JSON dashboard.

## **2\. Target Audience**

* **Retail Investors (F0 \- Fn):** Looking for quick summaries of company prospects without reading legal jargon.  
* **Financial Analysts / Brokers:** Need to quickly process dozens of AGM reports during peak earnings season to update their investment models.

## **3\. Core Tech Stack**

* **Agent Framework:** LangChain \+ LangGraph (for state-machine based agent orchestration).  
* **LLM:** OpenAI gpt-4o-mini (highly cost-effective for MVP, easily swappable to Claude 3.5 Sonnet for production).  
* **Document Parsing (Vision):** DeepSeek-OCR (Contexts Optical Compression) via API to handle messy, scanned Vietnamese PDFs, tables, and red stamps without losing structural integrity.  
* **Backend:** Python / FastAPI.  
* **Frontend:** React.js (dashboard & streaming UI).  
* **Database:** SQLite (local MVP) or Supabase (Postgres) for the Watchlist feature.

## **4\. Agentic Architecture & Data Flow**

The core of the application is a LangGraph state machine.

### **4.1. The "Skill Reader" Utility**

Instead of hardcoding massive prompts in the Python backend, the system will feature a SkillReader utility. This allows the backend to dynamically load markdown files from a .claude/skills directory (e.g., agm\_qa\_parser.md, sentiment\_analyzer.md) and inject them into the LangGraph nodes' system prompts, promoting composability and easy prompt iteration.

### **4.2. LangGraph Nodes & Tools**

1. **Plan Node:** Takes user input (Ticker \+ Year) and formulates a search strategy.  
2. **Search & Fetch Node (Tool):** Uses a web search tool (e.g., Tavily or SerpAPI tailored to cafef.vn or vietstock.vn) to find the PDF link, then downloads it.  
3. **Vision Parse Node (Tool):** Sends the PDF to the DeepSeek-OCR API to convert the visual document into a clean, structured Markdown.  
4. **Synthesize Node (RAG):** Uses gpt-4o-mini (powered by the .claude/skills instructions) to scan the Markdown specifically for the "Hỏi đáp" (Q\&A) or "Thảo luận" sections.  
5. **Structure Output Node:** Enforces a strict Pydantic schema to output the final JSON:  
   * ticker, meeting\_date  
   * qa\_sessions (Array of: question, answer, management\_tone, takeaway)  
   * overall\_vibe (e.g., "Cautiously optimistic")

## **5\. User Experience (UX) & Interface**

**Solving the "Waiting Problem":**

Because downloading and parsing a 50-page PDF takes time, the UI cannot rely on a static loading spinner.

* The FastAPI backend will utilize **Server-Sent Events (SSE)** via LangGraph's .astream\_events() method.  
* The React frontend will listen to this stream and display a real-time "Terminal" or "Status Timeline" to the user.  
* *Expected UX Flow:*  
  1. User enters "FPT 2025" and clicks "Analyze".  
  2. UI terminal streams: \[⏳\] Searching for FPT 2025 Biên bản ĐHĐCĐ...  
  3. UI terminal streams: \[📄\] PDF located. Compressing via DeepSeek-OCR...  
  4. UI terminal streams: \[🧠\] Analyzing Q\&A tone with GPT-4o-mini...  
  5. UI renders the final dashboard with the structured data.

## **6\. Scope Constraints & Edge Cases (MVP)**

* **Messy PDFs:** By utilizing DeepSeek-OCR instead of standard text-extractors (like PyPDF2), the MVP natively supports scanned images, skewed pages, and documents with official red stamps covering text.  
* **Document Length:** To manage API costs and processing time during V1, if a document exceeds 100 pages, the backend will attempt to trim it or warn the user.  
* **Language:** The primary focus is Vietnamese text. The agent's prompts must explicitly instruct the LLM to understand Vietnamese financial slang and corporate terminology.

## **7\. "Next Step" Retention Features (The Watchlist)**

To make the application "sticky," users will have the ability to track companies over time.

* **Feature:** "Add to Watchlist" button on the final dashboard.  
* **Functionality:** Saves the structured JSON output to the database (Supabase/SQLite).  
* **Value:** When a user analyzes the same ticker the following year, the React UI will pull historical data and display a year-over-year comparison trendline (e.g., *Management tone shifted from "Defensive" in 2024 to "Confident" in 2025*).