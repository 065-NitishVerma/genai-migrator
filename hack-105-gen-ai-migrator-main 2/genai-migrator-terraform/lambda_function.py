import json
import boto3
import os
import tempfile
import subprocess
from urllib.parse import unquote_plus

s3 = boto3.client('s3')
bedrock_agent = boto3.client('bedrock-agent')

def lambda_handler(event, context):
    """
    Lambda function triggered by S3 upload to process assessment files
    Creates RAG documents and updates Knowledge Base
    """
    
    try:
        # Get S3 event details
        bucket = event['Records'][0]['s3']['bucket']['name']
        key = unquote_plus(event['Records'][0]['s3']['object']['key'])
        
        print(f"Processing file: s3://{bucket}/{key}")
        
        # Download assessment file
        with tempfile.TemporaryDirectory() as temp_dir:
            assessment_file = os.path.join(temp_dir, 'assessment-output.json')
            s3.download_file(bucket, key, assessment_file)
            
            # Create RAG documents using the script
            rag_dir = create_rag_documents(assessment_file, temp_dir)
            
            if rag_dir and os.path.exists(rag_dir):
                # Upload RAG documents to knowledge base bucket
                uploaded_files = upload_rag_documents(rag_dir)
                
                # Trigger knowledge base ingestion
                trigger_kb_ingestion()
                
                return {
                    'statusCode': 200,
                    'body': json.dumps({
                        'message': 'RAG documents created and uploaded successfully',
                        'uploaded_files': uploaded_files,
                        'knowledge_base_updated': True
                    })
                }
            else:
                raise Exception("Failed to create RAG documents")
                
    except Exception as e:
        print(f"Error processing file: {str(e)}")
        return {
            'statusCode': 500,
            'body': json.dumps({
                'error': str(e)
            })
        }

def create_rag_documents(assessment_file, temp_dir):
    """Create RAG documents using the create_rag_documents_fixed.py logic"""
    
    # Inline RAG document creation (simplified version)
    with open(assessment_file, 'r') as f:
        assessment_data = json.load(f)
    
    rag_dir = os.path.join(temp_dir, 'rag-documents')
    os.makedirs(rag_dir, exist_ok=True)
    
    documents = []
    
    # Create server documents
    for app in assessment_data['applications']:
        for server in app['servers']:
            server_doc = create_server_document(server, app)
            
            filename = f"server_{server['serverId']}_{server['serverName']}.json"
            filepath = os.path.join(rag_dir, filename)
            
            with open(filepath, 'w') as f:
                json.dump(server_doc, f, indent=2)
            
            documents.append(server_doc)
    
    # Create application documents
    for app in assessment_data['applications']:
        app_doc = create_application_document(app, app['servers'])
        
        filename = f"application_{app['applicationId']}_{app['applicationName'].replace('-', '_')}.json"
        filepath = os.path.join(rag_dir, filename)
        
        with open(filepath, 'w') as f:
            json.dump(app_doc, f, indent=2)
        
        documents.append(app_doc)
    
    return rag_dir

def create_server_document(server, app_info):
    """Create server document for RAG"""
    target_account = server['target_accounts'][0]
    vpc_config = target_account['vpc']
    
    return {
        "document_type": "server_migration_profile",
        "server_id": server['serverId'],
        "server_name": server['serverName'],
        "content": f"""# Server Migration Profile: {server['serverName']}

## Basic Information
- Server Name: {server['serverName']}
- Server ID: {server['serverId']}
- Application: {app_info['applicationName']}
- Environment: {server['env']}
- Migration Wave: {server['waveId']}

## Technical Specifications
- Operating System: {server['os']} ({server['server_os_version']})
- Instance Type: {server['instance_type']}
- Private IP: {server['privateIpAddress']}

## Infrastructure Details
- Target Account: {target_account['accountId']}
- VPC: {vpc_config['vpcId']}
- Security Group ID: {vpc_config['securityGroup'].get('sg-id', 'Not deployed')}
- ALB DNS: {vpc_config['alb'].get('alb-DNS', 'Not deployed')}

## Keywords
server migration, {server['serverName']}, {app_info['applicationName']}, {server['waveId']}, {server['os']}, {server['instance_type']}""",
        "metadata": {
            "server_name": server['serverName'],
            "server_id": server['serverId'],
            "application_name": app_info['applicationName'],
            "wave_id": server['waveId'],
            "target_account": target_account['accountId'],
            "document_type": "server_profile"
        }
    }

def create_application_document(app_info, servers):
    """Create application document for RAG"""
    server_names = [server['serverName'] for server in servers]
    
    return {
        "document_type": "application_migration_profile",
        "application_id": app_info['applicationId'],
        "application_name": app_info['applicationName'],
        "content": f"""# Application Migration Profile: {app_info['applicationName']}

## Application Overview
- Application Name: {app_info['applicationName']}
- Application ID: {app_info['applicationId']}
- Total Servers: {len(servers)}
- Server List: {', '.join(server_names)}

## Server Details
""" + '\n'.join([f"- {server['serverName']}: {server['instance_type']} ({server['waveId']})" for server in servers]) + f"""

## Keywords
application migration, {app_info['applicationName']}, {app_info['applicationId']}, {', '.join(server_names)}""",
        "metadata": {
            "application_name": app_info['applicationName'],
            "application_id": app_info['applicationId'],
            "server_count": len(servers),
            "servers": server_names,
            "document_type": "application_profile"
        }
    }

def upload_rag_documents(rag_dir):
    """Upload RAG documents to knowledge base S3 bucket"""
    rag_bucket = os.environ['RAG_BUCKET']
    uploaded_files = []
    
    for filename in os.listdir(rag_dir):
        if filename.endswith('.json'):
            file_path = os.path.join(rag_dir, filename)
            s3_key = f"rag-documents/{filename}"
            
            s3.upload_file(file_path, rag_bucket, s3_key)
            uploaded_files.append(f"s3://{rag_bucket}/{s3_key}")
    
    return uploaded_files

def trigger_kb_ingestion():
    """Trigger Bedrock Knowledge Base ingestion job"""
    kb_id = os.environ['KB_ID']
    ds_id = os.environ['DS_ID']
    
    response = bedrock_agent.start_ingestion_job(
        knowledgeBaseId=kb_id,
        dataSourceId=ds_id
    )
    
    print(f"Started ingestion job: {response['ingestionJob']['ingestionJobId']}")
    return response
