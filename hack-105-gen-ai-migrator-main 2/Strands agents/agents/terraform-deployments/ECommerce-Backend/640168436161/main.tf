terraform {
  required_providers {
    aws = {
      source  = "hashicorp/aws"
      version = "~> 5.0"
    }
  }
}

provider "aws" {
  region = "us-east-1"
  assume_role {
    role_arn = "arn:aws:iam::640168436161:role/genai-migrator-resource-deployment-role"
  }
}

data "aws_vpc" "existing" {
  id = "vpc-0e14079fc3829eb75"
}

resource "aws_security_group" "appefa08160_3e1e2dcc_sg" {
  name        = "appefa08160-3e1e2dcc-sg"
  description = "Security group for db-server-01"
  vpc_id      = data.aws_vpc.existing.id

  ingress {
    from_port   = 3306
    to_port     = 3306
    protocol    = "tcp"
    cidr_blocks = ["10.0.0.0/16"]
  }
  ingress {
    from_port   = 22
    to_port     = 22
    protocol    = "tcp"
    cidr_blocks = ["10.0.0.0/16"]
  }
  egress {
    from_port   = 0
    to_port     = 0
    protocol    = "-1"
    cidr_blocks = ["0.0.0.0/0"]
  }
}

resource "aws_lb_target_group" "appefa08160_3e1e2dcc_tg" {
  name     = "appefa08160-3e1e2dcc-tg"
  port     = 3306
  protocol = "HTTP"
  vpc_id   = data.aws_vpc.existing.id

  health_check {
    enabled             = true
    healthy_threshold   = 2
    unhealthy_threshold = 2
    timeout             = 5
    interval            = 30
    path                = "/health"
    port                = "8080"
    matcher             = "200"
  }

  tags = {
    Name = "appefa08160-3e1e2dcc-tg"
    Application = "ECommerce-Backend"
  }
}

resource "aws_security_group" "appefa08160_3e1e2dcc_alb_sg" {
  name        = "appefa08160-3e1e2dcc-alb-sg"
  description = "Security group for appefa08160-3e1e2dcc-alb ALB"
  vpc_id      = data.aws_vpc.existing.id

  ingress {
    from_port   = 3306
    to_port     = 3306
    protocol    = "tcp"
    cidr_blocks = ["10.0.0.0/16"]
  }
  egress {
    from_port   = 3306
    to_port     = 3306
    protocol    = "tcp"
    cidr_blocks = ["10.0.1.0/24"]
  }

  tags = {
    Name = "appefa08160-3e1e2dcc-alb-sg"
    Application = "ECommerce-Backend"
  }
}

resource "aws_lb" "appefa08160_3e1e2dcc_alb" {
  name               = "appefa08160-3e1e2dcc-alb"
  internal           = true
  load_balancer_type = "application"
  security_groups    = [aws_security_group.appefa08160_3e1e2dcc_alb_sg.id]
  subnets            = ["subnet-0e31df4dd488e44ed", "subnet-0d19533972ecedece"]

  tags = {
    Name = "appefa08160-3e1e2dcc-alb"
    Application = "ECommerce-Backend"
  }
}

resource "aws_lb_listener" "appefa08160_3e1e2dcc_alb_listener" {
  load_balancer_arn = aws_lb.appefa08160_3e1e2dcc_alb.arn
  port              = "3306"
  protocol          = "HTTP"

  default_action {
    type             = "forward"
    target_group_arn = aws_lb_target_group.appefa08160_3e1e2dcc_tg.arn
  }
}

resource "aws_security_group" "appefa08160_74c6f76d_sg" {
  name        = "appefa08160-74c6f76d-sg"
  description = "Security group for app-server-01"
  vpc_id      = data.aws_vpc.existing.id

  ingress {
    from_port   = 8080
    to_port     = 8080
    protocol    = "tcp"
    cidr_blocks = ["10.0.0.0/16"]
  }
  ingress {
    from_port   = 22
    to_port     = 22
    protocol    = "tcp"
    cidr_blocks = ["10.0.0.0/16"]
  }
  egress {
    from_port   = 0
    to_port     = 0
    protocol    = "-1"
    cidr_blocks = ["0.0.0.0/0"]
  }
}

resource "aws_lb_target_group" "appefa08160_74c6f76d_tg" {
  name     = "appefa08160-74c6f76d-tg"
  port     = 8080
  protocol = "HTTP"
  vpc_id   = data.aws_vpc.existing.id

  health_check {
    enabled             = true
    healthy_threshold   = 2
    unhealthy_threshold = 2
    timeout             = 5
    interval            = 30
    path                = "/health"
    port                = "8080"
    matcher             = "200"
  }

  tags = {
    Name = "appefa08160-74c6f76d-tg"
    Application = "ECommerce-Backend"
  }
}

resource "aws_security_group" "appefa08160_74c6f76d_alb_sg" {
  name        = "appefa08160-74c6f76d-alb-sg"
  description = "Security group for appefa08160-74c6f76d-alb ALB"
  vpc_id      = data.aws_vpc.existing.id

  ingress {
    from_port   = 8080
    to_port     = 8080
    protocol    = "tcp"
    cidr_blocks = ["10.0.0.0/16"]
  }
  egress {
    from_port   = 8080
    to_port     = 8080
    protocol    = "tcp"
    cidr_blocks = ["10.0.1.0/24"]
  }

  tags = {
    Name = "appefa08160-74c6f76d-alb-sg"
    Application = "ECommerce-Backend"
  }
}

resource "aws_lb" "appefa08160_74c6f76d_alb" {
  name               = "appefa08160-74c6f76d-alb"
  internal           = true
  load_balancer_type = "application"
  security_groups    = [aws_security_group.appefa08160_74c6f76d_alb_sg.id]
  subnets            = ["subnet-0e31df4dd488e44ed", "subnet-0d19533972ecedece"]

  tags = {
    Name = "appefa08160-74c6f76d-alb"
    Application = "ECommerce-Backend"
  }
}

resource "aws_lb_listener" "appefa08160_74c6f76d_alb_listener" {
  load_balancer_arn = aws_lb.appefa08160_74c6f76d_alb.arn
  port              = "8080"
  protocol          = "HTTP"

  default_action {
    type             = "forward"
    target_group_arn = aws_lb_target_group.appefa08160_74c6f76d_tg.arn
  }
}

output "appefa08160_3e1e2dcc_sg_id" { value = aws_security_group.appefa08160_3e1e2dcc_sg.id }
output "appefa08160_3e1e2dcc_alb_arn" { value = aws_lb.appefa08160_3e1e2dcc_alb.arn }
output "appefa08160_3e1e2dcc_alb_dns_name" { value = aws_lb.appefa08160_3e1e2dcc_alb.dns_name }
output "appefa08160_3e1e2dcc_alb_sg_id" { value = aws_security_group.appefa08160_3e1e2dcc_alb_sg.id }
output "appefa08160_3e1e2dcc_tg_arn" { value = aws_lb_target_group.appefa08160_3e1e2dcc_tg.arn }
output "appefa08160_74c6f76d_sg_id" { value = aws_security_group.appefa08160_74c6f76d_sg.id }
output "appefa08160_74c6f76d_alb_arn" { value = aws_lb.appefa08160_74c6f76d_alb.arn }
output "appefa08160_74c6f76d_alb_dns_name" { value = aws_lb.appefa08160_74c6f76d_alb.dns_name }
output "appefa08160_74c6f76d_alb_sg_id" { value = aws_security_group.appefa08160_74c6f76d_alb_sg.id }
output "appefa08160_74c6f76d_tg_arn" { value = aws_lb_target_group.appefa08160_74c6f76d_tg.arn }