import React from 'react';
import { Link } from 'react-router-dom';
import { Button } from '../components/ui/button';
import { Card, CardContent, CardDescription, CardHeader, CardTitle } from '../components/ui/card';
import { Mail, Zap, Target, Shield, TrendingUp, Users } from 'lucide-react';
import SEO from '../components/SEO';

const Landing = () => {
  const features = [
    {
      icon: <Zap className="h-12 w-12 text-green-600" />,
      title: 'AI-Powered Personalization',
      description: 'Generate hyper-personalized cold emails using advanced AI that analyzes LinkedIn profiles and company data.',
    },
    {
      icon: <Target className="h-12 w-12 text-green-600" />,
      title: 'Smart Targeting',
      description: 'Upload CSV files with recipient data and let our system scrape and analyze profiles for maximum relevance.',
    },
    {
      icon: <TrendingUp className="h-12 w-12 text-green-600" />,
      title: 'Scale with Ease',
      description: 'Handle 10,000+ users asynchronously with our robust Redis-backed message queue system.',
    },
    {
      icon: <Shield className="h-12 w-12 text-green-600" />,
      title: 'API Access',
      description: 'Integrate OutreachHub into your workflow with our powerful API and custom API keys.',
    },
    {
      icon: <Users className="h-12 w-12 text-green-600" />,
      title: 'Real-time Progress',
      description: 'Track your campaigns in real-time with live progress updates and estimated completion times.',
    },
    {
      icon: <Mail className="h-12 w-12 text-green-600" />,
      title: 'Multiple Tones & Intents',
      description: 'Customize email tone and intent to match your outreach strategy perfectly.',
    },
  ];

  return (
    <>
      <SEO />
      <div data-testid="landing-page" className="app-gradient">
        {/* Hero Section */}
        <section className="container mx-auto px-4 py-20">
          <div className="max-w-4xl mx-auto text-center">
            <h1 className="text-5xl sm:text-6xl lg:text-7xl font-bold mb-6 bg-clip-text text-transparent bg-gradient-to-r from-green-600 to-emerald-600">
              Generate Cold Emails
              <br />
              That Actually Convert
            </h1>
            <p className="text-lg sm:text-xl text-gray-600 mb-8 max-w-2xl mx-auto">
              Leverage AI to create hyper-personalized cold emails at scale. Scrape profiles, analyze data, and generate compelling outreach in minutes.
            </p>
            <div className="flex flex-col sm:flex-row gap-4 justify-center">
              <Link to="/register" data-testid="hero-get-started-btn">
                <Button size="lg" className="btn-primary px-8 py-6 text-lg">
                  Get Started Free
                </Button>
              </Link>
              <Link to="/pricing" data-testid="hero-pricing-btn">
                <Button size="lg" variant="outline" className="px-8 py-6 text-lg">
                  View Pricing
                </Button>
              </Link>
            </div>
            <p className="text-sm text-gray-500 mt-4">🎁 20 free credits on signup • No credit card required</p>
          </div>
        </section>

      {/* Features Section */}
      <section className="container mx-auto px-4 py-20" data-testid="features-section">
        <div className="text-center mb-16">
          <h2 className="text-4xl font-bold mb-4">Why Choose OutreachHub?</h2>
          <p className="text-gray-600 text-lg">Everything you need for successful cold email campaigns</p>
        </div>

        <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-3 gap-8">
          {features.map((feature, index) => (
            <Card key={index} className="feature-card glass-card border-none" data-testid={`feature-card-${index}`}>
              <CardHeader>
                <div className="mb-4">{feature.icon}</div>
                <CardTitle className="text-xl">{feature.title}</CardTitle>
              </CardHeader>
              <CardContent>
                <CardDescription className="text-base">{feature.description}</CardDescription>
              </CardContent>
            </Card>
          ))}
        </div>
      </section>

      {/* How It Works Section */}
      <section className="container mx-auto px-4 py-20">
        <div className="text-center mb-16">
          <h2 className="text-4xl font-bold mb-4">How It Works</h2>
          <p className="text-gray-600 text-lg">Simple 3-step process to launch your campaign</p>
        </div>

        <div className="max-w-4xl mx-auto space-y-12">
          <div className="flex flex-col md:flex-row items-center gap-8">
            <div className="w-full md:w-1/3">
              <div className="bg-green-600 text-white rounded-full w-16 h-16 flex items-center justify-center text-2xl font-bold mb-4">
                1
              </div>
              <h3 className="text-2xl font-semibold mb-2">Add Your Profile</h3>
              <p className="text-gray-600">Provide your company URL, LinkedIn profile, or custom text about your business.</p>
            </div>
            <div className="w-full md:w-1/3">
              <div className="bg-green-600 text-white rounded-full w-16 h-16 flex items-center justify-center text-2xl font-bold mb-4">
                2
              </div>
              <h3 className="text-2xl font-semibold mb-2">Upload Recipients</h3>
              <p className="text-gray-600">Upload a CSV with recipient details or use our API for bulk operations.</p>
            </div>
            <div className="w-full md:w-1/3">
              <div className="bg-green-600 text-white rounded-full w-16 h-16 flex items-center justify-center text-2xl font-bold mb-4">
                3
              </div>
              <h3 className="text-2xl font-semibold mb-2">Generate & Export</h3>
              <p className="text-gray-600">Our AI generates personalized emails. Track progress and export when ready.</p>
            </div>
          </div>
        </div>
      </section>

      {/* CTA Section */}
      <section className="container mx-auto px-4 py-20">
        <div className="glass-card rounded-2xl p-12 text-center max-w-3xl mx-auto">
          <h2 className="text-4xl font-bold mb-4">Ready to Scale Your Outreach?</h2>
          <p className="text-gray-600 text-lg mb-8">
            Join thousands of professionals using OutreachHub to generate high-converting cold emails.
          </p>
          <Link to="/register" data-testid="cta-get-started-btn">
            <Button size="lg" className="btn-primary px-12 py-6 text-lg">
              Start For Free
            </Button>
          </Link>
        </div>
      </section>
      </div>
    </>
  );
};

export default Landing;