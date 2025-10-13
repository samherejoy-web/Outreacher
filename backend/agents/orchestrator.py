from typing import List, Dict, Any, Optional
from agents.base_agent import BaseAgent, AgentState
import logging
import asyncio

logger = logging.getLogger(__name__)


class WorkflowPipeline:
    """
    Orchestrates multiple agents in a sequential or parallel pipeline
    Follows Parlant.io multi-agent architecture pattern
    """
    
    def __init__(self, name: str):
        self.name = name
        self.agents: List[BaseAgent] = []
        self.parallel_groups: List[List[BaseAgent]] = []
        self.logger = logging.getLogger(f"pipeline.{name}")
    
    def add_agent(self, agent: BaseAgent) -> 'WorkflowPipeline':
        """Add an agent to the sequential pipeline"""
        self.agents.append(agent)
        return self
    
    def add_parallel_agents(self, agents: List[BaseAgent]) -> 'WorkflowPipeline':
        """Add a group of agents to run in parallel"""
        self.parallel_groups.append(agents)
        return self
    
    async def execute_sequential(self, state: AgentState) -> AgentState:
        """Execute agents sequentially"""
        for agent in self.agents:
            self.logger.info(f"Executing agent: {agent.name}")
            state = await agent.run(state)
            
            # Stop pipeline if agent failed
            if state.status == "failed":
                self.logger.error(f"Pipeline stopped due to agent failure: {agent.name}")
                break
        
        return state
    
    async def execute_parallel_group(self, agents: List[BaseAgent], state: AgentState) -> AgentState:
        """Execute a group of agents in parallel"""
        self.logger.info(f"Executing {len(agents)} agents in parallel")
        
        tasks = [agent.run(state) for agent in agents]
        results = await asyncio.gather(*tasks, return_exceptions=True)
        
        # Check for failures
        for i, result in enumerate(results):
            if isinstance(result, Exception):
                state.add_error(f"Parallel agent {agents[i].name} failed: {str(result)}")
                state.fail()
        
        return state
    
    async def execute(self, initial_data: Dict[str, Any]) -> AgentState:
        """
        Execute the complete pipeline
        Args:
            initial_data: Initial state data
        Returns:
            Final state after pipeline execution
        """
        self.logger.info(f"Starting pipeline: {self.name}")
        
        state = AgentState()
        state.data = initial_data
        state.status = "running"
        
        try:
            # Execute sequential agents
            if self.agents:
                state = await self.execute_sequential(state)
            
            # Execute parallel groups
            for group in self.parallel_groups:
                if state.status != "failed":
                    state = await self.execute_parallel_group(group, state)
            
            # Mark as completed if not failed
            if state.status != "failed":
                state.complete()
            
            self.logger.info(f"Pipeline '{self.name}' completed with status: {state.status}")
            return state
            
        except Exception as e:
            self.logger.error(f"Pipeline '{self.name}' failed: {str(e)}")
            state.add_error(f"Pipeline error: {str(e)}")
            state.fail()
            return state


class CampaignOrchestrator:
    """
    Main orchestrator for campaign processing
    Manages the workflow of scraping, analyzing, and generating emails
    """
    
    def __init__(self, db):
        self.db = db
        self.logger = logging.getLogger("campaign_orchestrator")
    
    async def create_campaign_pipeline(self, campaign_id: str) -> WorkflowPipeline:
        """Create a pipeline for campaign processing"""
        from agents.scraper_agent import ProfileScraperAgent, CompanyScraperAgent
        from agents.draft_agent import DraftAgent
        from agents.validation_agent import ValidationAgent
        
        pipeline = WorkflowPipeline(f"campaign_{campaign_id}")
        
        # Sequential workflow
        pipeline.add_agent(ProfileScraperAgent(self.db))
        pipeline.add_agent(CompanyScraperAgent(self.db))
        pipeline.add_agent(DraftAgent(self.db))
        pipeline.add_agent(ValidationAgent(self.db))
        
        return pipeline
    
    async def process_campaign(self, campaign_id: str) -> Dict[str, Any]:
        """
        Process a campaign through the orchestration pipeline
        """
        self.logger.info(f"Orchestrating campaign: {campaign_id}")
        
        # Get campaign data
        campaign = await self.db.campaigns.find_one({"id": campaign_id})
        if not campaign:
            raise ValueError(f"Campaign {campaign_id} not found")
        
        # Get recipients
        recipients = await self.db.recipients.find({"campaign_id": campaign_id}).to_list(1000)
        
        # Create pipeline
        pipeline = await self.create_campaign_pipeline(campaign_id)
        
        # Execute pipeline
        initial_data = {
            "campaign_id": campaign_id,
            "campaign": campaign,
            "recipients": recipients,
            "sender_profile": campaign.get("sender_profile", {}),
            "tone": campaign.get("tone", "professional"),
            "intent": campaign.get("intent", "introduction")
        }
        
        state = await pipeline.execute(initial_data)
        
        # Return results
        return {
            "campaign_id": campaign_id,
            "status": state.status,
            "errors": state.errors,
            "processed_count": state.get("processed_count", 0),
            "total_recipients": len(recipients),
            "execution_time": (state.completed_at - state.started_at).total_seconds() if state.completed_at else None
        }
