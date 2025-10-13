import React, { useState, useEffect } from 'react';
import { useParams, useNavigate } from 'react-router-dom';
import api from '../utils/api';
import { Button } from '../components/ui/button';
import { Card, CardContent, CardDescription, CardHeader, CardTitle } from '../components/ui/card';
import { Badge } from '../components/ui/badge';
import { Progress } from '../components/ui/progress';
import { Tabs, TabsContent, TabsList, TabsTrigger } from '../components/ui/tabs';
import { toast } from 'sonner';
import { ArrowLeft, RefreshCw, Download, Clock, CheckCircle, Mail, Settings } from 'lucide-react';
import GmailAccountManager from '../components/GmailAccountManager';
import GmailDraftCreator from '../components/GmailDraftCreator';

const CampaignDetail = () => {
  const { id } = useParams();
  const navigate = useNavigate();
  const [campaign, setCampaign] = useState(null);
  const [recipients, setRecipients] = useState([]);
  const [progress, setProgress] = useState(null);
  const [loading, setLoading] = useState(true);
  const [refreshInterval, setRefreshInterval] = useState(null);
  const [showGmailManager, setShowGmailManager] = useState(false);
  const [showDraftCreator, setShowDraftCreator] = useState(false);

  useEffect(() => {
    fetchCampaignData();
    
    // Auto-refresh for processing campaigns
    const interval = setInterval(() => {
      if (campaign?.status === 'processing') {
        fetchProgress();
      }
    }, 5000);
    
    setRefreshInterval(interval);
    
    return () => {
      if (interval) clearInterval(interval);
    };
  }, [id]);

  const fetchCampaignData = async () => {
    try {
      const [campaignRes, recipientsRes] = await Promise.all([
        api.get(`/campaigns/${id}`),
        api.get(`/campaigns/${id}/recipients`),
      ]);
      
      setCampaign(campaignRes.data);
      setRecipients(recipientsRes.data);
      
      if (campaignRes.data.status === 'processing') {
        fetchProgress();
      }
    } catch (error) {
      toast.error('Failed to load campaign');
      navigate('/dashboard');
    } finally {
      setLoading(false);
    }
  };

  const fetchProgress = async () => {
    try {
      const response = await api.get(`/campaigns/${id}/progress`);
      setProgress(response.data);
      
      // If completed, refresh full data
      if (response.data.status === 'completed') {
        fetchCampaignData();
        if (refreshInterval) clearInterval(refreshInterval);
      }
    } catch (error) {
      console.error('Failed to fetch progress');
    }
  };

  const downloadResults = () => {
    const completedRecipients = recipients.filter(r => r.email_draft);
    
    if (completedRecipients.length === 0) {
      toast.error('No emails generated yet');
      return;
    }

    const csv = [
      ['First Name', 'Last Name', 'Company', 'Email Draft'].join(','),
      ...completedRecipients.map(r => [
        r.first_name,
        r.last_name,
        r.company_domain,
        `"${(r.email_draft || '').replace(/"/g, '""')}"`
      ].join(','))
    ].join('\n');

    const blob = new Blob([csv], { type: 'text/csv' });
    const url = URL.createObjectURL(blob);
    const a = document.createElement('a');
    a.href = url;
    a.download = `${campaign.name}_results.csv`;
    a.click();
    toast.success('Results downloaded');
  };

  if (loading) {
    return (
      <div className="app-gradient min-h-screen flex items-center justify-center">
        <div className="loading-dots flex space-x-2">
          <span className="h-3 w-3 bg-green-600 rounded-full"></span>
          <span className="h-3 w-3 bg-green-600 rounded-full"></span>
          <span className="h-3 w-3 bg-green-600 rounded-full"></span>
        </div>
      </div>
    );
  }

  return (
    <div className="app-gradient min-h-screen" data-testid="campaign-detail-page">
      <div className="container mx-auto px-4 py-8">
        {/* Header */}
        <div className="flex items-center mb-6">
          <Button variant="ghost" onClick={() => navigate('/dashboard')} className="mr-4" data-testid="back-btn">
            <ArrowLeft className="h-4 w-4 mr-2" />
            Back
          </Button>
        </div>

        <div className="flex flex-col md:flex-row justify-between items-start md:items-center mb-8 gap-4">
          <div>
            <h1 className="text-4xl font-bold mb-2">{campaign.name}</h1>
            <p className="text-gray-600">Campaign created on {new Date(campaign.created_at).toLocaleDateString()}</p>
          </div>
          <div className="flex gap-2 flex-wrap">
            <Button variant="outline" onClick={fetchCampaignData} data-testid="refresh-btn">
              <RefreshCw className="h-4 w-4 mr-2" />
              Refresh
            </Button>
            {campaign.status === 'completed' && (
              <>
                <Button className="btn-primary" onClick={downloadResults} data-testid="download-btn">
                  <Download className="h-4 w-4 mr-2" />
                  Download Results
                </Button>
                <Button
                  className="bg-green-600 hover:bg-green-700"
                  onClick={() => setShowDraftCreator(true)}
                  disabled={recipients.filter(r => r.email && r.email_subject).length === 0}
                >
                  <Mail className="h-4 w-4 mr-2" />
                  Create Gmail Drafts
                </Button>
                <Button
                  variant="outline"
                  onClick={() => setShowGmailManager(true)}
                >
                  <Settings className="h-4 w-4 mr-2" />
                  Gmail Accounts
                </Button>
              </>
            )}
          </div>
        </div>

        {/* Progress Card */}
        {campaign.status === 'processing' && progress && (
          <Card className="glass-card border-none mb-6 bg-blue-50" data-testid="progress-card">
            <CardHeader>
              <CardTitle className="flex items-center">
                <Clock className="h-5 w-5 mr-2 text-blue-600 animate-spin" />
                Processing Campaign
              </CardTitle>
              <CardDescription>Your emails are being generated</CardDescription>
            </CardHeader>
            <CardContent className="space-y-4">
              <div>
                <div className="flex justify-between text-sm mb-2">
                  <span>Progress</span>
                  <span className="font-semibold">{progress.progress}%</span>
                </div>
                <Progress value={progress.progress} className="h-3" />
              </div>
              <div className="grid grid-cols-2 gap-4 text-sm">
                <div>
                  <p className="text-gray-600">Processed</p>
                  <p className="font-semibold text-lg">{progress.processed_recipients} / {progress.total_recipients}</p>
                </div>
                {progress.estimated_completion && (
                  <div>
                    <p className="text-gray-600">Est. Completion</p>
                    <p className="font-semibold">{new Date(progress.estimated_completion).toLocaleTimeString()}</p>
                  </div>
                )}
              </div>
            </CardContent>
          </Card>
        )}

        {/* Campaign Info */}
        <div className="grid grid-cols-1 md:grid-cols-4 gap-6 mb-8">
          <Card className="glass-card border-none" data-testid="status-card">
            <CardHeader className="pb-2">
              <CardTitle className="text-sm font-medium text-gray-600">Status</CardTitle>
            </CardHeader>
            <CardContent>
              <Badge className={campaign.status === 'completed' ? 'bg-green-100 text-green-700' : 'bg-blue-100 text-blue-700'}>
                {campaign.status}
              </Badge>
            </CardContent>
          </Card>

          <Card className="glass-card border-none">
            <CardHeader className="pb-2">
              <CardTitle className="text-sm font-medium text-gray-600">Recipients</CardTitle>
            </CardHeader>
            <CardContent>
              <div className="text-2xl font-bold">{campaign.total_recipients}</div>
            </CardContent>
          </Card>

          <Card className="glass-card border-none">
            <CardHeader className="pb-2">
              <CardTitle className="text-sm font-medium text-gray-600">Processed</CardTitle>
            </CardHeader>
            <CardContent>
              <div className="text-2xl font-bold">{campaign.processed_recipients}</div>
            </CardContent>
          </Card>

          <Card className="glass-card border-none">
            <CardHeader className="pb-2">
              <CardTitle className="text-sm font-medium text-gray-600">Credits Used</CardTitle>
            </CardHeader>
            <CardContent>
              <div className="text-2xl font-bold text-green-600">{campaign.credits_used}</div>
            </CardContent>
          </Card>
        </div>

        {/* Tabs */}
        <Tabs defaultValue="recipients" className="space-y-6">
          <TabsList>
            <TabsTrigger value="recipients" data-testid="recipients-tab">Recipients</TabsTrigger>
            <TabsTrigger value="settings" data-testid="settings-tab">Settings</TabsTrigger>
          </TabsList>

          <TabsContent value="recipients">
            <Card className="glass-card border-none">
              <CardHeader>
                <CardTitle>Recipients & Generated Emails</CardTitle>
                <CardDescription>{recipients.length} total recipients</CardDescription>
              </CardHeader>
              <CardContent>
                <div className="space-y-4" data-testid="recipients-list">
                  {recipients.map((recipient, index) => (
                    <div key={recipient.id} className="border rounded-lg p-4" data-testid={`recipient-item-${index}`}>
                      <div className="flex justify-between items-start mb-3">
                        <div>
                          <h4 className="font-semibold">
                            {recipient.first_name} {recipient.last_name}
                          </h4>
                          {recipient.email && (
                            <p className="text-sm text-blue-600 mb-1">
                              📧 {recipient.email}
                            </p>
                          )}
                          <p className="text-sm text-gray-600">
                            {recipient.job_title && `${recipient.job_title} • `}
                            {recipient.company_domain}
                          </p>
                        </div>
                        <Badge className={recipient.status === 'completed' ? 'bg-green-100 text-green-700' : 'bg-gray-100 text-gray-700'}>
                          {recipient.status === 'completed' ? (
                            <><CheckCircle className="h-3 w-3 mr-1" /> Completed</>
                          ) : (
                            <><Clock className="h-3 w-3 mr-1" /> {recipient.status}</>
                          )}
                        </Badge>
                      </div>

                      {recipient.email_subject && (
                        <div className="mt-3 p-4 bg-gray-50 rounded-lg">
                          <p className="text-sm font-medium mb-1">Subject:</p>
                          <p className="text-sm font-semibold text-gray-800 mb-3">{recipient.email_subject}</p>
                          
                          <p className="text-sm font-medium mb-1">Email Body:</p>
                          <pre className="text-sm whitespace-pre-wrap text-gray-700">{recipient.email_body || recipient.email_draft}</pre>
                          
                          {recipient.gmail_draft_id && (
                            <div className="mt-3 flex items-center text-xs text-green-600">
                              <CheckCircle className="h-3 w-3 mr-1" />
                              Gmail draft created
                            </div>
                          )}
                        </div>
                      )}
                      
                      {!recipient.email_subject && recipient.email_draft && (
                        <div className="mt-3 p-4 bg-gray-50 rounded-lg">
                          <p className="text-sm font-medium mb-2">Generated Email:</p>
                          <pre className="text-sm whitespace-pre-wrap text-gray-700">{recipient.email_draft}</pre>
                        </div>
                      )}
                    </div>
                  ))}
                </div>
              </CardContent>
            </Card>
          </TabsContent>

          <TabsContent value="settings">
            <Card className="glass-card border-none">
              <CardHeader>
                <CardTitle>Campaign Settings</CardTitle>
              </CardHeader>
              <CardContent className="space-y-4">
                <div className="grid grid-cols-1 md:grid-cols-2 gap-4">
                  <div>
                    <p className="text-sm font-medium text-gray-600">Tone</p>
                    <p className="font-semibold capitalize">{campaign.tone}</p>
                  </div>
                  <div>
                    <p className="text-sm font-medium text-gray-600">Intent</p>
                    <p className="font-semibold capitalize">{campaign.intent}</p>
                  </div>
                </div>

                {campaign.sender_profile && (
                  <div className="space-y-3 border-t pt-4">
                    <h4 className="font-semibold">Sender Profile</h4>
                    {campaign.sender_profile.company_url && (
                      <div>
                        <p className="text-sm text-gray-600">Company URL</p>
                        <p className="font-medium">{campaign.sender_profile.company_url}</p>
                      </div>
                    )}
                    {campaign.sender_profile.linkedin_url && (
                      <div>
                        <p className="text-sm text-gray-600">LinkedIn URL</p>
                        <p className="font-medium">{campaign.sender_profile.linkedin_url}</p>
                      </div>
                    )}
                    {campaign.sender_profile.text_input && (
                      <div>
                        <p className="text-sm text-gray-600">Additional Info</p>
                        <p className="font-medium">{campaign.sender_profile.text_input}</p>
                      </div>
                    )}
                  </div>
                )}
              </CardContent>
            </Card>
          </TabsContent>
        </Tabs>

        {/* Gmail Modals */}
        <GmailAccountManager
          open={showGmailManager}
          onOpenChange={setShowGmailManager}
        />
        
        <GmailDraftCreator
          open={showDraftCreator}
          onOpenChange={setShowDraftCreator}
          campaignId={id}
          recipients={recipients.filter(r => r.status === 'completed')}
          onSuccess={fetchCampaignData}
        />
      </div>
    </div>
  );
};

export default CampaignDetail;