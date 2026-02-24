# azure open telemetry integration
import os 
import logging
from azure.monitor.opentelemetry import configure_azure_monitor

# create a dedicated logger
# logging setup
logging.basicConfig(
    level=logging.INFO,
    format="%(ascitime)s - %(levelname)s - %(message)s"
)
logger=logging.getLogger("brand-guardian-telemetry")

def setup_telemetry():
    '''
    Initializes Azure Monitor OpenTelemetry
    Tracks: HTTP Request, database query, errors, performance metrics
    Sends the data to Azure Monitor
    it autocaptures every API requests
    No need to manuall log each endpoint
    '''

    # retrieve connection string
    connection_string=os.getenv("APPLICATIONINSIGHT_CONNECTION_STRING")
    if not connection_string:
        logger.warning(f"check your credentials for telemetry")
        return 
    # configure Azure Monitor
    try:
        configure_azure_monitor(
            connection_string=connection_string,
            logger="brand-guardian-tracer"
        )
        logger.info(f"Azure Monitor Tracking enabled")
    except Exception as e:
        logger.error(f"Failed to initialize Azure Monitor {e}")

'''
Why do we use telemetry?
1. Without:
    API is slow -> No idea which specefic API
    How many users today, no visibility
2. With:
    /audit  endpoint averages 3s, /indexer endpoint takes 50s
    Error logs show: 12% audits fail due to YouTube download error
    Metrics shows: 700 API calls today, 90% sucess rate
'''