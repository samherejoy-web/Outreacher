from typing import Dict, Any, Optional
from models import Transaction, Plan, PaymentStatus
from services.credit_service import CreditService
from config import config
import logging
from datetime import datetime, timezone

logger = logging.getLogger(__name__)

class PaymentService:
    """Service for payment processing (Single Responsibility Principle)"""
    
    @staticmethod
    async def create_transaction(db, user_id: str, plan_id: str, amount: float, credits: int) -> Transaction:
        """Create a new transaction record"""
        transaction = Transaction(
            user_id=user_id,
            plan_id=plan_id,
            amount=amount,
            credits=credits
        )
        
        transaction_dict = transaction.model_dump()
        transaction_dict['created_at'] = transaction_dict['created_at'].isoformat()
        
        await db.transactions.insert_one(transaction_dict)
        return transaction
    
    @staticmethod
    async def complete_transaction(db, transaction_id: str, payment_id: str) -> bool:
        """Mark transaction as completed and add credits to user"""
        try:
            transaction = await db.transactions.find_one({"id": transaction_id})
            if not transaction:
                return False
            
            # Update transaction status
            await db.transactions.update_one(
                {"id": transaction_id},
                {"$set": {"status": PaymentStatus.COMPLETED.value, "payment_id": payment_id}}
            )
            
            # Add credits to user account
            await CreditService.add_credits(db, transaction['user_id'], transaction['credits'])
            
            # Update user's plan
            plan = await db.plans.find_one({"id": transaction['plan_id']})
            if plan:
                await db.users.update_one(
                    {"id": transaction['user_id']},
                    {"$set": {"current_plan": plan['type']}}
                )
            
            return True
        except Exception as e:
            logger.error(f"Error completing transaction: {e}")
            return False
    
    @staticmethod
    async def fail_transaction(db, transaction_id: str, error_message: str = "") -> bool:
        """Mark transaction as failed"""
        try:
            await db.transactions.update_one(
                {"id": transaction_id},
                {"$set": {"status": PaymentStatus.FAILED.value}}
            )
            return True
        except Exception as e:
            logger.error(f"Error failing transaction: {e}")
            return False
    
    @staticmethod
    def create_paypal_order(amount: float, description: str) -> Dict[str, Any]:
        """Create PayPal order (simplified for sandbox)"""
        # In production, integrate with PayPal SDK
        return {
            "id": f"PAYPAL_{datetime.now(timezone.utc).timestamp()}",
            "status": "CREATED",
            "amount": amount,
            "description": description
        }
    
    @staticmethod
    async def get_user_transactions(db, user_id: str) -> list:
        """Get all transactions for a user"""
        transactions = await db.transactions.find({"user_id": user_id}, {"_id": 0}).to_list(100)
        return transactions