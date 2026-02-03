#!/usr/bin/env python3
import json
import subprocess

def get_terraform_outputs(tf_dir):
    try:
        result = subprocess.run(['terraform', 'output', '-json'], 
                              cwd=tf_dir, capture_output=True, text=True)
        return json.loads(result.stdout) if result.returncode == 0 else {}
    except:
        return {}

def update_assessment_file():
    tf_dirs = {
        'ECommerce-Frontend': './terraform-deployments/ECommerce-Frontend/640168436161',
        'ECommerce-Backend': './terraform-deployments/ECommerce-Backend/640168436161', 
        'Linux-App': './terraform-deployments/Linux-App/640168436161'
    }
    
    deployments = {}
    for app_name, tf_dir in tf_dirs.items():
        outputs = get_terraform_outputs(tf_dir)
        print(f"Outputs for {app_name}: {outputs}")
        deployments[app_name] = {}
        
        for key, value in outputs.items():
            deployments[app_name][key] = value['value']
    
    with open('assessment-output.json', 'r') as f:
        data = json.load(f)
    
    for app in data['applications']:
        app_name = app['applicationName']
        if app_name in deployments:
            outputs = deployments[app_name]
            
            for server in app['servers']:
                server_id = server['serverId']
                
                # Find matching outputs for this server
                alb_dns_key = next((k for k in outputs.keys() if server_id.replace('ser-', '') in k and 'alb_dns_name' in k), None)
                sg_id_key = next((k for k in outputs.keys() if server_id.replace('ser-', '') in k and 'sg_id' in k and 'alb_sg' not in k), None)
                alb_sg_id_key = next((k for k in outputs.keys() if server_id.replace('ser-', '') in k and 'alb_sg_id' in k), None)
                tg_arn_key = next((k for k in outputs.keys() if server_id.replace('ser-', '') in k and 'tg_arn' in k), None)
                
                if alb_dns_key:
                    alb_dns = outputs[alb_dns_key]
                    server['target_accounts'][0]['vpc']['alb']['alb-DNS'] = alb_dns
                    server['target_accounts'][0]['vpc']['alb']['name'] = alb_dns.split('.')[0]
                
                if sg_id_key:
                    server['target_accounts'][0]['vpc']['securityGroup']['sg-id'] = outputs[sg_id_key]
                
                if alb_sg_id_key:
                    server['target_accounts'][0]['vpc']['alb']['alb-security_group']['sg-id'] = outputs[alb_sg_id_key]
                
                # Update names
                sg_name = f"{app_name.lower()}-{server['serverName']}-sg"
                server['target_accounts'][0]['vpc']['securityGroup']['name'] = sg_name
                server['target_accounts'][0]['vpc']['securityGroup']['description'] = f"Security group for {server['serverName']}"
                
                server['target_accounts'][0]['vpc']['alb']['alb-security_group']['name'] = f"{sg_name}-alb"
                server['target_accounts'][0]['vpc']['alb']['alb-security_group']['description'] = f"ALB security group for {server['serverName']}"
                
                if tg_arn_key:
                    tg_name = outputs[tg_arn_key].split('/')[-2]
                    server['target_accounts'][0]['vpc']['alb']['listeners'][0]['target_group']['name'] = tg_name
                
                server['target_accounts'][0]['vpc']['eni']['privateIp'] = server['privateIpAddress']
    
    with open('assessment-output-updated.json', 'w') as f:
        json.dump(data, f, indent=2)
    
    print("✅ Created assessment-output-updated.json!")

if __name__ == "__main__":
    update_assessment_file()
