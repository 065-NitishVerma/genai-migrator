#!/usr/bin/env python3
"""
Simple Infrastructure Deployment - Generate Terraform Files Only
"""

import json
import os

def extract_region_from_az(availability_zone: str) -> str:
    """Extract AWS region from availability zone"""
    return availability_zone[:-1]

def generate_terraform_for_application(app_name: str, account_config: dict, account_id: str, availability_zone: str) -> str:
    """Generate Terraform configuration with region from AZ"""
    
    region = extract_region_from_az(availability_zone)
    
    terraform_config = f'''terraform {{
  required_providers {{
    aws = {{
      source  = "hashicorp/aws"
      version = "~> 5.0"
    }}
  }}
}}

provider "aws" {{
  region = "{region}"
  assume_role {{
    role_arn = "arn:aws:iam::{account_id}:role/genai-migrator-resource-deployment-role"
  }}
}}

data "aws_vpc" "existing" {{
  id = "{account_config['vpc']['vpcId']}"
}}
'''
    
    outputs = []
    
    for server in account_config['servers']:
        # Use app ID and server ID for shorter, unique names - prefix with letters
        app_id = server.get('applicationId', 'app')[-8:]  # Last 8 chars of app ID
        server_id = server.get('serverId', 'srv')[-8:]    # Last 8 chars of server ID
        
        # Create unique resource names
        sg_name = f"app{app_id}_{server_id}_sg"
        tg_name = f"app{app_id}_{server_id}_tg"
        alb_name = f"app{app_id}_{server_id}_alb"
        alb_sg_name = f"app{app_id}_{server_id}_alb_sg"
        listener_name = f"app{app_id}_{server_id}_alb_listener"
        
        # Security Group for the server - using rules from assessment
        sg_config = server['target_accounts'][0]['vpc']['securityGroup']
        terraform_config += f'''
resource "aws_security_group" "{sg_name}" {{
  name        = "{sg_name.replace('_', '-')}"
  description = "Security group for {server['serverName']}"
  vpc_id      = data.aws_vpc.existing.id
'''
        
        # Add ingress rules from assessment
        for rule in sg_config['ingress']:
            cidr_blocks = ', '.join([f'"{cidr}"' for cidr in rule['cidrBlocks']])
            terraform_config += f'''
  ingress {{
    from_port   = {rule['fromPort']}
    to_port     = {rule['toPort']}
    protocol    = "{rule['protocol']}"
    cidr_blocks = [{cidr_blocks}]
  }}'''
        
        # Add egress rules from assessment
        for rule in sg_config['egress']:
            cidr_blocks = ', '.join([f'"{cidr}"' for cidr in rule['cidrBlocks']])
            terraform_config += f'''
  egress {{
    from_port   = {rule['fromPort']}
    to_port     = {rule['toPort']}
    protocol    = "{rule['protocol']}"
    cidr_blocks = [{cidr_blocks}]
  }}'''
        
        terraform_config += '''
}
'''
        
        # Target Group - using health check from assessment
        alb_config = server['target_accounts'][0]['vpc']['alb']
        health_check = alb_config['listeners'][0]['target_group']
        terraform_config += f'''
resource "aws_lb_target_group" "{tg_name}" {{
  name     = "{tg_name.replace('_', '-')}"
  port     = {alb_config['listeners'][0]['port']}
  protocol = "{alb_config['listeners'][0]['protocol']}"
  vpc_id   = data.aws_vpc.existing.id

  health_check {{
    enabled             = true
    healthy_threshold   = 2
    unhealthy_threshold = 2
    timeout             = 5
    interval            = 30
    path                = "{health_check['healthCheckPath']}"
    port                = "{health_check['healthCheckPort']}"
    matcher             = "200"
  }}

  tags = {{
    Name = "{tg_name.replace('_', '-')}"
    Application = "{app_name}"
  }}
}}
'''
        
        # ALB Security Group - using rules from assessment
        alb_sg_config = alb_config['alb-security_group']
        terraform_config += f'''
resource "aws_security_group" "{alb_sg_name}" {{
  name        = "{alb_sg_name.replace('_', '-')}"
  description = "Security group for {alb_name.replace('_', '-')} ALB"
  vpc_id      = data.aws_vpc.existing.id
'''
        
        # Add ALB ingress rules from assessment
        for rule in alb_sg_config['ingress']:
            cidr_blocks = ', '.join([f'"{cidr}"' for cidr in rule['cidrBlocks']])
            terraform_config += f'''
  ingress {{
    from_port   = {rule['fromPort']}
    to_port     = {rule['toPort']}
    protocol    = "{rule['protocol']}"
    cidr_blocks = [{cidr_blocks}]
  }}'''
        
        # Add ALB egress rules from assessment
        for rule in alb_sg_config['egress']:
            cidr_blocks = ', '.join([f'"{cidr}"' for cidr in rule['cidrBlocks']])
            terraform_config += f'''
  egress {{
    from_port   = {rule['fromPort']}
    to_port     = {rule['toPort']}
    protocol    = "{rule['protocol']}"
    cidr_blocks = [{cidr_blocks}]
  }}'''
        
        terraform_config += f'''

  tags = {{
    Name = "{alb_sg_name.replace('_', '-')}"
    Application = "{app_name}"
  }}
}}
'''
        
        # Application Load Balancer - using type from assessment
        is_internal = alb_config['type'] == 'internal'
        subnets = []
        if 'subnets' in account_config['vpc'] and account_config['vpc']['subnets']:
            subnets = [subnet['subnetId'] for subnet in account_config['vpc']['subnets']]
        else:
            subnets = [account_config['vpc']['subnet']['subnetId']]
        
        subnets_str = ', '.join([f'"{subnet}"' for subnet in subnets])
        
        terraform_config += f'''
resource "aws_lb" "{alb_name}" {{
  name               = "{alb_name.replace('_', '-')}"
  internal           = {str(is_internal).lower()}
  load_balancer_type = "application"
  security_groups    = [aws_security_group.{alb_sg_name}.id]
  subnets            = [{subnets_str}]

  tags = {{
    Name = "{alb_name.replace('_', '-')}"
    Application = "{app_name}"
  }}
}}
'''
        
        # ALB Listener - using port and protocol from assessment
        listener_config = alb_config['listeners'][0]
        terraform_config += f'''
resource "aws_lb_listener" "{listener_name}" {{
  load_balancer_arn = aws_lb.{alb_name}.arn
  port              = "{listener_config['port']}"
  protocol          = "{listener_config['protocol']}"

  default_action {{
    type             = "forward"
    target_group_arn = aws_lb_target_group.{tg_name}.arn
  }}
}}
'''
        
        # Add outputs
        outputs.extend([
            f'output "{sg_name}_id" {{ value = aws_security_group.{sg_name}.id }}',
            f'output "{alb_name}_arn" {{ value = aws_lb.{alb_name}.arn }}',
            f'output "{alb_name}_dns_name" {{ value = aws_lb.{alb_name}.dns_name }}',
            f'output "{alb_sg_name}_id" {{ value = aws_security_group.{alb_sg_name}.id }}',
            f'output "{tg_name}_arn" {{ value = aws_lb_target_group.{tg_name}.arn }}'
        ])
    
    # Add all outputs to the configuration
    terraform_config += '\n' + '\n'.join(outputs)
    
    return terraform_config

def generate_terraform_files_only(assessment_file_path: str) -> dict:
    """Generate Terraform files without executing them"""
    
    with open(assessment_file_path, 'r') as f:
        data = json.load(f)
    
    results = {'generated_apps': [], 'errors': []}
    
    for app in data['applications']:
        app_name = app['applicationName']
        app_id = app['applicationId']
        
        # Group by account and region
        account_region_configs = {}
        
        for server in app['servers']:
            # Add app_id and server_id to server data for naming
            server['applicationId'] = app_id
            
            for target_account in server['target_accounts']:
                account_id = target_account['accountId']
                vpc_config = target_account['vpc']
                az = vpc_config['subnet']['az']
                region = extract_region_from_az(az)
                
                key = f"{account_id}_{region}"
                
                if key not in account_region_configs:
                    account_region_configs[key] = {
                        'account_id': account_id,
                        'region': region,
                        'az': az,
                        'vpc': vpc_config,
                        'servers': []
                    }
                
                account_region_configs[key]['servers'].append(server)
        
        # Generate Terraform files for each account-region combination
        for key, config in account_region_configs.items():
            terraform_config = generate_terraform_for_application(
                app_name, config, config['account_id'], config['az']
            )
            
            # Create directory structure
            base_dir = "./terraform-deployments"
            tf_dir = os.path.join(base_dir, app_name, config['account_id'])
            os.makedirs(tf_dir, exist_ok=True)
            
            # Write Terraform configuration
            tf_file = os.path.join(tf_dir, 'main.tf')
            print(f"Writing Terraform config to {tf_file}")
            with open(tf_file, 'w') as f:
                f.write(terraform_config)
            
            print(f"✓ Terraform files created for {app_name} in {tf_dir}")
            print(f"To deploy manually, run:")
            print(f"  cd {tf_dir}")
            print(f"  terraform init")
            print(f"  terraform plan")
            print(f"  terraform apply")
            print()
            
            results['generated_apps'].append({
                'app_name': app_name,
                'account_region': key,
                'terraform_dir': tf_dir
            })
    
    return results

if __name__ == "__main__":
    assessment_file = "/Users/nitverse/Desktop/AI Migrator/Strands agents/agents/assessment-output.json"
    
    print("Generating Terraform files...")
    results = generate_terraform_files_only(assessment_file)
    
    print(f"\nGeneration completed!")
    print(f"Generated files for {len(results['generated_apps'])} applications")
    for app in results['generated_apps']:
        print(f"  - {app['app_name']}: {app['terraform_dir']}")
