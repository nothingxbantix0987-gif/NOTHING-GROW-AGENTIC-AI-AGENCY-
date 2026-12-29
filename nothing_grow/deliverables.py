"""Local, deterministic deliverable templates for specialist agents.

These helpers create useful starting documents from the user's task. They do not
claim to browse the web, execute code, publish content, or contact customers.
"""


def build_deliverable(agent_name: str, task: str) -> dict:
    """Return a structured, reviewable draft appropriate to a specialist."""
    clean_task = task.strip()
    if agent_name == "Research Agent":
        return {
            "type": "research_brief",
            "title": f"Research brief: {clean_task}",
            "research_questions": [
                f"What are the key facts about: {clean_task}?",
                "What do authoritative and primary sources say?",
                "Where do sources disagree or leave uncertainty?",
            ],
            "source_log": [],
            "evidence_table": [],
            "summary_sections": [
                "Verified findings",
                "Conflicting evidence",
                "Limitations and open questions",
                "Conclusion",
            ],
            "status": "template_only_sources_not_fetched",
        }
    if agent_name == "Coding Agent":
        return {
            "type": "engineering_work_item",
            "title": f"Engineering task: {clean_task}",
            "sections": {
                "expected_behaviour": "Describe the intended result.",
                "actual_behaviour": "Record the observed result and error.",
                "reproduction": ["1. Add exact reproduction steps."],
                "root_cause": "Not assessed; inspect the relevant code first.",
                "proposed_change": "Choose the smallest maintainable fix.",
                "tests": ["Normal case", "Edge case", "Invalid input", "Regression case"],
                "review_checklist": [
                    "Review the diff",
                    "Check for secrets and unsafe side effects",
                    "Run the test suite",
                ],
            },
            "status": "analysis_template_only_no_code_executed",
        }
    if agent_name == "Content Agent":
        return {
            "type": "content_draft",
            "topic": clean_task,
            "audience": "To be confirmed",
            "language": "To be confirmed",
            "script": [
                {"section": "Hook", "draft": f"Have you ever wondered about {clean_task}?"},
                {"section": "Main explanation", "draft": "Explain one useful idea in simple, accurate steps."},
                {"section": "Takeaway", "draft": "Summarize the most important point."},
                {"section": "Close", "draft": "Invite viewers to learn more without misleading claims."},
            ],
            "metadata": {
                "title_ideas": [clean_task[:70]],
                "description": "Add a concise summary and verify every factual claim before publishing.",
                "captions": "Create captions from the final reviewed narration.",
            },
            "status": "editable_first_draft_not_published",
        }
    if agent_name == "Business Agent":
        return {
            "type": "lean_business_brief",
            "idea": clean_task,
            "sections": {
                "customer_problem": "Define the specific problem to solve.",
                "target_customer": "Describe one narrow customer group.",
                "offer": "State the service or product and its boundaries.",
                "validation": ["Interview potential users", "Test a small prototype", "Record evidence of demand"],
                "delivery": "List the work, time and tools needed.",
                "costs_and_pricing": "Estimate costs before choosing a price.",
                "risks": ["Weak demand", "Unclear scope", "Time constraints"],
                "next_step": "Choose one low-cost validation action.",
            },
            "status": "planning_template_no_sales_or_outreach",
        }
    return {
        "type": "general_action_brief",
        "goal": clean_task,
        "sections": [
            "Define the desired outcome",
            "List constraints and assumptions",
            "Break work into verifiable steps",
            "Check risks and dependencies",
            "Review the result against success criteria",
        ],
        "status": "planning_draft",
    }
