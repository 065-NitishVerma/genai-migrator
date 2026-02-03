class AIMigratorApp {
    constructor() {
        this.sessionId = null;
        this.applications = [];
        this.availableTasks = [];
        this.initializeEventListeners();
        this.loadMigrationTasks();
    }

    initializeEventListeners() {
        // File upload events
        document.getElementById('upload-btn').addEventListener('click', () => {
            document.getElementById('file-input').click();
        });

        document.getElementById('file-input').addEventListener('change', (e) => {
            this.handleFileSelection(e.target.files[0]);
        });

        document.getElementById('process-btn').addEventListener('click', () => {
            this.uploadFile();
        });

        // Resource creation
        document.getElementById('create-resources-btn').addEventListener('click', () => {
            this.createResources();
        });

        // CMF form creation
        document.getElementById('create-cmf-btn').addEventListener('click', () => {
            this.createCMFForm();
        });

        // Download
        document.getElementById('download-btn').addEventListener('click', () => {
            this.downloadCMFForm();
        });

        // Chat functionality
        document.getElementById('send-btn').addEventListener('click', () => {
            this.sendChatMessage();
        });

        document.getElementById('chat-input').addEventListener('keypress', (e) => {
            if (e.key === 'Enter') {
                this.sendChatMessage();
            }
        });

        // Migration task events
        this.initializeMigrationTaskEvents();
    }

    initializeMigrationTaskEvents() {
        // Wave tab switching
        document.querySelectorAll('.wave-tab').forEach(tab => {
            tab.addEventListener('click', (e) => {
                this.switchWave(e.target.dataset.wave);
            });
        });

        // Task buttons for all waves
        document.querySelectorAll('.btn-task').forEach(button => {
            button.addEventListener('click', (e) => {
                const taskType = e.target.dataset.task;
                const waveId = e.target.dataset.wave;
                
                if (taskType === 'mgn-actions') {
                    this.showMGNActionsModal(waveId);
                } else {
                    this.executeMigrationTask(taskType, waveId);
                }
            });
        });

        // Wave-specific chat
        document.querySelectorAll('.chat-send').forEach(button => {
            button.addEventListener('click', (e) => {
                const waveId = e.target.dataset.wave;
                this.sendWaveChatMessage(waveId);
            });
        });

        // Wave chat input enter key
        document.querySelectorAll('.chat-input').forEach(input => {
            input.addEventListener('keypress', (e) => {
                if (e.key === 'Enter') {
                    const waveId = e.target.id.split('-')[1]; // Extract wave number from ID
                    this.sendWaveChatMessage(waveId);
                }
            });
        });
    }

    switchWave(waveId) {
        // Update active tab
        document.querySelectorAll('.wave-tab').forEach(tab => {
            tab.classList.remove('active');
        });
        document.querySelector(`[data-wave="${waveId}"]`).classList.add('active');

        // Update active content
        document.querySelectorAll('.wave-content').forEach(content => {
            content.classList.remove('active');
        });
        document.getElementById(`wave-${waveId}-content`).classList.add('active');
    }

    async executeMigrationTask(taskType, waveId, action = null) {
        console.log(`🚀 Starting migration task: ${taskType} for wave ${waveId}`, action ? `with action: ${action}` : '');
        
        try {
            // Create the exact query that will be sent to Strands agent
            let taskQuery;
            if (action && taskType === 'mgn-actions') {
                taskQuery = `run ${action} job for wave ${waveId}`;
            } else {
                const readableTask = taskType.replace('-', ' ');
                taskQuery = `run ${readableTask} job for wave ${waveId}`;
            }
            
            // Debug: Check if messages container exists
            const messagesContainer = document.getElementById(`wave-${waveId}-messages`);
            console.log('Messages container found:', messagesContainer);
            console.log('Task query:', taskQuery);
            
            // Show the task query in wave chat
            if (messagesContainer) {
                this.addWaveChatMessage(messagesContainer, 'user', taskQuery);
                console.log('Added user message to chat');
            } else {
                console.error('Messages container not found for wave', waveId);
            }
            
            this.showProgress(`Executing ${taskType} for wave ${waveId}...`);
            
            const payload = {
                task_type: taskType,
                wave_id: waveId
            };
            
            if (action) {
                payload.action = action;
            }

            console.log('📤 Sending payload to server:', payload);

            const response = await fetch('/api/migration-tasks/execute', {
                method: 'POST',
                headers: {
                    'Content-Type': 'application/json'
                },
                body: JSON.stringify(payload)
            });

            const data = await response.json();
            console.log('Server response:', data);
            
            if (response.ok) {
                console.log(`✅ Task ${taskType} completed successfully for Wave ${waveId}!`);
                this.showSuccess(`Task ${taskType} completed successfully for Wave ${waveId}!`);
                
                // Show formatted response in wave chat
                if (messagesContainer) {
                    this.addWaveChatMessage(messagesContainer, 'assistant', data.result);
                    console.log('📝 Added assistant response to chat');
                }
            } else {
                console.error(`❌ Task failed: ${data.error}`);
                this.showError(`Task failed: ${data.error}`);
                
                // Show error in wave chat
                if (messagesContainer) {
                    this.addWaveChatMessage(messagesContainer, 'assistant', `❌ Task failed: ${data.error}`);
                }
            }
        } catch (error) {
            console.error('💥 Error executing task:', error);
            this.showError(`Error executing task: ${error.message}`);
            
            // Show error in wave chat
            const messagesContainer = document.getElementById(`wave-${waveId}-messages`);
            if (messagesContainer) {
                this.addWaveChatMessage(messagesContainer, 'assistant', `❌ Error executing task: ${error.message}`);
            }
        } finally {
            this.hideProgress();
            console.log(`🏁 Migration task ${taskType} for wave ${waveId} completed`);
        }
        }
    }

    showMGNActionsModal(waveId) {
        const actions = [
            'Start Cutover',
            'Start Test', 
            'Mark as Ready for Cutover',
            'Finalize Cutover',
            'Terminate Launched instances',
            'Disconnect from AWS',
            'Mark as archived'
        ];

        const modal = document.createElement('div');
        modal.className = 'modal';
        modal.innerHTML = `
            <div class="modal-content">
                <h3>Select MGN Action for Wave ${waveId}</h3>
                <select id="mgn-action-select" class="form-control">
                    ${actions.map(action => `<option value="${action}">${action}</option>`).join('')}
                </select>
                <div class="modal-buttons">
                    <button id="execute-mgn-action" class="btn btn-primary">Execute</button>
                    <button id="cancel-mgn-action" class="btn btn-secondary">Cancel</button>
                </div>
            </div>
        `;

        document.body.appendChild(modal);

        document.getElementById('execute-mgn-action').addEventListener('click', () => {
            const selectedAction = document.getElementById('mgn-action-select').value;
            this.executeMigrationTask('mgn-actions', waveId, selectedAction);
            document.body.removeChild(modal);
        });

        document.getElementById('cancel-mgn-action').addEventListener('click', () => {
            document.body.removeChild(modal);
        });
    }

    showTaskResult(result, waveId) {
        const resultContainer = document.getElementById(`wave-${waveId}-result`);
        if (resultContainer) {
            resultContainer.innerHTML = `
                <div class="task-result-content">
                    <h4>Task Output for Wave ${waveId}:</h4>
                    <pre>${result}</pre>
                </div>
            `;
            resultContainer.style.display = 'block';
        }
        
        // Also show result in wave chat
        const messagesContainer = document.getElementById(`wave-${waveId}-messages`);
        if (messagesContainer) {
            this.addWaveChatMessage(messagesContainer, 'assistant', `Task completed successfully!\n\n${result}`);
        }
    }

    async sendWaveChatMessage(waveId) {
        const inputElement = document.getElementById(`wave-${waveId}-input`);
        const messagesContainer = document.getElementById(`wave-${waveId}-messages`);
        const message = inputElement.value.trim();
        
        if (!message) return;

        // Add user message
        this.addWaveChatMessage(messagesContainer, 'user', message);
        inputElement.value = '';

        try {
            // Send to wave-specific session
            const response = await fetch('/api/strands/query', {
                method: 'POST',
                headers: {
                    'Content-Type': 'application/json'
                },
                body: JSON.stringify({
                    query: `Wave ${waveId}: ${message}`,
                    sessionId: `${this.sessionId}-wave-${waveId}`
                })
            });

            const data = await response.json();
            
            if (response.ok) {
                this.addWaveChatMessage(messagesContainer, 'assistant', data.response);
            } else {
                this.addWaveChatMessage(messagesContainer, 'assistant', `Error: ${data.error}`);
            }
        } catch (error) {
            this.addWaveChatMessage(messagesContainer, 'assistant', `Error: ${error.message}`);
        }
    }

    addWaveChatMessage(container, role, message) {
        const messageDiv = document.createElement('div');
        messageDiv.className = `chat-message ${role}`;
        messageDiv.innerHTML = `
            <div class="message-content">
                <strong>${role === 'user' ? 'You' : 'Assistant'}:</strong>
                <p>${message}</p>
            </div>
        `;
        container.appendChild(messageDiv);
        container.scrollTop = container.scrollHeight;
    }

    handleFileSelection(file) {
        if (!file) return;

        const fileInfo = document.getElementById('file-info');
        const processBtn = document.getElementById('process-btn');

        if (file.type !== 'application/json') {
            this.showError('Please select a JSON file');
            return;
        }

        fileInfo.innerHTML = `
            <i class="fas fa-file-alt"></i>
            <strong>Selected File:</strong> ${file.name}<br>
            <strong>Size:</strong> ${(file.size / 1024).toFixed(2)} KB<br>
            <strong>Type:</strong> ${file.type}
        `;
        fileInfo.style.display = 'block';
        processBtn.style.display = 'inline-block';
    }

    async uploadFile() {
        const fileInput = document.getElementById('file-input');
        const file = fileInput.files[0];

        if (!file) {
            this.showError('Please select a file first');
            return;
        }

        this.showLoading(true);

        try {
            const formData = new FormData();
            formData.append('assessmentFile', file);

            const response = await fetch('/api/upload', {
                method: 'POST',
                body: formData
            });

            const result = await response.json();

            if (response.ok && result.sessionId) {
                this.sessionId = result.sessionId;
                this.applications = result.applications;
                this.showApplications();
                this.hideSection('upload-section');
                console.log('File uploaded successfully!');
            } else {
                this.showError(result.error || 'Upload failed');
            }
        } catch (error) {
            this.showError('Upload failed: ' + error.message);
        } finally {
            this.showLoading(false);
        }
    }

    showApplications() {
        const section = document.getElementById('applications-section');
        const list = document.getElementById('applications-list');

        list.innerHTML = this.applications.map(app => `
            <div class="application-card">
                <h4><i class="fas fa-cube"></i> ${app.name}</h4>
                <p><strong>ID:</strong> ${app.id}</p>
                <p>Ready for resource creation</p>
            </div>
        `).join('');

        section.style.display = 'block';
    }

    async createResources() {
        if (!this.sessionId) {
            this.showError('No active session');
            return;
        }

        // Get button reference
        const createBtn = document.getElementById('create-resources-btn');
        
        // Prevent multiple simultaneous calls
        if (createBtn.disabled) {
            console.log('Resource creation already in progress, ignoring duplicate call');
            return;
        }

        // Disable button to prevent double-clicks
        createBtn.disabled = true;
        createBtn.innerHTML = '<i class="fas fa-spinner fa-spin"></i> Creating Resources...';

        this.showSection('progress-section');
        this.hideSection('applications-section');

        const progressFill = document.getElementById('progress-fill');
        const progressText = document.getElementById('progress-text');
        const progressDetails = document.getElementById('progress-details');

        progressText.textContent = 'Creating resources for applications...';
        progressDetails.innerHTML = '';

        try {
            console.log('Making API call to create resources for session:', this.sessionId);
            const response = await fetch('/api/create-resources', {
                method: 'POST',
                headers: {
                    'Content-Type': 'application/json'
                },
                body: JSON.stringify({ sessionId: this.sessionId })
            });

            console.log('API response status:', response.status);
            const result = await response.json();
            console.log('API response received:', result);

            if (response.status === 409) {
                this.showError('Resource creation is already in progress. Please wait for it to complete.');
                return;
            }

            if (response.ok && result.results) {
                // Simulate progress for each application
                let completed = 0;
                const total = result.results.length;
                console.log(`Processing ${total} application results`);

                for (const appResult of result.results) {
                    completed++;
                    const progress = (completed / total) * 100;
                    
                    progressFill.style.width = `${progress}%`;
                    progressText.textContent = `Processing ${appResult.applicationName}... (${completed}/${total})`;

                    const statusIcon = appResult.status === 'success' ? 'fas fa-check-circle' : 'fas fa-exclamation-circle';
                    const statusClass = appResult.status === 'success' ? 'success' : 'error';
                    
                    progressDetails.innerHTML += `
                        <div class="progress-item ${statusClass}">
                            <i class="${statusIcon}"></i>
                            <div>
                                <strong>${appResult.applicationName}</strong><br>
                                ${appResult.status === 'success' ? 'Resources created successfully' : 'Error: ' + appResult.error}
                            </div>
                        </div>
                    `;

                    // Simulate deployment time (5 minutes = 300 seconds, but we'll simulate faster)
                    await this.simulateDeployment(appResult.applicationName);
                }

                progressText.textContent = 'All resources created successfully!';
                
                // Show CMF section after a delay
                setTimeout(() => {
                    this.showSection('cmf-section');
                }, 2000);

            } else {
                console.error('API returned error:', result.error);
                this.showError(result.error || 'Failed to create resources');
            }
        } catch (error) {
            console.error('Error in createResources:', error);
            this.showError('Failed to create resources: ' + error.message);
        } finally {
            // Re-enable button (though it should be hidden by now)
            createBtn.disabled = false;
            createBtn.innerHTML = '<i class="fas fa-rocket"></i> Create Resources';
        }
    }

    async simulateDeployment(appName) {
        // Simulate 5-minute deployment with progress updates
        const steps = 10;
        const stepDelay = 500; // 500ms per step (total 5 seconds to simulate)

        for (let i = 0; i < steps; i++) {
            await new Promise(resolve => setTimeout(resolve, stepDelay));
            
            // Update progress text to show deployment progress
            const progressText = document.getElementById('progress-text');
            const deploymentProgress = Math.round((i + 1) / steps * 100);
            progressText.textContent = `Deploying ${appName}... ${deploymentProgress}% complete`;
        }
    }

    async createCMFForm() {
        if (!this.sessionId) {
            this.showError('No active session');
            return;
        }

        const createBtn = document.getElementById('create-cmf-btn');
        const statusDiv = document.getElementById('cmf-status');

        createBtn.disabled = true;
        createBtn.innerHTML = '<i class="fas fa-spinner fa-spin"></i> Creating Form...';
        
        statusDiv.innerHTML = '<p><i class="fas fa-info-circle"></i> Creating CMF intake form...</p>';
        statusDiv.style.display = 'block';

        try {
            const response = await fetch('/api/create-cmf-form', {
                method: 'POST',
                headers: {
                    'Content-Type': 'application/json'
                },
                body: JSON.stringify({ sessionId: this.sessionId })
            });

            const result = await response.json();

            if (response.ok && result.success) {
                statusDiv.innerHTML = `
                    <div style="background: #f0fff4; border: 1px solid #9ae6b4; padding: 15px; border-radius: 8px; color: #276749;">
                        <i class="fas fa-check-circle"></i> CMF intake form created successfully!
                    </div>
                `;
                
                this.showSection('download-section');
            } else {
                throw new Error(result.error || 'Failed to create CMF form');
            }
        } catch (error) {
            console.error('Error creating CMF form:', error);
            statusDiv.innerHTML = `
                <div style="background: #fff5f5; border: 1px solid #feb2b2; padding: 15px; border-radius: 8px; color: #c53030;">
                    <i class="fas fa-exclamation-circle"></i> Error: ${error.message}
                </div>
            `;
        } finally {
            createBtn.disabled = false;
            createBtn.innerHTML = '<i class="fas fa-file-plus"></i> Create CMF Intake Form';
        }
    }

    async downloadCMFForm() {
        try {
            const response = await fetch('/api/download-cmf-form');
            
            if (response.ok) {
                // Get the filename from the response headers or use default
                const filename = 'cmf-intake-form.xlsx';
                
                // Create blob from response
                const blob = await response.blob();
                
                // Create download link
                const link = document.createElement('a');
                link.href = window.URL.createObjectURL(blob);
                link.download = filename;
                document.body.appendChild(link);
                link.click();
                document.body.removeChild(link);
                
                // Clean up the blob URL
                window.URL.revokeObjectURL(link.href);
                
                console.log('Download started! Check your downloads folder.');
                
                // Show waves and chat sections after successful download
                this.showSection('waves-section');
                this.showSection('chat-section');
            } else {
                this.showError('Failed to download CMF form');
            }
        } catch (error) {
            this.showError('Download failed: ' + error.message);
        }
    }

    async sendChatMessage() {
        const input = document.getElementById('chat-input');
        const message = input.value.trim();

        if (!message || !this.sessionId) return;

        const messagesContainer = document.getElementById('chat-messages');
        
        // Add user message
        this.addChatMessage('user', message);
        input.value = '';

        // Add loading message
        const loadingId = 'loading-' + Date.now();
        this.addChatMessage('assistant', '<i class="fas fa-spinner fa-spin"></i> Thinking...', loadingId);

        try {
            const response = await fetch('/api/strands/query', {
                method: 'POST',
                headers: {
                    'Content-Type': 'application/json'
                },
                body: JSON.stringify({
                    sessionId: this.sessionId,
                    query: message,
                    agentType: 'general'
                })
            });

            const result = await response.json();

            // Remove loading message
            const loadingElement = document.getElementById(loadingId);
            if (loadingElement) {
                loadingElement.remove();
            }

            if (response.ok && result.response) {
                this.addChatMessage('assistant', result.response);
            } else {
                this.addChatMessage('system', 'Error: ' + (result.error || 'Failed to get response'));
            }
        } catch (error) {
            // Remove loading message
            const loadingElement = document.getElementById(loadingId);
            if (loadingElement) {
                loadingElement.remove();
            }
            
            this.addChatMessage('system', 'Error: ' + error.message);
        }
    }

    showWavesSection() {
        const wavesContainer = document.getElementById('waves-container');
        const waves = ['Wave 1', 'Wave 2', 'Wave 3'];
        
        const generalActions = [
            'Check MGN Prerequisites',
            'Copy Post Launch Scripts',
            'Verify Replication Status',
            'Verify Instance Status',
            'Get Target Instance IP',
            'Verify Target Server Connection',
            'Post Cutover Validation',
            'Install MGN Agents'
        ];

        const mgnActions = [
            'Start replication',
            'Stop replication',
            'Pause replication',
            'Resume replication',
            'Validate Launch Template',
            'Launch Test Instances',
            'Mark as Ready for Cutover',
            'Launch Cutover Instances',
            'Finalize Cutover',
            'Revert to ready for testing',
            'Revert to ready for cutover',
            'Terminate Launched instances',
            'Disconnect from AWS',
            'Mark as archived'
        ];

        wavesContainer.innerHTML = waves.map((wave, index) => `
            <div class="wave-container">
                <div class="wave-header" onclick="app.toggleWave(${index})">
                    <span><i class="fas fa-layer-group"></i> ${wave}</span>
                    <i class="fas fa-chevron-down"></i>
                </div>
                <div class="wave-content" id="wave-content-${index}">
                    <div class="mgn-actions">
                        <h4><i class="fas fa-tasks"></i> General Actions</h4>
                        <div class="action-buttons">
                            ${generalActions.map(action => `
                                <button class="btn btn-action" onclick="app.performAction('${action}', '${wave}')">
                                    ${action}
                                </button>
                            `).join('')}
                        </div>
                        
                        <h4><i class="fas fa-cogs"></i> MGN Actions</h4>
                        <div class="action-buttons">
                            ${mgnActions.map(action => `
                                <button class="btn btn-action" onclick="app.performMGNAction('${action}', '${wave}')">
                                    ${action}
                                </button>
                            `).join('')}
                        </div>
                    </div>
                    
                    <div class="wave-chat">
                        <h4><i class="fas fa-comment-dots"></i> Wave Chat</h4>
                        <div class="wave-chat-messages" id="wave-chat-${index}"></div>
                        <div class="wave-chat-input">
                            <input type="text" placeholder="Ask about ${wave}..." id="wave-input-${index}" onkeypress="if(event.key==='Enter') app.sendWaveMessage(${index})">
                            <button class="btn btn-primary" onclick="app.sendWaveMessage(${index})">
                                <i class="fas fa-paper-plane"></i>
                            </button>
                        </div>
                    </div>
                </div>
            </div>
        `).join('');

        this.showSection('waves-section');
    }

    toggleWave(index) {
        const content = document.getElementById(`wave-content-${index}`);
        content.classList.toggle('active');
    }

    async performAction(action, wave) {
        const query = `${action} for ${wave}`;
        await this.sendWaveQuery(query, wave);
    }

    async performMGNAction(action, wave) {
        const query = `Perform MGN-Action '${action}' for ${wave}`;
        await this.sendWaveQuery(query, wave);
    }

    async sendWaveQuery(query, wave) {
        const waveIndex = parseInt(wave.split(' ')[1]) - 1;
        const messagesContainer = document.getElementById(`wave-chat-${waveIndex}`);
        
        this.addWaveMessage(waveIndex, 'user', query);
        const loadingId = `wave-loading-${Date.now()}`;
        this.addWaveMessage(waveIndex, 'assistant', '<i class="fas fa-spinner fa-spin"></i> Processing...', loadingId);

        try {
            const response = await fetch('/api/strands/query', {
                method: 'POST',
                headers: {
                    'Content-Type': 'application/json'
                },
                body: JSON.stringify({
                    sessionId: this.sessionId,
                    query: query,
                    agentType: 'wave'
                })
            });

            const result = await response.json();
            
            const loadingElement = document.getElementById(loadingId);
            if (loadingElement) {
                loadingElement.remove();
            }

            if (result.success) {
                this.addWaveMessage(waveIndex, 'assistant', result.response);
            } else {
                this.addWaveMessage(waveIndex, 'system', 'Error: ' + (result.error || 'Failed to get response'));
            }
        } catch (error) {
            const loadingElement = document.getElementById(loadingId);
            if (loadingElement) {
                loadingElement.remove();
            }
            this.addWaveMessage(waveIndex, 'system', 'Error: ' + error.message);
        }
    }

    async sendWaveMessage(waveIndex) {
        const input = document.getElementById(`wave-input-${waveIndex}`);
        const message = input.value.trim();
        if (!message) return;

        const wave = `Wave ${waveIndex + 1}`;
        input.value = '';
        await this.sendWaveQuery(message, wave);
    }

    addWaveMessage(waveIndex, type, content, id = null) {
        const messagesContainer = document.getElementById(`wave-chat-${waveIndex}`);
        const messageDiv = document.createElement('div');
        messageDiv.className = `message ${type}`;
        if (id) messageDiv.id = id;
        messageDiv.innerHTML = content;
        messagesContainer.appendChild(messageDiv);
        messagesContainer.scrollTop = messagesContainer.scrollHeight;
    }

    addChatMessage(type, content, id = null) {
        const messagesContainer = document.getElementById('chat-messages');
        const messageDiv = document.createElement('div');
        messageDiv.className = `message ${type}`;
        if (id) messageDiv.id = id;
        messageDiv.innerHTML = content;
        messagesContainer.appendChild(messageDiv);
        messagesContainer.scrollTop = messagesContainer.scrollHeight;
    }

    showProgress(message) {
        const progressSection = document.getElementById('progress-section');
        const progressText = document.getElementById('progress-text');
        
        if (progressSection && progressText) {
            progressText.textContent = message;
            progressSection.style.display = 'block';
        }
    }

    hideProgress() {
        const progressSection = document.getElementById('progress-section');
        if (progressSection) {
            progressSection.style.display = 'none';
        }
    }

    showSuccess(message) {
        console.log('Success:', message);
        // Removed alert popup - just log to console
    }

    showError(message) {
        console.error('Error:', message);
        alert('Error: ' + message);
    }

    showSection(sectionId) {
        document.getElementById(sectionId).style.display = 'block';
    }

    hideSection(sectionId) {
        document.getElementById(sectionId).style.display = 'none';
    }

    showLoading(show) {
        document.getElementById('loading-overlay').style.display = show ? 'flex' : 'none';
    }
}

// Initialize the application when the page loads
let app;
document.addEventListener('DOMContentLoaded', () => {
    app = new AIMigratorApp();
});
