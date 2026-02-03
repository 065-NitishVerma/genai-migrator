#!/usr/bin/env python3
import sys
import json
import argparse
import requests
import mfcommon
import time
import boto3
from urllib.parse import quote
from pathlib import Path

# UUID constant
SCRIPT_PACKAGE_UUID = "8fdfca80-f693-4b4e-84e5-c7d7dc0fb323"

def load_factory_endpoints():
    """Load factory endpoints from FactoryEndpoints.json"""
    try:
        endpoints_file = Path(__file__).resolve().parent / "FactoryEndpoints.json"
        
        with open(endpoints_file, 'r') as f:
            endpoints = json.load(f)
            
        required_fields = ['Region', 'DynamoDBTable', 'AutomationApiEndpoint']
        missing_fields = [field for field in required_fields if field not in endpoints]
        
        if missing_fields:
            raise KeyError(f"Missing required fields in FactoryEndpoints.json: {', '.join(missing_fields)}")
            
        return endpoints
        
    except FileNotFoundError:
        sys.exit("Error: FactoryEndpoints.json not found")
    except json.JSONDecodeError:
        sys.exit("Error: FactoryEndpoints.json is not valid JSON")
    except Exception as e:
        sys.exit(f"Error loading FactoryEndpoints.json: {str(e)}")

def trigger_job(token, wave_id):
    """Triggers the verification job through CMF's automation API"""
    try:
        payload = {
            "jobname": f"Copy Post Launch Scripts",
            "script": {
                "package_uuid": SCRIPT_PACKAGE_UUID,
                "script_arguments": {
                    "Waveid": wave_id,
                    "AppIds": "1",
                    "mi_id": "i-0f2027b6a739fc682",
                    "LinuxSource": "/root/postscripts",
                    "NoPrompts": True
                }
            }
        }
        
        response = requests.post(
            API_ENDPOINT,
            headers={'Authorization': token, 'Content-Type': 'application/json'},
            json=payload,
            verify=True
        )
        
        print(f"Response status: {response.status_code}")
        print(f"Response body: {response.text}")
        if response.status_code == 200:
            return response.json().strip('"')
        raise Exception(f"Request failed with status {response.status_code}: {response.text}")
            
    except Exception as e:
        raise Exception(f"Error triggering verification job: {str(e)}")

def get_job_details(job_id):
    """Get job details from DynamoDB"""
    try:
        dynamodb = boto3.resource('dynamodb', region_name=AWS_REGION)
        table = dynamodb.Table(DYNAMODB_TABLE_NAME)
        
        # Try with original job_id first
        response = table.get_item(Key={'SSMId': job_id})
        
        # If not found, try with URL-encoded job_id
        if 'Item' not in response:
            response = table.get_item(Key={'SSMId': quote(job_id)})
            
        return response.get('Item')
                
    except Exception:
        return None

def monitor_job(job_id):
    """Monitor the verification job status and logs from DynamoDB"""
    try:
        job_id = job_id.replace("SSMId: ", "") if job_id.startswith("SSMId: ") else job_id
        last_output = ""
        
        for _ in range(60):  # 10-minute timeout (60 * 10 seconds)
            if ssm_data := get_job_details(job_id):
                current_status = ssm_data.get('status', 'IN_PROGRESS')
                current_output = ssm_data.get('output', '')
                
                # Print only new output
                if new_output := current_output[len(last_output):].strip():
                    print(new_output)
                    last_output = current_output
                
                # Check job completion status
                if current_status == 'COMPLETE' or "JOB_COMPLETE" in current_output:
                    return True
                if current_status in ['FAILED', 'TIMED-OUT'] or "JOB_FAILED" in current_output:
                    return False
                    
            time.sleep(10)
        
        return False
            
    except Exception as e:
        print(f"\nError monitoring job: {str(e)}")
        return False

def process_server_list(server_list):
    """Process and organize server list by account and region"""
    processed_list = []
    
    if not isinstance(server_list, (list, tuple)) or not server_list:
        return processed_list
        
    outer_list = server_list[0] if isinstance(server_list[0], list) else [server_list[0]]
    
    for item in outer_list:
        if not isinstance(item, dict):
            continue
            
        account_info = {
            'aws_accountid': item.get('aws_accountid'),
            'aws_region': item.get('aws_region'),
            'servers': []
        }
        
        # Combine Linux and Windows servers
        for server_type in ['servers_linux', 'servers_windows']:
            for server in item.get(server_type, []):
                if isinstance(server, dict):
                    account_info['servers'].append(server)
        
        if account_info['servers']:
            processed_list.append(account_info)
    
    return processed_list

def verify_job(token, serverlist, wave_id):
    """Verify replication status for all servers in the list"""
    failed_servers = 0
    
    for account in serverlist:
        print(f"\n### Processing servers in Account: {account['aws_accountid']}, "
              f"Region: {account['aws_region']} ###")
        
        if not account.get('servers'):
            continue
        
        try:
            # Print server information
            for server in account['servers']:
                if server_id := server.get('server_id'):
                    print(f"Server: {server.get('server_name', 'Unknown')} (ID: {server_id})")
            
            # Trigger and monitor job
            ssm_id = trigger_job(token, wave_id)
            print(f"\n*** Monitoring job {ssm_id} ***")
            
            if not monitor_job(ssm_id):
                failed_servers += 1
                
        except Exception as e:
            print(f"Error processing account {account['aws_accountid']}: {str(e)}")
            failed_servers += 1
    
    return failed_servers

def main(args):
    """Main function"""
    parser = argparse.ArgumentParser()
    parser.add_argument('--Waveid', required=True, help='Wave ID')
    args = parser.parse_args(args)
    
    print("*Login to Migration factory*")
    token = mfcommon.factory_login()
    
    print("\n*** Getting Server List ****")
    if not (server_list := mfcommon.get_factory_servers(args.Waveid, token)):
        return 1
    
    # Print initial server list
    if isinstance(server_list, list) and server_list:
        for item in server_list[0]:
            if isinstance(item, dict):
                print(f"### Servers in Target Account: {item.get('aws_accountid')}, "
                      f"region: {item.get('aws_region')} ###")
                
                for server_type in ['servers_linux', 'servers_windows']:
                    for server in item.get(server_type, []):
                        print(f"{server.get('server_fqdn', 'No FQDN available')}")
    
    failed_servers = verify_job(token, process_server_list(server_list), args.Waveid)
    
    if failed_servers > 0:
        print(f"\n{failed_servers} servers have had output issues. Check log for details.")
        return 1
    
    return 0

if __name__ == '__main__':
    # Load configuration from FactoryEndpoints.json
    CONFIG = load_factory_endpoints()
    DYNAMODB_TABLE_NAME = CONFIG['DynamoDBTable']
    AWS_REGION = CONFIG['Region']
    API_ENDPOINT = CONFIG['AutomationApiEndpoint'] 
    sys.exit(main(sys.argv[1:]))