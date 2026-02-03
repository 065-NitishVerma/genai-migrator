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

def trigger_job(token, wave_id, action, app_id):
    """Triggers the MGN action through CMF's automation API"""
    try:
        # Define valid MGN actions
        valid_actions = ["Start replication", "Stop replication", "Pause replication", "Resume replication", "Validate Launch Template", "Launch Test Instances", "Mark as Ready for Cutover", "Launch Cutover Instances", "Finalize Cutover", "Revert to ready for testing", "Revert to ready for cutover", "Terminate Launched instances", "Disconnect from AWS", "Mark as archived"]
  
        # Validate action
        if action not in valid_actions:
            raise ValueError(f"Invalid action: {action}. Valid actions are: {', '.join(valid_actions)}")
        
        # Create payload based on action
        payload = {
            "action": action,
            "waveid": wave_id,
            "appidlist": app_id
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
        raise Exception(f"Error triggering MGN action: {str(e)}")
    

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

# This function is no longer needed as we're executing MGN actions directly in main()

def main(args):
    """Main function"""
    parser = argparse.ArgumentParser()
    parser.add_argument('--Waveid', required=True, help='Wave ID')
    parser.add_argument('--action', default='LaunchTest', 
                      help='MGN action to perform (LaunchTest, Cutover, Finalize, Disconnect, MarkAsReady, Terminate)')
    parser.add_argument('--AppIds', default='1', help='Application ID list')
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
    
    # Process each account
    failed_servers = 0
    processed_servers = process_server_list(server_list)
    
    for account in processed_servers:
        print(f"\n### Processing servers in Account: {account['aws_accountid']}, "
              f"Region: {account['aws_region']} ###")
        
        try:
            # Print server information
            for server in account.get('servers', []):
                print(f"Server: {server.get('server_name', 'Unknown')} (ID: {server.get('server_id', 'Unknown')})")
            
            # Execute the MGN action directly
            print(f"Executing MGN action: {args.action}")
            result = trigger_job(token, args.Waveid, args.action, args.AppIds)
            print(f"Action initiated successfully. Result: {result}")
                
        except Exception as e:
            print(f"Error processing account {account['aws_accountid']}: {str(e)}")
            failed_servers += 1
    
    if failed_servers > 0:
        print(f"\n{failed_servers} servers have had output issues. Check log for details.")
        return 1
    
    return 0

if __name__ == '__main__':
    # Load configuration from FactoryEndpoints.json
    CONFIG = load_factory_endpoints()
    AWS_REGION = CONFIG['Region']
    API_ENDPOINT = CONFIG['MGNAutomationApiEndpoint']
    
    sys.exit(main(sys.argv[1:]))