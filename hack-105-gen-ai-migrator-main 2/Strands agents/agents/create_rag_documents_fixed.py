#!/usr/bin/env python3
"""
Create Individual Server Documents for RAG (Fixed Version)
Generates separate documents for each server optimized for vector search
"""

import json
import os
from datetime import datetime

def load_assessment_data():
    """Load the assessment output JSON file"""
    with open('assessment-output.json', 'r') as f:
        return json.load(f)

def create_server_document(server, app_info):
    """Create a comprehensive document for a single server"""
    target_account = server['target_accounts'][0]
    vpc_config = target_account['vpc']
    
    # Create a rich, contextual document
    doc = {
        "document_type": "server_migration_profile",
        "server_id": server['serverId'],
        "server_name": server['serverName'],
        "content": f"""# Server Migration Profile: {server['serverName']}

## Basic Information
- **Server Name**: {server['serverName']}
- **Server ID**: {server['serverId']}
- **Application**: {app_info['applicationName']} ({app_info['applicationId']})
- **Environment**: {server['env']}
- **Migration Wave**: {server['waveId']}

## Technical Specifications
- **Operating System**: {server['os']} ({server['server_os_version']})
- **Instance Type**: {server['instance_type']}
- **Server FQDN**: {server['server_fqdn']}
- **Private IP Address**: {server['privateIpAddress']}

## Migration Details
- **Migration Type**: Rehost (Lift and Shift)
- **Source Environment**: On-premises data center
- **Target AWS Account**: {target_account['accountId']}
- **Target Region**: us-east-1
- **Target VPC**: {vpc_config['vpcId']} ({vpc_config['cidr']})
- **Target Subnet**: {vpc_config['subnet']['subnetId']} ({vpc_config['subnet']['cidr']})
- **Availability Zone**: {vpc_config['subnet']['az']}

## Application Context
- **Application Name**: {app_info['applicationName']}
- **Application Role**: {"Database Server" if "db" in server['serverName'].lower() else "Web Server" if "web" in server['serverName'].lower() else "API Server" if "api" in server['serverName'].lower() else "Application Server"}
- **Application Tier**: {"Data Tier" if "db" in server['serverName'].lower() else "Presentation Tier" if "web" in server['serverName'].lower() else "Application Tier"}

## Network Configuration
- **Security Group Configuration**: Ingress and egress rules configured for {vpc_config['alb']['type']} access
- **Load Balancer**: {vpc_config['alb']['type']} ALB configured
- **Network Access**: {"Database access on port 3306" if "db" in server['serverName'].lower() else "Web access on ports 80/443" if "web" in server['serverName'].lower() else "API access on port 8080" if "api" in server['serverName'].lower() else "Application access configured"}

## Migration Wave Information
- **Wave ID**: {server['waveId']}
- **Wave Priority**: {"High Priority - Standalone test application" if server['waveId'] == 'wave1' else "High Priority - Customer-facing frontend services" if server['waveId'] == 'wave2' else "Medium Priority - Backend foundation services"}
- **Dependencies**: {"No dependencies - standalone application" if server['waveId'] == 'wave1' else "Depends on wave3 backend services" if server['waveId'] == 'wave2' else "Must be completed before wave2 frontend services"}

## Troubleshooting Context
- **Common Issues**: {"Web server configuration, SSL certificates, load balancer health checks" if "web" in server['serverName'].lower() else "Database connectivity, port 3306 access, data replication" if "db" in server['serverName'].lower() else "API endpoint configuration, service discovery" if "api" in server['serverName'].lower() else "Application service startup, configuration files"}
- **Monitoring Points**: {"HTTP response codes, page load times, SSL certificate expiry" if "web" in server['serverName'].lower() else "Database connections, query performance, disk space" if "db" in server['serverName'].lower() else "API response times, error rates, throughput" if "api" in server['serverName'].lower() else "Application logs, memory usage, CPU utilization"}

## Keywords for Search
server migration, {server['serverName']}, {app_info['applicationName']}, {server['waveId']}, {server['os']}, {server['instance_type']}, rehost, lift and shift, AWS migration, {target_account['accountId']}""",
        "metadata": {
            "server_name": server['serverName'],
            "server_id": server['serverId'],
            "application_name": app_info['applicationName'],
            "application_id": app_info['applicationId'],
            "wave_id": server['waveId'],
            "os": server['os'],
            "os_version": server['server_os_version'],
            "instance_type": server['instance_type'],
            "environment": server['env'],
            "target_account": target_account['accountId'],
            "private_ip": server['privateIpAddress'],
            "server_fqdn": server['server_fqdn'],
            "document_type": "server_profile",
            "created_at": datetime.now().isoformat()
        }
    }
    
    return doc

def create_application_document(app_info, servers):
    """Create a comprehensive document for an application"""
    waves = list(set(server['waveId'] for server in servers))
    server_names = [server['serverName'] for server in servers]
    
    doc = {
        "document_type": "application_migration_profile",
        "application_id": app_info['applicationId'],
        "application_name": app_info['applicationName'],
        "content": f"""# Application Migration Profile: {app_info['applicationName']}

## Application Overview
- **Application Name**: {app_info['applicationName']}
- **Application ID**: {app_info['applicationId']}
- **Total Servers**: {len(servers)}
- **Migration Waves**: {', '.join(waves)}
- **Server List**: {', '.join(server_names)}

## Architecture Overview
- **Application Type**: {"Frontend Web Application" if "Frontend" in app_info['applicationName'] else "Backend Services Application" if "Backend" in app_info['applicationName'] else "Multi-tier Application"}
- **Technology Stack**: Linux-based servers running on Amazon Linux 2023
- **Deployment Model**: Multi-server distributed architecture

## Server Breakdown""",
        "metadata": {
            "application_name": app_info['applicationName'],
            "application_id": app_info['applicationId'],
            "server_count": len(servers),
            "waves": waves,
            "servers": server_names,
            "document_type": "application_profile",
            "created_at": datetime.now().isoformat()
        }
    }
    
    # Add server details to content
    for server in servers:
        doc["content"] += f"""

### {server['serverName']}
- **Role**: {"Database Server" if "db" in server['serverName'].lower() else "Web Server" if "web" in server['serverName'].lower() else "API Server" if "api" in server['serverName'].lower() else "Application Server"}
- **Wave**: {server['waveId']}
- **Instance Type**: {server['instance_type']}
- **Private IP**: {server['privateIpAddress']}"""
    
    doc["content"] += f"""

## Migration Strategy
- **Approach**: Rehost (Lift and Shift) migration
- **Wave Distribution**: Servers distributed across {len(waves)} migration waves
- **Dependencies**: {"Frontend depends on backend services" if "Frontend" in app_info['applicationName'] else "Backend provides services to frontend" if "Backend" in app_info['applicationName'] else "Standalone application"}

## Keywords for Search
application migration, {app_info['applicationName']}, {app_info['applicationId']}, {', '.join(waves)}, {', '.join(server_names)}, multi-server, distributed architecture"""
    
    return doc

def create_wave_document(wave_id, wave_servers, wave_apps):
    """Create a comprehensive document for a migration wave"""
    doc = {
        "document_type": "wave_migration_profile",
        "wave_id": wave_id,
        "content": f"""# Migration Wave Profile: {wave_id.upper()}

## Wave Overview
- **Wave ID**: {wave_id}
- **Total Servers**: {len(wave_servers)}
- **Applications**: {len(wave_apps)} applications
- **Application List**: {', '.join(wave_apps)}

## Server Details""",
        "metadata": {
            "wave_id": wave_id,
            "server_count": len(wave_servers),
            "application_count": len(wave_apps),
            "applications": wave_apps,
            "servers": [server['name'] for server in wave_servers],
            "document_type": "wave_profile",
            "created_at": datetime.now().isoformat()
        }
    }
    
    # Add server details
    for server in wave_servers:
        doc["content"] += f"""

### {server['name']} ({server['app']})
- **Instance Type**: {server['type']}
- **Operating System**: {server['os']}
- **Role**: {server['role']}"""
    
    doc["content"] += f"""

## Migration Characteristics
- **Wave Priority**: {"High Priority - Standalone test application" if wave_id == 'wave1' else "High Priority - Customer-facing frontend services" if wave_id == 'wave2' else "Medium Priority - Backend foundation services"}
- **Migration Approach**: Rehost (Lift and Shift)
- **Estimated Duration**: {len(wave_servers) * 3} hours (3 hours per server average)
- **Dependencies**: {"No dependencies - standalone application" if wave_id == 'wave1' else "Depends on wave3 backend services" if wave_id == 'wave2' else "Must be completed before wave2 frontend services"}

## Keywords for Search
migration wave, {wave_id}, wave planning, {', '.join([server['name'] for server in wave_servers])}, {', '.join(wave_apps)}"""
    
    return doc

def main():
    """Main function to generate RAG-optimized documents"""
    print("🚀 Creating RAG-Optimized Documents...")
    
    # Check if assessment file exists
    if not os.path.exists('assessment-output.json'):
        print("❌ Error: assessment-output.json not found!")
        return
    
    # Create rag-documents directory
    rag_dir = 'rag-documents'
    os.makedirs(rag_dir, exist_ok=True)
    
    # Load assessment data
    assessment_data = load_assessment_data()
    
    documents = []
    wave_data = {}
    
    # Create individual server documents
    print("📄 Creating server documents...")
    for app in assessment_data['applications']:
        for server in app['servers']:
            server_doc = create_server_document(server, app)
            
            # Save as JSON file
            filename = f"server_{server['serverId']}_{server['serverName']}.json"
            filepath = os.path.join(rag_dir, filename)
            with open(filepath, 'w') as f:
                json.dump(server_doc, f, indent=2)
            
            documents.append(server_doc)
            print(f"  ✅ Created: {filename}")
            
            # Collect wave data (fixed)
            wave_id = server['waveId']
            if wave_id not in wave_data:
                wave_data[wave_id] = {'servers': [], 'apps': set()}
            
            wave_data[wave_id]['servers'].append({
                'name': server['serverName'],
                'app': app['applicationName'],
                'type': server['instance_type'],
                'os': server['server_os_version'],
                'role': "Database Server" if "db" in server['serverName'].lower() else "Web Server" if "web" in server['serverName'].lower() else "API Server" if "api" in server['serverName'].lower() else "Application Server"
            })
            wave_data[wave_id]['apps'].add(app['applicationName'])  # Fixed: just add the name as string
    
    # Create application documents
    print("📄 Creating application documents...")
    for app in assessment_data['applications']:
        app_doc = create_application_document(app, app['servers'])
        
        filename = f"application_{app['applicationId']}_{app['applicationName'].replace('-', '_')}.json"
        filepath = os.path.join(rag_dir, filename)
        with open(filepath, 'w') as f:
            json.dump(app_doc, f, indent=2)
        
        documents.append(app_doc)
        print(f"  ✅ Created: {filename}")
    
    # Create wave documents
    print("📄 Creating wave documents...")
    for wave_id, wave_info in wave_data.items():
        wave_apps = list(wave_info['apps'])  # Convert set to list
        wave_doc = create_wave_document(wave_id, wave_info['servers'], wave_apps)
        
        filename = f"wave_{wave_id}.json"
        filepath = os.path.join(rag_dir, filename)
        with open(filepath, 'w') as f:
            json.dump(wave_doc, f, indent=2)
        
        documents.append(wave_doc)
        print(f"  ✅ Created: {filename}")
    
    # Create summary metadata
    summary = {
        "created_at": datetime.now().isoformat(),
        "source_file": "assessment-output.json",
        "total_documents": len(documents),
        "document_types": {
            "server_profiles": len([d for d in documents if d.get('document_type') == 'server_migration_profile']),
            "application_profiles": len([d for d in documents if d.get('document_type') == 'application_migration_profile']),
            "wave_profiles": len([d for d in documents if d.get('document_type') == 'wave_migration_profile'])
        },
        "optimization_notes": [
            "Each server has its own document for precise retrieval",
            "Rich contextual information for better embeddings",
            "Metadata included for filtering and faceted search",
            "Keywords optimized for common migration queries",
            "Cross-references between servers, apps, and waves"
        ]
    }
    
    summary_file = os.path.join(rag_dir, 'rag_summary.json')
    with open(summary_file, 'w') as f:
        json.dump(summary, f, indent=2)
    
    print(f"\n🎉 RAG Documents Created!")
    print(f"\n📊 Summary:")
    print(f"  - Total Documents: {len(documents)}")
    print(f"  - Server Profiles: {summary['document_types']['server_profiles']}")
    print(f"  - Application Profiles: {summary['document_types']['application_profiles']}")
    print(f"  - Wave Profiles: {summary['document_types']['wave_profiles']}")
    
    print(f"\n📁 Documents created in '{rag_dir}' directory")
    print(f"\n🎯 Best Practices Applied:")
    for note in summary['optimization_notes']:
        print(f"  - {note}")
    
    print(f"\n📋 Next Steps:")
    print(f"  1. Upload JSON files to S3 bucket")
    print(f"  2. Configure OpenSearch vector store with Titan embeddings")
    print(f"  3. Set chunk size to 300-500 tokens for optimal retrieval")
    print(f"  4. Test queries like:")
    print(f"     - 'Show me web-server-01 details'")
    print(f"     - 'What servers are in ECommerce-Frontend?'")
    print(f"     - 'Tell me about wave1 migration plan'")

if __name__ == "__main__":
    main()
