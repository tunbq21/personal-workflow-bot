from fastapi import APIRouter, Depends, HTTPException
from typing import List, Optional
from pydantic import BaseModel
import uuid

from src.core.security import get_api_key
from src.services.database import DatabaseService, get_db_service

router = APIRouter(prefix="/tools", tags=["Tools"])

class WebhookTool(BaseModel):
    id: Optional[str] = None
    name: str
    prompt: str
    webhook_url: str
    is_active: bool = True
    http_method: str = "POST"  # GET or POST

@router.get("", response_model=List[WebhookTool], dependencies=[Depends(get_api_key)])
async def get_tools(db: DatabaseService = Depends(get_db_service)):
    """Fetches all webhook tools."""
    if db.db is None:
        db.connect()
        
    try:
        cursor = db.db.webhook_tools.find()
        tools = await cursor.to_list(length=100)
        
        result = []
        for tool in tools:
            result.append(WebhookTool(
                id=str(tool.get("_id")),
                name=tool.get("name"),
                prompt=tool.get("prompt"),
                webhook_url=tool.get("webhook_url"),
                is_active=tool.get("is_active", True),
                http_method=tool.get("http_method", "POST")
            ))
        return result
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))

@router.post("", response_model=WebhookTool, dependencies=[Depends(get_api_key)])
async def create_tool(tool: WebhookTool, db: DatabaseService = Depends(get_db_service)):
    """Creates a new webhook tool."""
    if db.db is None:
        db.connect()
        
    try:
        tool_id = str(uuid.uuid4())
        tool_dict = tool.dict(exclude={"id"})
        tool_dict["_id"] = tool_id
        
        await db.db.webhook_tools.insert_one(tool_dict)
        tool.id = tool_id
        return tool
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))

from bson import ObjectId

@router.put("/{tool_id}", response_model=WebhookTool, dependencies=[Depends(get_api_key)])
async def update_tool(tool_id: str, tool: WebhookTool, db: DatabaseService = Depends(get_db_service)):
    """Updates an existing webhook tool."""
    if db.db is None:
        db.connect()
        
    try:
        tool_dict = tool.dict(exclude={"id"})
        
        # Try both string ID and ObjectId
        query = {"_id": tool_id}
        if len(tool_id) == 24:
            try:
                query = {"$or": [{"_id": tool_id}, {"_id": ObjectId(tool_id)}]}
            except:
                pass
                
        result = await db.db.webhook_tools.update_one(
            query,
            {"$set": tool_dict}
        )
        if result.matched_count == 0:
            raise HTTPException(status_code=404, detail="Tool not found")
            
        tool.id = tool_id
        return tool
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))

@router.delete("/{tool_id}", dependencies=[Depends(get_api_key)])
async def delete_tool(tool_id: str, db: DatabaseService = Depends(get_db_service)):
    """Deletes a webhook tool."""
    if db.db is None:
        db.connect()
        
    try:
        query = {"_id": tool_id}
        if len(tool_id) == 24:
            try:
                query = {"$or": [{"_id": tool_id}, {"_id": ObjectId(tool_id)}]}
            except:
                pass
                
        result = await db.db.webhook_tools.delete_one(query)
        if result.deleted_count == 0:
            raise HTTPException(status_code=404, detail="Tool not found")
        return {"status": "success"}
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))
