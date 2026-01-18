provider "aws" {
  region = "ap-south-1"
}

resource "aws_s3_bucket" "resume_bucket" {
  bucket = "resume-reviewer-bucket-592004"
}

output "bucket_name" {
  value = aws_s3_bucket.resume_bucket.bucket
}


# Security group to allow SSH and Gradio UI
resource "aws_security_group" "resume_sg" {
  name        = "resume-reviewer-sg"
  description = "Allow SSH and Gradio access"

  ingress {
    description = "SSH"
    from_port   = 22
    to_port     = 22
    protocol    = "tcp"
    cidr_blocks = ["0.0.0.0/0"]
  }

  ingress {
    description = "Gradio UI"
    from_port   = 7860
    to_port     = 7860
    protocol    = "tcp"
    cidr_blocks = ["0.0.0.0/0"]
  }

  egress {
    from_port   = 0
    to_port     = 0
    protocol    = "-1"
    cidr_blocks = ["0.0.0.0/0"]
  }
}

# EC2 instance (Free Tier)
resource "aws_instance" "resume_ec2" {
  ami           = "ami-0f5ee92e2d63afc18" # Amazon Linux 2 (ap-south-1)
  instance_type = "t3.micro"

  key_name      = "resume-key-final" # we will create this next
  security_groups = [
    aws_security_group.resume_sg.name
  ]

  tags = {
    Name = "resume-reviewer-ec2"
  }
}

# Output EC2 public IP
output "ec2_public_ip" {
  value = aws_instance.resume_ec2.public_ip
}
