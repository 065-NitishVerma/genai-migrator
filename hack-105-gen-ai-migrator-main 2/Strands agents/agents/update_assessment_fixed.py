#!/usr/bin/env python3
import json
import os
import subprocess
from typing import Dict

ASSESSMENT_FILE = os.getenv("ASSESSMENT_FILE", "assessment-output.json")
UPDATED_ASSESSMENT_FILE = os.getenv("UPDATED_ASSESSMENT_FILE", "assessment-output-updated.json")
TERRAFORM_DEPLOYMENTS_DIR = os.getenv("TERRAFORM_DEPLOYMENTS_DIR", "terraform-deployments")
TF_DIRS_JSON = os.getenv("TF_DIRS_JSON", "")
TF_DIRS_CSV = os.getenv("TF_DIRS", "")


def get_terraform_outputs(tf_dir: str) -> Dict:
    try:
        result = subprocess.run(
            ['terraform', 'output', '-json'],
            cwd=tf_dir,
            capture_output=True,
            text=True
        )
        return json.loads(result.stdout) if result.returncode == 0 else {}
    except Exception:
        return {}


def discover_tf_dirs() -> Dict[str, str]:
    if TF_DIRS_JSON:
        try:
            return json.loads(TF_DIRS_JSON)
        except json.JSONDecodeError:
            return {}

    if TF_DIRS_CSV:
        tf_dirs = {}
        for entry in TF_DIRS_CSV.split(','):
            entry = entry.strip()
            if not entry:
                continue
            app_name = os.path.basename(os.path.dirname(entry))
            tf_dirs[app_name] = entry
        return tf_dirs

    if not os.path.isdir(TERRAFORM_DEPLOYMENTS_DIR):
        return {}

    tf_dirs = {}
    for app_name in os.listdir(TERRAFORM_DEPLOYMENTS_DIR):
        app_path = os.path.join(TERRAFORM_DEPLOYMENTS_DIR, app_name)
        if not os.path.isdir(app_path):
            continue
        for account_id in os.listdir(app_path):
            account_path = os.path.join(app_path, account_id)
            if os.path.isdir(account_path):
                tf_dirs[app_name] = account_path
    return tf_dirs


def update_assessment_file():
    tf_dirs = discover_tf_dirs()

    deployments = {}
    for app_name, tf_dir in tf_dirs.items():
        outputs = get_terraform_outputs(tf_dir)
        print(f"Outputs for {app_name}: {outputs}")
        deployments[app_name] = {}

        for key, value in outputs.items():
            deployments[app_name][key] = value['value']

    with open(ASSESSMENT_FILE, 'r') as f:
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

    with open(UPDATED_ASSESSMENT_FILE, 'w') as f:
        json.dump(data, f, indent=2)

    print("[OK] Created assessment-output-updated.json!")


if __name__ == "__main__":
    update_assessment_file()
