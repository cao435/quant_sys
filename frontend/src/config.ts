// Application configuration
export const config = {
  apiUrl: process.env.REACT_APP_API_URL || 'http://localhost:8000/api/v1',
  appName: process.env.REACT_APP_APP_NAME || 'Quant Portfolio Papers',
  version: process.env.REACT_APP_VERSION || '1.0.0',
  
  // Default pagination
  defaultPageSize: 12,
  
  // Search defaults
  defaultSearchResults: 10,
  maxSearchResults: 50,
  
  // Categories
  categories: [
    'q-fin.PM', // Portfolio Management
    'q-fin.GN', // General Finance
    'q-fin.ST', // Statistical Finance
    'q-fin.CP', // Computational Finance
    'q-fin.MF', // Mathematical Finance
    'q-fin.PR', // Pricing of Securities
    'q-fin.RM', // Risk Management
    'q-fin.TR', // Trading and Market Microstructure
  ],
} as const;

export default config;
