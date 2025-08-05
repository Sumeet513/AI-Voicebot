import React, { useState, useEffect } from 'react';
import { 
  Play, 
  Phone, 
  Database, 
  Users, 
  CheckCircle, 
  XCircle, 
  Clock, 
  PhoneCall,
  Download,
  Calendar,
  User,
  Shield,
  Activity,
  AlertCircle,
  Loader,
  PlayCircle,
  StopCircle
} from 'lucide-react';

// Define interfaces for our data types
interface Patient {
  id: number;
  name: string;
  dob: string;
  insurance_payer_name: string;
  subscriber_id: string;
  diagnosis_code: string;
  provider_no: string;
  provider_telecom: string;
  insurance_type?: string;
  plan_name?: string;
  group_id?: string;
}

interface Call {
  id: number;
  date: string;
  agent: string;
  duration: string;
  messages: number;
  status: string;
  patient: string;
}

interface Conversation {
  summary: string;
  metadata: {
    date: string;
    duration: string;
    callCredits: number;
    llmCredits: number;
    llmCost: string;
    totalCost: string;
  };
}

type StatusType = 'Successful' | 'Error' | 'No answer' | string;

const HealthcareCommunicationUI = () => {
  const [currentStep, setCurrentStep] = useState<string>('extract');
  const [extractionStatus, setExtractionStatus] = useState<string>('idle'); // idle, loading, success, error
  const [outboundStatus, setOutboundStatus] = useState<string>('idle');
  const [extractedData, setExtractedData] = useState<Patient[]>([]);
  const [callHistory, setCallHistory] = useState<Call[]>([]);
  const [selectedCall, setSelectedCall] = useState<Call | null>(null);
  const [stats, setStats] = useState({
    totalPatients: 0,
    successfulCalls: 0,
    failedCalls: 0,
    pendingCalls: 0
  });

  // Mock extracted patient data
  const mockExtractedData: Patient[] = [
    {
      id: 1,
      name: "Jenny Thompson",
      dob: "1985-03-15",
      insurance_payer_name: "Blue Cross Blue Shield",
      subscriber_id: "XYZ123456789",
      diagnosis_code: "J45.901",
      provider_no: "Everwell Medical Group",
      provider_telecom: "+1-555-0123",
      insurance_type: "Primary",
      plan_name: "PPO",
      group_id: "GRP123456"
    },
    {
      id: 2,
      name: "Michael Johnson",
      dob: "1976-11-28",
      insurance_payer_name: "Aetna Healthcare",
      subscriber_id: "AET987654321",
      diagnosis_code: "E11.9",
      provider_no: "City Health Center",
      provider_telecom: "+1-555-0124",
      insurance_type: "Primary",
      plan_name: "HMO",
      group_id: "GRP654321"
    },
    {
      id: 3,
      name: "Sarah Davis",
      dob: "1992-07-08",
      insurance_payer_name: "United Healthcare",
      subscriber_id: "UHC456789123",
      diagnosis_code: "M79.3",
      provider_no: "Metro Medical Associates",
      provider_telecom: "+1-555-0125",
      insurance_type: "Secondary",
      plan_name: "EPO",
      group_id: "GRP789123"
    }
  ];

  // Mock call history data
  const mockCallHistory: Call[] = [
    {
      id: 1,
      date: "Jul 23, 2025, 12:43 PM",
      agent: "Support agent",
      duration: "0:00",
      messages: 0,
      status: "Error",
      patient: "Jenny Thompson"
    },
    {
      id: 2,
      date: "Jul 16, 2025, 5:57 PM",
      agent: "Support agent",
      duration: "0:40",
      messages: 7,
      status: "Successful",
      patient: "Michael Johnson"
    },
    {
      id: 3,
      date: "Jul 16, 2025, 5:56 PM",
      agent: "Support agent",
      duration: "0:00",
      messages: 0,
      status: "Error",
      patient: "Sarah Davis"
    },
    {
      id: 4,
      date: "Jul 16, 2025, 5:56 PM",
      agent: "Support agent",
      duration: "0:00",
      messages: 0,
      status: "No answer",
      patient: "Jenny Thompson"
    },
    {
      id: 5,
      date: "Jul 16, 2025, 5:54 PM",
      agent: "Support agent",
      duration: "0:31",
      messages: 7,
      status: "Successful",
      patient: "Michael Johnson"
    }
  ];

  const mockConversation: Conversation = {
    summary: "Jerry from Everwell Medical Group called Hariprasad Palakkal to verify insurance benefits for Jenny Thompson with Blue Cross Blue Shield. Hariprasad initially had the agent on hold. They confirmed the patient's name and date of birth. There were corrections to the insurance plan name, subscriber ID (XYZ123456789), and diagnosis code (J45.901). The plan is commercial, effective from January 1, 2024, to December 31, 2024. The call was cut off before the agent could finish the last question.",
    metadata: {
      date: "Jul 3, 7:32 PM",
      duration: "5:01",
      callCredits: 3342,
      llmCredits: 73,
      llmCost: "$0.0014 / min",
      totalCost: "$0.0072"
    }
  };

  // Load initial data and stats
  useEffect(() => {
    const loadInitialData = async () => {
      try {
        // Fetch existing call history and stats
        const historyResponse = await fetch('http://localhost:3001/api/call-history');
        const historyData = await historyResponse.json();
        
        const statsResponse = await fetch('http://localhost:3001/api/stats');
        const statsData = await statsResponse.json();
        
        setCallHistory(historyData.calls || []);
        setStats(statsData || {
          totalPatients: 0,
          successfulCalls: 0,
          failedCalls: 0,
          pendingCalls: 0
        });
        
        // If there are extracted patients, show them
        if (historyData.extractedPatients) {
          setExtractedData(historyData.extractedPatients);
          setExtractionStatus('success');
        }
        
        // Determine current step based on data
        if (historyData.calls && historyData.calls.length > 0) {
          setCurrentStep('history');
          setOutboundStatus('success');
        } else if (historyData.extractedPatients && historyData.extractedPatients.length > 0) {
          setCurrentStep('outbound');
        }
        
      } catch (error) {
        console.error('Failed to load initial data:', error);
        // Fall back to mock data for development
        const successful = mockCallHistory.filter(call => call.status === "Successful").length;
        const failed = mockCallHistory.filter(call => call.status === "Error").length;
        const noAnswer = mockCallHistory.filter(call => call.status === "No answer").length;
        
        setStats({
          totalPatients: mockExtractedData.length,
          successfulCalls: successful,
          failedCalls: failed + noAnswer,
          pendingCalls: mockExtractedData.length - mockCallHistory.length
        });
      }
    };
    
    loadInitialData();
  }, []);

  const handleExtraction = async () => {
    setExtractionStatus('loading');
    try {
      // API call to our backend server that runs extract.py
      const response = await fetch('http://localhost:3001/api/extract-patients', {
        method: 'POST',
        headers: {
          'Content-Type': 'application/json',
        },
        body: JSON.stringify({})
      });
      
      if (!response.ok) {
        throw new Error('Failed to extract patient data');
      }
      
      const data = await response.json();
      setExtractedData(data.patients || []);
      setExtractionStatus('success');
      setCurrentStep('outbound');
    } catch (error) {
      console.error('Extraction failed:', error);
      setExtractionStatus('error');
    }
  };

  const handleOutboundCalls = async () => {
    setOutboundStatus('loading');
    setCurrentStep('calling');
    try {
      // Real API call to your Python backend
      const response = await fetch('http://localhost:3001/api/start-outbound-calls', {
        method: 'POST',
        headers: {
          'Content-Type': 'application/json',
        },
        body: JSON.stringify({
          patients: extractedData,
          // Add any other required parameters for your main.py script
        })
      });
      
      if (!response.ok) {
        throw new Error('Failed to start outbound calls');
      }
      
      // Poll for call status updates
      const pollInterval = setInterval(async () => {
        const statusResponse = await fetch('http://localhost:3001/api/call-status');
        const statusData = await statusResponse.json();
        
        if (statusData.completed) {
          clearInterval(pollInterval);
          setCallHistory(statusData.callHistory || []);
          setOutboundStatus('success');
          setCurrentStep('history');
        }
        
        // Update progress if available
        if (statusData.progress) {
          // Update UI with progress information
        }
      }, 2000);
      
    } catch (error) {
      console.error('Outbound calls failed:', error);
      setOutboundStatus('error');
    }
  };

  const getStatusColor = (status: StatusType): string => {
    switch (status) {
      case 'Successful': return 'bg-green-100 text-green-800';
      case 'Error': return 'bg-red-100 text-red-800';
      case 'No answer': return 'bg-gray-100 text-gray-800';
      default: return 'bg-blue-100 text-blue-800';
    }
  };

  const getStatusIcon = (status: StatusType): JSX.Element => {
    switch (status) {
      case 'Successful': return <CheckCircle className="w-4 h-4" />;
      case 'Error': return <XCircle className="w-4 h-4" />;
      case 'No answer': return <AlertCircle className="w-4 h-4" />;
      default: return <Clock className="w-4 h-4" />;
    }
  };

  return (
    <div className="min-h-screen bg-gradient-to-br from-blue-50 via-indigo-50 to-purple-50">
      {/* Header */}
      <div className="bg-white shadow-lg border-b border-gray-200">
        <div className="max-w-7xl mx-auto px-6 py-4">
          <div className="flex items-center justify-between">
            <div className="flex items-center space-x-3">
              <div className="p-2 bg-gradient-to-r from-blue-600 to-indigo-600 rounded-lg">
                <Phone className="w-6 h-6 text-white" />
              </div>
              <div>
                <h1 className="text-2xl font-bold text-gray-900">Healthcare Communication System</h1>
                <p className="text-sm text-gray-600">Automated patient outreach and insurance verification</p>
              </div>
            </div>
            <div className="flex items-center space-x-4">
              <div className="text-right">
                <div className="text-sm text-gray-500">System Status</div>
                <div className="flex items-center space-x-2">
                  <div className="w-2 h-2 bg-green-400 rounded-full animate-pulse"></div>
                  <span className="text-sm font-medium text-green-600">Active</span>
                </div>
              </div>
            </div>
          </div>
        </div>
      </div>

      {/* Stats Dashboard */}
      <div className="max-w-7xl mx-auto px-6 py-6">
        <div className="grid grid-cols-1 md:grid-cols-4 gap-6 mb-8">
          <div className="bg-white rounded-xl shadow-lg p-6 border border-gray-100">
            <div className="flex items-center justify-between">
              <div>
                <p className="text-sm font-medium text-gray-600">Total Patients</p>
                <p className="text-3xl font-bold text-gray-900">{stats.totalPatients}</p>
              </div>
              <div className="p-3 bg-blue-100 rounded-lg">
                <Users className="w-6 h-6 text-blue-600" />
              </div>
            </div>
          </div>
          
          <div className="bg-white rounded-xl shadow-lg p-6 border border-gray-100">
            <div className="flex items-center justify-between">
              <div>
                <p className="text-sm font-medium text-gray-600">Successful Calls</p>
                <p className="text-3xl font-bold text-green-600">{stats.successfulCalls}</p>
              </div>
              <div className="p-3 bg-green-100 rounded-lg">
                <CheckCircle className="w-6 h-6 text-green-600" />
              </div>
            </div>
          </div>
          
          <div className="bg-white rounded-xl shadow-lg p-6 border border-gray-100">
            <div className="flex items-center justify-between">
              <div>
                <p className="text-sm font-medium text-gray-600">Failed Calls</p>
                <p className="text-3xl font-bold text-red-600">{stats.failedCalls}</p>
              </div>
              <div className="p-3 bg-red-100 rounded-lg">
                <XCircle className="w-6 h-6 text-red-600" />
              </div>
            </div>
          </div>
          
          <div className="bg-white rounded-xl shadow-lg p-6 border border-gray-100">
            <div className="flex items-center justify-between">
              <div>
                <p className="text-sm font-medium text-gray-600">Pending Calls</p>
                <p className="text-3xl font-bold text-orange-600">{stats.pendingCalls}</p>
              </div>
              <div className="p-3 bg-orange-100 rounded-lg">
                <Clock className="w-6 h-6 text-orange-600" />
              </div>
            </div>
          </div>
        </div>

        {/* Main Content */}
        <div className="grid grid-cols-1 lg:grid-cols-3 gap-8">
          {/* Left Panel - Actions */}
          <div className="lg:col-span-1">
            <div className="bg-white rounded-xl shadow-lg p-6 border border-gray-100">
              <h2 className="text-xl font-bold text-gray-900 mb-6">System Operations</h2>
              
              {/* Step 1: Extract Data */}
              <div className="mb-6">
                <div className="flex items-center justify-between mb-3">
                  <div className="flex items-center space-x-3">
                    <div className={`p-2 rounded-lg ${extractionStatus === 'success' ? 'bg-green-100' : 'bg-blue-100'}`}>
                      <Database className={`w-5 h-5 ${extractionStatus === 'success' ? 'text-green-600' : 'text-blue-600'}`} />
                    </div>
                    <span className="font-medium text-gray-900">Extract Patient Data</span>
                  </div>
                  {extractionStatus === 'success' && <CheckCircle className="w-5 h-5 text-green-600" />}
                </div>
                
                <button
                  onClick={handleExtraction}
                  disabled={extractionStatus === 'loading' || extractionStatus === 'success'}
                  className={`w-full py-3 px-4 rounded-lg font-medium transition-all duration-200 ${
                    extractionStatus === 'success' 
                      ? 'bg-green-100 text-green-800 cursor-not-allowed'
                      : extractionStatus === 'loading'
                      ? 'bg-blue-100 text-blue-800 cursor-not-allowed'
                      : 'bg-gradient-to-r from-blue-600 to-indigo-600 text-white hover:from-blue-700 hover:to-indigo-700 transform hover:scale-105'
                  }`}
                >
                  {extractionStatus === 'loading' ? (
                    <div className="flex items-center justify-center space-x-2">
                      <Loader className="w-4 h-4 animate-spin" />
                      <span>Extracting...</span>
                    </div>
                  ) : extractionStatus === 'success' ? (
                    <div className="flex items-center justify-center space-x-2">
                      <CheckCircle className="w-4 h-4" />
                      <span>Data Extracted</span>
                    </div>
                  ) : (
                    <div className="flex items-center justify-center space-x-2">
                      <Download className="w-4 h-4" />
                      <span>Extract Data</span>
                    </div>
                  )}
                </button>
              </div>

              {/* Step 2: Outbound Calls */}
              <div className="mb-6">
                <div className="flex items-center justify-between mb-3">
                  <div className="flex items-center space-x-3">
                    <div className={`p-2 rounded-lg ${outboundStatus === 'success' ? 'bg-green-100' : 'bg-purple-100'}`}>
                      <PhoneCall className={`w-5 h-5 ${outboundStatus === 'success' ? 'text-green-600' : 'text-purple-600'}`} />
                    </div>
                    <span className="font-medium text-gray-900">Start Outbound Calls</span>
                  </div>
                  {outboundStatus === 'success' && <CheckCircle className="w-5 h-5 text-green-600" />}
                </div>
                
                <button
                  onClick={handleOutboundCalls}
                  disabled={extractionStatus !== 'success' || outboundStatus === 'loading' || outboundStatus === 'success'}
                  className={`w-full py-3 px-4 rounded-lg font-medium transition-all duration-200 ${
                    extractionStatus !== 'success'
                      ? 'bg-gray-100 text-gray-400 cursor-not-allowed'
                      : outboundStatus === 'success'
                      ? 'bg-green-100 text-green-800 cursor-not-allowed'
                      : outboundStatus === 'loading'
                      ? 'bg-purple-100 text-purple-800 cursor-not-allowed'
                      : 'bg-gradient-to-r from-purple-600 to-pink-600 text-white hover:from-purple-700 hover:to-pink-700 transform hover:scale-105'
                  }`}
                >
                  {outboundStatus === 'loading' ? (
                    <div className="flex items-center justify-center space-x-2">
                      <Loader className="w-4 h-4 animate-spin" />
                      <span>Calling...</span>
                    </div>
                  ) : outboundStatus === 'success' ? (
                    <div className="flex items-center justify-center space-x-2">
                      <CheckCircle className="w-4 h-4" />
                      <span>Calls Completed</span>
                    </div>
                  ) : (
                    <div className="flex items-center justify-center space-x-2">
                      <Play className="w-4 h-4" />
                      <span>Start Calls</span>
                    </div>
                  )}
                </button>
              </div>

              {/* Current Status */}
              <div className="border-t border-gray-200 pt-6">
                <h3 className="font-medium text-gray-900 mb-3">Current Status</h3>
                <div className="space-y-2">
                  <div className="flex items-center justify-between">
                    <span className="text-sm text-gray-600">Phase:</span>
                    <span className="text-sm font-medium text-gray-900 capitalize">{currentStep}</span>
                  </div>
                  <div className="flex items-center justify-between">
                    <span className="text-sm text-gray-600">Extracted Records:</span>
                    <span className="text-sm font-medium text-gray-900">{extractedData.length}</span>
                  </div>
                  <div className="flex items-center justify-between">
                    <span className="text-sm text-gray-600">Calls Made:</span>
                    <span className="text-sm font-medium text-gray-900">{callHistory.length}</span>
                  </div>
                </div>
              </div>
            </div>
          </div>

          {/* Right Panel - Data Display */}
          <div className="lg:col-span-2">
            {currentStep === 'extract' && (
              <div className="bg-white rounded-xl shadow-lg p-6 border border-gray-100">
                <h2 className="text-xl font-bold text-gray-900 mb-6">Ready to Extract Data</h2>
                <div className="text-center py-12">
                  <Database className="w-16 h-16 text-gray-400 mx-auto mb-4" />
                  <p className="text-gray-600 mb-2">Click "Extract Data" to begin fetching patient information from the FHIR system.</p>
                  <p className="text-sm text-gray-500">This will retrieve patient records, insurance details, and provider information.</p>
                </div>
              </div>
            )}

            {currentStep === 'outbound' && extractedData.length > 0 && (
              <div className="bg-white rounded-xl shadow-lg p-6 border border-gray-100">
                <h2 className="text-xl font-bold text-gray-900 mb-6">Extracted Patient Data</h2>
                <div className="space-y-4">
                  {extractedData.map((patient) => (
                    <div key={patient.id} className="border border-gray-200 rounded-lg p-4 hover:shadow-md transition-shadow">
                      <div className="flex items-center justify-between mb-2">
                        <h3 className="font-semibold text-gray-900">{patient.name}</h3>
                        <span className="text-sm text-gray-500">ID: {patient.id}</span>
                      </div>
                      <div className="grid grid-cols-2 gap-4 text-sm">
                        <div>
                          <span className="text-gray-600">DOB:</span>
                          <span className="ml-2 text-gray-900">{patient.dob}</span>
                        </div>
                        <div>
                          <span className="text-gray-600">Phone:</span>
                          <span className="ml-2 text-gray-900">{patient.provider_telecom}</span>
                        </div>
                        <div>
                          <span className="text-gray-600">Insurance:</span>
                          <span className="ml-2 text-gray-900">{patient.insurance_payer_name}</span>
                        </div>
                        <div>
                          <span className="text-gray-600">Provider:</span>
                          <span className="ml-2 text-gray-900">{patient.provider_no}</span>
                        </div>
                      </div>
                    </div>
                  ))}
                </div>
              </div>
            )}

            {currentStep === 'calling' && (
              <div className="bg-white rounded-xl shadow-lg p-6 border border-gray-100">
                <h2 className="text-xl font-bold text-gray-900 mb-6">Making Outbound Calls</h2>
                <div className="text-center py-12">
                  <div className="relative">
                    <PhoneCall className="w-16 h-16 text-purple-600 mx-auto mb-4 animate-pulse" />
                    <div className="absolute -top-1 -right-1 w-4 h-4 bg-green-400 rounded-full animate-ping"></div>
                  </div>
                  <p className="text-gray-600 mb-2">Initiating calls to patients using ElevenLabs AI...</p>
                  <p className="text-sm text-gray-500">This may take several minutes to complete.</p>
                  <div className="mt-6">
                    <div className="bg-gray-200 rounded-full h-2 max-w-md mx-auto">
                      <div className="bg-gradient-to-r from-purple-600 to-pink-600 h-2 rounded-full animate-pulse" style={{width: '60%'}}></div>
                    </div>
                  </div>
                </div>
              </div>
            )}

            {currentStep === 'history' && (
              <div className="space-y-6">
                {/* Call History */}
                <div className="bg-white rounded-xl shadow-lg p-6 border border-gray-100">
                  <h2 className="text-xl font-bold text-gray-900 mb-6">Call History</h2>
                  <div className="overflow-x-auto">
                    <table className="w-full">
                      <thead>
                        <tr className="border-b border-gray-200">
                          <th className="text-left py-3 text-sm font-medium text-gray-600">Date</th>
                          <th className="text-left py-3 text-sm font-medium text-gray-600">Patient</th>
                          <th className="text-left py-3 text-sm font-medium text-gray-600">Duration</th>
                          <th className="text-left py-3 text-sm font-medium text-gray-600">Messages</th>
                          <th className="text-left py-3 text-sm font-medium text-gray-600">Status</th>
                          <th className="text-left py-3 text-sm font-medium text-gray-600">Action</th>
                        </tr>
                      </thead>
                      <tbody>
                        {callHistory.map((call) => (
                          <tr key={call.id} className="border-b border-gray-100 hover:bg-gray-50">
                            <td className="py-3 text-sm text-gray-900">{call.date}</td>
                            <td className="py-3 text-sm text-gray-900">{call.patient}</td>
                            <td className="py-3 text-sm text-gray-900">{call.duration}</td>
                            <td className="py-3 text-sm text-gray-900">{call.messages}</td>
                            <td className="py-3">
                              <span className={`inline-flex items-center space-x-1 px-2 py-1 rounded-full text-xs font-medium ${getStatusColor(call.status)}`}>
                                {getStatusIcon(call.status)}
                                <span>{call.status}</span>
                              </span>
                            </td>
                            <td className="py-3">
                              <button
                                onClick={() => setSelectedCall(call)}
                                className="text-blue-600 hover:text-blue-800 text-sm font-medium"
                              >
                                View Details
                              </button>
                            </td>
                          </tr>
                        ))}
                      </tbody>
                    </table>
                  </div>
                </div>

                {/* Conversation Details */}
                {selectedCall && (
                  <div className="bg-white rounded-xl shadow-lg p-6 border border-gray-100">
                    <div className="flex items-center justify-between mb-6">
                      <h2 className="text-xl font-bold text-gray-900">Conversation Details</h2>
                      <button
                        onClick={() => setSelectedCall(null)}
                        className="text-gray-400 hover:text-gray-600"
                      >
                        <XCircle className="w-5 h-5" />
                      </button>
                    </div>
                    
                    <div className="grid grid-cols-1 lg:grid-cols-3 gap-6">
                      <div className="lg:col-span-2">
                        <h3 className="font-semibold text-gray-900 mb-3">Summary</h3>
                        <p className="text-gray-700 leading-relaxed">{mockConversation.summary}</p>
                      </div>
                      
                      <div>
                        <h3 className="font-semibold text-gray-900 mb-3">Metadata</h3>
                        <div className="space-y-2">
                          <div className="flex justify-between">
                            <span className="text-sm text-gray-600">Date:</span>
                            <span className="text-sm text-gray-900">{mockConversation.metadata.date}</span>
                          </div>
                          <div className="flex justify-between">
                            <span className="text-sm text-gray-600">Duration:</span>
                            <span className="text-sm text-gray-900">{mockConversation.metadata.duration}</span>
                          </div>
                          <div className="flex justify-between">
                            <span className="text-sm text-gray-600">Call Credits:</span>
                            <span className="text-sm text-gray-900">{mockConversation.metadata.callCredits}</span>
                          </div>
                          <div className="flex justify-between">
                            <span className="text-sm text-gray-600">LLM Credits:</span>
                            <span className="text-sm text-gray-900">{mockConversation.metadata.llmCredits}</span>
                          </div>
                          <div className="flex justify-between">
                            <span className="text-sm text-gray-600">Total Cost:</span>
                            <span className="text-sm text-gray-900">{mockConversation.metadata.totalCost}</span>
                          </div>
                        </div>
                      </div>
                    </div>
                  </div>
                )}
              </div>
            )}
          </div>
        </div>
      </div>
    </div>
  );
};

export default HealthcareCommunicationUI;
