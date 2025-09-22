import streamlit as st
import sqlite3
import pandas as pd
import os
import io
import sqlite3
from datetime import datetime
import requests
import google.generativeai as genai
from dotenv import load_dotenv
from tavily import TavilyClient
from pypdf import PdfReader
from trafilatura import extract

# === SETUP & CONFIGURATION ===
# Load environment variables from a .env file
load_dotenv()

# Configure API clients with keys from environment variables
tavily_api_key = os.getenv("TAVILY_API_KEY")
gemini_api_key = os.getenv("GEMINI_API_KEY")
genai.configure(api_key=gemini_api_key)
tavily = TavilyClient(api_key=tavily_api_key)
##############################################################################################
# === AGENT CORE FUNCTIONS ===

def search_web(query: str) -> list:
    """
    Searches the web for a given query using the Tavily API.
    Returns a list of URLs or an empty list if the search fails.
    This function is robust to handle both dict and object responses from the Tavily client.
    """
    print(f"🔎 Searching the web for: '{query}'...")
    try: 
        response = tavily.search(query=query, search_depth="basic", max_results=5)
        # Handle both possible response types from the library
        if isinstance(response, dict):
            return [result["url"] for result in response["results"]]
        else:
            return [result["url"] for result in response.results]
    except Exception as e:
        print(f"An error occurred during web search: {e}")
        return []

def extract_content_from_url(url: str) -> str | None:
    """
    Extracts the main text content from a given URL, handling both HTML and PDF formats.
    Returns the extracted text as a string, or None if extraction fails.
    """
    print(f"📄 Extracting content from: {url}...")
    try:
        headers = {
            'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/91.0.4472.124 Safari/537.36'
        }
        response = requests.get(url, headers=headers, timeout=15)
        response.raise_for_status()
        if url.lower().endswith('.pdf'):
            with io.BytesIO(response.content) as f:
                reader = PdfReader(f)
                text = " ".join(page.extract_text() for page in reader.pages if page.extract_text())
            return text
        else:
            return extract(response.text)
    except Exception as e:
        print(f"    - Could not extract content from {url}. Error: {e}")
        return None

def summarize_text_with_llm(text: str, query: str) -> str | None:
    """
    Generates a structured report from a body of text using the Gemini LLM.
    Returns the formatted report as a string, or None if generation fails.
    """
    print("🧠 Generating summary with LLM...")
    model = genai.GenerativeModel('gemini-1.5-flash')
    prompt = f"""Based on the following text collected from web searches, please provide a structured report on the query: "{query}".
    The report should include:
    1.  A concise, easy-to-read summary of the key findings.
    2.  A section with 3-5 bullet points highlighting the most important takeaways.
    Please format the output clearly with headings for each section.
    --- TEXT TO ANALYZE ---
    {text}"""
    try: 
        response = model.generate_content(prompt)
        return response.text
    except Exception as e: 
        print(f"An error occurred during LLM generation: {e}")
        return None

# === DATABASE FUNCTIONS ===

def init_database():
    """Initializes the SQLite database and creates the 'reports' table if it doesn't exist."""
    conn = sqlite3.connect('research_reports.db')
    cursor = conn.cursor()
    cursor.execute('''
        CREATE TABLE IF NOT EXISTS reports (
            id INTEGER PRIMARY KEY,
            query TEXT NOT NULL,
            report TEXT NOT NULL,
            timestamp DATETIME DEFAULT CURRENT_TIMESTAMP
        )
    ''')
    conn.commit()
    conn.close()

def save_report_to_db(query: str, report: str):
    """Saves a generated report and its original query to the SQLite database."""
    conn = sqlite3.connect('research_reports.db')
    cursor = conn.cursor()
    cursor.execute('INSERT INTO reports (query, report) VALUES (?, ?)', (query, report))
    conn.commit()
    conn.close()
    print(f"✅ Report for query '{query}' saved to database.")

##############################################################################################
def fetch_reports():
    conn = sqlite3.connect('research_reports.db')
    df = pd.read_sql_query("SELECT id,query,timestamp FROM reports ORDER BY timestamp DESC",conn)
    conn.close()
    return df 

def fetch_report_by_id(report_id): 
    conn = sqlite3.connect('research_reports.db')
    cursor = conn.cursor()
    cursor.execute("SELECT query, report FROM reports WHERE id = ?", (report_id,))
    data = cursor.fetchone()
    conn.close()
    return data

###############################################################################################

st.set_page_config(layout="wide", page_title="AI Research Agent")
# Initialize database on first run
init_database()
st.title("AI Summarizer")
# --- Main App Logic ---
# --- Input Form for New Reports ---
st.header("Generate a New Report")
with st.form("query_form"):
    user_query = st.text_input("Enter your research topic:", placeholder="e.g., What are the latest trends in renewable energy?")
    submitted = st.form_submit_button("Generate Report")

if submitted and user_query:
    with st.spinner("Your agent is researching... This may take a moment. 🧠"):
        st.write(f"🔎 Searching the web for: '{user_query}'...")
        found_urls = search_web(user_query)
        
        if found_urls:
            st.write(f"📄 Extracting content from {len(found_urls)} sources...")
            all_content = ""
            for url in found_urls:
                content = extract_content_from_url(url)
                if content:
                    all_content += content + "\n\n"
            
            if all_content:
                st.write("🧠 Generating the final report...")
                final_report = summarize_text_with_llm(all_content, user_query)
                if final_report:
                    save_report_to_db(user_query, final_report)
                    st.success("Report generated and saved successfully!")
                    st.balloons()
                    st.rerun()
                else:
                    st.error("Failed to generate the report. Please try again.")
            else:
                st.warning("Could not extract any content from the web search. Please try a different query.")
        else:
            st.error("Web search failed. Could not retrieve any URLs.")

st.divider()

# --- Display Area for Saved Reports ---
st.header("View Saved Reports")
report_df = fetch_reports()

if not report_df.empty:
    # --- Sidebar for Report Selection ---
    st.sidebar.title("Past Reports")
    report_df['display'] = report_df['query'] + " (" + pd.to_datetime(report_df['timestamp']).dt.strftime('%Y-%m-%d %H:%M') + ")"
    options = report_df['display'].tolist()
    selected_option = st.sidebar.radio("Select a report to view:", options)
    
    # --- Main Panel for Displaying Selected Report ---
    selected_index = options.index(selected_option)
    selected_id = int(report_df.iloc[selected_index]['id'])
    query, report_text = fetch_report_by_id(selected_id)
    
    st.subheader(f"Report for: '{query}'")
    st.markdown(report_text)
else:
    st.write("No reports found. Generate one using the form above!")