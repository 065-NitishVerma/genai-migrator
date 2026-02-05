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

const APP_DIR = __dirname;
const AGENTS_DIR = path.resolve(__dirname, '..');
const PYTHON_CMD = process.env.PYTHON_CMD || 'python';

// AWS Configuration
const awsConfig = {
    region: process.env.AWS_REGION || 'us-east-1'
};

const s3Client = new S3Client(awsConfig);
const bedrockClient = new BedrockAgentRuntimeClient(awsConfig);

// Agent IDs (default to existing values for compatibility)
const BEDROCK_AGENT_ID_DEFAULT = process.env.BEDROCK_AGENT_ID_DEFAULT || 'AKTJ6NIYWQ';
const BEDROCK_AGENT_ALIAS_DEFAULT = process.env.BEDROCK_AGENT_ALIAS_DEFAULT || 'XK609J7Q4A';
const BEDROCK_AGENT_ID_WAVE = process.env.BEDROCK_AGENT_ID_WAVE || 'QSMABGEZKL';
const BEDROCK_AGENT_ALIAS_WAVE = process.env.BEDROCK_AGENT_ALIAS_WAVE || 'MFUGDQMUGE';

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
    res.sendFile(path.join(APP_DIR, 'public', 'index.html'));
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
            applications: assessmentData.applications?.map(appItem => ({
                name: appItem.applicationName,
                id: appItem.applicationId
            })) || []
        });

    } catch (error) {
        console.error('[ERROR] Upload error:', error);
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

        let agentId;
        let agentAliasId;
        if (agentType === 'wave') {
            agentId = BEDROCK_AGENT_ID_WAVE;
            agentAliasId = BEDROCK_AGENT_ALIAS_WAVE;
        } else {
            agentId = BEDROCK_AGENT_ID_DEFAULT;
            agentAliasId = BEDROCK_AGENT_ALIAS_DEFAULT;
        }

        const invokeParams = {
            agentId,
            agentAliasId,
            sessionId,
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

        res.json({
            success: true,
            response: fullResponse,
            sessionId
        });

    } catch (error) {
        console.error('[ERROR] Bedrock query error:', error);
        res.status(500).json({ error: 'Failed to query Bedrock agent: ' + error.message });
    }
});

// Create resources for all applications
app.post('/api/create-resources', async (req, res) => {
    try {
        const { sessionId } = req.body;
        console.log(`[INFO] Resource creation request received for session: ${sessionId}`);

        if (!sessionId || !sessions.has(sessionId)) {
            console.log(`[WARN] Invalid session: ${sessionId}`);
            return res.status(400).json({ error: 'Invalid session' });
        }

        const sessionData = sessions.get(sessionId);

        if (sessionData.resourceCreationInProgress === true) {
            console.log(`[WARN] Resource creation already in progress for session: ${sessionId}`);
            return res.status(409).json({ error: 'Resource creation already in progress' });
        }

        sessionData.resourceCreationInProgress = true;
        console.log(`[INFO] Marked resource creation in progress for session: ${sessionId}`);

        const applications = sessionData.applications;
        console.log(`[INFO] Processing ${applications.length} applications for session: ${sessionId}`);

        const results = [];

        for (let i = 0; i < applications.length; i++) {
            const appItem = applications[i];
            console.log(`[INFO] Processing application ${i + 1}/${applications.length}: ${appItem.applicationName}`);

            try {
                const query = `create resource for application '${appItem.applicationName}'`;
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

                results.push({
                    applicationName: appItem.applicationName,
                    applicationId: appItem.applicationId,
                    success: true,
                    response: fullResponse
                });

                if (i < applications.length - 1) {
                    await new Promise(resolve => setTimeout(resolve, 2 * 1000));
                }

            } catch (error) {
                console.error(`[ERROR] Error processing ${appItem.applicationName}:`, error);
                results.push({
                    applicationName: appItem.applicationName,
                    applicationId: appItem.applicationId,
                    success: false,
                    error: error.message
                });

                if (i < applications.length - 1) {
                    await new Promise(resolve => setTimeout(resolve, 2 * 1000));
                }
            }
        }

        sessionData.resourceCreationInProgress = false;
        console.log(`[INFO] All applications processed for session: ${sessionId}`);

        res.json({
            success: true,
            results,
            totalApplications: applications.length
        });

    } catch (error) {
        console.error('[ERROR] Create resources error:', error);

        const { sessionId } = req.body;
        if (sessionId && sessions.has(sessionId)) {
            sessions.get(sessionId).resourceCreationInProgress = false;
            console.log(`[INFO] Cleared in-progress flag due to error for session: ${sessionId}`);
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

        const newSessionId = `${sessionId}-reset-${Date.now()}`;
        const sessionData = sessions.get(sessionId);
        sessions.set(newSessionId, sessionData);

        res.json({
            success: true,
            newSessionId: newSessionId,
            message: 'Session context reset'
        });

    } catch (error) {
        console.error('[ERROR] Session reset error:', error);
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

        const { spawn } = require('child_process');
        const pythonProcess = spawn(PYTHON_CMD, ['-c', `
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
        console.error('[ERROR] CMF form creation error:', error);
        res.status(500).json({ error: 'Failed to create CMF form: ' + error.message });
    }
});

// Get download link for CMF intake form
app.get('/api/download-cmf-form', async (req, res) => {
    try {
        const fileName = 'cmf-intake-form.xlsx';

        const command = new GetObjectCommand({
            Bucket: process.env.S3_BUCKET_NAME,
            Key: fileName
        });

        const signedUrl = await getSignedUrl(s3Client, command, { expiresIn: 3600 });

        res.json({
            success: true,
            downloadUrl: signedUrl,
            fileName: fileName
        });

    } catch (error) {
        console.error('[ERROR] Download link error:', error);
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
        applications: sessionData.applications.map(appItem => ({
            name: appItem.applicationName,
            id: appItem.applicationId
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
