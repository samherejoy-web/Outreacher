import React, { useState, useEffect } from 'react';
import api from '../utils/api';
import { Card, CardContent, CardHeader, CardTitle } from '../components/ui/card';
import { Button } from '../components/ui/button';
import { Input } from '../components/ui/input';
import { Label } from '../components/ui/label';
import { Select, SelectContent, SelectItem, SelectTrigger, SelectValue } from '../components/ui/select';
import { Badge } from '../components/ui/badge';
import { toast } from 'sonner';
import { Key, Plus, Trash2, RefreshCw, AlertCircle, CheckCircle, Eye, EyeOff } from 'lucide-react';

const AdminAPIKeysManager = () => {
  const [apiKeys, setApiKeys] = useState([]);
  const [stats, setStats] = useState({ brightdata: null, groq: null });
  const [loading, setLoading] = useState(true);
  const [showAddModal, setShowAddModal] = useState(false);
  const [newKey, setNewKey] = useState({ key_type: 'brightdata', api_key: '', label: '' });
  const [visibleKeys, setVisibleKeys] = useState({});

  useEffect(() => {
    fetchData();
  }, []);

  const fetchData = async () => {
    try {
      setLoading(true);
      const [keysRes, brightdataStats, groqStats] = await Promise.all([
        api.get('/admin/api-keys'),
        api.get('/admin/api-keys-stats/brightdata'),
        api.get('/admin/api-keys-stats/groq')
      ]);
      
      setApiKeys(keysRes.data);
      setStats({ brightdata: brightdataStats.data, groq: groqStats.data });
    } catch (error) {
      toast.error('Failed to load API keys');
    } finally {
      setLoading(false);
    }
  };

  const handleAddKey = async () => {
    try {
      if (!newKey.api_key.trim()) {
        toast.error('API key cannot be empty');
        return;
      }

      await api.post('/admin/api-keys', newKey);
      toast.success('API key added successfully');
      setNewKey({ key_type: 'brightdata', api_key: '', label: '' });
      setShowAddModal(false);
      fetchData();
    } catch (error) {
      toast.error(error.response?.data?.detail || 'Failed to add API key');
    }
  };

  const handleDeleteKey = async (keyId) => {
    if (!window.confirm('Are you sure you want to delete this API key?')) return;
    
    try {
      await api.delete(`/admin/api-keys/${keyId}`);
      toast.success('API key deleted');
      fetchData();
    } catch (error) {
      toast.error('Failed to delete API key');
    }
  };

  const handleResetFailures = async (keyId) => {
    try {
      await api.post(`/admin/api-keys/${keyId}/reset-failures`);
      toast.success('Failure count reset');
      fetchData();
    } catch (error) {
      toast.error('Failed to reset failures');
    }
  };

  const handleStatusToggle = async (key) => {
    const newStatus = key.status === 'active' ? 'inactive' : 'active';
    try {
      await api.put(`/admin/api-keys/${key.id}`, { status: newStatus });
      toast.success(`API key ${newStatus === 'active' ? 'activated' : 'deactivated'}`);
      fetchData();
    } catch (error) {
      toast.error('Failed to update status');
    }
  };

  const toggleKeyVisibility = (keyId) => {
    setVisibleKeys(prev => ({ ...prev, [keyId]: !prev[keyId] }));
  };

  const getStatusBadge = (status) => {
    const colors = {
      active: 'bg-green-100 text-green-800',
      inactive: 'bg-gray-100 text-gray-800',
      failed: 'bg-red-100 text-red-800'
    };
    return colors[status] || colors.inactive;
  };

  const brightdataKeys = apiKeys.filter(k => k.key_type === 'brightdata');
  const groqKeys = apiKeys.filter(k => k.key_type === 'groq');

  if (loading) {
    return <div className="flex justify-center py-12">Loading...</div>;
  }

  return (
    <div className="space-y-6">
      {/* Stats Cards */}
      <div className="grid grid-cols-1 md:grid-cols-2 gap-6">
        {/* BrightData Stats */}
        <Card>
          <CardHeader>
            <CardTitle className="flex items-center gap-2">
              <Key className="h-5 w-5 text-blue-600" />
              BrightData API Keys
            </CardTitle>
          </CardHeader>
          <CardContent>
            {stats.brightdata && (
              <div className="space-y-2">
                <div className="flex justify-between">
                  <span className="text-sm text-gray-600">Total Keys:</span>
                  <span className="font-semibold">{stats.brightdata.total_keys}</span>
                </div>
                <div className="flex justify-between">
                  <span className="text-sm text-gray-600">Active:</span>
                  <span className="font-semibold text-green-600">{stats.brightdata.active_keys}</span>
                </div>
                <div className="flex justify-between">
                  <span className="text-sm text-gray-600">Failed:</span>
                  <span className="font-semibold text-red-600">{stats.brightdata.failed_keys}</span>
                </div>
                <div className="flex justify-between">
                  <span className="text-sm text-gray-600">Total Usage:</span>
                  <span className="font-semibold">{stats.brightdata.total_usage}</span>
                </div>
              </div>
            )}
          </CardContent>
        </Card>

        {/* Groq Stats */}
        <Card>
          <CardHeader>
            <CardTitle className="flex items-center gap-2">
              <Key className="h-5 w-5 text-purple-600" />
              Groq API Keys
            </CardTitle>
          </CardHeader>
          <CardContent>
            {stats.groq && (
              <div className="space-y-2">
                <div className="flex justify-between">
                  <span className="text-sm text-gray-600">Total Keys:</span>
                  <span className="font-semibold">{stats.groq.total_keys}</span>
                </div>
                <div className="flex justify-between">
                  <span className="text-sm text-gray-600">Active:</span>
                  <span className="font-semibold text-green-600">{stats.groq.active_keys}</span>
                </div>
                <div className="flex justify-between">
                  <span className="text-sm text-gray-600">Failed:</span>
                  <span className="font-semibold text-red-600">{stats.groq.failed_keys}</span>
                </div>
                <div className="flex justify-between">
                  <span className="text-sm text-gray-600">Total Usage:</span>
                  <span className="font-semibold">{stats.groq.total_usage}</span>
                </div>
              </div>
            )}
          </CardContent>
        </Card>
      </div>

      {/* Add Key Button */}
      <div className="flex justify-end">
        <Button onClick={() => setShowAddModal(true)}>
          <Plus className="h-4 w-4 mr-2" />
          Add API Key
        </Button>
      </div>

      {/* Add Key Modal */}
      {showAddModal && (
        <Card className="border-2 border-blue-500">
          <CardHeader>
            <CardTitle>Add New API Key</CardTitle>
          </CardHeader>
          <CardContent className="space-y-4">
            <div>
              <Label>Key Type</Label>
              <Select 
                value={newKey.key_type} 
                onValueChange={(value) => setNewKey({ ...newKey, key_type: value })}
              >
                <SelectTrigger>
                  <SelectValue />
                </SelectTrigger>
                <SelectContent>
                  <SelectItem value="brightdata">BrightData</SelectItem>
                  <SelectItem value="groq">Groq</SelectItem>
                </SelectContent>
              </Select>
            </div>

            <div>
              <Label>API Key</Label>
              <Input
                type="text"
                placeholder="Enter API key..."
                value={newKey.api_key}
                onChange={(e) => setNewKey({ ...newKey, api_key: e.target.value })}
              />
            </div>

            <div>
              <Label>Label (Optional)</Label>
              <Input
                type="text"
                placeholder="e.g., Production Key 1"
                value={newKey.label}
                onChange={(e) => setNewKey({ ...newKey, label: e.target.value })}
              />
            </div>

            <div className="flex gap-2">
              <Button onClick={handleAddKey} className="flex-1">Add Key</Button>
              <Button onClick={() => setShowAddModal(false)} variant="outline" className="flex-1">
                Cancel
              </Button>
            </div>
          </CardContent>
        </Card>
      )}

      {/* BrightData Keys */}
      <Card>
        <CardHeader>
          <CardTitle>BrightData API Keys</CardTitle>
        </CardHeader>
        <CardContent>
          {brightdataKeys.length === 0 ? (
            <p className="text-gray-500 text-center py-8">No BrightData keys configured</p>
          ) : (
            <div className="space-y-3">
              {brightdataKeys.map((key) => (
                <div key={key.id} className="p-4 border rounded-lg space-y-2">
                  <div className="flex items-center justify-between">
                    <div className="flex items-center gap-3">
                      <Key className="h-5 w-5 text-blue-600" />
                      <div>
                        <p className="font-medium">{key.label || 'Unnamed Key'}</p>
                        <div className="flex items-center gap-2 mt-1">
                          <code className="text-xs bg-gray-100 px-2 py-1 rounded">
                            {visibleKeys[key.id] ? key.api_key : key.api_key}
                          </code>
                          <button onClick={() => toggleKeyVisibility(key.id)} className="text-gray-500 hover:text-gray-700">
                            {visibleKeys[key.id] ? <EyeOff className="h-4 w-4" /> : <Eye className="h-4 w-4" />}
                          </button>
                        </div>
                      </div>
                    </div>
                    <Badge className={getStatusBadge(key.status)}>
                      {key.status}
                    </Badge>
                  </div>

                  <div className="grid grid-cols-3 gap-4 text-sm mt-3">
                    <div>
                      <span className="text-gray-600">Usage:</span>
                      <span className="ml-2 font-semibold">{key.usage_count}</span>
                    </div>
                    <div>
                      <span className="text-gray-600">Failures:</span>
                      <span className="ml-2 font-semibold text-red-600">{key.failure_count}</span>
                    </div>
                    <div>
                      <span className="text-gray-600">Last Used:</span>
                      <span className="ml-2 text-xs">
                        {key.last_used ? new Date(key.last_used).toLocaleString() : 'Never'}
                      </span>
                    </div>
                  </div>

                  <div className="flex gap-2 mt-3 pt-3 border-t">
                    <Button size="sm" variant="outline" onClick={() => handleStatusToggle(key)}>
                      {key.status === 'active' ? 'Deactivate' : 'Activate'}
                    </Button>
                    {key.failure_count > 0 && (
                      <Button size="sm" variant="outline" onClick={() => handleResetFailures(key.id)}>
                        <RefreshCw className="h-3 w-3 mr-1" />
                        Reset Failures
                      </Button>
                    )}
                    <Button size="sm" variant="destructive" onClick={() => handleDeleteKey(key.id)}>
                      <Trash2 className="h-3 w-3 mr-1" />
                      Delete
                    </Button>
                  </div>
                </div>
              ))}
            </div>
          )}
        </CardContent>
      </Card>

      {/* Groq Keys */}
      <Card>
        <CardHeader>
          <CardTitle>Groq API Keys</CardTitle>
        </CardHeader>
        <CardContent>
          {groqKeys.length === 0 ? (
            <p className="text-gray-500 text-center py-8">No Groq keys configured</p>
          ) : (
            <div className="space-y-3">
              {groqKeys.map((key) => (
                <div key={key.id} className="p-4 border rounded-lg space-y-2">
                  <div className="flex items-center justify-between">
                    <div className="flex items-center gap-3">
                      <Key className="h-5 w-5 text-purple-600" />
                      <div>
                        <p className="font-medium">{key.label || 'Unnamed Key'}</p>
                        <div className="flex items-center gap-2 mt-1">
                          <code className="text-xs bg-gray-100 px-2 py-1 rounded">
                            {visibleKeys[key.id] ? key.api_key : key.api_key}
                          </code>
                          <button onClick={() => toggleKeyVisibility(key.id)} className="text-gray-500 hover:text-gray-700">
                            {visibleKeys[key.id] ? <EyeOff className="h-4 w-4" /> : <Eye className="h-4 w-4" />}
                          </button>
                        </div>
                      </div>
                    </div>
                    <Badge className={getStatusBadge(key.status)}>
                      {key.status}
                    </Badge>
                  </div>

                  <div className="grid grid-cols-3 gap-4 text-sm mt-3">
                    <div>
                      <span className="text-gray-600">Usage:</span>
                      <span className="ml-2 font-semibold">{key.usage_count}</span>
                    </div>
                    <div>
                      <span className="text-gray-600">Failures:</span>
                      <span className="ml-2 font-semibold text-red-600">{key.failure_count}</span>
                    </div>
                    <div>
                      <span className="text-gray-600">Last Used:</span>
                      <span className="ml-2 text-xs">
                        {key.last_used ? new Date(key.last_used).toLocaleString() : 'Never'}
                      </span>
                    </div>
                  </div>

                  <div className="flex gap-2 mt-3 pt-3 border-t">
                    <Button size="sm" variant="outline" onClick={() => handleStatusToggle(key)}>
                      {key.status === 'active' ? 'Deactivate' : 'Activate'}
                    </Button>
                    {key.failure_count > 0 && (
                      <Button size="sm" variant="outline" onClick={() => handleResetFailures(key.id)}>
                        <RefreshCw className="h-3 w-3 mr-1" />
                        Reset Failures
                      </Button>
                    )}
                    <Button size="sm" variant="destructive" onClick={() => handleDeleteKey(key.id)}>
                      <Trash2 className="h-3 w-3 mr-1" />
                      Delete
                    </Button>
                  </div>
                </div>
              ))}
            </div>
          )}
        </CardContent>
      </Card>
    </div>
  );
};

export default AdminAPIKeysManager;
