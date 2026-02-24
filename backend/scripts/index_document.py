import os
import glob
import logging
from dotenv import load_dotenv
load_dotenv(override=True)
from langchain_community.document_loaders import PyPDFLoader
from langchain_text_splitters import RecursiveCharacterTextSplitter
from langchain_openai import AzureOpenAIEmbeddings
from langchain_community.vectorstores import AzureSearch

# logging setup
logging.basicConfig(
    level=logging.INFO,
    format="%(ascitime)s - %(levelname)s - %(message)s"
)
logger=logging.getLogger("indexer")

def index_doc():
    '''
    read the PDFs, chunk them, store them to Azure AI Search
    '''
    # define path
    current_dir=os.path.dirname(os.path.abspath(__file__))
    data_folder=os.path.join(current_dir, "../../backend/data")

    # check for environmant variable
    logger.info('='*60)
    logger.info("Environment configuration check")
    logger.info(f"AZURE_OPENAI_ENDPOINT : {os.getenv("AZURE_OPENAI_ENDPOINT")}")
    logger.info(f"AZURE_OPENAI_API_VERSION : {os.getenv("AZURE_OPENAI_API_VERSION")}")
    logger.info(f"AZURE_OPENAI_EMBEDDING_DEPLOYMENT : {os.getenv("AZURE_OPENAI_EMBEDDING_DEPLOYMENT")}")
    logger.info(f"AZURE_SEARCH_ENDPOINT : {os.getenv("AZURE_SEARCH_ENDPOINT")}")
    logger.info(f"AZURE_SEARCH_INDEX_NAME : {os.getenv("AZURE_SEARCH_INDEX_NAME")}")
    logger.info('='*60)

    required_vars=[
        "AZURE_OPENAI_ENDPOINT", "AZURE_OPENAI_API_KEY", "AZURE_SEARCH_ENDPOINT",
        "AZURE_SEARCH_API_KEY", "AZURE_SEARCH_INDEX_NAME"
    ]
    missing_vars=[var for var in required_vars if not os.getenv(var)]
    if missing_vars:
        logger.error(f"Missing required env variable: {missing_vars}")
        return 
    
    # initialize the embedding model
    try:
        logger.info(f"..... Initializing OpenAI Embedding credentials .....")
        embeddings=AzureOpenAIEmbeddings(
            azure_deployment=os.getenv("AZURE_OPENAI_EMBEDDING_DEPLOYMENT"),
            azure_endpoint=os.getenv("AZURE_OPENAI_ENDPOINT"),
            api_key=os.getenv("AZURE_OPENAI_API_KEY"),
            openai_api_version=os.getenv("AZURE_OPENAI_API_VERSION")
        )
        logger.info(f"..... Embedding models initialized sucessfully .....")
    except Exception as e:
        logger.error(f"Failed to initialize embedding: {e}")
        return
    
    # initializing Azure search db
    try:
        logger.info(f"..... Initializing Azure AI Search credentials .....")
        vector_store=AzureSearch(
            azure_search_endpoint=os.getenv("AZURE_SEARCH_ENDPOINT"),
            index_name=os.getenv("AZURE_SEARCH_INDEX_NAME"),
            azure_search_key=os.getenv("AZURE_SEARCH_API_KEY"),
            embedding_function=embeddings.embed_query
        )
        logger.info(f"..... EAzure AI Search initialized sucessfully .....")
    except Exception as e:
        logger.error(f"Failed to initialize Azure AI Search: {e}")
        return
    
    # Find PDF file
    pdf_files=glob.glob(os.path.join(data_folder, "*.pdf"))
    if not pdf_files:
        logger.error(f"No pdf file found in {data_folder}")
    logger.info(f"found {len(pdf_files)} to process. {[os.path.basename(f) for f in pdf_files]}")

    all_splits=[]

    # process each pdfs
    for pdf_path in pdf_files:
        try:
            logger.info(f"..... loading {os.path.basename(pdf_path)} .....")
            loader=PyPDFLoader(pdf_path)
            raw_doc=loader.load()

            # Chunking
            text_splitter=RecursiveCharacterTextSplitter(chunk_size=1000, chunk_overlap=200)
            splits=text_splitter.split_documents(raw_doc)
            for split in splits:
                split.metadata['source']=os.path.basename(pdf_path)

            all_splits.extend(splits)
            logger.info(f"..... Split into {len(splits)} chunks .....")
        except Exception as e:
            logger.error(f"Error while loading pdf : {e}")

        # Uploading to Azure
        if all_splits:
            logger.info(f"..... Uploading {len(all_splits)} chunks to AI Search db .....")
            try:
                # azure search accepts batches automatically via this method
                vector_store.add_documents(documents=all_splits)
                logger.info("="*60)
                logger.info(f"..... Indexing complete. Knowledge base is ready .....")
                logger.info(f"..... Total chunks got indexed {len(all)} .....")
                logger.info("="*60)
            except Exception as e:
                logger.error(f"Failed to upload the document in the AI Search db : {e}")
        else:
            logger.warning(f"No document was processed")

if __name__=="__main__":
    index_doc()