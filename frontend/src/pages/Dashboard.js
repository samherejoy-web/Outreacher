import React, { useState, useEffect } from 'react';
import { Link, useNavigate } from 'react-router-dom';
import { useAuth } from '../context/AuthContext';
import api from '../utils/api';
import { Button } from '../components/ui/button';
import { Card, CardContent, CardDescription, CardHeader, CardTitle } from '../components/ui/card';
import { Badge } from '../components/ui/badge';
import { Progress } from '../components/ui/progress';
import { toast } from 'sonner';
import { Plus, Mail, Clock, CheckCircle, XCircle, TrendingUp, RefreshCw } from 'lucide-react';

const Dashboard = () => {
  const { user, refreshUser } = useAuth();
  const [campaigns, setCampaigns] = useState([]);
  const [loading, setLoading] = useState(true);
  const navigate = useNavigate();

  useEffect(() => {
    fetchCampaigns();
    refreshUser();
  }, []);

  const fetchCampaigns = async () => {
    try {
      const response = await api.get('/campaigns');
      setCampaigns(response.data);
    } catch (error) {
      toast.error('Failed to load campaigns');
    } finally {
      setLoading(false);
    }
  };

  const getStatusBadge = (status) => {
    const styles = {
      draft: 'bg-gray-100 text-gray-700',
      processing: 'bg-blue-100 text-blue-700',
      completed: 'bg-green-100 text-green-700',
      failed: 'bg-red-100 text-red-700',
    };

    return (
      <Badge className={styles[status] || styles.draft} data-testid={`status-badge-${status}`}>
        {status.charAt(0).toUpperCase() + status.slice(1)}
      </Badge>
    );
  };

  const getStatusIcon = (status) => {
    switch (status) {
      case 'completed':
        return <CheckCircle className="h-5 w-5 text-green-600" />;
      case 'failed':
        return <XCircle className="h-5 w-5 text-red-600" />;
      case 'processing':
        return <Clock className="h-5 w-5 text-blue-600 animate-spin" />;
      default:
        return <Clock className="h-5 w-5 text-gray-400" />;
    }
  };

  return (
    <div className="app-gradient min-h-screen" data-testid="dashboard-page">
      <div className="container mx-auto px-4 py-8">
        {/* Header */}
        <div className="flex flex-col md:flex-row justify-between items-start md:items-center mb-8 gap-4">
          <div>
            <h1 className="text-4xl font-bold mb-2">Dashboard</h1>
            <p className="text-gray-600">Manage your email campaigns and track progress</p>
          </div>
          <Link to="/campaigns/new" data-testid="new-campaign-btn">
            <Button className="btn-primary">
              <Plus className="h-4 w-4 mr-2" />
              New Campaign
            </Button>
          </Link>
        </div>

        {/* Stats Cards */}
        <div className="grid grid-cols-1 md:grid-cols-3 gap-6 mb-8">
          <Card className="glass-card border-none" data-testid="total-campaigns-card">
            <CardHeader className="flex flex-row items-center justify-between pb-2">
              <CardTitle className="text-sm font-medium text-gray-600">Total Campaigns</CardTitle>
              <Mail className="h-4 w-4 text-gray-400" />
            </CardHeader>
            <CardContent>
              <div className="text-3xl font-bold">{campaigns.length}</div>
            </CardContent>
          </Card>

          <Card className="glass-card border-none" data-testid="credits-card">
            <CardHeader className="flex flex-row items-center justify-between pb-2">
              <CardTitle className="text-sm font-medium text-gray-600">Available Credits</CardTitle>
              <TrendingUp className="h-4 w-4 text-gray-400" />
            </CardHeader>
            <CardContent>
              <div className="text-3xl font-bold text-green-600">{user?.credits || 0}</div>
              <Link to="/pricing" className="text-sm text-blue-600 hover:underline">
                Buy more
              </Link>
            </CardContent>
          </Card>

          <Card className="glass-card border-none" data-testid="emails-generated-card">
            <CardHeader className="flex flex-row items-center justify-between pb-2">
              <CardTitle className="text-sm font-medium text-gray-600">Emails Generated</CardTitle>
              <CheckCircle className="h-4 w-4 text-gray-400" />
            </CardHeader>
            <CardContent>
              <div className="text-3xl font-bold">
                {campaigns.reduce((acc, c) => acc + c.processed_recipients, 0)}
              </div>
            </CardContent>
          </Card>
        </div>

        {/* Campaigns List */}
        <Card className="glass-card border-none">
          <CardHeader>
            <div className="flex justify-between items-center">
              <div>
                <CardTitle>Recent Campaigns</CardTitle>
                <CardDescription>View and manage your email campaigns</CardDescription>
              </div>
              <Button variant="ghost" size="icon" onClick={fetchCampaigns} data-testid="refresh-btn">
                <RefreshCw className="h-4 w-4" />
              </Button>
            </div>
          </CardHeader>
          <CardContent>
            {loading ? (
              <div className="text-center py-12" data-testid="loading-state">
                <div className="loading-dots flex justify-center space-x-2">
                  <span className="h-3 w-3 bg-green-600 rounded-full"></span>
                  <span className="h-3 w-3 bg-green-600 rounded-full"></span>
                  <span className="h-3 w-3 bg-green-600 rounded-full"></span>
                </div>
                <p className="text-gray-500 mt-4">Loading campaigns...</p>
              </div>
            ) : campaigns.length === 0 ? (
              <div className="text-center py-12" data-testid="empty-state">
                <Mail className="h-16 w-16 text-gray-300 mx-auto mb-4" />
                <h3 className="text-lg font-semibold mb-2">No campaigns yet</h3>
                <p className="text-gray-500 mb-6">Create your first campaign to get started</p>
                <Link to="/campaigns/new" data-testid="empty-create-campaign-btn">
                  <Button className="btn-primary">
                    <Plus className="h-4 w-4 mr-2" />
                    Create Campaign
                  </Button>
                </Link>
              </div>
            ) : (
              <div className="space-y-4" data-testid="campaigns-list">
                {campaigns.map((campaign) => (
                  <div
                    key={campaign.id}
                    className="border rounded-lg p-6 hover:border-green-300 transition-all cursor-pointer"
                    onClick={() => navigate(`/campaigns/${campaign.id}`)}
                    data-testid={`campaign-${campaign.id}`}
                  >
                    <div className="flex items-start justify-between mb-4">
                      <div className="flex items-start gap-3">
                        {getStatusIcon(campaign.status)}
                        <div>
                          <h3 className="font-semibold text-lg">{campaign.name}</h3>
                          <p className="text-sm text-gray-500">
                            Created {new Date(campaign.created_at).toLocaleDateString()}
                          </p>
                        </div>
                      </div>
                      {getStatusBadge(campaign.status)}
                    </div>

                    <div className="grid grid-cols-2 md:grid-cols-4 gap-4 mb-4">
                      <div>
                        <p className="text-sm text-gray-500">Total Recipients</p>
                        <p className="font-semibold">{campaign.total_recipients}</p>
                      </div>
                      <div>
                        <p className="text-sm text-gray-500">Processed</p>
                        <p className="font-semibold">{campaign.processed_recipients}</p>
                      </div>
                      <div>
                        <p className="text-sm text-gray-500">Credits Used</p>
                        <p className="font-semibold">{campaign.credits_used}</p>
                      </div>
                      <div>
                        <p className="text-sm text-gray-500">Tone</p>
                        <p className="font-semibold capitalize">{campaign.tone}</p>
                      </div>
                    </div>

                    {campaign.status === 'processing' && (
                      <div>
                        <div className="flex justify-between text-sm mb-2">
                          <span className="text-gray-600">Progress</span>
                          <span className="font-semibold">
                            {Math.round((campaign.processed_recipients / campaign.total_recipients) * 100)}%
                          </span>
                        </div>
                        <Progress
                          value={(campaign.processed_recipients / campaign.total_recipients) * 100}
                          className="h-2"
                        />
                      </div>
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

export default Dashboard;
