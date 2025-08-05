import React from 'react';
import ReactDOM from 'react-dom/client';
import './index.css';
import HealthcareCommunicationUI from './healthcare-communication-ui';

const root = ReactDOM.createRoot(
  document.getElementById('root') as HTMLElement
);

root.render(
  <React.StrictMode>
    <HealthcareCommunicationUI />
  </React.StrictMode>
);
