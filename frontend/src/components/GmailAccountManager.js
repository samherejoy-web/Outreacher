import React, { useState, useEffect } from 'react';
import api from '../utils/api';
import { Button } from '../components/ui/button';
import {
  Dialog,
  DialogContent,
  DialogDescription,
  DialogHeader,
  DialogTitle,
} from '../components/ui/dialog';
import { toast } from 'sonner';
import { Mail, Trash2, Plus, Loader2 } from 'lucide-react';

const GmailAccountManager = ({ open, onOpenChange, embedded = false }) => {
  const [accounts, setAccounts] = useState([]);
  const [loading, setLoading] = useState(false);
  const [connecting, setConnecting] = useState(false);

  useEffect(() => {
    if (open || embedded) {
      fetchAccounts();
    }
  }, [open, embedded]);

  const fetchAccounts = async () => {
    try {
      setLoading(true);
      const response = await api.get('/gmail/accounts');
      setAccounts(response.data);
    } catch (error) {
      toast.error('Failed to load Gmail accounts');
    } finally {
      setLoading(false);
    }
  };

  const connectGmailAccount = async () => {
    try {
      setConnecting(true);
      const response = await api.get('/gmail/auth-url');
      
      // Open popup for OAuth
      const width = 600;
      const height = 700;
      const left = window.screen.width / 2 - width / 2;
      const top = window.screen.height / 2 - height / 2;
      
      const popup = window.open(
        response.data.auth_url,
        'Gmail Authorization',
        `width=${width},height=${height},left=${left},top=${top}`
      );

      // Poll for popup closure and check for success
      const pollTimer = setInterval(async () => {
        if (popup.closed) {
          clearInterval(pollTimer);
          setConnecting(false);
          // Refresh accounts after popup closes
          await fetchAccounts();
          toast.success('Gmail account connected successfully!');
        }
      }, 1000);

    } catch (error) {
      toast.error('Failed to initiate Gmail connection');
      setConnecting(false);
    }
  };

  const disconnectAccount = async (accountId) => {
    try {
      await api.delete(`/gmail/accounts/${accountId}`);
      toast.success('Gmail account disconnected');
      fetchAccounts();
    } catch (error) {
      toast.error('Failed to disconnect account');
    }
  };

  // Content component that can be used with or without Dialog
  const AccountsContent = () => (
    <div className="space-y-4 py-4">
      {loading ? (
        <div className="flex justify-center py-8">
          <Loader2 className="h-8 w-8 animate-spin text-gray-400" />
        </div>
      ) : accounts.length > 0 ? (
        <div className="space-y-3">
          {accounts.map((account) => (
            <div
              key={account.id}
              className="flex items-center justify-between p-3 border rounded-lg"
            >
              <div className="flex items-center gap-3">
                <Mail className="h-5 w-5 text-gray-600" />
                <div>
                  <p className="font-medium">{account.email}</p>
                  <p className="text-xs text-gray-500">
                    Connected {new Date(account.created_at).toLocaleDateString()}
                  </p>
                </div>
              </div>
              <Button
                variant="ghost"
                size="sm"
                onClick={() => disconnectAccount(account.id)}
              >
                <Trash2 className="h-4 w-4 text-red-500" />
              </Button>
            </div>
          ))}
        </div>
      ) : (
        <div className="text-center py-8 text-gray-500">
          <Mail className="h-12 w-12 mx-auto mb-3 text-gray-400" />
          <p>No Gmail accounts connected</p>
        </div>
      )}

      <Button
        onClick={connectGmailAccount}
        disabled={connecting}
        className="w-full"
      >
        {connecting ? (
          <>
            <Loader2 className="h-4 w-4 mr-2 animate-spin" />
            Connecting...
          </>
        ) : (
          <>
            <Plus className="h-4 w-4 mr-2" />
            Connect Gmail Account
          </>
        )}
      </Button>
    </div>
  );

  // If embedded mode, return content directly without Dialog
  if (embedded) {
    return <AccountsContent />;
  }

  // Otherwise, return Dialog wrapper
  return (
    <Dialog open={open} onOpenChange={onOpenChange}>
      <DialogContent className="sm:max-w-[500px]">
        <DialogHeader>
          <DialogTitle>Gmail Accounts</DialogTitle>
          <DialogDescription>
            Connect your Gmail accounts to create email drafts
          </DialogDescription>
        </DialogHeader>
        <AccountsContent />
      </DialogContent>
    </Dialog>
  );
};

export default GmailAccountManager;
