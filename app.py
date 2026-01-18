"""
AI-Style Resume Reviewer (AWS + Terraform Project)
===================================================
A comprehensive resume analysis tool focused on Cloud, Security, and DevOps roles.

Scoring Logic:
- Skills section: 40% weight
- Experience section: 35% weight  
- Projects section: 15% weight
- Education/Certifications: 10% weight

ATS Score combines:
- Keyword density
- Role-specific skill matches
- Section completeness
- Experience relevance
"""

import gradio as gr
import PyPDF2
import re
import io  # Add this line
from collections import defaultdict
from typing import Dict, List, Tuple, Set

# =============================================================================
# ROLE-SPECIFIC SKILL MAPS WITH SYNONYMS
# =============================================================================

ROLE_SKILLS = {
    "Cloud Engineer": {
        "core_skills": {
            "AWS": ["aws", "amazon web services", "ec2", "s3", "lambda", "cloudformation", "cloudwatch"],
            "Terraform": ["terraform", "iac", "infrastructure as code", "tf"],
            "Docker": ["docker", "containerization", "dockerfile"],
            "Kubernetes": ["kubernetes", "k8s", "eks", "helm", "kubectl"],
            "Linux": ["linux", "unix", "bash", "shell scripting", "ubuntu", "rhel"],
            "CI/CD": ["cicd", "ci/cd", "jenkins", "github actions", "gitlab ci", "azure devops"],
            "Networking": ["vpc", "networking", "dns", "load balancer", "cdn", "cloudfront"],
            "Monitoring": ["cloudwatch", "prometheus", "grafana", "datadog", "monitoring"],
        },
        "nice_to_have": ["Python", "Go", "Ansible", "Azure", "GCP"]
    },
    "DevSecOps Engineer": {
        "core_skills": {
            "Security Tools": ["snyk", "sonarqube", "trivy", "clair", "aqua", "sast", "dast"],
            "CI/CD Security": ["secure pipeline", "devsecops", "security automation"],
            "Container Security": ["container security", "image scanning", "docker security"],
            "AWS Security": ["iam", "security groups", "kms", "secrets manager", "guardduty", "security hub"],
            "Compliance": ["compliance", "cis", "pci-dss", "hipaa", "gdpr", "soc2"],
            "IaC": ["terraform", "cloudformation", "infrastructure as code"],
            "Kubernetes": ["kubernetes", "k8s", "pod security", "network policies"],
            "Scripting": ["python", "bash", "powershell", "automation"],
        },
        "nice_to_have": ["Vault", "OWASP", "Penetration Testing", "Incident Response"]
    },
    "Security Analyst": {
        "core_skills": {
            "SIEM": ["siem", "splunk", "elk", "sentinel", "log analysis"],
            "Threat Detection": ["threat hunting", "ids", "ips", "threat intelligence"],
            "Security Frameworks": ["nist", "cis", "iso 27001", "mitre att&ck"],
            "Incident Response": ["incident response", "forensics", "malware analysis"],
            "Vulnerability Management": ["vulnerability assessment", "nessus", "qualys", "burp suite"],
            "Network Security": ["firewall", "vpn", "network security", "packet analysis", "wireshark"],
            "Cloud Security": ["aws security", "azure security", "cloud security posture"],
            "Authentication": ["iam", "mfa", "sso", "identity management", "active directory"],
        },
        "nice_to_have": ["Python", "OSCP", "CEH", "CISSP", "Reverse Engineering"]
    },
    "Backend Engineer": {
        "core_skills": {
            "Languages": ["python", "java", "go", "node.js", "javascript", "typescript"],
            "Frameworks": ["django", "flask", "fastapi", "spring boot", "express"],
            "Databases": ["postgresql", "mysql", "mongodb", "redis", "dynamodb"],
            "APIs": ["rest api", "restful", "graphql", "api design", "microservices"],
            "Cloud": ["aws", "azure", "gcp", "cloud services"],
            "DevOps": ["docker", "kubernetes", "ci/cd", "jenkins"],
            "Testing": ["unit testing", "integration testing", "pytest", "junit"],
            "Version Control": ["git", "github", "gitlab", "version control"],
        },
        "nice_to_have": ["Kafka", "RabbitMQ", "Elasticsearch", "gRPC", "WebSockets"]
    }
}

# =============================================================================
# RESUME PARSING & NLP FUNCTIONS
# =============================================================================

def extract_text_from_pdf(pdf_file) -> str:
    """
    Robustly extract text from multi-page PDFs.
    Handles encoding issues and empty pages.
    """
    try:
        # Handle both file-like objects and bytes
        if isinstance(pdf_file, bytes):
            pdf_file = io.BytesIO(pdf_file)
        
        reader = PyPDF2.PdfReader(pdf_file)
        text = ""
        for page_num, page in enumerate(reader.pages):
            try:
                page_text = page.extract_text()
                if page_text:
                    text += page_text + "\n"
            except Exception as e:
                print(f"Warning: Could not extract text from page {page_num}: {e}")
        return text.strip()
    except Exception as e:
        return f"Error reading PDF: {str(e)}"


def detect_sections(content: str) -> Dict[str, str]:
    """
    Detect and extract major resume sections using pattern matching.
    Returns a dictionary with section names as keys and content as values.
    """
    content_lower = content.lower()
    sections = {
        "skills": "",
        "experience": "",
        "projects": "",
        "education": "",
        "certifications": ""
    }
    
    # Section headers patterns
    patterns = {
        "skills": r"(?:^|\n)(?:technical\s+)?skills?(?:\s|:|\n)",
        "experience": r"(?:^|\n)(?:work\s+)?experience(?:\s|:|\n)|(?:^|\n)employment(?:\s|:|\n)",
        "projects": r"(?:^|\n)projects?(?:\s|:|\n)",
        "education": r"(?:^|\n)education(?:\s|:|\n)",
        "certifications": r"(?:^|\n)certifications?(?:\s|:|\n)"
    }
    
    # Find section boundaries
    section_positions = []
    for section_name, pattern in patterns.items():
        matches = list(re.finditer(pattern, content_lower, re.IGNORECASE))
        if matches:
            section_positions.append((matches[0].start(), section_name))
    
    # Sort by position and extract content
    section_positions.sort()
    for i, (start, name) in enumerate(section_positions):
        end = section_positions[i + 1][0] if i + 1 < len(section_positions) else len(content)
        sections[name] = content[start:end]
    
    return sections


def normalize_and_find_skills(content: str, skill_map: Dict[str, List[str]]) -> Dict[str, bool]:
    """
    Find skills in content using synonyms and normalization.
    Returns a dictionary mapping skill categories to found/not found status.
    """
    content_lower = content.lower()
    # Remove special characters but keep spaces
    content_normalized = re.sub(r'[^a-z0-9\s\+\#]', ' ', content_lower)
    
    found_skills = {}
    for skill_category, synonyms in skill_map.items():
        found = False
        for synonym in synonyms:
            # Create regex pattern that matches whole words/phrases
            pattern = r'\b' + re.escape(synonym.lower()) + r'\b'
            if re.search(pattern, content_normalized):
                found = True
                break
        found_skills[skill_category] = found
    
    return found_skills


def calculate_ats_score(sections: Dict[str, str], role_skills: Dict, found_skills: Dict[str, bool]) -> Tuple[int, Dict]:
    """
    Calculate ATS score (0-100) based on multiple factors.
    
    Weighting:
    - Skills match: 40%
    - Experience completeness: 35%
    - Projects: 15%
    - Education/Certs: 10%
    """
    scores = {}
    
    # 1. Skills match score (40 points)
    total_core_skills = len(role_skills["core_skills"])
    matched_core_skills = sum(1 for found in found_skills.values() if found)
    skills_score = (matched_core_skills / total_core_skills) * 40 if total_core_skills > 0 else 0
    scores["skills"] = skills_score
    
    # 2. Experience score (35 points)
    experience_text = sections.get("experience", "")
    experience_score = 0
    if len(experience_text) > 100:
        experience_score += 15  # Has experience section
        # Check for quantifiable achievements
        if re.search(r'\d+%|\d+x|reduced|increased|improved|optimized', experience_text.lower()):
            experience_score += 10
        # Check for years of experience mentions
        if re.search(r'\d+\s*(?:year|yr)', experience_text.lower()):
            experience_score += 10
    scores["experience"] = experience_score
    
    # 3. Projects score (15 points)
    projects_text = sections.get("projects", "")
    projects_score = 0
    if len(projects_text) > 50:
        projects_score += 8
        # Check for technical project details
        if re.search(r'github|deployed|built|developed|implemented', projects_text.lower()):
            projects_score += 7
    scores["projects"] = projects_score
    
    # 4. Education/Certifications score (10 points)
    education_text = sections.get("education", "") + sections.get("certifications", "")
    edu_score = 0
    if len(education_text) > 30:
        edu_score += 5
        # Check for relevant certifications
        if re.search(r'aws|azure|security\+|cissp|ceh|certified', education_text.lower()):
            edu_score += 5
    scores["education"] = edu_score
    
    # Total ATS score
    total_score = sum(scores.values())
    return min(100, int(total_score)), scores


def analyze_strengths_weaknesses(sections: Dict[str, str], found_skills: Dict[str, bool], 
                                  content: str) -> Tuple[List[str], List[str]]:
    """
    Identify resume strengths and weaknesses based on content analysis.
    """
    strengths = []
    weaknesses = []
    
    # Check for quantifiable achievements
    if re.search(r'\d+%|\d+x|reduced by|increased by|improved by', content.lower()):
        strengths.append("Uses quantifiable achievements and metrics")
    else:
        weaknesses.append("Lacks quantifiable achievements (e.g., 'Reduced costs by 30%')")
    
    # Check skills section
    if len(sections.get("skills", "")) > 100:
        strengths.append("Has a dedicated technical skills section")
    else:
        weaknesses.append("Missing or minimal technical skills section")
    
    # Check experience details
    experience_text = sections.get("experience", "")
    if len(experience_text) > 200:
        if re.search(r'led|managed|architected|designed|spearheaded', experience_text.lower()):
            strengths.append("Shows leadership and ownership with action verbs")
    else:
        weaknesses.append("Insufficient work experience details")
    
    # Check for projects
    if len(sections.get("projects", "")) > 50:
        strengths.append("Includes relevant project work")
    
    # Check for certifications
    if re.search(r'aws certified|azure certified|certified|certification', content.lower()):
        strengths.append("Has relevant certifications listed")
    else:
        weaknesses.append("No professional certifications mentioned")
    
    # Check for buzzwords/modern tech
    modern_tech = ["kubernetes", "docker", "terraform", "ci/cd", "microservices", "cloud"]
    found_modern = [tech for tech in modern_tech if tech in content.lower()]
    if len(found_modern) >= 3:
        strengths.append("Demonstrates knowledge of modern technologies")
    
    # Length check
    word_count = len(content.split())
    if word_count < 200:
        weaknesses.append("Resume appears too short (less than 200 words)")
    elif word_count > 1000:
        weaknesses.append("Resume might be too long (consider condensing)")
    
    return strengths, weaknesses


def generate_suggestions(found_skills: Dict[str, bool], weaknesses: List[str], 
                         role_skills: Dict, sections: Dict[str, str]) -> List[str]:
    """
    Generate actionable suggestions for resume improvement.
    """
    suggestions = []
    
    # Missing core skills
    missing_core = [skill for skill, found in found_skills.items() if not found]
    if missing_core:
        suggestions.append(f"🎯 **Add these critical skills if you have them:** {', '.join(missing_core[:5])}")
    
    # Section-specific suggestions
    if len(sections.get("skills", "")) < 50:
        suggestions.append("📝 **Create a dedicated 'Technical Skills' section** near the top of your resume")
    
    if len(sections.get("experience", "")) < 100:
        suggestions.append("💼 **Expand work experience** with specific achievements and technologies used")
    
    if "Lacks quantifiable achievements" in weaknesses:
        suggestions.append("📊 **Add metrics and numbers** (e.g., 'Reduced deployment time by 40%' instead of 'Improved deployment process')")
    
    if len(sections.get("projects", "")) < 50:
        suggestions.append("🚀 **Add personal/professional projects** to demonstrate hands-on experience")
    
    if "certifications" not in sections or len(sections.get("certifications", "")) < 20:
        suggestions.append("🏅 **Consider adding AWS/Security certifications** (AWS Solutions Architect, Security+, etc.)")
    
    # Nice-to-have skills
    nice_to_have = role_skills.get("nice_to_have", [])
    if nice_to_have:
        suggestions.append(f"✨ **Nice-to-have skills to consider:** {', '.join(nice_to_have[:4])}")
    
    # General ATS tips
    suggestions.append("🤖 **Use standard section headers** (e.g., 'Work Experience', 'Technical Skills', 'Education')")
    suggestions.append("📄 **Use a clean, simple format** without tables, images, or complex layouts for better ATS parsing")
    
    return suggestions

# =============================================================================
# MAIN ANALYSIS FUNCTION
# =============================================================================

def analyze_resume(pdf_file, text_input, selected_role):
    """
    Main function that orchestrates the entire resume analysis.
    Returns formatted results for Gradio UI.
    """
    
    # 1. Extract content
    if pdf_file is not None:
        content = extract_text_from_pdf(pdf_file)
        if content.startswith("Error"):
            return content, "", "", "", "", ""
    elif text_input and text_input.strip():
        content = text_input.strip()
    else:
        return "⚠️ Please provide a resume (PDF upload or paste text)", "", "", "", "", ""
    
    if len(content) < 50:
        return "⚠️ Resume content is too short. Please provide a complete resume.", "", "", "", "", ""
    
    # 2. Get role-specific skills
    role_data = ROLE_SKILLS.get(selected_role, ROLE_SKILLS["Cloud Engineer"])
    
    # 3. Detect sections
    sections = detect_sections(content)
    
    # 4. Find skills
    found_skills = normalize_and_find_skills(content, role_data["core_skills"])
    
    # 5. Calculate ATS score
    ats_score, score_breakdown = calculate_ats_score(sections, role_data, found_skills)
    
    # 6. Analyze strengths and weaknesses
    strengths, weaknesses = analyze_strengths_weaknesses(sections, found_skills, content)
    
    # 7. Generate suggestions
    suggestions = generate_suggestions(found_skills, weaknesses, role_data, sections)
    
    # =============================================================================
    # FORMAT OUTPUT FOR GRADIO UI
    # =============================================================================
    
    # Summary Section
    word_count = len(content.split())
    summary_md = f"""
## 📄 Resume Summary
- **Target Role:** {selected_role}
- **Word Count:** {word_count}
- **Sections Detected:** {', '.join([s.title() for s, c in sections.items() if len(c) > 20])}
    """
    
    # Scores Section
    skill_match_pct = (sum(1 for found in found_skills.values() if found) / len(found_skills) * 100) if found_skills else 0
    
    scores_md = f"""
## 🎯 Overall Scores

### ATS Score: **{ats_score}/100**
{'🟢 Excellent' if ats_score >= 80 else '🟡 Good' if ats_score >= 60 else '🟠 Fair' if ats_score >= 40 else '🔴 Needs Improvement'}

### Skill Match: **{skill_match_pct:.1f}%**
**Breakdown:**
- Skills Section: {score_breakdown['skills']:.1f}/40 points
- Experience Section: {score_breakdown['experience']:.1f}/35 points
- Projects Section: {score_breakdown['projects']:.1f}/15 points
- Education/Certs: {score_breakdown['education']:.1f}/10 points
    """
    
    # Skill Match Table
    skill_table_md = "## ✅ Skill Match Analysis\n\n| Skill Category | Status |\n|---|---|\n"
    for skill, found in found_skills.items():
        status = "✅ Found" if found else "❌ Missing"
        skill_table_md += f"| {skill} | {status} |\n"
    
    # Missing Skills
    missing_skills = [skill for skill, found in found_skills.items() if not found]
    if missing_skills:
        missing_md = "## 🚨 Missing Critical Skills\n\n"
        for skill in missing_skills:
            synonyms = role_data["core_skills"][skill][:3]
            missing_md += f"- **{skill}** (e.g., {', '.join(synonyms)})\n"
    else:
        missing_md = "## 🎉 All Critical Skills Found!\n\nGreat job covering all the core competencies!"
    
    # Strengths
    strengths_md = "## 💪 Strengths\n\n"
    if strengths:
        for strength in strengths:
            strengths_md += f"- ✅ {strength}\n"
    else:
        strengths_md += "- Review suggestions below to improve your resume\n"
    
    # Weaknesses
    weaknesses_md = "\n## ⚠️ Areas for Improvement\n\n"
    if weaknesses:
        for weakness in weaknesses:
            weaknesses_md += f"- ⚠️ {weakness}\n"
    else:
        weaknesses_md += "- No major weaknesses detected!\n"
    
    strengths_weaknesses_md = strengths_md + weaknesses_md
    
    # Suggestions
    suggestions_md = "## 💡 Actionable Suggestions\n\n"
    for i, suggestion in enumerate(suggestions, 1):
        suggestions_md += f"{i}. {suggestion}\n\n"
    
    return summary_md, scores_md, skill_table_md, missing_md, strengths_weaknesses_md, suggestions_md


# =============================================================================
# GRADIO UI
# =============================================================================

def create_ui():
    """
    Create modern Gradio interface with tabs and formatted outputs.
    """
    
    with gr.Blocks(theme=gr.themes.Soft(), title="AI Resume Reviewer") as app:
        
        gr.Markdown("""
        # 🎯 AI-Style Resume Reviewer
        ### AWS + Terraform Portfolio Project
        
        **Analyze your resume for Cloud, Security, and DevOps roles**
        
        Get instant feedback on ATS compatibility, skill matches, and improvement areas using advanced NLP and rule-based analysis.
        """)
        
        with gr.Row():
            with gr.Column(scale=1):
                gr.Markdown("### 📤 Upload Your Resume")
                
                role_dropdown = gr.Dropdown(
                    choices=list(ROLE_SKILLS.keys()),
                    label="🎯 Target Role",
                    value="Cloud Engineer",
                    info="Select the role you're applying for"
                )
                
                pdf_input = gr.File(
                    label="📄 Upload PDF Resume",
                    file_types=[".pdf"],
                    type="binary"
                )
                
                gr.Markdown("**OR**")
                
                text_input = gr.Textbox(
                    label="📝 Paste Resume Text",
                    lines=8,
                    placeholder="Paste your resume content here..."
                )
                
                analyze_btn = gr.Button("🚀 Analyze Resume", variant="primary", size="lg")
                
                gr.Markdown("""
                ---
                **💡 Tips:**
                - Supports multi-page PDFs
                - Works completely offline
                - No data is stored or shared
                """)
            
            with gr.Column(scale=2):
                gr.Markdown("### 📊 Analysis Results")
                
                with gr.Tabs():
                    with gr.Tab("📄 Summary"):
                        summary_output = gr.Markdown()
                    
                    with gr.Tab("🎯 Scores"):
                        scores_output = gr.Markdown()
                    
                    with gr.Tab("✅ Skill Match"):
                        skill_match_output = gr.Markdown()
                    
                    with gr.Tab("🚨 Skill Gaps"):
                        missing_skills_output = gr.Markdown()
                    
                    with gr.Tab("💪 Strengths & Weaknesses"):
                        strengths_weaknesses_output = gr.Markdown()
                    
                    with gr.Tab("💡 Suggestions"):
                        suggestions_output = gr.Markdown()
        
        # Connect the analyze button
        analyze_btn.click(
            fn=analyze_resume,
            inputs=[pdf_input, text_input, role_dropdown],
            outputs=[
                summary_output,
                scores_output,
                skill_match_output,
                missing_skills_output,
                strengths_weaknesses_output,
                suggestions_output
            ]
        )
        
        gr.Markdown("""
        ---
        ### 🔧 How It Works
        
        **Analysis Pipeline:**
        1. **PDF Parsing** - Robust multi-page PDF text extraction
        2. **Section Detection** - Identifies Skills, Experience, Projects, Education
        3. **Keyword Matching** - Uses synonyms and normalization (e.g., "K8s" = "Kubernetes")
        4. **Weighted Scoring** - Skills (40%) + Experience (35%) + Projects (15%) + Education (10%)
        5. **Gap Analysis** - Compares against role-specific skill requirements
        6. **Smart Suggestions** - Actionable advice based on detected weaknesses
        
        **Tech Stack:** Python • Gradio • PyPDF2 • Regex • NLP Techniques
        """)
    
    return app


# =============================================================================
# LAUNCH APPLICATION
# =============================================================================

if __name__ == "__main__":
    app = create_ui()
    app.launch(
        server_name="0.0.0.0",
        server_port=7860,
        share=False
    )