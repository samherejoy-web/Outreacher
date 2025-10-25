"""
OTP Service for generating and verifying OTPs
"""
import random
import string
from datetime import datetime, timedelta
from typing import Optional, Dict
import logging

logger = logging.getLogger(__name__)


class OTPService:
    """Service for managing OTPs"""
    
    def __init__(self):
        self.otp_length = 6
        self.expiry_minutes = 10
        self.resend_cooldown_seconds = 60
    
    def get_collection(self):
        """Get OTP collection from database"""
        from database import db
        return db.get_db().otps
    
    def generate_otp(self) -> str:
        """Generate a random 6-digit OTP"""
        return ''.join(random.choices(string.digits, k=self.otp_length))
    
    async def create_otp(self, email: str, purpose: str, user_data: Optional[Dict] = None) -> str:
        """
        Create and store OTP for an email
        
        Args:
            email: Email address
            purpose: Purpose of OTP (registration, password_reset)
            user_data: Additional user data to store (for registration)
            
        Returns:
            str: Generated OTP
        """
        collection = self.get_collection()
        
        # Check for recent OTP (cooldown period)
        recent_otp = await collection.find_one({
            "email": email.lower(),
            "purpose": purpose,
            "created_at": {"$gte": datetime.utcnow() - timedelta(seconds=self.resend_cooldown_seconds)}
        })
        
        if recent_otp:
            # Return existing OTP if within cooldown
            return recent_otp["otp"]
        
        # Generate new OTP
        otp = self.generate_otp()
        expires_at = datetime.utcnow() + timedelta(minutes=self.expiry_minutes)
        
        # Delete any existing OTPs for this email and purpose
        await collection.delete_many({
            "email": email.lower(),
            "purpose": purpose
        })
        
        # Store new OTP
        otp_doc = {
            "email": email.lower(),
            "otp": otp,
            "purpose": purpose,
            "expires_at": expires_at,
            "created_at": datetime.utcnow(),
            "verified": False,
            "user_data": user_data or {}
        }
        
        await collection.insert_one(otp_doc)
        logger.info(f"OTP created for {email} (purpose: {purpose})")
        
        return otp
    
    async def verify_otp(self, email: str, otp: str, purpose: str) -> tuple[bool, Optional[Dict]]:
        """
        Verify OTP
        
        Args:
            email: Email address
            otp: OTP to verify
            purpose: Purpose of OTP
            
        Returns:
            tuple: (is_valid, user_data)
        """
        collection = self.get_collection()
        
        # Debug logging
        logger.info(f"Attempting to verify OTP for {email} (purpose: {purpose})")
        
        # Check all OTPs for this email/purpose for debugging
        all_otps = await collection.find({
            "email": email.lower(),
            "purpose": purpose
        }).to_list(length=10)
        
        logger.info(f"Found {len(all_otps)} OTP(s) for {email} with purpose {purpose}")
        for otp_entry in all_otps:
            logger.info(f"  OTP: {otp_entry.get('otp')[:2]}**, verified: {otp_entry.get('verified')}, expires_at: {otp_entry.get('expires_at')}")
        
        otp_doc = await collection.find_one({
            "email": email.lower(),
            "otp": otp,
            "purpose": purpose,
            "verified": False
        })
        
        if not otp_doc:
            logger.warning(f"Invalid OTP attempt for {email} - OTP not found or already verified")
            return False, None
        
        # Check if expired
        if datetime.utcnow() > otp_doc["expires_at"]:
            logger.warning(f"Expired OTP for {email} - Current time: {datetime.utcnow()}, Expires at: {otp_doc['expires_at']}")
            await collection.delete_one({"_id": otp_doc["_id"]})
            return False, None
        
        # Mark as verified
        await collection.update_one(
            {"_id": otp_doc["_id"]},
            {"$set": {"verified": True, "verified_at": datetime.utcnow()}}
        )
        
        logger.info(f"OTP verified successfully for {email} (purpose: {purpose})")
        return True, otp_doc.get("user_data")
    
    async def check_verified_otp(self, email: str, otp: str, purpose: str) -> tuple[bool, Optional[Dict]]:
        """
        Check if OTP is already verified (for two-step flows like password reset)
        
        Args:
            email: Email address
            otp: OTP to check
            purpose: Purpose of OTP
            
        Returns:
            tuple: (is_valid, user_data)
        """
        collection = self.get_collection()
        
        # Check for verified OTP
        otp_doc = await collection.find_one({
            "email": email.lower(),
            "otp": otp,
            "purpose": purpose,
            "verified": True
        })
        
        if not otp_doc:
            logger.warning(f"No verified OTP found for {email}")
            return False, None
        
        # Check if expired
        if datetime.utcnow() > otp_doc["expires_at"]:
            logger.warning(f"Expired verified OTP for {email}")
            await collection.delete_one({"_id": otp_doc["_id"]})
            return False, None
        
        logger.info(f"Verified OTP checked for {email} (purpose: {purpose})")
        return True, otp_doc.get("user_data")
    
    async def delete_otp(self, email: str, purpose: str):
        """Delete OTP after successful use"""
        collection = self.get_collection()
        await collection.delete_many({
            "email": email.lower(),
            "purpose": purpose
        })
        logger.info(f"OTP deleted for {email} (purpose: {purpose})")
    
    async def cleanup_expired(self):
        """Remove expired OTPs from database"""
        collection = self.get_collection()
        result = await collection.delete_many({
            "expires_at": {"$lt": datetime.utcnow()}
        })
        logger.info(f"Cleaned up {result.deleted_count} expired OTPs")
        return result.deleted_count


# Singleton instance
otp_service = OTPService()
