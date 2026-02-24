import operator
from typing import Annotated, List, Dict, Optional, Any, TypedDict

## Define the schema for a single compliance result(error report)
class ComplianceIssue(TypedDict):
    category: str
    description: str                 # specefic detail of voilation
    severity: str                    # Criptcal/warning
    timestamp: Optional[str] 

## Define the global graph state that gets passed around entire agentic workflow
class VideoAuditState(TypedDict):
    """
    Define the data schema for Langgraph execution content
    Main container: holds infornmation of audit (utl to report)
    """
    # Input parameters
    video_url: str
    video_id : str                     # unique id

    # Injestionand extraction data
    local_file_path: Optional[str]
    video_metadata: Dict[str, Any]     # eg: {"duration": 15, "resolution": "1080p"}
    transcript: Optional[str]          # Fully extracted speech-to-text 
    ocr_text: List[str]                # on screen text

    # analysis result(stores list of all violation found by AI) if any issue found
    compliance_result: Annotated[List[ComplianceIssue], operator.add]  ##  keep on adding to class
                                                                        
    # final deleverables
    final_status: str                  # pass/fail
    final_report: str                  # md format

    # system observability(errors: API timeout, system level error)
    errors: Annotated[List[str], operator.add] 
