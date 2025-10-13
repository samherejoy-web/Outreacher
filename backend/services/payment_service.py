from typing import Dict, Any, Optional
from models import Transaction, Plan, PaymentStatus
from services.credit_service import CreditService
from config import config
import logging
from datetime import datetime, timezone
import uuid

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
        """
        Create PayPal order (Mocked for sandbox/development)
        In production, this will integrate with PayPal SDK
        """
        order_id = f"PAYPAL_SANDBOX_{str(uuid.uuid4())[:8]}"
        
        # Mock PayPal order structure
        order = {
            "id": order_id,
            "status": "CREATED",
            "intent": "CAPTURE",
            "purchase_units": [
                {
                    "amount": {
                        "currency_code": "USD",
                        "value": str(amount)
                    },
                    "description": description
                }
            ],
            "create_time": datetime.now(timezone.utc).isoformat(),
            "links": [
                {
                    "href": f"https://www.sandbox.paypal.com/checkoutnow?token={order_id}",
                    "rel": "approve",
                    "method": "GET"
                },
                {
                    "href": f"https://api.sandbox.paypal.com/v2/checkout/orders/{order_id}",
                    "rel": "self",
                    "method": "GET"
                }
            ]
        }
        
        logger.info(f"Created mock PayPal order: {order_id} for ${amount}")
        return order
    
    @staticmethod
    def capture_paypal_order(order_id: str) -> Dict[str, Any]:
        """
        Capture PayPal order (Mocked for sandbox/development)
        In production, this will use PayPal SDK to capture payment
        """
        capture_result = {
            "id": order_id,
            "status": "COMPLETED",
            "payment_source": {
                "paypal": {
                    "email_address": "buyer@example.com",
                    "account_id": "MOCK_ACCOUNT_ID"
                }
            },
            "purchase_units": [
                {
                    "payments": {
                        "captures": [
                            {
                                "id": f"CAPTURE_{str(uuid.uuid4())[:8]}",
                                "status": "COMPLETED",
                                "amount": {
                                    "currency_code": "USD",
                                    "value": "0.00"
                                }
                            }
                        ]
                    }
                }
            ]
        }
        
        logger.info(f"Captured mock PayPal order: {order_id}")
        return capture_result
    
    @staticmethod
    async def get_user_transactions(db, user_id: str) -> list:
        """Get all transactions for a user"""
        transactions = await db.transactions.find({"user_id": user_id}, {"_id": 0}).to_list(100)
        return transactions