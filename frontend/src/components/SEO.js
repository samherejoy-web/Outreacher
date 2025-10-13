import React, { useEffect, useState } from 'react';
import { Helmet } from 'react-helmet-async';
import api from '../utils/api';

const SEO = ({ 
  title, 
  description, 
  keywords, 
  ogImage,
  canonicalUrl 
}) => {
  const [seoSettings, setSeoSettings] = useState(null);

  useEffect(() => {
    // Fetch SEO settings from backend
    const fetchSEO = async () => {
      try {
        const response = await api.get('/admin/seo');
        setSeoSettings(response.data);
      } catch (error) {
        // Use defaults if fetch fails
      }
    };
    fetchSEO();
  }, []);

  const finalTitle = title || seoSettings?.meta_title || 'OutreachHub - AI-Powered Cold Email Generator';
  const finalDescription = description || seoSettings?.meta_description || 'Generate hyper-personalized cold emails at scale using AI';
  const finalKeywords = keywords || seoSettings?.meta_keywords?.join(', ') || 'cold email, email generator, AI, outreach';
  const finalOgImage = ogImage || seoSettings?.og_image || 'https://outreachhub.com/og-image.jpg';
  const finalCanonicalUrl = canonicalUrl || window.location.href;

  return (
    <Helmet>
      {/* Basic Meta Tags */}
      <title>{finalTitle}</title>
      <meta name="description" content={finalDescription} />
      <meta name="keywords" content={finalKeywords} />
      <link rel="canonical" href={finalCanonicalUrl} />

      {/* Open Graph Tags */}
      <meta property="og:title" content={finalTitle} />
      <meta property="og:description" content={finalDescription} />
      <meta property="og:image" content={finalOgImage} />
      <meta property="og:url" content={finalCanonicalUrl} />
      <meta property="og:type" content="website" />

      {/* Twitter Card Tags */}
      <meta name="twitter:card" content="summary_large_image" />
      <meta name="twitter:title" content={finalTitle} />
      <meta name="twitter:description" content={finalDescription} />
      <meta name="twitter:image" content={finalOgImage} />

      {/* Additional Meta Tags */}
      <meta name="robots" content="index, follow" />
      <meta name="viewport" content="width=device-width, initial-scale=1.0" />
      <meta httpEquiv="Content-Type" content="text/html; charset=utf-8" />
    </Helmet>
  );
};

export default SEO;
