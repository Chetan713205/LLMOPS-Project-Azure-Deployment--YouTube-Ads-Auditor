import json
import os
import logging
from typing import Dict, Any, List 

from langchain_openai import AzureChatOpenAI, AzureOpenAIEmbeddings
from langchain_community.vectorstores import AzureSearch
from langchain_core.prompts import ChatPromptTemplates
from langchain_core.messages import SystemMessage, HumanMessage

# import state schema
from backend.src.graph.state import VideoAuditState, ComplianceIssue

# import service 
from backend.src.services.video_indexer import VideoIndexerService

# configure logging
logger=logging.getLogger("brand-guardian")
logging.basicConfig(level=logging.INFO)

# NODE 1: Indexer
# Function responsiblr to convert video --> text
def index_video_node(state: VideoAuditState) -> Dict[List, Any]:
    """
    Download the YouTube video from the URL
    uploadsto the Azure Video Indexer 
    extracts insight 
    """
    video_url=state.get("video_url") 
    video_id_input=state.get("video_id", "vid_demo")
    logger.info(f"--------[Node:Indexer] Processing: {video_url}--------")

    local_filename="temp_audit_video.mp4"
    try: 
        vi_service=VideoIndexerService()
        ## download
        if "youtube.com" in video_url:
            local_path=vi_service.download_youtube_video(video_url, output_path=local_filename)
        else:
            raise Exception("Please provide valid YouTube URL for this test")
        ## upload
        azure_video_id=vi_service.upload_video(local_path, video_name=video_id_input)
        logger.info(f"Upload Sucessfull AzureID: {azure_video_id}")
        ## performing cleanup of path
        if os.path.exists(local_path):
            os.remove(local_path)
        ## wait --> keeps on asking 'are you done?'
        raw_insight=vi_service.wait_for_processing(azure_video_id)
        ## extract 
        clean_data=vi_service.extract_data(raw_insight)
        logger.info(f"--------[Node:Indexer] Extraction Complete--------")
        return clean_data 
    except Exception as e:
        logger.error(f"Video Indexer failed {e}") 

# NODE 2: Compliance Auditor
def audio_content_node(state: VideoAuditState) -> Dict[str, Any]:
    """
    Perform RAG to audit the video 
    """
    logger.info(f"--------[Node:Auditor] quarring knowledge base & LLM--------")
    transcript=state.get("transcript", "")  ## if not return empty
    if not transcript:
        logger.warning(f"..... No transcript available, skipping audit .....")
        return {
            "final status": "FAIL",
            "final report": "Audit skipped, video processing failed"
        }
    # initializing client
    llm=AzureChatOpenAI(
        azure_deployment=os.getenv("AZURE_OPENAI_CHAT_DEPLOYMENT"),
        openai_api_version=os.getenv("AZURE_OPENAI_API_VERSION"),
        temperature=0.0
    )
    embeddings=AzureOpenAIEmbeddings(
        azure_deployment=os.getenv("AZURE_OPENAI_EMBEDDING_DEPLOYMENT"),
        openai_api_version=os.getenv("AZURE_OPENAI_API_VERSION"),
    )
    vector_store=AzureSearch(
        azure_search_endpoint=os.getenv("AZURE_SEARCH_ENDPOINT"),
        azure_search_key=os.getenv("AZURE_SEARCH_API_KEY"),
        index_name=os.getenv("AZURE_SEARCH_INDEX_NAME"),
        embedding_function=embeddings.embed_query
    )

    ## RAG Retrieval
    ocr_text=state.get("ocr_text", "")
    query_text=f"{transcript} {''.join(ocr_text)}"
    docs=vector_store.similarity_search(query_text, k=3)
    retrieved_rules="\n\n".join([doc.page_content for doc in docs])

    system_prompt="""
    You are a senior brand compliance auditor.
    OFFICIAL REGULATORY RULES:
    {retrieved_rules}
    INSTRUCTIONS:
    1. Analyze transcript and OCR text below.
    2. Analyze any voilation of the rules.
    3. Return strictly JSON in the following format:
    {{
    "compliance_results": [
    {{
        "category": "Claim Validation",
        "severity": "CRITICAL",
        "description": "Explain the violation..."
    }}
    ],
    "status": "FAIL",
    "fianl_report": "Summary of the findings..."
    }}

    If no violations are found, set status to "PASS" and "compliance_results" to [].
    """
    user_message=f"""
    VIDEO METADATA: {state.get('video_metadata'), {}}
    TRANSCRIPT: {transcript}
    ON-SCREEN-TEXT: {ocr_text}
    """

    try:
        response=llm.invoke([
            SystemMessage(content=system_prompt),
            HumanMessage(content=user_message)
        ])
        content=response.content
        audit_data=json.load(content.strip())
        return {
            "compliance_results": audit_data.get("compliance_results", []),
            "final_status": audit_data.get("status", "FAIL"),
            "final_report": audit_data.get("final_report", "No report generated")
        }
    except Exception as e:
        logger.error(f"System Error in Auditor Node {e}")
        ## logging the raw response
        logger.error(f"Raw LLM response: {response.content if 'response'in locals() else 'None'}")
        return {
            "errors": [str(e)],
            "final_status": 'FAIL'
        }