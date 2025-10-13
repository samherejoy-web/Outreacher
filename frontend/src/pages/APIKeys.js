import React, { useState, useEffect } from 'react';
import api from '../utils/api';
import { Button } from '../components/ui/button';
import { Card, CardContent, CardDescription, CardHeader, CardTitle } from '../components/ui/card';
import { Input } from '../components/ui/input';
import { Label } from '../components/ui/label';
import { Dialog, DialogContent, DialogDescription, DialogHeader, DialogTitle, DialogTrigger } from '../components/ui/dialog';
import { toast } from 'sonner';
import { Key, Plus, Copy, Trash2, Eye, EyeOff } from 'lucide-react';

const APIKeys = () => {
  const [apiKeys, setApiKeys] = useState([]);
  const [loading, setLoading] = useState(true);
  const [newKeyName, setNewKeyName] = useState('');
  const [creating, setCreating] = useState(false);
  const [dialogOpen, setDialogOpen] = useState(false);
  const [visibleKeys, setVisibleKeys] = useState({});

  useEffect(() => {
    fetchAPIKeys();
  }, []);

  const fetchAPIKeys = async () => {
    try {
      const response = await api.get('/api-keys');
      setApiKeys(response.data);
    } catch (error) {
      toast.error('Failed to load API keys');
    } finally {
      setLoading(false);
    }
  };

  const createAPIKey = async (e) => {
    e.preventDefault();
    if (!newKeyName.trim()) {
      toast.error('Please enter a key name');
      return;
    }

    setCreating(true);
    try {
      const response = await api.post('/api-keys', { name: newKeyName });
      toast.success('API key created successfully!');
      setApiKeys([response.data, ...apiKeys]);
      setNewKeyName('');
      setDialogOpen(false);
      
      // Show the key once
      setVisibleKeys({ ...visibleKeys, [response.data.key]: true });
      
      // Alert user to copy it
      toast.info('Copy your API key now! It will be hidden after refresh.', { duration: 5000 });
    } catch (error) {
      toast.error('Failed to create API key');
    } finally {
      setCreating(false);
    }
  };

  const revokeAPIKey = async (key) => {
    if (!window.confirm('Are you sure you want to revoke this API key?')) {
      return;
    }

    try {
      await api.delete(`/api-keys/${key}`);
      toast.success('API key revoked');
      setApiKeys(apiKeys.filter((k) => k.key !== key));
    } catch (error) {
      toast.error('Failed to revoke API key');
    }
  };

  const copyToClipboard = (text) => {
    navigator.clipboard.writeText(text);
    toast.success('API key copied to clipboard');
  };

  const toggleKeyVisibility = (key) => {
    setVisibleKeys({
      ...visibleKeys,
      [key]: !visibleKeys[key],
    });
  };

  const maskKey = (key) => {
    return key.substring(0, 8) + '•'.repeat(32);
  };

  return (
    <div className="app-gradient min-h-screen" data-testid="api-keys-page">
      <div className="container mx-auto px-4 py-8 max-w-4xl">
        <div className="flex justify-between items-start mb-8">
          <div>
            <h1 className="text-4xl font-bold mb-2">API Keys</h1>
            <p className="text-gray-600">Manage your API keys for programmatic access</p>
          </div>

          <Dialog open={dialogOpen} onOpenChange={setDialogOpen}>
            <DialogTrigger asChild>
              <Button className="btn-primary" data-testid="create-api-key-btn">
                <Plus className="h-4 w-4 mr-2" />
                Create API Key
              </Button>
            </DialogTrigger>
            <DialogContent>
              <DialogHeader>
                <DialogTitle>Create New API Key</DialogTitle>
                <DialogDescription>
                  Give your API key a descriptive name to identify it later
                </DialogDescription>
              </DialogHeader>
              <form onSubmit={createAPIKey} className="space-y-4">
                <div className="space-y-2">
                  <Label htmlFor="key-name">Key Name</Label>
                  <Input
                    id="key-name"
                    data-testid="key-name-input"
                    placeholder="Production API Key"
                    value={newKeyName}
                    onChange={(e) => setNewKeyName(e.target.value)}
                    required
                  />
                </div>
                <Button type="submit" className="w-full btn-primary" disabled={creating} data-testid="create-key-submit">
                  {creating ? 'Creating...' : 'Create API Key'}
                </Button>
              </form>
            </DialogContent>
          </Dialog>
        </div>

        {/* API Documentation */}
        <Card className="glass-card border-none mb-6">
          <CardHeader>
            <CardTitle>API Documentation</CardTitle>
            <CardDescription>How to use your API keys</CardDescription>
          </CardHeader>
          <CardContent className="space-y-4">
            <div>
              <h4 className="font-semibold mb-2">Authentication</h4>
              <p className="text-sm text-gray-600 mb-2">Include your API key in the request headers:</p>
              <pre className="bg-gray-900 text-green-400 p-4 rounded-lg text-sm overflow-x-auto">
                {`curl -X POST \\
  ${process.env.REACT_APP_BACKEND_URL}/api/campaigns \\
  -H "Authorization: Bearer YOUR_API_KEY" \\
  -H "Content-Type: application/json" \\
  -d '{"name":"Campaign Name",...}'`}
              </pre>
            </div>
            <div>
              <h4 className="font-semibold mb-2">Endpoints</h4>
              <ul className="text-sm text-gray-600 space-y-1">
                <li>• POST /api/campaigns - Create a new campaign</li>
                <li>• GET /api/campaigns - List your campaigns</li>
                <li>• GET /api/campaigns/:id - Get campaign details</li>
                <li>• GET /api/users/credits - Check credit balance</li>
              </ul>
            </div>
          </CardContent>
        </Card>

        {/* API Keys List */}
        <Card className="glass-card border-none">
          <CardHeader>
            <CardTitle>Your API Keys</CardTitle>
            <CardDescription>
              {apiKeys.length} active key{apiKeys.length !== 1 ? 's' : ''}
            </CardDescription>
          </CardHeader>
          <CardContent>
            {loading ? (
              <div className="text-center py-12">
                <div className="loading-dots flex justify-center space-x-2">
                  <span className="h-3 w-3 bg-green-600 rounded-full"></span>
                  <span className="h-3 w-3 bg-green-600 rounded-full"></span>
                  <span className="h-3 w-3 bg-green-600 rounded-full"></span>
                </div>
              </div>
            ) : apiKeys.length === 0 ? (
              <div className="text-center py-12" data-testid="empty-state">
                <Key className="h-16 w-16 text-gray-300 mx-auto mb-4" />
                <h3 className="text-lg font-semibold mb-2">No API keys yet</h3>
                <p className="text-gray-500 mb-6">Create your first API key to get started</p>
              </div>
            ) : (
              <div className="space-y-4" data-testid="api-keys-list">
                {apiKeys.map((apiKey) => (
                  <div
                    key={apiKey.key}
                    className="border rounded-lg p-4 hover:border-green-300 transition-all"
                    data-testid={`api-key-${apiKey.id}`}
                  >
                    <div className="flex items-start justify-between mb-3">
                      <div>
                        <h4 className="font-semibold flex items-center">
                          <Key className="h-4 w-4 mr-2 text-green-600" />
                          {apiKey.name}
                        </h4>
                        <p className="text-sm text-gray-500">
                          Created {new Date(apiKey.created_at).toLocaleDateString()}
                        </p>
                        {apiKey.last_used && (
                          <p className="text-sm text-gray-500">
                            Last used {new Date(apiKey.last_used).toLocaleDateString()}
                          </p>
                        )}
                      </div>
                      <div className="flex gap-2">
                        <Button
                          variant="ghost"
                          size="icon"
                          onClick={() => toggleKeyVisibility(apiKey.key)}
                          data-testid={`toggle-visibility-${apiKey.id}`}
                        >
                          {visibleKeys[apiKey.key] ? (
                            <EyeOff className="h-4 w-4" />
                          ) : (
                            <Eye className="h-4 w-4" />
                          )}
                        </Button>
                        <Button
                          variant="ghost"
                          size="icon"
                          onClick={() => copyToClipboard(apiKey.key)}
                          data-testid={`copy-${apiKey.id}`}
                        >
                          <Copy className="h-4 w-4" />
                        </Button>
                        <Button
                          variant="ghost"
                          size="icon"
                          onClick={() => revokeAPIKey(apiKey.key)}
                          data-testid={`revoke-${apiKey.id}`}
                        >
                          <Trash2 className="h-4 w-4 text-red-500" />
                        </Button>
                      </div>
                    </div>
                    <div className="bg-gray-50 p-3 rounded font-mono text-sm break-all">
                      {visibleKeys[apiKey.key] ? apiKey.key : maskKey(apiKey.key)}
                    </div>
                    {!apiKey.is_active && (
                      <p className="text-sm text-red-600 mt-2">This key has been revoked</p>
                    )}
                  </div>
                ))}
              </div>
            )}
          </CardContent>
        </Card>
      </div>
    </div>
  );
};

export default APIKeys;
