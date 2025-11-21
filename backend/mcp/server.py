"""
Model Context Protocol (MCP) Server Implementation
Provides standardized interface for tool and data access
"""

from typing import Dict, List, Any, Optional
import logging
import asyncio
from datetime import datetime
import json

from backend.config import settings
from backend.database.postgres import db_manager
from backend.mcp.tools import MCPTools

logger = logging.getLogger(__name__)


class MCPServer:
    """
    MCP Server for handling tool requests and data access.
    Implements the Model Context Protocol for seamless integration.
    """
    
    def __init__(self):
        self.tools = None
        self.server_info = {
            "name": "Intelligent Document Q&A MCP Server",
            "version": "1.0.0",
            "protocol_version": "0.1.0",
            "capabilities": [
                "database_query",
                "document_management",
                "vector_search",
                "statistics"
            ]
        }
        self.is_running = False
        logger.info("MCP Server initialized")
    
    async def start(self):
        """Start the MCP server"""
        try:
            # Initialize database session
            with db_manager.get_session() as session:
                self.tools = MCPTools(session)
            
            self.is_running = True
            logger.info(f"MCP Server started on port {settings.mcp_server_port}")
            
        except Exception as e:
            logger.error(f"Failed to start MCP server: {e}")
            raise
    
    async def stop(self):
        """Stop the MCP server"""
        self.is_running = False
        logger.info("MCP Server stopped")
    
    async def handle_request(self, request: Dict) -> Dict:
        """
        Handle incoming MCP requests
        
        Args:
            request: MCP request dictionary
            
        Returns:
            Response dictionary
        """
        try:
            method = request.get("method")
            params = request.get("params", {})
            request_id = request.get("id")
            
            logger.info(f"MCP request: {method}")
            
            # Route to appropriate handler
            if method == "tools/list":
                result = await self._handle_list_tools()
            elif method == "tools/call":
                result = await self._handle_tool_call(params)
            elif method == "server/info":
                result = self.server_info
            elif method == "database/query":
                result = await self._handle_database_query(params)
            elif method == "documents/list":
                result = await self._handle_list_documents(params)
            elif method == "documents/get":
                result = await self._handle_get_document(params)
            elif method == "documents/search":
                result = await self._handle_search_documents(params)
            elif method == "statistics/get":
                result = await self._handle_get_statistics()
            else:
                return {
                    "jsonrpc": "2.0",
                    "id": request_id,
                    "error": {
                        "code": -32601,
                        "message": f"Method not found: {method}"
                    }
                }
            
            return {
                "jsonrpc": "2.0",
                "id": request_id,
                "result": result
            }
            
        except Exception as e:
            logger.error(f"MCP request error: {e}")
            return {
                "jsonrpc": "2.0",
                "id": request.get("id"),
                "error": {
                    "code": -32603,
                    "message": str(e)
                }
            }
    
    async def _handle_list_tools(self) -> Dict:
        """List available MCP tools"""
        with db_manager.get_session() as session:
            tools = MCPTools(session)
            return {
                "tools": tools.get_available_tools()
            }
    
    async def _handle_tool_call(self, params: Dict) -> Any:
        """
        Execute a tool call
        
        Args:
            params: Tool parameters including name and arguments
            
        Returns:
            Tool execution result
        """
        tool_name = params.get("name")
        arguments = params.get("arguments", {})
        
        with db_manager.get_session() as session:
            tools = MCPTools(session)
            
            # Route to appropriate tool method
            if tool_name == "query_database":
                return await tools.query_database(
                    arguments.get("query"),
                    arguments.get("params")
                )
            elif tool_name == "get_document_info":
                return await tools.get_document_info(
                    arguments.get("document_id")
                )
            elif tool_name == "list_documents":
                return await tools.list_documents(
                    arguments.get("category"),
                    arguments.get("limit", 50),
                    arguments.get("offset", 0)
                )
            elif tool_name == "get_query_history":
                return await tools.get_query_history(
                    arguments.get("user_id"),
                    arguments.get("limit", 10)
                )
            elif tool_name == "get_system_stats":
                return await tools.get_system_stats()
            elif tool_name == "search_documents_by_keyword":
                return await tools.search_documents_by_keyword(
                    arguments.get("keyword"),
                    arguments.get("category"),
                    arguments.get("limit", 20)
                )
            else:
                raise ValueError(f"Unknown tool: {tool_name}")
    
    async def _handle_database_query(self, params: Dict) -> List[Dict]:
        """Handle database query request"""
        with db_manager.get_session() as session:
            tools = MCPTools(session)
            return await tools.query_database(
                params.get("query"),
                params.get("params")
            )
    
    async def _handle_list_documents(self, params: Dict) -> List[Dict]:
        """Handle list documents request"""
        with db_manager.get_session() as session:
            tools = MCPTools(session)
            return await tools.list_documents(
                params.get("category"),
                params.get("limit", 50),
                params.get("offset", 0)
            )
    
    async def _handle_get_document(self, params: Dict) -> Dict:
        """Handle get document request"""
        with db_manager.get_session() as session:
            tools = MCPTools(session)
            return await tools.get_document_info(
                params.get("document_id")
            )
    
    async def _handle_search_documents(self, params: Dict) -> List[Dict]:
        """Handle search documents request"""
        with db_manager.get_session() as session:
            tools = MCPTools(session)
            return await tools.search_documents_by_keyword(
                params.get("keyword"),
                params.get("category"),
                params.get("limit", 20)
            )
    
    async def _handle_get_statistics(self) -> Dict:
        """Handle get statistics request"""
        with db_manager.get_session() as session:
            tools = MCPTools(session)
            return await tools.get_system_stats()
    
    def get_server_info(self) -> Dict:
        """Get server information"""
        return {
            **self.server_info,
            "status": "running" if self.is_running else "stopped",
            "timestamp": datetime.utcnow().isoformat()
        }


# Global MCP server instance
mcp_server = MCPServer()


async def start_mcp_server():
    """Start the MCP server"""
    if settings.mcp_enabled:
        await mcp_server.start()
        logger.info("MCP Server is ready")
    else:
        logger.info("MCP Server is disabled")


async def stop_mcp_server():
    """Stop the MCP server"""
    await mcp_server.stop()


# Example usage for integration with FastAPI
def create_mcp_endpoint():
    """
    Create FastAPI endpoint for MCP requests
    Add this to your FastAPI routes:
    
    from fastapi import APIRouter
    router = APIRouter()
    
    @router.post("/mcp")
    async def mcp_endpoint(request: dict):
        return await mcp_server.handle_request(request)
    """
    pass