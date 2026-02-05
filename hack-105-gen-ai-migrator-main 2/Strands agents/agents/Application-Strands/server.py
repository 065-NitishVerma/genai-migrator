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
from pathlib import Path
import sys
import logging

# Add parent directory to path to import agents
BASE_DIR = Path(__file__).resolve().parent
AGENTS_DIR = BASE_DIR.parent
sys.path.append(str(AGENTS_DIR))

from migration_workflow_orchestrator import migration_orchestrator
from migration_task_agent import list_available_tasks
from knowledge_base_retrieval_agent import query_knowledge_base

app = Flask(__name__)
CORS(app)

logging.basicConfig(level=logging.INFO, format="%(asctime)s | %(levelname)s | %(message)s")
logger = logging.getLogger(__name__)

# Configuration
UPLOAD_FOLDER = BASE_DIR / "uploads"
CMF_FORM_PATH = AGENTS_DIR / "cmf-intake-form.xlsx"

UPLOAD_FOLDER.mkdir(parents=True, exist_ok=True)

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
        agents_file_path = AGENTS_DIR / 'assessment-output.json'
        agents_file_path.parent.mkdir(parents=True, exist_ok=True)

        file.save(str(agents_file_path))
        logger.info("File saved to: %s", agents_file_path)

        # Load and parse assessment data
        with open(agents_file_path, 'r') as f:
            assessment_data = json.load(f)

        # Extract applications
        applications = []
        if 'applications' in assessment_data:
            for app_item in assessment_data['applications']:
                applications.append({
                    'name': app_item.get('applicationName', 'Unknown'),
                    'id': app_item.get('applicationId', str(uuid.uuid4())),
                    'servers': len(app_item.get('servers', [])),
                    'wave': app_item.get('waveId', 'N/A')
                })

        # Store session data
        sessions[session_id] = {
            'assessment_data': assessment_data,
            'applications': applications,
            'file_path': str(agents_file_path)
        }

        logger.info("Session created: %s", session_id)
        logger.info("Applications found: %d", len(applications))

        return jsonify({
            'sessionId': session_id,
            'applications': applications,
            'message': 'File uploaded and processed successfully'
        }), 200

    except Exception as e:
        logger.exception("Upload error")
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

        response = migration_orchestrator(query)
        response_str = str(response) if response else "No response received"

        return jsonify({
            'response': response_str,
            'sessionId': session_id
        })

    except Exception as e:
        logger.exception("Query error")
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
        os.chdir(str(AGENTS_DIR))

        try:
            logger.info("Processing %d applications in single workflow", len(applications))

            query = "Deploy infrastructure and update assessment file"
            response = migration_orchestrator(query)
            response_str = str(response) if response else "Workflow completed"

            results = []
            for app_item in applications:
                results.append({
                    'applicationName': app_item['name'],
                    'applicationId': app_item['id'],
                    'status': 'success',
                    'response': "Infrastructure deployed successfully as part of batch workflow"
                })

            logger.info("Successfully processed all %d applications", len(applications))

        except Exception as error:
            logger.exception("Error in workflow")
            response_str = f"Workflow failed: {str(error)}"
            results = []
            for app_item in applications:
                results.append({
                    'applicationName': app_item['name'],
                    'applicationId': app_item['id'],
                    'status': 'error',
                    'error': str(error)
                })

        finally:
            os.chdir(original_cwd)

        sessions[session_id]['resource_results'] = results

        return jsonify({
            'sessionId': session_id,
            'results': results,
            'message': 'Resource creation completed',
            'workflow_response': response_str
        })

    except Exception as e:
        logger.exception("Create resources error")
        return jsonify({'error': f'Error creating resources: {str(e)}'}), 500


@app.route('/api/create-cmf-form', methods=['POST'])
def create_cmf_form():
    """Create CMF intake form using direct function call"""
    try:
        data = request.get_json()
        session_id = data.get('sessionId', '')

        if session_id not in sessions:
            return jsonify({'error': 'Invalid session'}), 400

        original_cwd = os.getcwd()
        os.chdir(str(AGENTS_DIR))

        try:
            from migration_workflow_orchestrator import create_cmf_intake_form
            result = create_cmf_intake_form()

            cmf_form_exists = CMF_FORM_PATH.exists()

            return jsonify({
                'sessionId': session_id,
                'success': cmf_form_exists,
                'response': str(result),
                'message': 'CMF intake form created successfully' if cmf_form_exists else 'Form creation failed'
            })

        finally:
            os.chdir(original_cwd)

    except Exception as e:
        logger.exception("Create CMF form error")
        return jsonify({'error': f'Error creating CMF form: {str(e)}'}), 500


@app.route('/api/download-cmf-form', methods=['GET'])
def download_cmf_form():
    """Download CMF intake form"""
    try:
        if not CMF_FORM_PATH.exists():
            return jsonify({'error': 'CMF form not found'}), 404

        return send_file(
            str(CMF_FORM_PATH),
            as_attachment=True,
            download_name='cmf-intake-form.xlsx',
            mimetype='application/vnd.openxmlformats-officedocument.spreadsheetml.sheet'
        )

    except Exception as e:
        logger.exception("Download CMF form error")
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
        logger.exception("Get migration tasks error")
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

        if action and task_type == 'mgn-actions':
            query = f"run {action} job for wave {wave_id}"
        else:
            readable_task = task_type.replace('-', ' ')
            query = f"run {readable_task} job for wave {wave_id}"

        result = migration_orchestrator(query)
        result_str = str(result) if result else "Task completed"

        return jsonify({
            'task_type': task_type,
            'wave_id': wave_id,
            'result': result_str,
            'message': 'Task executed successfully via Strands agent'
        })

    except Exception as e:
        logger.exception("Execute migration task error")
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
        logger.exception("Get session error")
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
        logger.exception("Reset session error")
        return jsonify({'error': f'Error resetting session: {str(e)}'}), 500


if __name__ == '__main__':
    logger.info("Starting AI Migrator with Strands Agents...")
    logger.info("Agents folder: %s", AGENTS_DIR)
    app.run(debug=True, host='0.0.0.0', port=3000)
