import React, { useState, useEffect } from 'react';
import { useAuth } from '../context/AuthContext';
import { useNavigate } from 'react-router-dom';
import api from '../utils/api';
import { Button } from '../components/ui/button';
import { Card, CardContent, CardDescription, CardHeader, CardTitle } from '../components/ui/card';
import { toast } from 'sonner';
import { Check, Zap } from 'lucide-react';

const Pricing = () => {
  const { isAuthenticated } = useAuth();
  const navigate = useNavigate();
  const [plans, setPlans] = useState([]);
  const [loading, setLoading] = useState(true);

  useEffect(() => {
    fetchPlans();
  }, []);

  const fetchPlans = async () => {
    try {
      const response = await api.get('/plans');
      setPlans(response.data);
    } catch (error) {
      toast.error('Failed to load plans');
    } finally {
      setLoading(false);
    }
  };

  const handlePurchase = async (planId) => {
    if (!isAuthenticated) {
      navigate('/login');
      return;
    }

    try {
      const response = await api.post('/payments/create-order', null, {
        params: { plan_id: planId },
      });

      toast.success('Redirecting to payment... (PayPal integration in sandbox mode)');
      
      // Simulate payment completion for demo
      setTimeout(async () => {
        try {
          await api.post('/payments/capture-order', null, {
            params: {
              transaction_id: response.data.transaction_id,
              paypal_order_id: response.data.paypal_order_id,
            },
          });
          toast.success('Payment successful! Credits added.');
          window.location.reload();
        } catch (error) {
          toast.error('Payment failed');
        }
      }, 2000);
    } catch (error) {
      toast.error(error.response?.data?.detail || 'Failed to create order');
    }
  };

  return (
    <div className="app-gradient min-h-screen" data-testid="pricing-page">
      <div className="container mx-auto px-4 py-16">
        <div className="text-center mb-16">
          <h1 className="text-5xl font-bold mb-4">Simple, Transparent Pricing</h1>
          <p className="text-xl text-gray-600">Choose the plan that fits your needs</p>
        </div>

        {loading ? (
          <div className="flex justify-center">
            <div className="loading-dots flex space-x-2">
              <span className="h-3 w-3 bg-green-600 rounded-full"></span>
              <span className="h-3 w-3 bg-green-600 rounded-full"></span>
              <span className="h-3 w-3 bg-green-600 rounded-full"></span>
            </div>
          </div>
        ) : (
          <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-4 gap-8 max-w-7xl mx-auto">
            {plans.map((plan) => (
              <Card
                key={plan.id}
                className={`glass-card border-none feature-card ${
                  plan.type === 'pro' ? 'ring-2 ring-green-500' : ''
                }`}
                data-testid={`plan-${plan.type}`}
              >
                {plan.type === 'pro' && (
                  <div className="bg-green-600 text-white text-center py-2 text-sm font-semibold rounded-t-lg">
                    Most Popular
                  </div>
                )}
                <CardHeader>
                  <CardTitle className="text-2xl">{plan.name}</CardTitle>
                  <CardDescription>{plan.description}</CardDescription>
                  <div className="mt-4">
                    <span className="text-4xl font-bold">${plan.price}</span>
                    {plan.price > 0 && <span className="text-gray-600"> /one-time</span>}
                  </div>
                  <p className="text-sm text-green-600 font-semibold mt-2">
                    {plan.credits} Email Credits
                  </p>
                </CardHeader>
                <CardContent className="space-y-4">
                  <ul className="space-y-3">
                    {plan.features.map((feature, index) => (
                      <li key={index} className="flex items-start">
                        <Check className="h-5 w-5 text-green-600 mr-2 flex-shrink-0 mt-0.5" />
                        <span className="text-sm">{feature}</span>
                      </li>
                    ))}
                  </ul>
                  <Button
                    className={`w-full ${
                      plan.type === 'free' ? '' : 'btn-primary'
                    }`}
                    variant={plan.type === 'free' ? 'outline' : 'default'}
                    onClick={() => handlePurchase(plan.id)}
                    data-testid={`purchase-${plan.type}-btn`}
                  >
                    {plan.type === 'free' ? (
                      isAuthenticated ? 'Current Plan' : 'Get Started'
                    ) : (
                      <>
                        <Zap className="h-4 w-4 mr-2" />
                        Purchase Now
                      </>
                    )}
                  </Button>
                </CardContent>
              </Card>
            ))}
          </div>
        )}

        <div className="mt-16 text-center">
          <p className="text-gray-600 mb-4">Need a custom plan? Contact us for enterprise solutions.</p>
          <Button variant="outline" size="lg">
            Contact Sales
          </Button>
        </div>
      </div>
    </div>
  );
};

export default Pricing;