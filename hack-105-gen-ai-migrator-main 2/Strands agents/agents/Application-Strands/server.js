const express = require('express');
const multer = require('multer');
const path = require('path');
const cors = require('cors');
const { v4: uuidv4 } = require('uuid');
require('dotenv').config();

// AWS SDK v3 imports
const { S3Client, PutObjectCommand, GetObjectCommand } = require('@aws-sdk/client-s3');
const { BedrockAgentRuntimeClient, InvokeAgentCommand } = require('@aws-sdk/client-bedrock-agent-runtime');
const { getSignedUrl } = require('@aws-sdk/s3-request-presigner');

const app = express();
const port = process.env.PORT || 3000;

// AWS Configuration
const awsConfig = {
    region: process.env.AWS_REGION || 'us-east-1'
};

const s3Client = new S3Client(awsConfig);
const bedrockClient = new BedrockAgentRuntimeClient(awsConfig);

// Middleware
app.use(cors());
app.use(express.json());
app.use(express.static('public'));

// Configure multer for file uploads
const storage = multer.memoryStorage();
const upload = multer({ storage: storage });

// Store session data (in production, use a proper session store)
const sessions = new Map();

// Routes
app.get('/', (req, res) => {
    res.sendFile(path.join(__dirname, 'public', 'index.html'));
});

// File upload endpoint
app.post('/api/upload', upload.single('assessmentFile'), async (req, res) => {
    try {
        if (!req.file) {
            return res.status(400).json({ error: 'No file uploaded' });
        }

        const sessionId = uuidv4();
        const fileName = 'assessment-output.json';
        
        // Parse the uploaded JSON to extract applications
        const assessmentData = JSON.parse(req.file.buffer.toString());
        
        // Upload to S3
        const uploadParams = {
            Bucket: process.env.S3_BUCKET_NAME,
            Key: fileName,
            Body: req.file.buffer,
            ContentType: 'application/json'
        };

        await s3Client.send(new PutObjectCommand(uploadParams));

        // Store session data
        sessions.set(sessionId, {
            assessmentData,
            applications: assessmentData.applications || [],
            uploadedAt: new Date()
        });

        res.json({
            success: true,
            sessionId,
            message: 'File uploaded successfully',
            applications: assessmentData.applications?.map(app => ({
                name: app.applicationName,
                id: app.applicationId
            })) || []
        });

    } catch (error) {
        console.error('Upload error:', error);
        res.status(500).json({ error: 'Failed to upload file: ' + error.message });
    }
});

// Bedrock agent query endpoint
app.post('/api/bedrock/query', async (req, res) => {
    try {
        const { sessionId, query, agentType } = req.body;
        
        if (!sessionId || !sessions.has(sessionId)) {
            return res.status(400).json({ error: 'Invalid session' });
        }

        // Use different agents based on type
        let agentId, agentAliasId;
        if (agentType === 'wave') {
            agentId = 'QSMABGEZKL';
            agentAliasId = 'MFUGDQMUGE';
        } else {
            agentId = 'AKTJ6NIYWQ';
            agentAliasId = 'XK609J7Q4A';
        }

        const invokeParams = {
            agentId: agentId,
            agentAliasId: agentAliasId,
            sessionId: sessionId,
            inputText: query
        };

        const command = new InvokeAgentCommand(invokeParams);
        const response = await bedrockClient.send(command);

        // Process the streaming response
        let fullResponse = '';
        if (response.completion) {
            for await (const chunk of response.completion) {
                if (chunk.chunk && chunk.chunk.bytes) {
                    const text = new TextDecoder().decode(chunk.chunk.bytes);
                    fullResponse += text;
                }
            }
        }

        res.json({
            success: true,
            response: fullResponse,
            sessionId
        });

    } catch (error) {
        console.error('Bedrock query error:', error);
        res.status(500).json({ error: 'Failed to query Bedrock agent: ' + error.message });
    }
});

// Create resources for all applications
app.post('/api/create-resources', async (req, res) => {
    try {
        const { sessionId } = req.body;
        console.log(`[${new Date().toISOString()}] Resource creation request received for session: ${sessionId}`);
        
        if (!sessionId || !sessions.has(sessionId)) {
            console.log(`Invalid session: ${sessionId}`);
            return res.status(400).json({ error: 'Invalid session' });
        }

        const sessionData = sessions.get(sessionId);
        
        // Check if resource creation is already in progress for this session
        if (sessionData.resourceCreationInProgress === true) {
            console.log(`Resource creation already in progress for session: ${sessionId}`);
            return res.status(409).json({ error: 'Resource creation already in progress' });
        }

        // Mark resource creation as in progress
        sessionData.resourceCreationInProgress = true;
        console.log(`Marked resource creation as in progress for session: ${sessionId}`);
        
        const applications = sessionData.applications;
        console.log(`Processing ${applications.length} applications for session: ${sessionId}`);

        const results = [];

        // Create resources for each application
        for (let i = 0; i < applications.length; i++) {
            const app = applications[i];
            console.log(`[${new Date().toISOString()}] Starting processing for application ${i + 1}/${applications.length}: ${app.applicationName}`);
            
            try {
                const query = `create resource for application '${app.applicationName}'`;
                console.log(`Making Bedrock query: "${query}"`);
                
                const invokeParams = {
                    agentId: process.env.BEDROCK_AGENT_ID,
                    agentAliasId: process.env.BEDROCK_AGENT_ALIAS_ID,
                    sessionId: sessionId,
                    inputText: query
                };

                const command = new InvokeAgentCommand(invokeParams);
                const response = await bedrockClient.send(command);

                let fullResponse = '';
                if (response.completion) {
                    for await (const chunk of response.completion) {
                        if (chunk.chunk && chunk.chunk.bytes) {
                            const text = new TextDecoder().decode(chunk.chunk.bytes);
                            fullResponse += text;
                        }
                    }
                }

                console.log(`[${new Date().toISOString()}] Successfully processed: ${app.applicationName}`);
                results.push({
                    applicationName: app.applicationName,
                    applicationId: app.applicationId,
                    success: true,
                    response: fullResponse
                });

                // Add 3-minute delay between queries (except for the last application)
                if (i < applications.length - 1) {
                    console.log(`[${new Date().toISOString()}] Waiting 2 seconds before processing next application...`);
                    await new Promise(resolve => setTimeout(resolve, 2 * 1000)); // 2 seconds
                }

            } catch (error) {
                console.error(`[${new Date().toISOString()}] Error processing ${app.applicationName}:`, error);
                results.push({
                    applicationName: app.applicationName,
                    applicationId: app.applicationId,
                    success: false,
                    error: error.message
                });

                // Add delay even on error (except for the last application)
                if (i < applications.length - 1) {
                    console.log(`[${new Date().toISOString()}] Waiting 2 seconds before processing next application (after error)...`);
                    await new Promise(resolve => setTimeout(resolve, 2 * 1000)); // 2 seconds
                }
            }
        }

        // Mark resource creation as completed
        sessionData.resourceCreationInProgress = false;
        console.log(`[${new Date().toISOString()}] All applications processed for session: ${sessionId}. Marked as completed.`);

        res.json({
            success: true,
            results,
            totalApplications: applications.length
        });

    } catch (error) {
        console.error(`[${new Date().toISOString()}] Create resources error:`, error);
        
        // Make sure to clear the in-progress flag on error
        const { sessionId } = req.body;
        if (sessionId && sessions.has(sessionId)) {
            sessions.get(sessionId).resourceCreationInProgress = false;
            console.log(`Cleared in-progress flag due to error for session: ${sessionId}`);
        }
        
        res.status(500).json({ error: 'Failed to create resources: ' + error.message });
    }
});

// Reset session context for new task
app.post('/api/reset-session', async (req, res) => {
    try {
        const { sessionId } = req.body;
        
        if (!sessionId || !sessions.has(sessionId)) {
            return res.status(400).json({ error: 'Invalid session' });
        }

        // Create new session ID to clear context
        const newSessionId = `${sessionId}-reset-${Date.now()}`;
        
        // Copy session data to new session
        const sessionData = sessions.get(sessionId);
        sessions.set(newSessionId, sessionData);
        
        res.json({
            success: true,
            newSessionId: newSessionId,
            message: 'Session context reset'
        });

    } catch (error) {
        console.error('Session reset error:', error);
        res.status(500).json({ error: 'Failed to reset session: ' + error.message });
    }
});

// Create CMF intake form
app.post('/api/create-cmf-form', async (req, res) => {
    try {
        const { sessionId } = req.body;
        
        if (!sessionId || !sessions.has(sessionId)) {
            return res.status(400).json({ error: 'Invalid session' });
        }

        // Execute the migration workflow orchestrator directly
        const { spawn } = require('child_process');
        const pythonProcess = spawn('python3', ['-c', `
import sys
import os
sys.path.append(os.path.join(os.path.dirname(__file__), '..'))
os.chdir('..')
from migration_workflow_orchestrator import create_cmf_intake_form
result = create_cmf_intake_form()
print(result)
        `], { cwd: __dirname });

        let output = '';
        let error = '';

        pythonProcess.stdout.on('data', (data) => {
            output += data.toString();
        });

        pythonProcess.stderr.on('data', (data) => {
            error += data.toString();
        });

        pythonProcess.on('close', (code) => {
            if (code === 0) {
                res.json({
                    success: true,
                    response: output.trim(),
                    message: 'CMF intake form creation completed'
                });
            } else {
                res.status(500).json({ 
                    error: `CMF creation failed: ${error || output}` 
                });
            }
        });

    } catch (error) {
        console.error('CMF form creation error:', error);
        res.status(500).json({ error: 'Failed to create CMF form: ' + error.message });
    }
});

// Get download link for CMF intake form
app.get('/api/download-cmf-form', async (req, res) => {
    try {
        const fileName = 'cmf-intake-form.xlsx';
        
        // Generate presigned URL for download
        const command = new GetObjectCommand({
            Bucket: process.env.S3_BUCKET_NAME,
            Key: fileName
        });

        const signedUrl = await getSignedUrl(s3Client, command, { expiresIn: 3600 }); // 1 hour

        res.json({
            success: true,
            downloadUrl: signedUrl,
            fileName: fileName
        });

    } catch (error) {
        console.error('Download link error:', error);
        res.status(500).json({ error: 'Failed to generate download link: ' + error.message });
    }
});

// Get session data
app.get('/api/session/:sessionId', (req, res) => {
    const { sessionId } = req.params;
    
    if (!sessions.has(sessionId)) {
        return res.status(404).json({ error: 'Session not found' });
    }

    const sessionData = sessions.get(sessionId);
    res.json({
        success: true,
        applications: sessionData.applications.map(app => ({
            name: app.applicationName,
            id: app.applicationId
        })),
        uploadedAt: sessionData.uploadedAt
    });
});

app.listen(port, () => {
    console.log(`AI Migrator App running on http://localhost:${port}`);
    console.log(`Make sure your AWS credentials are configured and you have access to:`);
    console.log(`- S3 bucket: ${process.env.S3_BUCKET_NAME}`);
    console.log(`- Bedrock agent: ${process.env.BEDROCK_AGENT_ID}`);
});
