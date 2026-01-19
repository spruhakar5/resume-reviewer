# Resume Reviewer (AWS + Terraform)

A resume analysis web app built with **Python and Gradio**, deployed on **AWS EC2** using **Terraform**.

## Features
- Upload resume as PDF or paste text
- ATS score (0–100)
- Skill match percentage
- Skill gap analysis
- Strengths & improvement suggestions
- Focused on Cloud / DevOps / Security roles

## Tech Stack
- Python
- Gradio
- AWS EC2 (Free Tier)
- AWS S3
- Terraform (Infrastructure as Code)

## Deployment to EC2

The application is developed locally and pushed to GitHub for version control.  
Deployment to EC2 is done manually using SSH.

Steps:
1. Copy the updated application code to the EC2 instance:
   scp -i resume-key-final.pem app.py ubuntu@<EC2_PUBLIC_IP>:/home/ubuntu/app/app.py

2. SSH into the EC2 instance:
   ssh -i resume-key-final.pem ubuntu@<EC2_PUBLIC_IP>

3. Install dependencies (one-time):
   pip3 install -r requirements.txt

4. Run the application:
   python3 app.py --server-name 0.0.0.0 --server-port 7860


## How to Run Locally
```bash
pip install -r requirements.txt
python3 app.py
```

Then open:
http://localhost:7860/

## Infrastructure

All AWS resources are provisioned using Terraform:

- EC2 instance

- Security Group

- S3 bucket

## Notes

- No paid APIs used

- Fully free-tier friendly

- Rule-based ATS logic