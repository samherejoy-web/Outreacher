from google.oauth2.credentials import Credentials
from google_auth_oauthlib.flow import Flow
from googleapiclient.discovery import build
from googleapiclient.errors import HttpError
from typing import Dict, Any, List, Optional
from datetime import datetime, timezone, timedelta
import base64
from email.mime.text import MIMEText
import logging
from config import config

logger = logging.getLogger(__name__)

class GmailService:
    """Service for Gmail OAuth and draft creation"""
    
    # Gmail API scopes
    SCOPES = ['https://www.googleapis.com/auth/gmail.compose']
    
    # OAuth2 credentials
    CLIENT_ID = "387382505084-m1tg4q71lulso2m33mr9a7ni8p6qddlt.apps.googleusercontent.com"
    CLIENT_SECRET = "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"
    
    @staticmethod
    def get_auth_url(state: str, redirect_uri: str) -> str:
        """Generate Gmail OAuth authorization URL"""
        try:
            client_config = {
                "web": {
                    "client_id": GmailService.CLIENT_ID,
                    "client_secret": GmailService.CLIENT_SECRET,
                    "auth_uri": "https://accounts.google.com/o/oauth2/auth",
                    "token_uri": "https://oauth2.googleapis.com/token",
                    "redirect_uris": [redirect_uri]
                }
            }
            
            flow = Flow.from_client_config(
                client_config,
                scopes=GmailService.SCOPES,
                redirect_uri=redirect_uri
            )
            
            authorization_url, _ = flow.authorization_url(
                access_type='offline',
                include_granted_scopes='true',
                state=state,
                prompt='consent'
            )
            
            return authorization_url
            
        except Exception as e:
            logger.error(f"Error generating auth URL: {e}")
            raise
    
    @staticmethod
    async def exchange_code_for_tokens(code: str, redirect_uri: str) -> Dict[str, Any]:
        """Exchange authorization code for access and refresh tokens"""
        try:
            client_config = {
                "web": {
                    "client_id": GmailService.CLIENT_ID,
                    "client_secret": GmailService.CLIENT_SECRET,
                    "auth_uri": "https://accounts.google.com/o/oauth2/auth",
                    "token_uri": "https://oauth2.googleapis.com/token",
                    "redirect_uris": [redirect_uri]
                }
            }
            
            flow = Flow.from_client_config(
                client_config,
                scopes=GmailService.SCOPES,
                redirect_uri=redirect_uri
            )
            
            flow.fetch_token(code=code)
            
            credentials = flow.credentials
            
            # Get user email
            service = build('gmail', 'v1', credentials=credentials)
            profile = service.users().getProfile(userId='me').execute()
            
            return {
                "email": profile['emailAddress'],
                "access_token": credentials.token,
                "refresh_token": credentials.refresh_token,
                "token_expiry": credentials.expiry.isoformat() if credentials.expiry else None
            }
            
        except Exception as e:
            logger.error(f"Error exchanging code for tokens: {e}")
            raise
    
    @staticmethod
    def _get_credentials(access_token: str, refresh_token: str, token_expiry: str) -> Credentials:
        """Create credentials object from stored tokens"""
        expiry = datetime.fromisoformat(token_expiry) if token_expiry else None
        
        credentials = Credentials(
            token=access_token,
            refresh_token=refresh_token,
            token_uri="https://oauth2.googleapis.com/token",
            client_id=GmailService.CLIENT_ID,
            client_secret=GmailService.CLIENT_SECRET,
            scopes=GmailService.SCOPES,
            expiry=expiry
        )
        
        return credentials
    
    @staticmethod
    async def refresh_access_token(db, account_id: str) -> Optional[str]:
        """Refresh access token if expired"""
        try:
            account = await db.gmail_accounts.find_one({"id": account_id})
            if not account:
                return None
            
            credentials = GmailService._get_credentials(
                account['access_token'],
                account['refresh_token'],
                account.get('token_expiry')
            )
            
            # Check if token needs refresh
            if credentials.expired and credentials.refresh_token:
                from google.auth.transport.requests import Request
                credentials.refresh(Request())
                
                # Update tokens in database
                await db.gmail_accounts.update_one(
                    {"id": account_id},
                    {
                        "$set": {
                            "access_token": credentials.token,
                            "token_expiry": credentials.expiry.isoformat() if credentials.expiry else None,
                            "updated_at": datetime.now(timezone.utc).isoformat()
                        }
                    }
                )
                
                return credentials.token
            
            return account['access_token']
            
        except Exception as e:
            logger.error(f"Error refreshing token: {e}")
            return None
    
    @staticmethod
    async def create_draft(
        db,
        account_id: str,
        to_email: str,
        subject: str,
        body: str
    ) -> Optional[str]:
        """Create a Gmail draft"""
        try:
            # Get account and refresh token if needed
            access_token = await GmailService.refresh_access_token(db, account_id)
            if not access_token:
                raise Exception("Failed to get valid access token")
            
            account = await db.gmail_accounts.find_one({"id": account_id})
            credentials = GmailService._get_credentials(
                access_token,
                account['refresh_token'],
                account.get('token_expiry')
            )
            
            # Create Gmail service
            service = build('gmail', 'v1', credentials=credentials)
            
            # Create message
            message = MIMEText(body)
            message['to'] = to_email
            message['subject'] = subject
            
            # Encode message
            raw_message = base64.urlsafe_b64encode(message.as_bytes()).decode('utf-8')
            
            # Create draft
            draft = service.users().drafts().create(
                userId='me',
                body={
                    'message': {
                        'raw': raw_message
                    }
                }
            ).execute()
            
            logger.info(f"Created draft {draft['id']} for {to_email}")
            return draft['id']
            
        except HttpError as e:
            logger.error(f"Gmail API error creating draft: {e}")
            return None
        except Exception as e:
            logger.error(f"Error creating draft: {e}")
            return None
    
    @staticmethod
    async def create_drafts_bulk(
        db,
        account_id: str,
        recipients: List[Dict[str, Any]]
    ) -> Dict[str, Any]:
        """Create multiple Gmail drafts (max 500)"""
        results = {
            "success": True,
            "created_count": 0,
            "failed_count": 0,
            "errors": []
        }
        
        # Limit to 500 recipients
        recipients = recipients[:500]
        
        for recipient in recipients:
            try:
                to_email = recipient.get('email')
                subject = recipient.get('email_subject', 'Personalized Outreach')
                body = recipient.get('email_body', '')
                
                if not to_email:
                    results['failed_count'] += 1
                    results['errors'].append({
                        "recipient_id": recipient.get('id'),
                        "error": "No email address provided"
                    })
                    continue
                
                draft_id = await GmailService.create_draft(
                    db, account_id, to_email, subject, body
                )
                
                if draft_id:
                    # Update recipient with draft ID
                    await db.recipients.update_one(
                        {"id": recipient['id']},
                        {"$set": {"gmail_draft_id": draft_id}}
                    )
                    results['created_count'] += 1
                else:
                    results['failed_count'] += 1
                    results['errors'].append({
                        "recipient_id": recipient.get('id'),
                        "error": "Failed to create draft"
                    })
                    
            except Exception as e:
                logger.error(f"Error creating draft for recipient {recipient.get('id')}: {e}")
                results['failed_count'] += 1
                results['errors'].append({
                    "recipient_id": recipient.get('id'),
                    "error": str(e)
                })
        
        if results['failed_count'] > 0:
            results['success'] = False
        
        return results
