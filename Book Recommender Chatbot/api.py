from fastapi import FastAPI, HTTPException
import uvicorn
from pydantic import BaseModel
from typing import List, Optional, Dict, Any
from dotenv import load_dotenv
from manager_agent import ManagerAgent
import json
import os

# Load environment variables
load_dotenv()

# Initialize FastAPI app
app = FastAPI(title="Movie & Book Recommendation API", version="1.0.0")

# Get environment variables
api_key = os.getenv("OPENAI_API_KEY")

# Validate required environment variables
if not api_key:
    raise ValueError("OPENAI_API_KEY environment variable is required")

movie_config = {
    "uri": os.getenv("MOVIE_URI"),
    "user": os.getenv("NEO4J_USER"),
    "password": os.getenv("MOVIE_PASSWORD"),
}

book_config = {
    "uri": os.getenv("BOOK_URI"),
    "user": os.getenv("NEO4J_USER"), 
    "password": os.getenv("BOOK_PASSWORD"),
}

# Validate configurations
for key, value in movie_config.items():
    if not value:
        raise ValueError(f"Movie config missing: {key.upper()}")

for key, value in book_config.items():
    if not value:
        raise ValueError(f"Book config missing: {key.upper()}")

# Initialize manager agent
try:
    manager_agent = ManagerAgent(api_key, movie_config, book_config)
except Exception as e:
    raise ValueError(f"Failed to initialize ManagerAgent: {str(e)}")

# Pydantic models
class QueryRequest(BaseModel):
    query: str

class AgentResponse(BaseModel):
    Type: str
    Context: Optional[List[Dict[str, Any]]] = None
    Recommendations: Optional[List[Dict[str, Any]]] = None
    error: Optional[str] = None

class ErrorResponse(BaseModel):
    detail: str
    error_type: str

# Health check endpoint
@app.get("/health")
def health_check():
    """Health check endpoint"""
    return {"status": "healthy", "message": "API is running"}

# Main recommendation endpoint - GET version
@app.get("/recommend/{query}", response_model=AgentResponse)
def get_recommendation(query: str):
    """Get recommendations based on query string (GET method)"""
    if not query or not query.strip():
        raise HTTPException(status_code=400, detail="Query cannot be empty")
    
    try:
        response = manager_agent.recommend(query.strip())
        
        if not response:
            raise HTTPException(
                status_code=500, 
                detail="Manager agent returned empty response"
            )
        
        # Check if response contains an error
        if isinstance(response, dict) and "error" in response:
            raise HTTPException(
                status_code=400, 
                detail=response["error"]
            )
        
        return response
        
    except HTTPException:
        # Re-raise HTTP exceptions
        raise
    except Exception as e:
        raise HTTPException(
            status_code=500, 
            detail=f"Internal server error: {str(e)}"
        )
        
if __name__ == "__main__":
    
    uvicorn.run(app, host="localhost", port=8000)

