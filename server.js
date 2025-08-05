const express = require('express');
const { exec } = require('child_process');
const cors = require('cors');
const fs = require('fs');
const path = require('path');

const app = express();
const PORT = 3001;

// Middleware
app.use(cors());
app.use(express.json());

// API endpoint to extract patient data
app.post('/api/extract-patients', (req, res) => {
  console.log('Received request to extract patient data');
  
  // Execute the extract.py script
  exec('python extract.py', (error, stdout, stderr) => {
    if (error) {
      console.error(`Error executing extract.py: ${error.message}`);
      return res.status(500).json({ error: 'Failed to extract patient data', details: error.message });
    }
    
    if (stderr) {
      console.error(`extract.py stderr: ${stderr}`);
    }
    
    console.log(`extract.py stdout: ${stdout}`);
    
    // Check if the CSV file was created
    const csvPath = path.join(__dirname, 'patient_insurance_data.csv');
    
    if (fs.existsSync(csvPath)) {
      // Read the CSV file
      fs.readFile(csvPath, 'utf8', (err, data) => {
        if (err) {
          console.error(`Error reading CSV file: ${err.message}`);
          return res.status(500).json({ error: 'Failed to read patient data', details: err.message });
        }
        
        // Parse CSV data
        const lines = data.trim().split('\n');
        const headers = lines[0].split(',');
        
        const patients = [];
        for (let i = 1; i < lines.length; i++) {
          const values = lines[i].split(',');
          const patient = {};
          
          for (let j = 0; j < headers.length; j++) {
            let key = headers[j];
            // Convert patient__name to name for frontend compatibility
            if (key === 'patient__name') {
              key = 'name';
            }
            patient[key] = values[j];
          }
          
          // Add an id field for the frontend
          patient.id = i;
          
          patients.push(patient);
        }
        
        return res.json({ success: true, patients });
      });
    } else {
      return res.status(500).json({ error: 'CSV file not found after extraction' });
    }
  });
});

// API endpoint to get call history (mock data for now)
app.get('/api/call-history', (req, res) => {
  // Return empty data since we don't have real call history yet
  res.json({ calls: [] });
});

// API endpoint to get stats (mock data for now)
app.get('/api/stats', (req, res) => {
  // Return empty stats since we don't have real stats yet
  res.json({
    totalPatients: 0,
    successfulCalls: 0,
    failedCalls: 0,
    pendingCalls: 0
  });
});

// Start the server
app.listen(PORT, () => {
  console.log(`Server running on http://localhost:${PORT}`);
});
