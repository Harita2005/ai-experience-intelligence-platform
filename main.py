from fastapi import FastAPI, HTTPException
from pydantic import BaseModel
from typing import List, Dict, Any, Optional
from orchestrator import orchestrator
from memory_layer import memory
from agents import survey_agent, insight_agent, action_agent
from multi_source_scraper import scraper

app = FastAPI(title="Experience Intelligence System", version="1.0.0")

class SurveyRequest(BaseModel):
    business_context: str
    survey_type: str = "customer_feedback"
    use_multisource: bool = True
    scrape_limit: int = 20

class ResponseSubmission(BaseModel):
    survey_id: str
    answers: List[Dict[str, Any]]
    user_id: Optional[str] = None

class AnalysisRequest(BaseModel):
    survey_id: str

class ScrapeRequest(BaseModel):
    query: str
    limit: int = 20
    survey_id: Optional[str] = None

@app.get("/")
def root():
    return {
        "message": "Experience Intelligence System - Agentic AI Platform",
        "version": "1.0.0",
        "endpoints": {
            "generate_survey": "/api/survey/generate",
            "submit_response": "/api/response/submit",
            "analyze_feedback": "/api/analysis/run",
            "get_insights": "/api/insights/{survey_id}",
            "get_actions": "/api/actions/{survey_id}",
            "get_dashboard": "/api/dashboard/{survey_id}",
            "run_full_cycle": "/api/cycle/run"
        }
    }

@app.post("/api/survey/generate")
def generate_survey(request: SurveyRequest):
    try:
        multi_source = {
            "enabled": request.use_multisource,
            "scrape_survey_id": None,
            "total_feedback": 0,
            "insight_count": 0,
            "status": "skipped"
        }

        if request.use_multisource:
            try:
                scraped = scraper.collect_feedback(
                    query=request.business_context,
                    limit=request.scrape_limit
                )
                multi_source["scrape_survey_id"] = scraped.get("survey_id")
                multi_source["total_feedback"] = scraped.get("total_feedback", 0)

                insights = insight_agent.extract_insights(scraped.get("survey_id", ""))
                if insights.get("error"):
                    multi_source["status"] = f"scraped_but_not_analyzed: {insights.get('error')}"
                else:
                    multi_source["insight_count"] = len(insights.get("insights", []))
                    multi_source["status"] = "scraped_and_analyzed"
            except Exception as scrape_error:
                multi_source["status"] = f"scrape_failed: {str(scrape_error)}"

        survey = survey_agent.generate_survey(
            request.business_context,
            request.survey_type
        )

        # Convert MongoDB ObjectId if present
        if "_id" in survey:
            survey["_id"] = str(survey["_id"])

        if "survey_id" in survey:
            survey["survey_id"] = str(survey["survey_id"])

        return {
            "status": "success",
            "survey": survey,
            "multi_source": multi_source
        }

    except Exception as e:
        return {
            "status": "error",
            "message": str(e)
        }

@app.post("/api/response/submit")
def submit_response(response: ResponseSubmission):
    try:
        response_data = {
            "survey_id": response.survey_id,
            "answers": response.answers,
            "user_id": response.user_id
        }
        response_id = memory.store_response(response_data)
        
        return {
            "status": "success",
            "response_id": response_id,
            "message": "Response submitted successfully"
        }
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))

@app.post("/api/analysis/run")
def run_analysis(request: AnalysisRequest):
    try:
        result = orchestrator.process_survey_responses(request.survey_id)
        
        return {
            "status": "success",
            "survey_id": request.survey_id,
            "insights": result.get('insights'),
            "actions": result.get('actions'),
            "message": "Analysis completed successfully"
        }
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))

@app.get("/api/insights/{survey_id}")
def get_insights(survey_id: str):
    try:
        insights = insight_agent.extract_insights(survey_id)
        return {
            "status": "success",
            "insights": insights
        }
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))

@app.get("/api/actions/{survey_id}")
def get_actions(survey_id: str):
    try:
        insights = insight_agent.extract_insights(survey_id)
        actions = action_agent.generate_actions(insights.get('insights', []))
        
        return {
            "status": "success",
            "actions": actions
        }
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))

@app.get("/api/dashboard/{survey_id}")
def get_dashboard(survey_id: str):
    try:
        insights = insight_agent.extract_insights(survey_id)
        
        sentiment_dist = {}
        category_dist = {}
        dept_dist = {}
        
        for insight in insights.get('insights', []):
            sentiment = insight.get('sentiment', 'neutral')
            sentiment_dist[sentiment] = sentiment_dist.get(sentiment, 0) + insight.get('frequency', 0)
            
            category = insight.get('category', 'General')
            category_dist[category] = category_dist.get(category, 0) + insight.get('frequency', 0)
            
            dept = insight.get('department', 'Unknown')
            dept_dist[dept] = dept_dist.get(dept, 0) + 1
        
        top_issues = sorted(
            insights.get('insights', []),
            key=lambda x: x.get('priority_score', 0),
            reverse=True
        )[:5]
        
        return {
            "status": "success",
            "dashboard": {
                "survey_id": survey_id,
                "total_responses": insights.get('total_responses', 0),
                "overall_sentiment": insights.get('overall_sentiment', 0),
                "avg_rating": insights.get('avg_rating'),
                "sentiment_distribution": sentiment_dist,
                "category_distribution": category_dist,
                "department_distribution": dept_dist,
                "top_issues": top_issues
            }
        }
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))

@app.post("/api/cycle/run")
def run_full_cycle(request: SurveyRequest):
    try:
        result = orchestrator.run_cycle(request.business_context)
        
        return {
            "status": "success",
            "message": "Full intelligence cycle initiated",
            "survey": result.get('survey_data'),
            "next_steps": "Collect responses and run analysis"
        }
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))

@app.post("/api/scrape/collect")
def collect_scraped_feedback(request: ScrapeRequest):
    try:
        result = scraper.collect_feedback(
            query=request.query,
            limit=request.limit,
            survey_id=request.survey_id or ""
        )
        return {
            "status": "success",
            "message": "Scraped feedback stored as responses",
            "result": result
        }
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))

@app.get("/api/patterns/recurring")
def get_recurring_patterns():
    try:
        patterns = memory.get_recurring_patterns()
        return {
            "status": "success",
            "patterns": patterns
        }
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))

@app.get("/api/history/insights")
def get_historical_insights(limit: int = 50):
    try:
        insights = memory.get_historical_insights(limit)
        return {
            "status": "success",
            "insights": insights
        }
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))

if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="0.0.0.0", port=8000)
