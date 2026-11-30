
import os
import json

blueprints = {
    # A. Software Engineering
    "blueprint-sw-fullstack": {"category": "Software Engineering", "title": "Full-Stack Application Development"},
    "blueprint-sw-frontend": {"category": "Software Engineering", "title": "Frontend Application Development"},
    "blueprint-sw-backend": {"category": "Software Engineering", "title": "Backend Service Development"},
    "blueprint-sw-restapi": {"category": "Software Engineering", "title": "REST API Design & Implementation"},
    "blueprint-sw-graphql": {"category": "Software Engineering", "title": "GraphQL API Development"},
    "blueprint-sw-cli": {"category": "Software Engineering", "title": "CLI Tool Development"},
    "blueprint-sw-desktop": {"category": "Software Engineering", "title": "Desktop Application Development"},
    "blueprint-sw-mobile": {"category": "Software Engineering", "title": "Mobile Application Development"},
    "blueprint-sw-saas": {"category": "Software Engineering", "title": "SaaS Platform Architecture"},
    "blueprint-sw-auth": {"category": "Software Engineering", "title": "Authentication Systems Implementation"},
    "blueprint-sw-relational-db": {"category": "Software Engineering", "title": "Relational Database Design"},
    "blueprint-sw-nosql-db": {"category": "Software Engineering", "title": "NoSQL Database Design"},
    "blueprint-sw-payments": {"category": "Software Engineering", "title": "Payment Gateway Integration"},
    "blueprint-sw-thirdparty-api": {"category": "Software Engineering", "title": "Third-Party API Integration"},
    "blueprint-sw-realtime": {"category": "Software Engineering", "title": "Real-Time Application Architecture"},
    "blueprint-sw-ai-app": {"category": "Software Engineering", "title": "AI-Powered Application Development"},
    "blueprint-sw-multiagent": {"category": "Software Engineering", "title": "Multi-Agent System Architecture"},
    "blueprint-sw-browser-ext": {"category": "Software Engineering", "title": "Browser Extension Development"},
    "blueprint-sw-automation-tool": {"category": "Software Engineering", "title": "Automation Tool Engineering"},
    "blueprint-sw-dev-tool": {"category": "Software Engineering", "title": "Developer Tool Creation"},

    # B. Debugging and Maintenance
    "blueprint-dbg-unfamiliar-code": {"category": "Debugging and Maintenance", "title": "Investigating Unfamiliar Codebases"},
    "blueprint-dbg-diagnose-errors": {"category": "Debugging and Maintenance", "title": "Diagnosing Errors"},
    "blueprint-dbg-build-failures": {"category": "Debugging and Maintenance", "title": "Debugging Build Failures"},
    "blueprint-dbg-runtime-failures": {"category": "Debugging and Maintenance", "title": "Debugging Runtime Failures"},
    "blueprint-dbg-dependency-conflicts": {"category": "Debugging and Maintenance", "title": "Resolving Dependency Conflicts"},
    "blueprint-dbg-performance": {"category": "Debugging and Maintenance", "title": "Diagnosing Performance Problems"},
    "blueprint-dbg-security": {"category": "Debugging and Maintenance", "title": "Fixing Security Vulnerabilities"},
    "blueprint-dbg-refactoring": {"category": "Debugging and Maintenance", "title": "Refactoring Existing Applications"},
    "blueprint-dbg-modernizing": {"category": "Debugging and Maintenance", "title": "Modernizing Legacy Systems"},
    "blueprint-dbg-codereview": {"category": "Debugging and Maintenance", "title": "Conducting Code Reviews"},
    "blueprint-dbg-regression": {"category": "Debugging and Maintenance", "title": "Writing Regression Tests"},
    "blueprint-dbg-intermittent": {"category": "Debugging and Maintenance", "title": "Investigating Intermittent Failures"},
    "blueprint-dbg-database": {"category": "Debugging and Maintenance", "title": "Diagnosing Database Problems"},
    "blueprint-dbg-deployment": {"category": "Debugging and Maintenance", "title": "Troubleshooting Deployment Failures"},

    # C. Software Quality
    "blueprint-qa-unit": {"category": "Software Quality", "title": "Unit Testing"},
    "blueprint-qa-integration": {"category": "Software Quality", "title": "Integration Testing"},
    "blueprint-qa-e2e": {"category": "Software Quality", "title": "End-to-End Testing"},
    "blueprint-qa-load": {"category": "Software Quality", "title": "Load Testing"},
    "blueprint-qa-stress": {"category": "Software Quality", "title": "Stress Testing"},
    "blueprint-qa-security": {"category": "Software Quality", "title": "Security Testing"},
    "blueprint-qa-accessibility": {"category": "Software Quality", "title": "Accessibility Testing"},
    "blueprint-qa-profiling": {"category": "Software Quality", "title": "Performance Profiling"},
    "blueprint-qa-tdd": {"category": "Software Quality", "title": "Test-Driven Development"},
    "blueprint-qa-cicd": {"category": "Software Quality", "title": "Continuous Integration and Delivery"},

    # D. Research and Information Intelligence
    "blueprint-res-technical": {"category": "Research and Information Intelligence", "title": "Technical Research"},
    "blueprint-res-web": {"category": "Research and Information Intelligence", "title": "Web Research"},
    "blueprint-res-market": {"category": "Research and Information Intelligence", "title": "Market Research"},
    "blueprint-res-competitor": {"category": "Research and Information Intelligence", "title": "Competitor Analysis"},
    "blueprint-res-tech-eval": {"category": "Research and Information Intelligence", "title": "Technology Evaluation"},
    "blueprint-res-opensource": {"category": "Research and Information Intelligence", "title": "Open-Source Repository Evaluation"},
    "blueprint-res-docs": {"category": "Research and Information Intelligence", "title": "Documentation Analysis"},
    "blueprint-res-fact": {"category": "Research and Information Intelligence", "title": "Fact Verification"},
    "blueprint-res-synthesis": {"category": "Research and Information Intelligence", "title": "Research Synthesis"},
    "blueprint-res-report": {"category": "Research and Information Intelligence", "title": "Structured Report Generation"},

    # E. Data and Analytics
    "blueprint-data-cleaning": {"category": "Data and Analytics", "title": "Data Cleaning"},
    "blueprint-data-eda": {"category": "Data and Analytics", "title": "Exploratory Data Analysis"},
    "blueprint-data-stats": {"category": "Data and Analytics", "title": "Statistical Analysis"},
    "blueprint-data-sql": {"category": "Data and Analytics", "title": "SQL Analysis"},
    "blueprint-data-viz": {"category": "Data and Analytics", "title": "Data Visualization"},
    "blueprint-data-dashboard": {"category": "Data and Analytics", "title": "Dashboard Development"},
    "blueprint-data-pipeline": {"category": "Data and Analytics", "title": "Data Pipeline Engineering"},
    "blueprint-data-spreadsheet": {"category": "Data and Analytics", "title": "Spreadsheet Automation"},
    "blueprint-data-forecasting": {"category": "Data and Analytics", "title": "Forecasting"},
    "blueprint-data-quality": {"category": "Data and Analytics", "title": "Data Quality Assessment"},

    # F. Automation and Orchestration
    "blueprint-auto-browser": {"category": "Automation and Orchestration", "title": "Browser Automation"},
    "blueprint-auto-desktop": {"category": "Automation and Orchestration", "title": "Desktop Automation"},
    "blueprint-auto-files": {"category": "Automation and Orchestration", "title": "File Management Automation"},
    "blueprint-auto-api": {"category": "Automation and Orchestration", "title": "API Automation"},
    "blueprint-auto-scheduled": {"category": "Automation and Orchestration", "title": "Scheduled Workflows"},
    "blueprint-auto-multiagent": {"category": "Automation and Orchestration", "title": "Multi-Agent Delegation"},
    "blueprint-auto-parallel": {"category": "Automation and Orchestration", "title": "Parallel Task Execution"},
    "blueprint-auto-autonomous": {"category": "Automation and Orchestration", "title": "Long-Running Autonomous Tasks"},
    "blueprint-auto-recovery": {"category": "Automation and Orchestration", "title": "Failure Recovery"},
    "blueprint-auto-monitoring": {"category": "Automation and Orchestration", "title": "Workflow Monitoring"},

    # G. General Assistant Capabilities
    "blueprint-gen-email": {"category": "General Assistant Capabilities", "title": "Professional Email Writing"},
    "blueprint-gen-proposal": {"category": "General Assistant Capabilities", "title": "Proposal Writing"},
    "blueprint-gen-docs": {"category": "General Assistant Capabilities", "title": "Technical Documentation"},
    "blueprint-gen-report": {"category": "General Assistant Capabilities", "title": "Report Writing"},
    "blueprint-gen-summary": {"category": "General Assistant Capabilities", "title": "Summarizing Documents"},
    "blueprint-gen-presentation": {"category": "General Assistant Capabilities", "title": "Creating Presentations"},
    "blueprint-gen-planning": {"category": "General Assistant Capabilities", "title": "Project Planning"},
    "blueprint-gen-meeting": {"category": "General Assistant Capabilities", "title": "Meeting Preparation"},
    "blueprint-gen-decision": {"category": "General Assistant Capabilities", "title": "Decision Analysis"},
    "blueprint-gen-organization": {"category": "General Assistant Capabilities", "title": "Information Organization"},
    "blueprint-gen-tutoring": {"category": "General Assistant Capabilities", "title": "Learning and Tutoring"},
    "blueprint-gen-comparison": {"category": "General Assistant Capabilities", "title": "Comparing Alternatives"},
    "blueprint-gen-structplan": {"category": "General Assistant Capabilities", "title": "Creating Structured Plans"},
    "blueprint-gen-review": {"category": "General Assistant Capabilities", "title": "Reviewing and Improving Written Work"}
}

os.makedirs("execution_library", exist_ok=True)
with open("execution_library/index.json", "w") as f:
    json.dump(blueprints, f, indent=2)

print(f"Successfully generated execution library index with {len(blueprints)} blueprints.")
