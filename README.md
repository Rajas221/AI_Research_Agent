AI Summarizer Agent

This project is an AI agent designed to automate the process of researching a given topic. The agent takes a user's query, finds relevant online sources, extracts key information, and generates a structured, summarized report using a Large Language Model (LLM). All generated reports are saved to a local database and can be viewed later through a simple web interface.

Features
1)	Accepts User Queries: The agent is initiated with a user-provided query on any topic, such as "Latest research on AI in education".
2)	 Automated Web Search: It finds 2-3 useful sources online using a web search API to discover relevant articles and documents.
3)	  Intelligent Content Extraction: It uses a content extractor to parse both HTML and PDF documents, pulling out only the relevant text.
4)	  LLM-Powered Summarization: The agent leverages an LLM to summarize the collected information and create a short, structured report with key points.
5)	  Persistent Memory: It saves every generated report into a SQLite database so it can be looked up later.
6)	  Simple Web Interface: A basic web view lists all past reports and allows a user to view a specific report by clicking on it.
7)	  Robust Error Handling: The agent clearly handles errors; for instance, if a web search fails, it will display a friendly message. It also gracefully skips any page that blocks scraping attempts.

Architecture
1)	Web Search API : Uses Tavily to discover relevant sources based on input
2)	Content Extractor : For each source found, trafilatura is used for HTML and PyPDF is used to extract clean text from URL 
3)	LLM : Gemini is used to generate a structured summary based on the fed information 
4)	Database : LLM output is stored in SQLite database which serves as the memory
5)	Web Interface : Streamlit reads from SQLite DB to list and display saved reports 

Setup and Installation 
Follow these steps to run the project locally.

1)	Clone the Repository 
git clone https://github.com/your-username/your-repository-name.git 
cd your-repository-name

2)	Create and Activate venv : 
python -m venv venv
venv\Scripts\activate

3)	Install Dependencies :
Pip install -r requirements.txt

4)	Setup API Keys
Create a file named .env in the root of the project folder and add your API keys:
TAVILY_API_KEY="your_tavily_api_key_here" 
GEMINI_API_KEY="your_gemini_api_key_here"


How to Run 
Run this command in the pip : streamlit run app.py
