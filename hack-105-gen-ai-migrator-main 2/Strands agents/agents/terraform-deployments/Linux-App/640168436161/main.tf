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

resource "aws_security_group" "applinux001_linux001_sg" {
  name        = "applinux001-linux001-sg"
  description = "Security group for linuxserver"
  vpc_id      = data.aws_vpc.existing.id

  ingress {
    from_port   = 22
    to_port     = 22
    protocol    = "tcp"
    cidr_blocks = ["10.0.0.0/16"]
  }
  ingress {
    from_port   = 8080
    to_port     = 8080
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

resource "aws_lb_target_group" "applinux001_linux001_tg" {
  name     = "applinux001-linux001-tg"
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
    Name = "applinux001-linux001-tg"
    Application = "Linux-App"
  }
}

resource "aws_security_group" "applinux001_linux001_alb_sg" {
  name        = "applinux001-linux001-alb-sg"
  description = "Security group for applinux001-linux001-alb ALB"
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
    Name = "applinux001-linux001-alb-sg"
    Application = "Linux-App"
  }
}

resource "aws_lb" "applinux001_linux001_alb" {
  name               = "applinux001-linux001-alb"
  internal           = true
  load_balancer_type = "application"
  security_groups    = [aws_security_group.applinux001_linux001_alb_sg.id]
  subnets            = ["subnet-0e31df4dd488e44ed", "subnet-0d19533972ecedece"]

  tags = {
    Name = "applinux001-linux001-alb"
    Application = "Linux-App"
  }
}

resource "aws_lb_listener" "applinux001_linux001_alb_listener" {
  load_balancer_arn = aws_lb.applinux001_linux001_alb.arn
  port              = "8080"
  protocol          = "HTTP"

  default_action {
    type             = "forward"
    target_group_arn = aws_lb_target_group.applinux001_linux001_tg.arn
  }
}

output "applinux001_linux001_sg_id" { value = aws_security_group.applinux001_linux001_sg.id }
output "applinux001_linux001_alb_arn" { value = aws_lb.applinux001_linux001_alb.arn }
output "applinux001_linux001_alb_dns_name" { value = aws_lb.applinux001_linux001_alb.dns_name }
output "applinux001_linux001_alb_sg_id" { value = aws_security_group.applinux001_linux001_alb_sg.id }
output "applinux001_linux001_tg_arn" { value = aws_lb_target_group.applinux001_linux001_tg.arn }