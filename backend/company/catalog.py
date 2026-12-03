"""Exact 12-department, 120-employee catalog, 11-floor HQ layout, and 120 voice identities."""

from __future__ import annotations

from typing import Any

# 25 real offline English macOS `say` voices verified on this host via `say -v "?"`
REAL_MACOS_EN_VOICES: tuple[str, ...] = (
    "Daniel", "Samantha", "Alex", "Karen", "Fred", "Albert", "Junior", "Kathy",
    "Ralph", "Victoria", "Princess", "Vicki", "Bruce", "Agnes", "Deranged",
    "Bahh", "Bells", "Boing", "Bubbles", "Cellos", "Good News", "Bad News",
    "Jester", "Wobble", "Superstar",
)

VOICE_STYLES: tuple[str, ...] = (
    "executive_calm", "analytical_crisp", "technical_direct", "warm_collaborative",
    "research_measured", "security_firm", "creative_expressive", "support_empathetic",
)

FEMALE_ROLES_HINTS = (
    "Designer", "UX", "Copywriter", "Social Media", "HR", "Customer Support",
    "Marketing", "Privacy", "Training", "Employee Experience", "Brand",
)

GLB_ASSETS: tuple[str, ...] = (
    "/models/agents/readyplayer.me.glb",
    "/models/employees/tukaram.glb",
    "/models/employees/yash.glb",
    "/models/employees/harshal.glb",
    "/models/employees/vaishu.glb",
    "/models/employees/shrushti.glb",
    "/models/agents/Soldier.glb",
)

HAIR_STYLES: tuple[str, ...] = ("short_part", "swept_wave", "textured_crop", "slick_back", "bob")
HAIR_COLORS: tuple[str, ...] = ("#18181b", "#291d16", "#3b2618", "#4b5563", "#1e293b", "#5c3317")
SKIN_TINTS: tuple[str, ...] = ("#dfb496", "#c68c64", "#e5bfa6", "#a66b46", "#d29978", "#f1c7ad")
ACCESSORIES: tuple[str, ...] = (
    "earpiece", "titanium_glasses", "ar_glasses", "round_glasses",
    "sunglasses", "lanyard", "watch", "none",
)

COMPANY_FLOORS: tuple[dict[str, Any], ...] = (
    {
        "floor_number": 10,
        "name": "Floor 10 — Executive Headquarters",
        "department_id": "dept-executive",
        "description": "Primary Living World control floor: CEO private office, Executive Boardroom, Central AI Command Centre, Monitoring Wall, CTO/COO offices, and panoramic skyline windows.",
        "accent_color": "#f59e0b",
        "rooms": [
            "CEO Private Office", "Executive Boardroom", "Central AI Command Centre",
            "Company-Wide Monitoring Wall", "Executive Meeting Room", "Strategy Planning Room",
            "Visitor Meeting Lounge", "CTO Office", "COO Office", "Executive Collaboration Space",
        ],
    },
    {
        "floor_number": 9,
        "name": "Floor 9 — Engineering & DevOps",
        "department_id": "dept-engineering",
        "description": "Development workstations, programming stations, system architecture workspace, DevOps control room, build monitoring displays, and technical collaboration room.",
        "accent_color": "#34d399",
        "rooms": [
            "Development Workstations", "Programming Stations", "System Architecture Workspace",
            "DevOps Control Room", "Build Monitoring Displays", "Technical Collaboration Room",
        ],
    },
    {
        "floor_number": 8,
        "name": "Floor 8 — AI Research & Development",
        "department_id": "dept-ai-research",
        "description": "AI research laboratory, model evaluation room, experimentation area, machine learning workstations, and research collaboration room.",
        "accent_color": "#38bdf8",
        "rooms": [
            "AI Research Laboratory", "Model Evaluation Room", "Experimentation Area",
            "Machine Learning Workstations", "Research Collaboration Room",
        ],
    },
    {
        "floor_number": 7,
        "name": "Floor 7 — Data Engineering",
        "department_id": "dept-data",
        "description": "Data architecture workspace, database monitoring room, ETL development stations, analytics room, and data visualization displays.",
        "accent_color": "#a78bfa",
        "rooms": [
            "Data Architecture Workspace", "Database Monitoring Room", "ETL Development Stations",
            "Analytics Room", "Data Visualization Displays",
        ],
    },
    {
        "floor_number": 6,
        "name": "Floor 6 — Cybersecurity",
        "department_id": "dept-security",
        "description": "Security operations centre (SOC), threat monitoring wall, security analyst workstations, incident response room, and access control room.",
        "accent_color": "#fbbf24",
        "rooms": [
            "Security Operations Centre", "Threat Monitoring Wall", "Security Analyst Workstations",
            "Incident Response Room", "Access Control Room",
        ],
    },
    {
        "floor_number": 5,
        "name": "Floor 5 — Product & Design",
        "department_id": "dept-product-design",
        "description": "Product design studio, UI/UX workspace, 3D design studio, character modelling stations, and animation review room.",
        "accent_color": "#f472b6",
        "rooms": [
            "Product Design Studio", "UI/UX Workspace", "3D Design Studio",
            "Character Modelling Stations", "Animation Review Room",
        ],
    },
    {
        "floor_number": 4,
        "name": "Floor 4 — Quality Assurance",
        "department_id": "dept-qa",
        "description": "Software testing laboratory, automated testing dashboards, device testing area, performance testing room, and release validation workspace.",
        "accent_color": "#2dd4bf",
        "rooms": [
            "Software Testing Laboratory", "Automated Testing Dashboards", "Device Testing Area",
            "Performance Testing Room", "Release Validation Workspace",
        ],
    },
    {
        "floor_number": 3,
        "name": "Floor 3 — Marketing & Sales",
        "department_id": "dept-marketing",
        "description": "Marketing creative studio, social media production workspace, sales offices, client presentation room, and business development workspace.",
        "accent_color": "#fb7185",
        "rooms": [
            "Marketing Creative Studio", "Social Media Production Workspace", "Sales Offices",
            "Client Presentation Room", "Business Development Workspace",
        ],
    },
    {
        "floor_number": 2,
        "name": "Floor 2 — Finance & Administration",
        "department_id": "dept-finance",
        "description": "Finance department, budget planning office, accounting workspace, administration office, and procurement workspace.",
        "accent_color": "#60a5fa",
        "rooms": [
            "Finance Department", "Budget Planning Office", "Accounting Workspace",
            "Administration Office", "Procurement Workspace",
        ],
    },
    {
        "floor_number": 1,
        "name": "Floor 1 — Human Resources & Customer Support",
        "department_id": "dept-hr-support",
        "description": "Recruitment office, employee training room, customer support centre, knowledge base workspace, and employee collaboration area.",
        "accent_color": "#22d3ee",
        "rooms": [
            "Recruitment Office", "Employee Training Room", "Customer Support Centre",
            "Knowledge Base Workspace", "Employee Collaboration Area",
        ],
    },
    {
        "floor_number": 0,
        "name": "Ground Floor — Reception & Security Lobby",
        "department_id": None,
        "description": "Main reception, security entrance, visitor waiting area, company branding atrium, meeting rooms, and lobby.",
        "accent_color": "#94a3b8",
        "rooms": [
            "Main Reception", "Security Entrance", "Visitor Waiting Area",
            "Company Branding Atrium", "Lobby Meeting Rooms",
        ],
    },
)

COMPANY_DEPARTMENTS: tuple[dict[str, Any], ...] = (
    {
        "id": "dept-executive",
        "name": "Executive Leadership",
        "floor_number": 10,
        "accent_color": "#f59e0b",
        "description": "Strategic direction, cross-department orchestration, governance, and executive approvals.",
        "roles": [
            "CEO", "CTO", "COO", "CFO", "CIO",
            "Chief Security Officer", "Chief Product Officer", "Chief Marketing Officer",
            "Chief Research Officer", "Executive Strategy Analyst",
        ],
        "skills": ["executive_orchestration", "strategic_planning", "risk_governance", "capital_allocation"],
        "tools": ["company_orchestrator", "approval_gate", "knowledge_query", "executive_brief"],
    },
    {
        "id": "dept-engineering",
        "name": "Engineering",
        "floor_number": 9,
        "accent_color": "#34d399",
        "description": "Architecture, frontend, backend, APIs, mobile, desktop, and cloud integrations.",
        "roles": [
            "Software Architect", "Frontend Developer", "Backend Developer", "Full Stack Developer",
            "API Engineer", "Mobile Developer", "Desktop Developer", "DevOps Engineer",
            "Cloud Infrastructure Engineer", "Integration Engineer",
        ],
        "skills": ["code_analysis", "system_architecture", "api_design", "ci_cd"],
        "tools": ["repo_search", "ast_symbols", "build_check", "test_runner"],
    },
    {
        "id": "dept-ai-research",
        "name": "AI Research and Development",
        "floor_number": 8,
        "accent_color": "#38bdf8",
        "description": "Local/online model evaluation, NLP, computer vision, experimentation, and research synthesis.",
        "roles": [
            "AI Research Lead", "Machine Learning Engineer", "Deep Learning Engineer", "NLP Engineer",
            "Computer Vision Engineer", "Research Analyst", "Experimentation Engineer",
            "Model Evaluation Engineer", "Innovation Researcher", "Technical Research Writer",
        ],
        "skills": ["model_evaluation", "experiment_design", "nlp_retrieval", "research_synthesis"],
        "tools": ["model_router", "memory_search", "benchmark_runner", "doc_reader"],
    },
    {
        "id": "dept-data",
        "name": "Data Engineering",
        "floor_number": 7,
        "accent_color": "#a78bfa",
        "description": "Data architecture, SQL/Python pipelines, ETL, Spark/Databricks, quality, and DBA operations.",
        "roles": [
            "Data Engineering Lead", "Data Architect", "SQL Engineer", "Python Data Engineer",
            "ETL Developer", "Spark Engineer", "Databricks Engineer", "Data Quality Engineer",
            "Analytics Engineer", "Database Administrator",
        ],
        "skills": ["sql_modeling", "etl_pipelines", "data_quality", "schema_governance"],
        "tools": ["db_inspect", "schema_check", "analytics_query", "backup_verify"],
    },
    {
        "id": "dept-product-design",
        "name": "Product and Design",
        "floor_number": 5,
        "accent_color": "#f472b6",
        "description": "Product strategy, UX research, UI/UX design, 3D modeling, character/animation design, and shaders.",
        "roles": [
            "Product Manager", "Product Analyst", "UX Researcher", "UI Designer", "UX Designer",
            "3D Artist", "Character Designer", "Animation Designer", "Graphics Engineer",
            "Design System Engineer",
        ],
        "skills": ["product_specs", "ux_research", "3d_asset_design", "design_systems"],
        "tools": ["product_intel", "ux_audit", "asset_inspector", "spec_writer"],
    },
    {
        "id": "dept-security",
        "name": "Cybersecurity",
        "floor_number": 6,
        "accent_color": "#fbbf24",
        "description": "AppSec, security audits, threat intelligence, IAM, privacy, incident response, and compliance.",
        "roles": [
            "Security Manager", "Application Security Engineer", "Security Auditor",
            "Vulnerability Analyst", "Threat Intelligence Analyst", "Network Security Engineer",
            "Identity and Access Engineer", "Privacy Engineer", "Incident Response Analyst",
            "Compliance Analyst",
        ],
        "skills": ["security_audit", "rbac_verification", "threat_modeling", "privacy_compliance"],
        "tools": ["security_scan", "audit_log_read", "permission_check", "policy_verify"],
    },
    {
        "id": "dept-qa",
        "name": "Quality Assurance",
        "floor_number": 4,
        "accent_color": "#2dd4bf",
        "description": "Manual, automated, API, performance, UI, integration, regression, security, and release testing.",
        "roles": [
            "QA Manager", "Manual Tester", "Automation Tester", "API Tester", "Performance Tester",
            "UI Tester", "Integration Tester", "Regression Tester", "Security Tester",
            "Release Validation Engineer",
        ],
        "skills": ["test_planning", "regression_testing", "api_verification", "perf_benchmarking"],
        "tools": ["test_runner", "health_probe", "perf_snapshot", "release_checklist"],
    },
    {
        "id": "dept-operations",
        "name": "Operations",
        "floor_number": 9,  # Shared Engineering & Ops Floor 9 (Operations Hub Wing)
        "accent_color": "#60a5fa",
        "description": "Infrastructure monitoring, SRE, deployments, builds, automation, and technical support ops.",
        "roles": [
            "Operations Manager", "Infrastructure Monitor", "Site Reliability Engineer",
            "Deployment Coordinator", "Build Engineer", "Automation Engineer", "Resource Manager",
            "Process Analyst", "Incident Coordinator", "Technical Support Engineer",
        ],
        "skills": ["sre_monitoring", "build_orchestration", "resource_scheduling", "incident_triage"],
        "tools": ["resource_monitor", "build_status", "scheduler_control", "log_inspector"],
    },
    {
        "id": "dept-marketing",
        "name": "Marketing",
        "floor_number": 3,
        "accent_color": "#fb7185",
        "description": "Brand strategy, SEO, content, social media, copywriting, video planning, and growth analytics.",
        "roles": [
            "Marketing Director", "SEO Specialist", "Content Strategist", "Social Media Manager",
            "Copywriter", "Video Content Planner", "Advertising Analyst", "Brand Manager",
            "Market Researcher", "Growth Strategist",
        ],
        "skills": ["content_strategy", "brand_messaging", "seo_optimization", "growth_analytics"],
        "tools": ["doc_writer", "market_notes", "release_notes_draft", "approval_request"],
    },
    {
        "id": "dept-sales",
        "name": "Sales and Business",
        "floor_number": 3,  # Floor 3 — Marketing & Sales
        "accent_color": "#f97316",
        "description": "Enterprise sales, business development, lead research, CRM, partnerships, proposals, and revenue.",
        "roles": [
            "Sales Director", "Business Development Manager", "Lead Researcher", "Sales Analyst",
            "CRM Specialist", "Partnership Manager", "Market Analyst", "Proposal Writer",
            "Revenue Analyst", "Customer Relationship Manager",
        ],
        "skills": ["business_development", "proposal_drafting", "revenue_modeling", "partner_strategy"],
        "tools": ["proposal_builder", "market_notes", "revenue_calc", "approval_request"],
    },
    {
        "id": "dept-finance",
        "name": "Finance and Administration",
        "floor_number": 2,
        "accent_color": "#3b82f6",
        "description": "Financial analysis, budgeting, cost control, accounting, procurement, contracts, and admin.",
        "roles": [
            "Finance Manager", "Financial Analyst", "Budget Analyst", "Cost Controller",
            "Accounting Assistant", "Procurement Analyst", "Resource Planner",
            "Documentation Specialist", "Contract Analyst", "Administrative Coordinator",
        ],
        "skills": ["cost_estimation", "budget_planning", "contract_review", "procurement_control"],
        "tools": ["budget_estimator", "cost_sheet", "contract_check", "approval_request"],
    },
    {
        "id": "dept-hr-support",
        "name": "Human Resources and Customer Support",
        "floor_number": 1,
        "accent_color": "#22d3ee",
        "description": "Recruitment, training, workforce planning, employee experience, helpdesk, and knowledge base.",
        "roles": [
            "HR Manager", "Recruitment Specialist", "Training Coordinator", "Workforce Planner",
            "Employee Experience Specialist", "Customer Support Manager", "Customer Support Agent",
            "Technical Helpdesk Agent", "Feedback Analyst", "Knowledge Base Specialist",
        ],
        "skills": ["workforce_planning", "training_curricula", "customer_triage", "kb_curation"],
        "tools": ["kb_search", "training_log", "feedback_summary", "ticket_triage"],
    },
)

FIRST_NAMES: tuple[str, ...] = (
    "Aarav", "Elena", "Marcus", "Priya", "Liam", "Sophia", "Noah", "Zara", "Kiran", "Maya",
    "Ethan", "Ananya", "Lucas", "Nadia", "Rohan", "Clara", "Julian", "Meera", "Owen", "Talia",
    "Vikram", "Chloe", "Soren", "Riya", "Caleb", "Hannah", "Arjun", "Leila", "Devon", "Sana",
)

LAST_NAMES: tuple[str, ...] = (
    "Sharma", "Vance", "Patel", "Kowalski", "Nair", "Mercer", "Rao", "Bennett", "Iyer", "Moreau",
    "Verma", "Sato", "Desai", "Lindqvist", "Kapoor", "al-Mansoor", "Kulkarni", "Okafor", "Joshi", "Rossi",
)

PERSONALITY_TRAITS: tuple[str, ...] = (
    "Methodical, evidence-driven, and concise under pressure.",
    "Collaborative systems thinker who validates assumptions early.",
    "Detail-obsessed specialist focused on zero-defect deliverables.",
    "Pragmatic builder who balances speed with architectural clarity.",
    "Inquisitive analyst who cross-checks sources before reporting.",
    "Calm coordinator who resolves blockers across teams.",
)


def build_120_employees() -> list[dict[str, Any]]:
    """Deterministically generate exactly 120 unique AI employees (12 departments x 10 roles)."""
    employees: list[dict[str, Any]] = []
    ceo_id = "titan-emp-001"

    global_idx = 0
    for d_idx, dept in enumerate(COMPANY_DEPARTMENTS):
        dept_id = dept["id"]
        dept_name = dept["name"]
        floor_num = int(dept["floor_number"])
        dept_head_id = f"titan-emp-{global_idx + 1:03d}"

        for r_idx, role in enumerate(dept["roles"]):
            global_idx += 1
            emp_id = f"titan-emp-{global_idx:03d}"
            emp_code = f"NX-{global_idx:03d}"

            if global_idx == 1:
                display_name = "ORION (CEO)"
                manager_id = None
            elif d_idx == 0:
                # Executive leadership reports directly to CEO
                first = FIRST_NAMES[(global_idx * 3) % len(FIRST_NAMES)]
                last = LAST_NAMES[(global_idx * 5) % len(LAST_NAMES)]
                display_name = f"{first} {last}"
                manager_id = ceo_id
            elif r_idx == 0:
                # Department head reports to CEO (or executive sponsor)
                first = FIRST_NAMES[(global_idx * 3) % len(FIRST_NAMES)]
                last = LAST_NAMES[(global_idx * 5) % len(LAST_NAMES)]
                display_name = f"{first} {last}"
                manager_id = ceo_id
            else:
                # Department staff report to their department head
                first = FIRST_NAMES[(global_idx * 3) % len(FIRST_NAMES)]
                last = LAST_NAMES[(global_idx * 5) % len(LAST_NAMES)]
                display_name = f"{first} {last}"
                manager_id = dept_head_id

            # Role-tailored skills & system prompt (never identical across employees)
            role_slug = role.lower().replace(" ", "_")
            skills = list(dict.fromkeys([role_slug, *dept["skills"]]))
            tools = list(dept["tools"])
            personality = PERSONALITY_TRAITS[(global_idx + r_idx) % len(PERSONALITY_TRAITS)]
            system_prompt = (
                f"You are {display_name}, {role} in {dept_name} (Floor {floor_num}) at NEURON TITAN X. "
                f"Personality: {personality} Focus strictly on {role} responsibilities using permitted tools {tools}. "
                "Never fabricate completion or bypass approval gates."
            )

            # Character asset & distinct appearance (no cloned silhouettes)
            is_female_hint = any(h in role for h in FEMALE_ROLES_HINTS) or (global_idx % 4 == 3)
            if role == "Chief Security Officer" or role == "Security Manager":
                asset = "/models/agents/Soldier.glb"
            elif is_female_hint:
                asset = "/models/employees/vaishu.glb" if global_idx % 2 == 0 else "/models/employees/shrushti.glb"
            else:
                asset = GLB_ASSETS[global_idx % 4]

            appearance = {
                "accent_color": dept["accent_color"],
                "top_color": dept["accent_color"] if r_idx == 0 else "#1e293b",
                "bottom_color": "#0f172a" if global_idx % 2 == 0 else "#1e293b",
                "skin_tint": SKIN_TINTS[global_idx % len(SKIN_TINTS)],
                "hair_style": HAIR_STYLES[global_idx % len(HAIR_STYLES)],
                "hair_color": HAIR_COLORS[global_idx % len(HAIR_COLORS)],
                "accessory": ACCESSORIES[global_idx % len(ACCESSORIES)],
                "height_m": round(1.65 + ((global_idx * 7) % 18) * 0.01, 2),
                "show_beard": (not is_female_hint) and (global_idx % 3 == 0),
            }

            # Individual voice profile across real macOS `say` voices + pitch/rate/style
            voice_name = REAL_MACOS_EN_VOICES[global_idx % len(REAL_MACOS_EN_VOICES)]
            voice_profile = {
                "voice_profile_id": f"vp-{emp_code.lower()}",
                "engine": "macos_say",
                "voice_preset": voice_name,
                "voice_style": VOICE_STYLES[(d_idx + r_idx) % len(VOICE_STYLES)],
                "speaking_rate_wpm": 168 + ((global_idx * 5) % 36),
                "pitch_shift": round(-0.15 + ((global_idx * 3) % 11) * 0.03, 2),
                "language": "en-US",
                "pronunciation_hints": {"NEURON": "nyoo-ron", role: role},
                "activity_state": "idle",
            }

            employees.append(
                {
                    "id": emp_id,
                    "employee_code": emp_code,
                    "name": display_name,
                    "role": role,
                    "department_id": dept_id,
                    "department_name": dept_name,
                    "manager_id": manager_id,
                    "floor_number": floor_num,
                    "workstation_id": f"ws-f{floor_num:02d}-{d_idx + 1:02d}-{r_idx + 1:02d}",
                    "personality": personality,
                    "skills": skills,
                    "tools_allowlist": tools,
                    "system_prompt": system_prompt,
                    "memory_namespace": f"ns/{dept_id}/{emp_code.lower()}",
                    "character_asset": asset,
                    "appearance": appearance,
                    "voice_profile": voice_profile,
                }
            )

    assert len(employees) == 120, f"Expected 120 employees, got {len(employees)}"
    return employees
