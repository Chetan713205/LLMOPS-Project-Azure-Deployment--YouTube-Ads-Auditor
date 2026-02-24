'''
Main execution entery point for the Compliance QA Pipeline
'''
import uuid
import logging
import json
from pprint import pprint

from dotenv import load_dotenv
load_dotenv(override=True)

from backend.src.graph.workflow import app

# logging setup
logging.basicConfig(
    level=logging.INFO,
    format="%(ascitime)s - %(levelname)s - %(message)s"
)
logger=logging.getLogger("brand-guardian-runner")

def run_cli_simulation():
    '''
    Simulates the video compliance audit report
    '''

    # generate the unique session ID
    session_id=str(uuid.uuid4())
    print(f"Starting the audit session: {session_id}")

    # define the initial state
    initial_input={
        "video_url" : "https://www.youtube.com/watch?v=Cyzz4tgLJXE",
        "video_id" : f"vid_{session_id[:8]}",
        "compliance_results" : [],
        "errors" : []
    }
    print(f".......... Initializing the workflow ..........")
    print(f"Input Payload : {json.dumps(initial_input, indent=2)}")

    try:
        final_state=app.invoke(initial_input)
        print(f"\n.......... Workflow Execution is Complete ..........")
        print(f"\n == Compliance Audit Report ==")
        print(f"Video ID: {final_state.get('video_id')}")
        print(f"Status: {final_state.get('final_status')}")
        print(f"\n [VIOLATIONS DETECTED]")
        results=final_state.get('compliance_results', [])
        if results:
            for issue in results:
                print(f"- [{issue.get('severity')}] [{issue.get('category')}] [{issue.get('description')}]")
        else:
            print(f"No Violations Detected")
            print(f"\n [FINAL SUMMARY]")
            print(final_state.get('final_report'))
    except Exception as e:
        logger.error(f"Workflow execution failed : {str(e)}")
        raise e
    
if __name__=="__main__":
    run_cli_simulation()