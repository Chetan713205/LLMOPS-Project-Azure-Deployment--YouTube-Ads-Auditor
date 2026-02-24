import uuid
import logging
from fastapi import FastAPI, HTTPException
from pydantic import BaseModel
from typing import List, Optional

from dotenv import load_dotenv
load_dotenv(override=True)

from backend.src.api.telemetry import setup_telemetry
setup_telemetry()

from backend.src.graph.workflow import app as compliance_graph
logging.basicConfig(level=logging.INFO)
logger=logging.getLogger("api-server")

# create FastAPI application
app=FastAPI(title="Brand Guardian API")

# define data models
class AuditRequests(BaseModel):
    '''
    Defines the expected structure of incoming API requests
    '''
    video_url : str 

class ComplianceIssue(BaseModel):
    category : str 
    severity : str 
    description : str 

class AuditResponse(BaseModel):
    session_id : str 
    video_id : str 
    status : str 
    final_report : str 
    compliance_result : List[ComplianceIssue]

# Define the main endpoint
@app.post("/audit", response_model=AuditResponse)
async def audit_video(request: AuditRequests):
    '''
    Main API endpoint that executes the entire workflow
    '''
    session_id=str(uuid.uuid4())
    logger.info(f"Received the audio request: {request.video_url}, session: {session_id}")
    # graph input 
    initial_input={
        "video_url" : "",
        "video_id" : f"vid_{session_id[:8]}",
        "compliance_results" : [],
        "errors" : []
    }
    try:
        final_state=compliance_graph.invoke(initial_input)
        return AuditResponse(
            session_id=session_id, 
            video_id=final_state.get("video_id"),
            status=final_state.get("final_status", ""),
            final_report=final_state.get("final_report", "no report generated"),
            compliance_result=final_state.get("compliance_result", [])
        )
    except Exception as e:
        logger.error(f"Audit Failed: {str(e)}")
        raise HTTPException(
            status_code=500,
            detail=f"Workflow execution failed {str(e)}"
        )

# Health check endpoint 
@app.get("/health")
def health_check():
    '''
    API to check if the health is working or not
    '''
    return {"status": "healthy", "service": "Brand-Guardian-AI"}