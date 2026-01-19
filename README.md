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

## How to Run Locally
```bash
pip install -r requirements.txt
python3 app.py
```

Then open:
http://15.207.98.3:7860/

## Infrastructure

All AWS resources are provisioned using Terraform:

- EC2 instance

- Security Group

- S3 bucket

## Notes

- No paid APIs used

- Fully free-tier friendly

- Rule-based ATS logic