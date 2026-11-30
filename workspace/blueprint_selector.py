
import json
import os

class BlueprintSelector:
    def __init__(self, index_path="execution_library/index.json"):
        if os.path.exists(index_path):
            with open(index_path, "r") as f:
                self.blueprints = json.load(f)
        else:
            self.blueprints = {}

    def select(self, user_request):
        req_lower = user_request.lower()
        selected = []
        
        # Keyword matching / semantic categorization
        keywords = {
            "saas": ["blueprint-sw-saas", "blueprint-sw-fullstack", "blueprint-qa-e2e", "blueprint-sw-payments"],
            "subscription": ["blueprint-sw-saas", "blueprint-sw-payments"],
            "payment": ["blueprint-sw-payments"],
            "debug": ["blueprint-dbg-diagnose-errors", "blueprint-dbg-runtime-failures", "blueprint-dbg-build-failures"],
            "next.js": ["blueprint-sw-frontend", "blueprint-dbg-build-failures"],
            "crash": ["blueprint-dbg-runtime-failures", "blueprint-dbg-build-failures"],
            "build": ["blueprint-sw-fullstack"],
            "research": ["blueprint-res-technical", "blueprint-res-web", "blueprint-res-synthesis"],
            "startup": ["blueprint-res-market", "blueprint-res-competitor", "blueprint-res-technical"],
            "csv": ["blueprint-data-cleaning", "blueprint-data-eda", "blueprint-data-viz"],
            "dataset": ["blueprint-data-eda", "blueprint-data-stats"],
            "dashboard": ["blueprint-data-dashboard", "blueprint-data-viz"],
            "proposal": ["blueprint-gen-proposal", "blueprint-gen-report"],
            "business": ["blueprint-gen-proposal", "blueprint-gen-report"],
            "python": ["blueprint-sw-cli", "blueprint-sw-automation-tool"],
            "automation": ["blueprint-auto-browser", "blueprint-auto-files", "blueprint-sw-automation-tool"],
            "refactor": ["blueprint-dbg-refactoring", "blueprint-dbg-unfamiliar-code"],
            "legacy": ["blueprint-dbg-modernizing", "blueprint-dbg-unfamiliar-code"],
            "ai": ["blueprint-sw-ai-app", "blueprint-gen-summary"],
            "document": ["blueprint-gen-summary", "blueprint-res-docs"],
            "assistant": ["blueprint-sw-ai-app", "blueprint-gen-summary"],
            "database": ["blueprint-dbg-database", "blueprint-sw-relational-db"],
            "query": ["blueprint-dbg-database", "blueprint-data-sql"],
            "slow": ["blueprint-dbg-performance", "blueprint-dbg-database"],
            "multi-agent": ["blueprint-sw-multiagent", "blueprint-auto-multiagent"],
            "project": ["blueprint-gen-planning", "blueprint-auto-multiagent"],
            "coordinate": ["blueprint-auto-multiagent", "blueprint-gen-planning"]
        }

        matched_keys = set()
        for kw, bp_list in keywords.items():
            if kw in req_lower:
                for bp in bp_list:
                    matched_keys.add(bp)

        # Fallback if no direct keyword match
        if not matched_keys:
            matched_keys = {"blueprint-sw-fullstack", "blueprint-gen-planning"}

        result_blueprints = []
        for key in matched_keys:
            if key in self.blueprints:
                result_blueprints.append({
                    "id": key,
                    "title": self.blueprints[key]["title"],
                    "category": self.blueprints[key]["category"]
                })

        return result_blueprints

if __name__ == "__main__":
    selector = BlueprintSelector()
    test_cases = [
        "Build a SaaS application with subscription payments.",
        "Debug a Next.js application that crashes during production builds.",
        "Research the feasibility of a startup idea.",
        "Analyze a CSV dataset and create a dashboard.",
        "Write a professional business proposal.",
        "Build a Python automation tool.",
        "Refactor an unfamiliar legacy codebase.",
        "Build an AI-powered document assistant.",
        "Investigate a slow database query.",
        "Plan and coordinate a multi-agent development project."
    ]

    print("=== TESTING BLUEPRINT SELECTOR ON 10 TEST CASES ===")
    for i, tc in enumerate(test_cases, 1):
        bps = selector.select(tc)
        print(f"\nTest {i}: \"{tc}\"")
        print("  -> Selected Blueprints:")
        for bp in bps:
            print(f"     * [{bp['category']}] {bp['title']} ({bp['id']})")
