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

resource "aws_security_group" "app34b54b55_c94775c7_sg" {
  name        = "app34b54b55-c94775c7-sg"
  description = "Security group for web-server-01"
  vpc_id      = data.aws_vpc.existing.id

  ingress {
    from_port   = 80
    to_port     = 80
    protocol    = "tcp"
    cidr_blocks = ["10.0.0.0/16"]
  }
  ingress {
    from_port   = 443
    to_port     = 443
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

resource "aws_lb_target_group" "app34b54b55_c94775c7_tg" {
  name     = "app34b54b55-c94775c7-tg"
  port     = 80
  protocol = "HTTP"
  vpc_id   = data.aws_vpc.existing.id

  health_check {
    enabled             = true
    healthy_threshold   = 2
    unhealthy_threshold = 2
    timeout             = 5
    interval            = 30
    path                = "/health"
    port                = "80"
    matcher             = "200"
  }

  tags = {
    Name = "app34b54b55-c94775c7-tg"
    Application = "ECommerce-Frontend"
  }
}

resource "aws_security_group" "app34b54b55_c94775c7_alb_sg" {
  name        = "app34b54b55-c94775c7-alb-sg"
  description = "Security group for app34b54b55-c94775c7-alb ALB"
  vpc_id      = data.aws_vpc.existing.id

  ingress {
    from_port   = 80
    to_port     = 80
    protocol    = "tcp"
    cidr_blocks = ["0.0.0.0/0"]
  }
  ingress {
    from_port   = 443
    to_port     = 443
    protocol    = "tcp"
    cidr_blocks = ["0.0.0.0/0"]
  }
  egress {
    from_port   = 80
    to_port     = 80
    protocol    = "tcp"
    cidr_blocks = ["10.0.1.0/24"]
  }
  egress {
    from_port   = 443
    to_port     = 443
    protocol    = "tcp"
    cidr_blocks = ["10.0.1.0/24"]
  }

  tags = {
    Name = "app34b54b55-c94775c7-alb-sg"
    Application = "ECommerce-Frontend"
  }
}

resource "aws_lb" "app34b54b55_c94775c7_alb" {
  name               = "app34b54b55-c94775c7-alb"
  internal           = false
  load_balancer_type = "application"
  security_groups    = [aws_security_group.app34b54b55_c94775c7_alb_sg.id]
  subnets            = ["subnet-0e31df4dd488e44ed", "subnet-0d19533972ecedece"]

  tags = {
    Name = "app34b54b55-c94775c7-alb"
    Application = "ECommerce-Frontend"
  }
}

resource "aws_lb_listener" "app34b54b55_c94775c7_alb_listener" {
  load_balancer_arn = aws_lb.app34b54b55_c94775c7_alb.arn
  port              = "80"
  protocol          = "HTTP"

  default_action {
    type             = "forward"
    target_group_arn = aws_lb_target_group.app34b54b55_c94775c7_tg.arn
  }
}

resource "aws_security_group" "app34b54b55_e0feb14b_sg" {
  name        = "app34b54b55-e0feb14b-sg"
  description = "Security group for api-server-01"
  vpc_id      = data.aws_vpc.existing.id

  ingress {
    from_port   = 80
    to_port     = 80
    protocol    = "tcp"
    cidr_blocks = ["10.0.0.0/16"]
  }
  ingress {
    from_port   = 443
    to_port     = 443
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

resource "aws_lb_target_group" "app34b54b55_e0feb14b_tg" {
  name     = "app34b54b55-e0feb14b-tg"
  port     = 80
  protocol = "HTTP"
  vpc_id   = data.aws_vpc.existing.id

  health_check {
    enabled             = true
    healthy_threshold   = 2
    unhealthy_threshold = 2
    timeout             = 5
    interval            = 30
    path                = "/health"
    port                = "80"
    matcher             = "200"
  }

  tags = {
    Name = "app34b54b55-e0feb14b-tg"
    Application = "ECommerce-Frontend"
  }
}

resource "aws_security_group" "app34b54b55_e0feb14b_alb_sg" {
  name        = "app34b54b55-e0feb14b-alb-sg"
  description = "Security group for app34b54b55-e0feb14b-alb ALB"
  vpc_id      = data.aws_vpc.existing.id

  ingress {
    from_port   = 80
    to_port     = 80
    protocol    = "tcp"
    cidr_blocks = ["0.0.0.0/0"]
  }
  ingress {
    from_port   = 443
    to_port     = 443
    protocol    = "tcp"
    cidr_blocks = ["0.0.0.0/0"]
  }
  egress {
    from_port   = 80
    to_port     = 80
    protocol    = "tcp"
    cidr_blocks = ["10.0.1.0/24"]
  }
  egress {
    from_port   = 443
    to_port     = 443
    protocol    = "tcp"
    cidr_blocks = ["10.0.1.0/24"]
  }

  tags = {
    Name = "app34b54b55-e0feb14b-alb-sg"
    Application = "ECommerce-Frontend"
  }
}

resource "aws_lb" "app34b54b55_e0feb14b_alb" {
  name               = "app34b54b55-e0feb14b-alb"
  internal           = false
  load_balancer_type = "application"
  security_groups    = [aws_security_group.app34b54b55_e0feb14b_alb_sg.id]
  subnets            = ["subnet-0e31df4dd488e44ed", "subnet-0d19533972ecedece"]

  tags = {
    Name = "app34b54b55-e0feb14b-alb"
    Application = "ECommerce-Frontend"
  }
}

resource "aws_lb_listener" "app34b54b55_e0feb14b_alb_listener" {
  load_balancer_arn = aws_lb.app34b54b55_e0feb14b_alb.arn
  port              = "80"
  protocol          = "HTTP"

  default_action {
    type             = "forward"
    target_group_arn = aws_lb_target_group.app34b54b55_e0feb14b_tg.arn
  }
}

output "app34b54b55_c94775c7_sg_id" { value = aws_security_group.app34b54b55_c94775c7_sg.id }
output "app34b54b55_c94775c7_alb_arn" { value = aws_lb.app34b54b55_c94775c7_alb.arn }
output "app34b54b55_c94775c7_alb_dns_name" { value = aws_lb.app34b54b55_c94775c7_alb.dns_name }
output "app34b54b55_c94775c7_alb_sg_id" { value = aws_security_group.app34b54b55_c94775c7_alb_sg.id }
output "app34b54b55_c94775c7_tg_arn" { value = aws_lb_target_group.app34b54b55_c94775c7_tg.arn }
output "app34b54b55_e0feb14b_sg_id" { value = aws_security_group.app34b54b55_e0feb14b_sg.id }
output "app34b54b55_e0feb14b_alb_arn" { value = aws_lb.app34b54b55_e0feb14b_alb.arn }
output "app34b54b55_e0feb14b_alb_dns_name" { value = aws_lb.app34b54b55_e0feb14b_alb.dns_name }
output "app34b54b55_e0feb14b_alb_sg_id" { value = aws_security_group.app34b54b55_e0feb14b_alb_sg.id }
output "app34b54b55_e0feb14b_tg_arn" { value = aws_lb_target_group.app34b54b55_e0feb14b_tg.arn }