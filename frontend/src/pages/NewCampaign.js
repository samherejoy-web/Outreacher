import React, { useState } from 'react';
import { useNavigate } from 'react-router-dom';
import { useAuth } from '../context/AuthContext';
import api from '../utils/api';
import { Button } from '../components/ui/button';
import { Input } from '../components/ui/input';
import { Label } from '../components/ui/label';
import { Textarea } from '../components/ui/textarea';
import { Card, CardContent, CardDescription, CardHeader, CardTitle } from '../components/ui/card';
import { Select, SelectContent, SelectItem, SelectTrigger, SelectValue } from '../components/ui/select';
import { toast } from 'sonner';
import { Upload, Plus, Trash2, Download } from 'lucide-react';

const NewCampaign = () => {
  const { user } = useAuth();
  const navigate = useNavigate();
  const [loading, setLoading] = useState(false);
  
  // Form state
  const [campaignName, setCampaignName] = useState('');
  const [companyUrl, setCompanyUrl] = useState('');
  const [linkedinUrl, setLinkedinUrl] = useState('');
  const [textInput, setTextInput] = useState('');
  const [tone, setTone] = useState('professional');
  const [intent, setIntent] = useState('introduction');
  const [recipients, setRecipients] = useState([]);

  const handleCSVUpload = async (e) => {
    const file = e.target.files[0];
    if (!file) return;

    const formData = new FormData();
    formData.append('file', file);

    try {
      const response = await api.post('/campaigns/upload-csv', formData, {
        headers: { 'Content-Type': 'multipart/form-data' },
      });
      
      setRecipients(response.data.recipients);
      toast.success(`Loaded ${response.data.recipients_count} recipients`);
    } catch (error) {
      toast.error(error.response?.data?.detail || 'Failed to upload CSV');
    }
  };

  const addRecipientManually = () => {
    setRecipients([
      ...recipients,
      {
        first_name: '',
        last_name: '',
        email: '',
        company_domain: '',
        linkedin_url: '',
        job_title: '',
        industry: '',
      },
    ]);
  };

  const updateRecipient = (index, field, value) => {
    const updated = [...recipients];
    updated[index][field] = value;
    setRecipients(updated);
  };

  const removeRecipient = (index) => {
    setRecipients(recipients.filter((_, i) => i !== index));
  };

  const handleSubmit = async (e) => {
    e.preventDefault();

    if (recipients.length === 0) {
      toast.error('Please add at least one recipient');
      return;
    }

    if (recipients.length > user.credits) {
      toast.error(`Insufficient credits. You have ${user.credits} credits but need ${recipients.length}`);
      return;
    }

    setLoading(true);

    try {
      const response = await api.post('/campaigns', {
        name: campaignName,
        sender_profile: {
          company_url: companyUrl,
          linkedin_url: linkedinUrl,
          text_input: textInput,
        },
        tone,
        intent,
        recipients: recipients.map((r) => ({
          first_name: r.first_name || '',
          last_name: r.last_name || '',
          email: r.email || null,
          company_domain: r.company_domain || '',
          linkedin_url: r.linkedin_url || '',
          job_title: r.job_title || '',
          industry: r.industry || '',
        })),
      });

      toast.success('Campaign created! Processing started.');
      navigate(`/campaigns/${response.data.id}`);
    } catch (error) {
      toast.error(error.response?.data?.detail || 'Failed to create campaign');
    } finally {
      setLoading(false);
    }
  };

  const downloadTemplate = () => {
    const csv = 'FirstName,LastName,Email,CompanyDomain,LinkedInURL,JobTitle,Industry\nJohn,Doe,john.doe@example.com,example.com,https://www.linkedin.com/in/johndoe/,CEO,Technology';
    const blob = new Blob([csv], { type: 'text/csv' });
    const url = URL.createObjectURL(blob);
    const a = document.createElement('a');
    a.href = url;
    a.download = 'recipients_template.csv';
    a.click();
  };

  return (
    <div className="app-gradient min-h-screen" data-testid="new-campaign-page">
      <div className="container mx-auto px-4 py-8 max-w-4xl">
        <div className="mb-8">
          <h1 className="text-4xl font-bold mb-2">Create New Campaign</h1>
          <p className="text-gray-600">Generate personalized cold emails at scale</p>
        </div>

        <form onSubmit={handleSubmit} className="space-y-6">
          {/* Campaign Details */}
          <Card className="glass-card border-none">
            <CardHeader>
              <CardTitle>Campaign Details</CardTitle>
              <CardDescription>Basic information about your campaign</CardDescription>
            </CardHeader>
            <CardContent className="space-y-4">
              <div className="space-y-2">
                <Label htmlFor="campaign-name">Campaign Name *</Label>
                <Input
                  id="campaign-name"
                  data-testid="campaign-name-input"
                  placeholder="Q1 2024 Outreach"
                  value={campaignName}
                  onChange={(e) => setCampaignName(e.target.value)}
                  required
                />
              </div>

              <div className="grid grid-cols-1 md:grid-cols-2 gap-4">
                <div className="space-y-2">
                  <Label htmlFor="tone">Tone</Label>
                  <Select value={tone} onValueChange={setTone}>
                    <SelectTrigger id="tone" data-testid="tone-select">
                      <SelectValue />
                    </SelectTrigger>
                    <SelectContent>
                      <SelectItem value="professional">Professional</SelectItem>
                      <SelectItem value="casual">Casual</SelectItem>
                      <SelectItem value="friendly">Friendly</SelectItem>
                      <SelectItem value="formal">Formal</SelectItem>
                    </SelectContent>
                  </Select>
                </div>

                <div className="space-y-2">
                  <Label htmlFor="intent">Intent</Label>
                  <Select value={intent} onValueChange={setIntent}>
                    <SelectTrigger id="intent" data-testid="intent-select">
                      <SelectValue />
                    </SelectTrigger>
                    <SelectContent>
                      <SelectItem value="introduction">Introduction</SelectItem>
                      <SelectItem value="partnership">Partnership</SelectItem>
                      <SelectItem value="sales">Sales</SelectItem>
                      <SelectItem value="hiring">Hiring</SelectItem>
                    </SelectContent>
                  </Select>
                </div>
              </div>
            </CardContent>
          </Card>

          {/* Sender Profile */}
          <Card className="glass-card border-none">
            <CardHeader>
              <CardTitle>Your Profile</CardTitle>
              <CardDescription>Information about you or your company</CardDescription>
            </CardHeader>
            <CardContent className="space-y-4">
              <div className="space-y-2">
                <Label htmlFor="company-url">Company Website</Label>
                <Input
                  id="company-url"
                  data-testid="company-url-input"
                  type="url"
                  placeholder="https://yourcompany.com"
                  value={companyUrl}
                  onChange={(e) => setCompanyUrl(e.target.value)}
                />
              </div>

              <div className="space-y-2">
                <Label htmlFor="linkedin-url">LinkedIn Profile</Label>
                <Input
                  id="linkedin-url"
                  data-testid="linkedin-url-input"
                  type="url"
                  placeholder="https://www.linkedin.com/in/yourprofile/"
                  value={linkedinUrl}
                  onChange={(e) => setLinkedinUrl(e.target.value)}
                />
              </div>

              <div className="space-y-2">
                <Label htmlFor="text-input">Additional Information (Optional)</Label>
                <Textarea
                  id="text-input"
                  data-testid="text-input"
                  placeholder="Tell us about your company, product, or what you're offering..."
                  value={textInput}
                  onChange={(e) => setTextInput(e.target.value)}
                  rows={4}
                />
              </div>
            </CardContent>
          </Card>

          {/* Recipients */}
          <Card className="glass-card border-none">
            <CardHeader>
              <CardTitle>Recipients</CardTitle>
              <CardDescription>Upload CSV or add recipients manually</CardDescription>
            </CardHeader>
            <CardContent className="space-y-4">
              <div className="flex flex-col sm:flex-row gap-3">
                <Button
                  type="button"
                  variant="outline"
                  onClick={() => document.getElementById('csv-upload').click()}
                  data-testid="upload-csv-btn"
                >
                  <Upload className="h-4 w-4 mr-2" />
                  Upload CSV
                </Button>
                <input
                  id="csv-upload"
                  type="file"
                  accept=".csv"
                  onChange={handleCSVUpload}
                  className="hidden"
                />
                
                <Button type="button" variant="outline" onClick={downloadTemplate} data-testid="download-template-btn">
                  <Download className="h-4 w-4 mr-2" />
                  Download Template
                </Button>
                
                <Button type="button" variant="outline" onClick={addRecipientManually} data-testid="add-recipient-btn">
                  <Plus className="h-4 w-4 mr-2" />
                  Add Manually
                </Button>
              </div>

              {recipients.length > 0 && (
                <div className="space-y-4">
                  <p className="text-sm font-medium">
                    {recipients.length} recipient(s) • {recipients.length} credits required
                  </p>
                  
                  <div className="space-y-3 max-h-96 overflow-y-auto">
                    {recipients.map((recipient, index) => (
                      <div key={index} className="border rounded-lg p-4 space-y-3" data-testid={`recipient-${index}`}>
                        <div className="flex justify-between items-center mb-2">
                          <span className="text-sm font-medium">Recipient #{index + 1}</span>
                          <Button
                            type="button"
                            variant="ghost"
                            size="icon"
                            onClick={() => removeRecipient(index)}
                            data-testid={`remove-recipient-${index}`}
                          >
                            <Trash2 className="h-4 w-4 text-red-500" />
                          </Button>
                        </div>
                        <div className="grid grid-cols-1 md:grid-cols-2 gap-3">
                          <Input
                            placeholder="First Name"
                            value={recipient.first_name}
                            onChange={(e) => updateRecipient(index, 'first_name', e.target.value)}
                          />
                          <Input
                            placeholder="Last Name"
                            value={recipient.last_name}
                            onChange={(e) => updateRecipient(index, 'last_name', e.target.value)}
                          />
                          <Input
                            placeholder="Email (required for Gmail drafts)"
                            type="email"
                            value={recipient.email || ''}
                            onChange={(e) => updateRecipient(index, 'email', e.target.value)}
                          />
                          <Input
                            placeholder="Company Domain"
                            value={recipient.company_domain}
                            onChange={(e) => updateRecipient(index, 'company_domain', e.target.value)}
                          />
                          <Input
                            placeholder="LinkedIn URL"
                            value={recipient.linkedin_url}
                            onChange={(e) => updateRecipient(index, 'linkedin_url', e.target.value)}
                          />
                          <Input
                            placeholder="Job Title"
                            value={recipient.job_title}
                            onChange={(e) => updateRecipient(index, 'job_title', e.target.value)}
                          />
                          <Input
                            placeholder="Industry"
                            value={recipient.industry}
                            onChange={(e) => updateRecipient(index, 'industry', e.target.value)}
                          />
                        </div>
                      </div>
                    ))}
                  </div>
                </div>
              )}
            </CardContent>
          </Card>

          {/* Submit */}
          <div className="flex justify-end gap-4">
            <Button type="button" variant="outline" onClick={() => navigate('/dashboard')} data-testid="cancel-btn">
              Cancel
            </Button>
            <Button type="submit" className="btn-primary" disabled={loading} data-testid="create-campaign-submit-btn">
              {loading ? 'Creating...' : 'Create Campaign'}
            </Button>
          </div>
        </form>
      </div>
    </div>
  );
};

export default NewCampaign;
