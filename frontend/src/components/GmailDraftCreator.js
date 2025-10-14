import React, { useState, useEffect } from 'react';
import api from '../utils/api';
import { Button } from '../components/ui/button';
import {
  Dialog,
  DialogContent,
  DialogDescription,
  DialogHeader,
  DialogTitle,
  DialogFooter,
} from '../components/ui/dialog';
import {
  Select,
  SelectContent,
  SelectItem,
  SelectTrigger,
  SelectValue,
} from '../components/ui/select';
import { toast } from 'sonner';
import { Mail, Loader2, CheckCircle, XCircle } from 'lucide-react';
import { Progress } from '../components/ui/progress';

const GmailDraftCreator = ({ open, onOpenChange, campaignId, recipients = [], onSuccess }) => {
  const [accounts, setAccounts] = useState([]);
  const [selectedAccount, setSelectedAccount] = useState('');
  const [loading, setLoading] = useState(false);
  const [creating, setCreating] = useState(false);
  const [result, setResult] = useState(null);

  useEffect(() => {
    if (open) {
      fetchAccounts();
      setResult(null);
    }
  }, [open]);

  const fetchAccounts = async () => {
    try {
      setLoading(true);
      const response = await api.get('/gmail/accounts');
      setAccounts(response.data);
      if (response.data.length > 0) {
        setSelectedAccount(response.data[0].id);
      }
    } catch (error) {
      toast.error('Failed to load Gmail accounts');
    } finally {
      setLoading(false);
    }
  };

  const createDrafts = async () => {
    if (!selectedAccount) {
      toast.error('Please select a Gmail account');
      return;
    }

    // Filter recipients with email addresses and generated content
    const recipientsWithEmail = recipients.filter(r => r.email && r.email_subject);
    
    if (recipientsWithEmail.length === 0) {
      toast.error('No recipients have email addresses. Please add email addresses to your recipients to create Gmail drafts.');
      return;
    }

    // Limit to 500
    const recipientIds = recipientsWithEmail.slice(0, 500).map(r => r.id);

    try {
      setCreating(true);
      const response = await api.post('/gmail/create-drafts', {
        account_id: selectedAccount,
        recipient_ids: recipientIds,
        campaign_id: campaignId
      });

      setResult(response.data);
      
      if (response.data.success) {
        toast.success(`Created ${response.data.created_count} Gmail drafts!`);
        if (onSuccess) onSuccess();
      } else {
        toast.error(`Created ${response.data.created_count} drafts, ${response.data.failed_count} failed`);
      }
    } catch (error) {
      toast.error('Failed to create Gmail drafts');
    } finally {
      setCreating(false);
    }
  };

  const recipientsWithEmail = recipients.filter(r => r.email && r.email_subject).slice(0, 500);
  const recipientsWithoutEmail = recipients.filter(r => !r.email || !r.email_subject);

  return (
    <Dialog open={open} onOpenChange={onOpenChange}>
      <DialogContent className="sm:max-w-[550px]">
        <DialogHeader>
          <DialogTitle>Create Gmail Drafts</DialogTitle>
          <DialogDescription>
            Select a Gmail account and create drafts for your recipients
          </DialogDescription>
        </DialogHeader>

        <div className="space-y-4 py-4">
          {loading ? (
            <div className="flex justify-center py-8">
              <Loader2 className="h-8 w-8 animate-spin text-gray-400" />
            </div>
          ) : accounts.length === 0 ? (
            <div className="text-center py-8 text-gray-500">
              <Mail className="h-12 w-12 mx-auto mb-3 text-gray-400" />
              <p>No Gmail accounts connected</p>
              <p className="text-sm mt-2">Please connect a Gmail account first</p>
            </div>
          ) : (
            <>
              <div>
                <label className="text-sm font-medium mb-2 block">
                  Select Gmail Account
                </label>
                <Select value={selectedAccount} onValueChange={setSelectedAccount}>
                  <SelectTrigger>
                    <SelectValue placeholder="Choose account" />
                  </SelectTrigger>
                  <SelectContent>
                    {accounts.map((account) => (
                      <SelectItem key={account.id} value={account.id}>
                        {account.email}
                      </SelectItem>
                    ))}
                  </SelectContent>
                </Select>
              </div>

              <div className="border rounded-lg p-4 bg-gray-50">
                <h4 className="font-medium mb-3">Recipients Summary</h4>
                <div className="space-y-2 text-sm">
                  <div className="flex justify-between">
                    <span className="text-gray-600">Total recipients:</span>
                    <span className="font-semibold">{recipients.length}</span>
                  </div>
                  <div className="flex justify-between text-green-600">
                    <span>With email addresses:</span>
                    <span className="font-semibold">{recipientsWithEmail.length}</span>
                  </div>
                  {recipientsWithoutEmail.length > 0 && (
                    <div className="flex justify-between text-orange-600">
                      <span>Without email addresses:</span>
                      <span className="font-semibold">{recipientsWithoutEmail.length}</span>
                    </div>
                  )}
                  {recipientsWithEmail.length > 500 && (
                    <p className="text-yellow-600 text-xs mt-2">
                      ⚠️ Only the first 500 recipients will be processed
                    </p>
                  )}
                  {recipientsWithEmail.length === 0 && (
                    <div className="mt-3 p-3 bg-blue-50 border border-blue-200 rounded text-xs">
                      <p className="text-blue-800 font-medium mb-1">📧 Email addresses required</p>
                      <p className="text-blue-700">
                        To create Gmail drafts, please include email addresses in your CSV file under the "Email" column.
                      </p>
                    </div>
                  )}
                </div>
              </div>

              {result && (
                <div className={`border rounded-lg p-4 ${result.success ? 'bg-green-50 border-green-200' : 'bg-yellow-50 border-yellow-200'}`}>
                  <div className="flex items-start gap-3">
                    {result.success ? (
                      <CheckCircle className="h-5 w-5 text-green-600 mt-0.5" />
                    ) : (
                      <XCircle className="h-5 w-5 text-yellow-600 mt-0.5" />
                    )}
                    <div className="flex-1">
                      <h4 className="font-medium mb-2">
                        {result.success ? 'All drafts created!' : 'Drafts created with some errors'}
                      </h4>
                      <div className="space-y-1 text-sm">
                        <p className="text-green-600">✓ Created: {result.created_count}</p>
                        {result.failed_count > 0 && (
                          <p className="text-red-600">✗ Failed: {result.failed_count}</p>
                        )}
                      </div>
                      {result.errors && result.errors.length > 0 && (
                        <details className="mt-2">
                          <summary className="cursor-pointer text-xs text-gray-600">
                            View errors
                          </summary>
                          <div className="mt-2 max-h-32 overflow-y-auto text-xs space-y-1">
                            {result.errors.slice(0, 10).map((error, idx) => (
                              <p key={idx} className="text-red-600">
                                {error.recipient_id}: {error.error}
                              </p>
                            ))}
                          </div>
                        </details>
                      )}
                    </div>
                  </div>
                </div>
              )}
            </>
          )}
        </div>

        <DialogFooter>
          <Button variant="outline" onClick={() => onOpenChange(false)}>
            Close
          </Button>
          {accounts.length > 0 && recipientsWithEmail.length > 0 && (
            <Button
              onClick={createDrafts}
              disabled={creating || !selectedAccount}
              className="bg-green-600 hover:bg-green-700"
            >
              {creating ? (
                <>
                  <Loader2 className="h-4 w-4 mr-2 animate-spin" />
                  Creating Drafts...
                </>
              ) : (
                <>
                  <Mail className="h-4 w-4 mr-2" />
                  Create {Math.min(recipientsWithEmail.length, 500)} Drafts
                </>
              )}
            </Button>
          )}
        </DialogFooter>
      </DialogContent>
    </Dialog>
  );
};

export default GmailDraftCreator;
