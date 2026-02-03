#!/usr/bin/env python3
"""
Flask server for AI Migrator using Strands Agents
Replaces Bedrock agents with Strands agents
"""

from flask import Flask, request, jsonify, send_file, send_from_directory
from flask_cors import CORS
import json
import os
import uuid
import shutil
from pathlib import Path
import sys

# Add parent directory to path to import agents
sys.path.append('..')

from migration_workflow_orchestrator import migration_orchestrator
from migration_task_agent import list_available_tasks, get_task_requirements, execute_migration_task
from knowledge_base_retrieval_agent import query_knowledge_base

app = Flask(__name__)
CORS(app)

# Configuration
UPLOAD_FOLDER = 'uploads'
AGENTS_FOLDER = '../'  # Parent directory where agents are located
CMF_FORM_PATH = '../cmf-intake-form.xlsx'

# Ensure upload folder exists
os.makedirs(UPLOAD_FOLDER, exist_ok=True)

# Store session data (in production, use proper session store)
sessions = {}

@app.route('/')
def index():
    """Serve the main HTML page"""
    return send_from_directory('public', 'index.html')

@app.route('/<path:filename>')
def serve_static(filename):
    """Serve static files"""
    return send_from_directory('public', filename)

@app.route('/api/upload', methods=['POST'])
def upload_file():
    """Handle file upload and process assessment data"""
    try:
        if 'assessmentFile' not in request.files:
            return jsonify({'error': 'No file uploaded'}), 400
        
        file = request.files['assessmentFile']
        if file.filename == '':
            return jsonify({'error': 'No file selected'}), 400
        
        # Generate session ID
        session_id = str(uuid.uuid4())
        
        # Save file to agents folder
        agents_file_path = os.path.join(AGENTS_FOLDER, 'assessment-output.json')
        
        # Ensure the directory exists
        os.makedirs(os.path.dirname(agents_file_path), exist_ok=True)
        
        # Save the file
        file.save(agents_file_path)
        print(f"File saved to: {agents_file_path}")
        
        # Load and parse assessment data
        with open(agents_file_path, 'r') as f:
            assessment_data = json.load(f)
        
        # Extract applications
        applications = []
        if 'applications' in assessment_data:
            for app in assessment_data['applications']:
                applications.append({
                    'name': app.get('applicationName', 'Unknown'),
                    'id': app.get('applicationId', str(uuid.uuid4())),
                    'servers': len(app.get('servers', [])),
                    'wave': app.get('waveId', 'N/A')
                })
        
        # Store session data
        sessions[session_id] = {
            'assessment_data': assessment_data,
            'applications': applications,
            'file_path': agents_file_path
        }
        
        print(f"Session created: {session_id}")
        print(f"Applications found: {len(applications)}")
        
        return jsonify({
            'sessionId': session_id,
            'applications': applications,
            'message': 'File uploaded and processed successfully'
        }), 200
        
    except Exception as e:
        print(f"Upload error: {str(e)}")
        return jsonify({'error': f'Error processing file: {str(e)}'}), 500

@app.route('/api/strands/query', methods=['POST'])
def strands_query():
    """Handle knowledge base queries using Strands agents"""
    try:
        data = request.get_json()
        query = data.get('query', '')
        session_id = data.get('sessionId', '')
        
        if not query:
            return jsonify({'error': 'No query provided'}), 400
        
        # Use migration orchestrator for queries
        response = migration_orchestrator(query)
        
        # Convert response to string to avoid JSON serialization issues
        response_str = str(response) if response else "No response received"
        
        return jsonify({
            'response': response_str,
            'sessionId': session_id
        })
        
    except Exception as e:
        return jsonify({'error': f'Error processing query: {str(e)}'}), 500

@app.route('/api/create-resources', methods=['POST'])
def create_resources():
    """Create resources using Strands migration orchestrator"""
    try:
        data = request.get_json()
        session_id = data.get('sessionId', '')
        
        if session_id not in sessions:
            return jsonify({'error': 'Invalid session'}), 400
        
        session_data = sessions[session_id]
        applications = session_data['applications']
        
        # Change to agents directory for orchestrator to work properly
        original_cwd = os.getcwd()
        agents_dir = os.path.abspath(AGENTS_FOLDER)
        os.chdir(agents_dir)
        
        try:
            # Run workflow ONCE for ALL applications
            print(f"Processing {len(applications)} applications in single workflow...")
            
            # Use migration orchestrator to deploy infrastructure for all apps
            query = "Deploy infrastructure and update assessment file"
            response = migration_orchestrator(query)
            
            # Convert response to string to avoid JSON serialization issues
            response_str = str(response) if response else "Workflow completed"
            
            # Create success results for all applications
            results = []
            for app in applications:
                results.append({
                    'applicationName': app['name'],
                    'applicationId': app['id'],
                    'status': 'success',
                    'response': f"Infrastructure deployed successfully as part of batch workflow"
                })
            
            print(f"Successfully processed all {len(applications)} applications in single workflow")
        
        except Exception as error:
            print(f"Error in workflow: {error}")
            response_str = f"Workflow failed: {str(error)}"
            # Create error results for all applications
            results = []
            for app in applications:
                results.append({
                    'applicationName': app['name'],
                    'applicationId': app['id'],
                    'status': 'error',
                    'error': str(error)
                })
        
        finally:
            # Always restore original directory
            os.chdir(original_cwd)
        
        # Update session with results
        sessions[session_id]['resource_results'] = results
        
        return jsonify({
            'sessionId': session_id,
            'results': results,
            'message': 'Resource creation completed',
            'workflow_response': response_str
        })
        
    except Exception as e:
        print(f"Create resources error: {str(e)}")
        return jsonify({'error': f'Error creating resources: {str(e)}'}), 500

@app.route('/api/create-cmf-form', methods=['POST'])
def create_cmf_form():
    """Create CMF intake form using direct function call"""
    try:
        data = request.get_json()
        session_id = data.get('sessionId', '')
        
        if session_id not in sessions:
            return jsonify({'error': 'Invalid session'}), 400
        
        # Change to parent directory where the assessment file is located
        original_cwd = os.getcwd()
        parent_dir = os.path.abspath('..')
        os.chdir(parent_dir)
        
        try:
            # Import and call the function directly
            from migration_workflow_orchestrator import create_cmf_intake_form
            result = create_cmf_intake_form()
            
            # Check if form was created
            cmf_form_exists = os.path.exists('cmf-intake-form.xlsx')
            
            return jsonify({
                'sessionId': session_id,
                'success': cmf_form_exists,
                'response': str(result),
                'message': 'CMF intake form created successfully' if cmf_form_exists else 'Form creation failed'
            })
            
        finally:
            # Always restore original directory
            os.chdir(original_cwd)
        
    except Exception as e:
        return jsonify({'error': f'Error creating CMF form: {str(e)}'}), 500

@app.route('/api/download-cmf-form', methods=['GET'])
def download_cmf_form():
    """Download CMF intake form"""
    try:
        cmf_form_path = os.path.join(AGENTS_FOLDER, 'cmf-intake-form.xlsx')
        
        if not os.path.exists(cmf_form_path):
            return jsonify({'error': 'CMF form not found'}), 404
        
        return send_file(
            cmf_form_path,
            as_attachment=True,
            download_name='cmf-intake-form.xlsx',
            mimetype='application/vnd.openxmlformats-officedocument.spreadsheetml.sheet'
        )
        
    except Exception as e:
        return jsonify({'error': f'Error downloading form: {str(e)}'}), 500

@app.route('/api/migration-tasks', methods=['GET'])
def get_migration_tasks():
    """Get available migration tasks"""
    try:
        tasks_response = list_available_tasks()
        return jsonify({
            'tasks': tasks_response,
            'message': 'Available migration tasks retrieved'
        })
    except Exception as e:
        return jsonify({'error': f'Error getting tasks: {str(e)}'}), 500

@app.route('/api/migration-tasks/execute', methods=['POST'])
def execute_migration_task_api():
    """Execute a migration task using Strands agents"""
    try:
        data = request.get_json()
        task_type = data.get('task_type', '')
        wave_id = data.get('wave_id', '')
        action = data.get('action', '')
        
        if not task_type or not wave_id:
            return jsonify({'error': 'task_type and wave_id are required'}), 400
        
        # Create standardized query for Strands agent
        if action and task_type == 'mgn-actions':
            query = f"run {action} job for wave {wave_id}"
        else:
            # Convert task_type to readable format (e.g., verify-replication -> verify replication)
            readable_task = task_type.replace('-', ' ')
            query = f"run {readable_task} job for wave {wave_id}"
        
        # Use migration orchestrator (Strands agent)
        result = migration_orchestrator(query)
        
        # Convert response to string to avoid JSON serialization issues
        result_str = str(result) if result else "Task completed"
        
        return jsonify({
            'task_type': task_type,
            'wave_id': wave_id,
            'result': result_str,
            'message': 'Task executed successfully via Strands agent'
        })
        
    except Exception as e:
        return jsonify({'error': f'Error executing task: {str(e)}'}), 500

@app.route('/api/session/<session_id>', methods=['GET'])
def get_session(session_id):
    """Get session data"""
    try:
        if session_id not in sessions:
            return jsonify({'error': 'Session not found'}), 404
        
        session_data = sessions[session_id]
        
        return jsonify({
            'sessionId': session_id,
            'applications': session_data['applications'],
            'hasResults': 'resource_results' in session_data
        })
        
    except Exception as e:
        return jsonify({'error': f'Error getting session: {str(e)}'}), 500

@app.route('/api/reset-session', methods=['POST'])
def reset_session():
    """Reset session data"""
    try:
        data = request.get_json()
        session_id = data.get('sessionId', '')
        
        if session_id in sessions:
            del sessions[session_id]
        
        return jsonify({
            'message': 'Session reset successfully'
        })
        
    except Exception as e:
        return jsonify({'error': f'Error resetting session: {str(e)}'}), 500

if __name__ == '__main__':
    print("🚀 Starting AI Migrator with Strands Agents...")
    print("📁 Agents folder:", os.path.abspath(AGENTS_FOLDER))
    app.run(debug=True, host='0.0.0.0', port=3000)
