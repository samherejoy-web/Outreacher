import React, { useState, useEffect } from 'react';
import api from '../utils/api';
import { Card, CardContent, CardDescription, CardHeader, CardTitle } from '../components/ui/card';
import { Button } from '../components/ui/button';
import { Input } from '../components/ui/input';
import { Label } from '../components/ui/label';
import { Tabs, TabsContent, TabsList, TabsTrigger } from '../components/ui/tabs';
import { Badge } from '../components/ui/badge';
import { toast } from 'sonner';
import AdminAPIKeysManager from '../components/AdminAPIKeysManager';
import { 
  Users, 
  Mail, 
  TrendingUp, 
  DollarSign, 
  Activity, 
  CreditCard,
  Settings,
  Plus,
  Minus,
  Ban,
  CheckCircle,
  Search,
  Key
} from 'lucide-react';

const EnhancedAdminPanel = () => {
  const [stats, setStats] = useState(null);
  const [users, setUsers] = useState([]);
  const [transactions, setTransactions] = useState([]);
  const [seoSettings, setSeoSettings] = useState(null);
  const [loading, setLoading] = useState(true);
  const [searchQuery, setSearchQuery] = useState('');
  const [selectedUser, setSelectedUser] = useState(null);

  useEffect(() => {
    fetchAdminData();
  }, []);

  const fetchAdminData = async () => {
    try {
      const [statsRes, usersRes, transactionsRes, seoRes] = await Promise.all([
        api.get('/admin/stats'),
        api.get('/admin/users'),
        api.get('/admin/transactions'),
        api.get('/admin/seo'),
      ]);
      
      setStats(statsRes.data);
      setUsers(usersRes.data);
      setTransactions(transactionsRes.data);
      setSeoSettings(seoRes.data);
    } catch (error) {
      toast.error('Failed to load admin data');
    } finally {
      setLoading(false);
    }
  };

  const handleAddCredits = async (userId, credits) => {
    try {
      await api.post(`/admin/users/${userId}/add-credits?credits=${credits}`);
      toast.success(`Added ${credits} credits`);
      fetchAdminData();
    } catch (error) {
      toast.error(error.response?.data?.detail || 'Failed to add credits');
    }
  };

  const handleDeductCredits = async (userId, credits) => {
    try {
      await api.post(`/admin/users/${userId}/deduct-credits?credits=${credits}`);
      toast.success(`Deducted ${credits} credits`);
      fetchAdminData();
    } catch (error) {
      toast.error(error.response?.data?.detail || 'Failed to deduct credits');
    }
  };

  const handleToggleUserStatus = async (userId, currentStatus) => {
    try {
      await api.put(`/admin/users/${userId}/status?is_active=${!currentStatus}`);
      toast.success(`User ${!currentStatus ? 'enabled' : 'disabled'}`);
      fetchAdminData();
    } catch (error) {
      toast.error(error.response?.data?.detail || 'Failed to update user status');
    }
  };

  const handleUpdateSEO = async () => {
    try {
      await api.put('/admin/seo', seoSettings);
      toast.success('SEO settings updated');
    } catch (error) {
      toast.error('Failed to update SEO settings');
    }
  };

  const filteredUsers = users.filter(user => 
    user.email.toLowerCase().includes(searchQuery.toLowerCase())
  );

  if (loading) {
    return (
      <div className="app-gradient min-h-screen flex items-center justify-center">
        <div className="loading-dots flex space-x-2">
          <span className="h-3 w-3 bg-green-600 rounded-full animate-bounce"></span>
          <span className="h-3 w-3 bg-green-600 rounded-full animate-bounce delay-100"></span>
          <span className="h-3 w-3 bg-green-600 rounded-full animate-bounce delay-200"></span>
        </div>
      </div>
    );
  }

  return (
    <div className="app-gradient min-h-screen" data-testid="admin-panel-page">
      <div className="container mx-auto px-4 py-8">
        <div className="mb-8">
          <h1 className="text-4xl font-bold mb-2 bg-gradient-to-r from-green-600 to-blue-600 bg-clip-text text-transparent">
            Super Admin Dashboard
          </h1>
          <p className="text-gray-600">Platform management and analytics</p>
        </div>

        {/* Stats Cards */}
        <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-3 xl:grid-cols-6 gap-4 mb-8">
          <Card className="glass-card border-none hover:shadow-lg transition-all">
            <CardHeader className="flex flex-row items-center justify-between pb-2">
              <CardTitle className="text-sm font-medium text-gray-600">Total Users</CardTitle>
              <Users className="h-4 w-4 text-blue-500" />
            </CardHeader>
            <CardContent>
              <div className="text-3xl font-bold text-blue-600">{stats?.total_users || 0}</div>
            </CardContent>
          </Card>

          <Card className="glass-card border-none hover:shadow-lg transition-all">
            <CardHeader className="flex flex-row items-center justify-between pb-2">
              <CardTitle className="text-sm font-medium text-gray-600">Campaigns</CardTitle>
              <TrendingUp className="h-4 w-4 text-purple-500" />
            </CardHeader>
            <CardContent>
              <div className="text-3xl font-bold text-purple-600">{stats?.total_campaigns || 0}</div>
            </CardContent>
          </Card>

          <Card className="glass-card border-none hover:shadow-lg transition-all">
            <CardHeader className="flex flex-row items-center justify-between pb-2">
              <CardTitle className="text-sm font-medium text-gray-600">Active</CardTitle>
              <Activity className="h-4 w-4 text-orange-500" />
            </CardHeader>
            <CardContent>
              <div className="text-3xl font-bold text-orange-600">{stats?.active_campaigns || 0}</div>
            </CardContent>
          </Card>

          <Card className="glass-card border-none hover:shadow-lg transition-all">
            <CardHeader className="flex flex-row items-center justify-between pb-2">
              <CardTitle className="text-sm font-medium text-gray-600">Emails</CardTitle>
              <Mail className="h-4 w-4 text-pink-500" />
            </CardHeader>
            <CardContent>
              <div className="text-3xl font-bold text-pink-600">{stats?.total_emails_generated || 0}</div>
            </CardContent>
          </Card>

          <Card className="glass-card border-none hover:shadow-lg transition-all">
            <CardHeader className="flex flex-row items-center justify-between pb-2">
              <CardTitle className="text-sm font-medium text-gray-600">Revenue</CardTitle>
              <DollarSign className="h-4 w-4 text-green-500" />
            </CardHeader>
            <CardContent>
              <div className="text-3xl font-bold text-green-600">
                ${stats?.total_revenue?.toFixed(2) || '0.00'}
              </div>
            </CardContent>
          </Card>

          <Card className="glass-card border-none hover:shadow-lg transition-all">
            <CardHeader className="flex flex-row items-center justify-between pb-2">
              <CardTitle className="text-sm font-medium text-gray-600">Credits</CardTitle>
              <CreditCard className="h-4 w-4 text-indigo-500" />
            </CardHeader>
            <CardContent>
              <div className="text-3xl font-bold text-indigo-600">{stats?.total_credits_distributed || 0}</div>
            </CardContent>
          </Card>
        </div>

        {/* Tabs */}
        <Tabs defaultValue="users" className="space-y-6">
          <TabsList className="glass-card">
            <TabsTrigger value="users" className="data-[state=active]:bg-white">
              <Users className="h-4 w-4 mr-2" />
              Users
            </TabsTrigger>
            <TabsTrigger value="transactions" className="data-[state=active]:bg-white">
              <DollarSign className="h-4 w-4 mr-2" />
              Transactions
            </TabsTrigger>
            <TabsTrigger value="apikeys" className="data-[state=active]:bg-white">
              <Key className="h-4 w-4 mr-2" />
              API Keys
            </TabsTrigger>
            <TabsTrigger value="seo" className="data-[state=active]:bg-white">
              <Settings className="h-4 w-4 mr-2" />
              SEO
            </TabsTrigger>
          </TabsList>

          {/* Users Tab */}
          <TabsContent value="users">
            <Card className="glass-card border-none">
              <CardHeader>
                <div className="flex flex-col md:flex-row justify-between items-start md:items-center gap-4">
                  <div>
                    <CardTitle>User Management</CardTitle>
                    <CardDescription>{users.length} registered users</CardDescription>
                  </div>
                  <div className="relative w-full md:w-64">
                    <Search className="absolute left-3 top-1/2 transform -translate-y-1/2 h-4 w-4 text-gray-400" />
                    <Input
                      placeholder="Search users..."
                      value={searchQuery}
                      onChange={(e) => setSearchQuery(e.target.value)}
                      className="pl-10"
                    />
                  </div>
                </div>
              </CardHeader>
              <CardContent>
                <div className="overflow-x-auto">
                  <table className="w-full">
                    <thead>
                      <tr className="border-b">
                        <th className="text-left p-4 font-semibold">Email</th>
                        <th className="text-left p-4 font-semibold">Role</th>
                        <th className="text-left p-4 font-semibold">Credits</th>
                        <th className="text-left p-4 font-semibold">Plan</th>
                        <th className="text-left p-4 font-semibold">Status</th>
                        <th className="text-left p-4 font-semibold">Actions</th>
                      </tr>
                    </thead>
                    <tbody>
                      {filteredUsers.map((user) => (
                        <tr key={user.id} className="border-b hover:bg-gray-50 transition-colors">
                          <td className="p-4 font-medium">{user.email}</td>
                          <td className="p-4">
                            <Badge className={user.role === 'admin' ? 'bg-purple-100 text-purple-700' : 'bg-gray-100 text-gray-700'}>
                              {user.role}
                            </Badge>
                          </td>
                          <td className="p-4">
                            <span className="font-bold text-green-600">{user.credits}</span>
                          </td>
                          <td className="p-4 capitalize">{user.current_plan}</td>
                          <td className="p-4">
                            <Badge className={user.is_active ? 'bg-green-100 text-green-700' : 'bg-red-100 text-red-700'}>
                              {user.is_active ? 'Active' : 'Disabled'}
                            </Badge>
                          </td>
                          <td className="p-4">
                            <div className="flex gap-2">
                              <Button
                                size="sm"
                                variant="outline"
                                onClick={() => handleAddCredits(user.id, 10)}
                                className="hover:bg-green-50"
                              >
                                <Plus className="h-3 w-3" />
                              </Button>
                              <Button
                                size="sm"
                                variant="outline"
                                onClick={() => handleDeductCredits(user.id, 10)}
                                className="hover:bg-red-50"
                              >
                                <Minus className="h-3 w-3" />
                              </Button>
                              <Button
                                size="sm"
                                variant="outline"
                                onClick={() => handleToggleUserStatus(user.id, user.is_active)}
                                className={user.is_active ? 'hover:bg-red-50' : 'hover:bg-green-50'}
                              >
                                {user.is_active ? <Ban className="h-3 w-3" /> : <CheckCircle className="h-3 w-3" />}
                              </Button>
                            </div>
                          </td>
                        </tr>
                      ))}
                    </tbody>
                  </table>
                </div>
              </CardContent>
            </Card>
          </TabsContent>

          {/* Transactions Tab */}
          <TabsContent value="transactions">
            <Card className="glass-card border-none">
              <CardHeader>
                <CardTitle>Transaction History</CardTitle>
                <CardDescription>{transactions.length} total transactions</CardDescription>
              </CardHeader>
              <CardContent>
                <div className="overflow-x-auto">
                  <table className="w-full">
                    <thead>
                      <tr className="border-b">
                        <th className="text-left p-4 font-semibold">User ID</th>
                        <th className="text-left p-4 font-semibold">Amount</th>
                        <th className="text-left p-4 font-semibold">Credits</th>
                        <th className="text-left p-4 font-semibold">Method</th>
                        <th className="text-left p-4 font-semibold">Status</th>
                        <th className="text-left p-4 font-semibold">Date</th>
                      </tr>
                    </thead>
                    <tbody>
                      {transactions.map((transaction) => (
                        <tr key={transaction.id} className="border-b hover:bg-gray-50 transition-colors">
                          <td className="p-4 font-mono text-xs">{transaction.user_id.slice(0, 8)}...</td>
                          <td className="p-4 font-bold text-green-600">${transaction.amount.toFixed(2)}</td>
                          <td className="p-4 font-semibold">{transaction.credits}</td>
                          <td className="p-4 capitalize">{transaction.payment_method}</td>
                          <td className="p-4">
                            <Badge className={
                              transaction.status === 'completed' 
                                ? 'bg-green-100 text-green-700' 
                                : transaction.status === 'pending'
                                ? 'bg-yellow-100 text-yellow-700'
                                : 'bg-red-100 text-red-700'
                            }>
                              {transaction.status}
                            </Badge>
                          </td>
                          <td className="p-4 text-sm text-gray-600">
                            {new Date(transaction.created_at).toLocaleDateString()}
                          </td>
                        </tr>
                      ))}
                    </tbody>
                  </table>
                </div>
              </CardContent>
            </Card>
          </TabsContent>

          {/* API Keys Tab */}
          <TabsContent value="apikeys">
            <AdminAPIKeysManager />
          </TabsContent>

          {/* SEO Tab */}
          <TabsContent value="seo">
            <Card className="glass-card border-none">
              <CardHeader>
                <CardTitle>SEO Settings</CardTitle>
                <CardDescription>Manage website SEO metadata</CardDescription>
              </CardHeader>
              <CardContent className="space-y-4">
                {seoSettings && (
                  <>
                    <div className="space-y-2">
                      <Label htmlFor="meta-title">Meta Title</Label>
                      <Input
                        id="meta-title"
                        value={seoSettings.meta_title}
                        onChange={(e) => setSeoSettings({...seoSettings, meta_title: e.target.value})}
                      />
                    </div>
                    <div className="space-y-2">
                      <Label htmlFor="meta-description">Meta Description</Label>
                      <Input
                        id="meta-description"
                        value={seoSettings.meta_description}
                        onChange={(e) => setSeoSettings({...seoSettings, meta_description: e.target.value})}
                      />
                    </div>
                    <div className="space-y-2">
                      <Label htmlFor="meta-keywords">Keywords (comma-separated)</Label>
                      <Input
                        id="meta-keywords"
                        value={seoSettings.meta_keywords.join(', ')}
                        onChange={(e) => setSeoSettings({
                          ...seoSettings, 
                          meta_keywords: e.target.value.split(',').map(k => k.trim())
                        })}
                      />
                    </div>
                    <div className="space-y-2">
                      <Label htmlFor="og-image">OG Image URL</Label>
                      <Input
                        id="og-image"
                        value={seoSettings.og_image || ''}
                        onChange={(e) => setSeoSettings({...seoSettings, og_image: e.target.value})}
                        placeholder="https://example.com/image.jpg"
                      />
                    </div>
                    <Button onClick={handleUpdateSEO} className="btn-primary">
                      Update SEO Settings
                    </Button>
                  </>
                )}
              </CardContent>
            </Card>
          </TabsContent>
        </Tabs>
      </div>
    </div>
  );
};

export default EnhancedAdminPanel;
