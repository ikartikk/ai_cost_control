from fastapi import FastAPI, HTTPException, Request
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse
from pydantic import BaseModel, Field, validator
from router import Router
import uuid
import time
import logging
from typing import Optional, Dict, Any

# Configure logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger(__name__)

# Initialize FastAPI app
app = FastAPI(
    title="AI Cost-Control Router",
    description="Intelligent routing system for cost-optimized AI model selection",
    version="1.0.0",
    docs_url="/docs",
    redoc_url="/redoc"
)

# Add CORS middleware for web dashboard access
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],  # In production, specify exact origins
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Initialize router
router = Router(policy_version='v1')


class ChatRequest(BaseModel):
    """Request model for chat endpoint."""
    user_id: str = Field(..., min_length=1, max_length=100, description="User identifier")
    prompt: str = Field(..., min_length=1, max_length=10000, description="User prompt")
    metadata: Dict[str, Any] = Field(default_factory=dict, description="Optional metadata")
    
    @validator('prompt')
    def validate_prompt(cls, v):
        """Validate prompt is not empty or whitespace."""
        if not v or not v.strip():
            raise ValueError("Prompt cannot be empty or whitespace")
        return v.strip()
    
    class Config:
        schema_extra = {
            "example": {
                "user_id": "user_123",
                "prompt": "Explain how neural networks work",
                "metadata": {"source": "web", "session_id": "abc123"}
            }
        }


class ChatResponse(BaseModel):
    """Response model for chat endpoint."""
    id: str = Field(..., description="Unique request identifier")
    response: str = Field(..., description="Model response")
    meta: Dict[str, Any] = Field(..., description="Routing metadata and decision info")
    latency_ms: Optional[int] = Field(None, description="Request latency in milliseconds")
    
    class Config:
        schema_extra = {
            "example": {
                "id": "550e8400-e29b-41d4-a716-446655440000",
                "response": "Neural networks are...",
                "meta": {
                    "model": "llama-3-8b",
                    "task": "reasoning",
                    "confidence": 0.85,
                    "policy_version": "v1"
                },
                "latency_ms": 245
            }
        }


class HealthResponse(BaseModel):
    """Health check response model."""
    status: str
    version: str
    uptime: float
    policy_version: str


class StatsResponse(BaseModel):
    """Statistics response model."""
    total_requests: int
    models_used: Dict[str, int]
    tasks: Dict[str, int]
    avg_confidence: float
    total_cost: float


# Track application start time for uptime
START_TIME = time.time()


@app.exception_handler(Exception)
async def global_exception_handler(request: Request, exc: Exception):
    """Global exception handler for unhandled errors."""
    logger.error(f"Unhandled exception: {str(exc)}", exc_info=True)
    return JSONResponse(
        status_code=500,
        content={
            "detail": "Internal server error occurred",
            "error": str(exc),
            "request_id": str(uuid.uuid4())
        }
    )


@app.get('/', response_model=HealthResponse, tags=["Health"])
async def root():
    """Root endpoint with health check information."""
    uptime = time.time() - START_TIME
    return {
        "status": "Cost-Control Router is running",
        "version": "1.0.0",
        "uptime": round(uptime, 2),
        "policy_version": router.policy_version
    }


@app.get('/health', response_model=HealthResponse, tags=["Health"])
async def health_check():
    """Detailed health check endpoint."""
    uptime = time.time() - START_TIME
    return {
        "status": "healthy",
        "version": "1.0.0",
        "uptime": round(uptime, 2),
        "policy_version": router.policy_version
    }


@app.get('/stats', response_model=StatsResponse, tags=["Analytics"])
async def get_stats():
    """
    Get routing statistics and analytics.
    
    Returns aggregated statistics about routing decisions,
    model usage, and cost estimates.
    """
    try:
        stats = router.get_stats()
        return stats
    except Exception as e:
        logger.error(f"Failed to get stats: {str(e)}")
        raise HTTPException(
            status_code=500,
            detail=f"Failed to retrieve statistics: {str(e)}"
        )


@app.post('/api/v1/chat', response_model=ChatResponse, tags=["Chat"])
async def chat(req: ChatRequest):
    """
    Main chat endpoint with intelligent routing.
    
    This endpoint:
    1. Analyzes the prompt to determine optimal model
    2. Routes to the selected model
    3. Falls back to expensive model on failure
    4. Logs all requests for analytics
    5. Returns response with routing metadata
    
    Args:
        req: ChatRequest with user_id, prompt, and optional metadata
        
    Returns:
        ChatResponse with model response and routing information
    """
    start = time.time()
    req_id = str(uuid.uuid4())
    
    logger.info(f"Request {req_id} from user {req.user_id}: {req.prompt[:50]}...")
    
    try:
        # Step 1: Get routing decision
        decision = router.decide(req.prompt, req.metadata)
        logger.info(f"Request {req_id} routed to {decision['model']} (confidence: {decision['confidence']})")
        
        # Step 2: Call the selected model
        try:
            model_resp, token_usage = router.call_model(decision, req.prompt)
            logger.info(f"Request {req_id} completed successfully with {decision['model']}")
            
        except Exception as e:
            # Step 3: Fallback on model failure
            logger.warning(f"Request {req_id} failed with {decision['model']}, falling back: {str(e)}")
            decision = router.fallback(decision, reason=str(e))
            
            try:
                model_resp, token_usage = router.call_model(decision, req.prompt)
                logger.info(f"Request {req_id} succeeded after fallback to {decision['model']}")
            except Exception as fallback_error:
                logger.error(f"Request {req_id} failed even after fallback: {str(fallback_error)}")
                raise HTTPException(
                    status_code=503,
                    detail=f"All models failed: {str(fallback_error)}"
                )
        
        # Step 4: Calculate metrics
        latency = int((time.time() - start) * 1000)
        cost_estimate = router.estimate_cost(decision, token_usage)
        
        # Step 5: Log request
        router.log_request(
            req_id=req_id,
            user_id=req.user_id,
            prompt=req.prompt,
            decision=decision,
            latency=latency,
            tokens=token_usage,
            cost_estimate=cost_estimate
        )
        
        logger.info(f"Request {req_id} logged: latency={latency}ms, cost=${cost_estimate:.6f}")
        
        # Step 6: Return response
        return {
            "id": req_id,
            "response": model_resp,
            "meta": decision,
            "latency_ms": latency
        }
        
    except HTTPException:
        # Re-raise HTTP exceptions
        raise
    except Exception as e:
        logger.error(f"Request {req_id} encountered unexpected error: {str(e)}", exc_info=True)
        raise HTTPException(
            status_code=500,
            detail=f"Request processing failed: {str(e)}"
        )


@app.post('/api/v1/chat/batch', tags=["Chat"])
async def batch_chat(requests: list[ChatRequest]):
    """
    Batch processing endpoint for multiple chat requests.
    
    Processes multiple prompts in parallel for better throughput.
    
    Args:
        requests: List of ChatRequest objects
        
    Returns:
        List of ChatResponse objects
    """
    if len(requests) > 100:
        raise HTTPException(
            status_code=400,
            detail="Batch size cannot exceed 100 requests"
        )
    
    results = []
    for req in requests:
        try:
            result = await chat(req)
            results.append(result)
        except Exception as e:
            logger.error(f"Batch request failed for user {req.user_id}: {str(e)}")
            results.append({
                "id": str(uuid.uuid4()),
                "response": "",
                "meta": {"error": str(e)},
                "latency_ms": 0
            })
    
    return results


@app.get('/api/v1/models', tags=["Configuration"])
async def list_models():
    """
    List available models and their configurations.
    
    Returns information about available models and their
    cost characteristics.
    """
    return {
        "models": router.model_map,
        "cost_per_1k_tokens": {
            "phi-3-mini": 0.01,
            "llama-3-8b": 0.03,
            "gemini-2.5": 0.06
        },
        "policy_version": router.policy_version
    }


@app.get('/api/v1/requests/{request_id}', tags=["Analytics"])
async def get_request(request_id: str):
    """
    Get details of a specific request by ID.
    
    Args:
        request_id: Unique request identifier
        
    Returns:
        Request details including routing decision and response
    """
    try:
        requests = router.db.fetch_all(limit=1000)
        for req in requests:
            if req['id'] == request_id:
                return req
        
        raise HTTPException(
            status_code=404,
            detail=f"Request {request_id} not found"
        )
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Failed to fetch request {request_id}: {str(e)}")
        raise HTTPException(
            status_code=500,
            detail=f"Failed to retrieve request: {str(e)}"
        )


@app.delete('/api/v1/requests/cleanup', tags=["Maintenance"])
async def cleanup_old_requests(days: int = 30):
    """
    Delete requests older than specified days.
    
    Args:
        days: Number of days to keep (default: 30)
        
    Returns:
        Number of deleted records
    """
    try:
        deleted = router.db.delete_old_requests(days)
        logger.info(f"Cleaned up {deleted} requests older than {days} days")
        return {
            "deleted": deleted,
            "days": days,
            "message": f"Successfully deleted {deleted} old requests"
        }
    except Exception as e:
        logger.error(f"Cleanup failed: {str(e)}")
        raise HTTPException(
            status_code=500,
            detail=f"Cleanup operation failed: {str(e)}"
        )


if __name__ == "__main__":
    import uvicorn
    
    logger.info("Starting AI Cost-Control Router API...")
    uvicorn.run(
        app,
        host="0.0.0.0",
        port=8000,
        log_level="info",
        access_log=True
    )