from abc import ABC, abstractmethod
from typing import Dict, Any, Optional
from datetime import datetime, timezone
import logging

logger = logging.getLogger(__name__)


class AgentState:
    """Represents the state of an agent execution"""
    
    def __init__(self):
        self.data: Dict[str, Any] = {}
        self.errors: list = []
        self.started_at: datetime = datetime.now(timezone.utc)
        self.completed_at: Optional[datetime] = None
        self.status: str = "initialized"  # initialized, running, completed, failed
    
    def update(self, key: str, value: Any):
        """Update state data"""
        self.data[key] = value
    
    def get(self, key: str, default: Any = None) -> Any:
        """Get state data"""
        return self.data.get(key, default)
    
    def add_error(self, error: str):
        """Add error to state"""
        self.errors.append({
            "error": error,
            "timestamp": datetime.now(timezone.utc).isoformat()
        })
    
    def complete(self):
        """Mark state as completed"""
        self.completed_at = datetime.now(timezone.utc)
        self.status = "completed"
    
    def fail(self):
        """Mark state as failed"""
        self.completed_at = datetime.now(timezone.utc)
        self.status = "failed"


class BaseAgent(ABC):
    """
    Base Agent class following Parlant.io architecture
    Each agent has a specific responsibility and can be composed in workflows
    """
    
    def __init__(self, name: str):
        self.name = name
        self.logger = logging.getLogger(f"agent.{name}")
    
    @abstractmethod
    async def execute(self, state: AgentState) -> AgentState:
        """
        Execute the agent's main logic
        Args:
            state: Current workflow state
        Returns:
            Updated state after execution
        """
        pass
    
    async def run(self, state: AgentState) -> AgentState:
        """
        Run the agent with error handling and logging
        """
        self.logger.info(f"Agent '{self.name}' started execution")
        state.status = "running"
        
        try:
            state = await self.execute(state)
            self.logger.info(f"Agent '{self.name}' completed successfully")
            return state
        except Exception as e:
            self.logger.error(f"Agent '{self.name}' failed: {str(e)}")
            state.add_error(f"{self.name}: {str(e)}")
            state.fail()
            raise
    
    def validate_input(self, state: AgentState, required_keys: list) -> bool:
        """Validate that required keys exist in state"""
        for key in required_keys:
            if key not in state.data:
                raise ValueError(f"Missing required key: {key}")
        return True
