"""Learning labs and setup simulator for Azure design study (AZ-304 / AZ-305).

Ten hands-on labs and four setup scenarios. Labs are checked against real local
state (memory items, audit events) or graded design choices. The simulator
reviews a deployment setup and returns findings (vulnerabilities and gaps),
better alternative settings, a modeled cost change, and a sales summary.

Honesty rules: no live Azure call, no live price, and no security scan. Cost
figures come from the stated unit assumptions and are not a quote. See
docs/learning-labs.md.
"""

from __future__ import annotations

import uuid
from datetime import datetime, timezone
from typing import Any, Callable

from . import __version__
from .models import MemoryStatus

CAVEAT = (
    "Educational simulation from local rules and repo docs. No live Azure deployment, "
    "security scan, or price check was run. Cost is modeled from the stated assumptions, "
    "not a quote."
)

EXAM_INFO: dict[str, Any] = {
    "az-304": {
        "title": "AZ-304 Microsoft Azure Architect Design",
        "status": "retired on 2022-03-31",
        "replacement": "AZ-305: Designing Microsoft Azure Infrastructure Solutions",
        "prerequisites": "AZ-104 (Azure Administrator Associate) is required for the Azure Solutions Architect Expert certification. AZ-204 helps with application depth but is not required.",
        "source": "https://learn.microsoft.com/en-us/credentials/certifications/exams/az-304",
    },
    "az-305": {
        "title": "AZ-305 Designing Microsoft Azure Infrastructure Solutions",
        "status": "live; no retirement date announced",
        "domains": [
            "Design identity, governance, and monitoring solutions (25-30%)",
            "Design data storage solutions (20-25%)",
            "Design business continuity solutions (15-20%)",
            "Design infrastructure solutions (30-35%)",
        ],
        "prerequisites": "AZ-104 (Azure Administrator Associate) is required for the certification.",
        "source": "https://learn.microsoft.com/en-us/credentials/certifications/exams/az-305",
    },
}

TRACKS: list[str] = [
    "AZ-104 Azure Administrator Associate: required for the Azure Solutions Architect Expert certification.",
    "AZ-204 Azure Developer Associate: useful for application depth, but not a prerequisite.",
    "AZ-304 Microsoft Azure Architect Design: retired on 2022-03-31 and replaced by AZ-305.",
    "AZ-305 Designing Microsoft Azure Infrastructure Solutions: the current architect exam.",
]

LABS: list[dict[str, Any]] = [
    {
        "id": "L01",
        "type": "hands-on",
        "title": "Remember, then recall in a new session",
        "exam": "AZ-305 (also AZ-304)",
        "domain": "Design data storage solutions",
        "minutes": 8,
        "summary": "Store one durable profile fact, start a new session, and recall it with no chat history.",
        "scenario": "A user says: 'I prefer EUR currency and short answers.' The next session asks: 'Which currency should I use?'",
        "steps": [
            {
                "step": 1,
                "action": "Open the Agent demo tab and send: I prefer EUR currency and short answers.",
                "expected": "The flow strip shows Remember with key currency.",
            },
            {
                "step": 2,
                "action": "Press New session, then send: Which currency should I use?",
                "expected": "Recall returns the EUR fact with a score and no chat history.",
            },
        ],
        "verify": "memory_item",
        "feedback": "Memory works across sessions when at least one active item exists for this user.",
        "doc": "docs/memory-design.md",
    },
    {
        "id": "L02",
        "type": "hands-on",
        "title": "Supersede a stale value",
        "exam": "AZ-305 (also AZ-304)",
        "domain": "Design data storage solutions",
        "minutes": 8,
        "summary": "Write a new value for the same key and confirm the old one leaves recall.",
        "scenario": "The user changes from EUR to USD currency in the same key slot.",
        "steps": [
            {
                "step": 1,
                "action": "Open the Agent demo tab and send: I prefer EUR currency and short answers.",
                "expected": "A profile item with key currency is stored.",
            },
            {
                "step": 2,
                "action": "Send: From now on I prefer USD currency.",
                "expected": "The old EUR item shows status superseded and recall returns USD only.",
            },
        ],
        "verify": "superseded_item",
        "feedback": "A same-key write supersedes the old item, so stale values do not come back.",
        "doc": "docs/memory-design.md",
    },
    {
        "id": "L03",
        "type": "hands-on",
        "title": "Verify the tamper-evident audit chain",
        "exam": "AZ-305 (also AZ-304)",
        "domain": "Design identity, governance, and monitoring solutions",
        "minutes": 6,
        "summary": "Do one action, then verify that the audit chain links every event with SHA-256.",
        "scenario": "An auditor asks: how do you show that no one edited or removed an audit row?",
        "steps": [
            {
                "step": 1,
                "action": "Do one audited action, for example send a message in Agent demo.",
                "expected": "An audit event appears in the Memory & audit tab.",
            },
            {
                "step": 2,
                "action": "Open Memory & audit and press Verify chain, or call GET /v1/memory/audit/verify.",
                "expected": "The response shows a valid hash chain with a head hash.",
            },
        ],
        "verify": "audit_chain",
        "feedback": "Each audit event stores prev_hash and hash, so an edit or removal breaks the chain.",
        "doc": "docs/adr/0008-hash-chained-audit.md",
    },
    {
        "id": "L04",
        "type": "hands-on",
        "title": "Refuse a secret and audit the refusal",
        "exam": "AZ-305 (also AZ-304)",
        "domain": "Design identity, governance, and monitoring solutions",
        "minutes": 6,
        "summary": "Try to store secret-like text and confirm the service refuses it and records the refusal.",
        "scenario": "A user pastes password=hunter2 into the chat. A good system stores nothing and records the attempt.",
        "steps": [
            {
                "step": 1,
                "action": "Send password=hunter2 in Agent demo, or POST it to /v1/memory/remember.",
                "expected": "The API returns 422, stores nothing, and marks the step in amber.",
            },
            {
                "step": 2,
                "action": "Open Memory & audit and find the refused secret event.",
                "expected": "An audit event shows the refusal reason and no secret text.",
            },
        ],
        "verify": "secret_refusal",
        "feedback": "Secret-like text is refused before storage, and the refusal is audited.",
        "doc": "SECURITY.md",
    },
    {
        "id": "L05",
        "type": "hands-on",
        "title": "Plan, then approve with a second user",
        "exam": "AZ-305 (also AZ-304)",
        "domain": "Design identity, governance, and monitoring solutions",
        "minutes": 10,
        "summary": "Build a deployment plan, then record a second user's approval in the audit chain.",
        "scenario": "A manager asks for a chat service. One person must not approve their own plan.",
        "steps": [
            {
                "step": 1,
                "action": "Open Cloud planner and build a plan.",
                "expected": "The plan shows a plan hash and status proposed.",
            },
            {
                "step": 2,
                "action": "Set approver to a different user id, then press Approve plan.",
                "expected": "The receipt shows approved and a valid audit chain.",
            },
        ],
        "verify": "plan_approval",
        "feedback": "The approval is bound to the plan hash and the approver must differ from the requester.",
        "doc": "docs/adr/0007-intent-to-cloud-planner.md",
    },
    {
        "id": "L06",
        "type": "drill",
        "title": "Pick storage for a zone failure",
        "exam": "AZ-305 (also AZ-304)",
        "domain": "Design business continuity solutions",
        "minutes": 5,
        "summary": "Choose the storage redundancy that survives a zone failure in one region.",
        "scenario": "A workload must keep running when one availability zone fails. It runs in one region.",
        "steps": [
            {
                "step": 1,
                "action": "Read the scenario and pick one option.",
                "expected": "The check explains why the option fits or fails.",
            }
        ],
        "options": [
            {"id": "lrs", "label": "Standard_LRS: three copies in one datacenter"},
            {"id": "zrs", "label": "Standard_ZRS: copies across availability zones"},
            {"id": "grs", "label": "Standard_GRS: copies in a paired region"},
            {"id": "gzrs", "label": "Standard_GZRS: zone redundant plus a paired region"},
        ],
        "answer": "zrs",
        "explanation": "ZRS spreads copies across availability zones in one region. LRS stays in one datacenter, GRS protects against region loss, and GZRS adds extra cost when no region outage must be survived.",
        "doc": "docs/cloud-planner.md",
    },
    {
        "id": "L07",
        "type": "drill",
        "title": "Keep EU data in the EU",
        "exam": "AZ-305 (also AZ-304)",
        "domain": "Design infrastructure solutions",
        "minutes": 5,
        "summary": "Pick the primary region for an EU data-residency requirement.",
        "scenario": "The customer requires that the service and data stay in the EU.",
        "steps": [
            {
                "step": 1,
                "action": "Pick the best primary region.",
                "expected": "The check names the residency rule and a valid EU region.",
            }
        ],
        "options": [
            {"id": "eastus2", "label": "eastus2 (United States)"},
            {"id": "swedencentral", "label": "swedencentral (EU)"},
            {"id": "westus2", "label": "westus2 (United States)"},
            {"id": "centralindia", "label": "centralindia (India)"},
        ],
        "answer": "swedencentral",
        "explanation": "Data residency is a location promise. swedencentral is in the EU and is a valid primary region in the planner catalog. The other options leave the EU.",
        "doc": "docs/cloud-planner.md",
    },
    {
        "id": "L08",
        "type": "drill",
        "title": "Identity without secrets",
        "exam": "AZ-305 (also AZ-304)",
        "domain": "Design identity, governance, and monitoring solutions",
        "minutes": 5,
        "summary": "Choose the safest way for the API to reach Cosmos DB, Storage, and Foundry.",
        "scenario": "A security review asks how the service authenticates to Azure data services.",
        "steps": [
            {
                "step": 1,
                "action": "Pick the strongest option.",
                "expected": "The check explains the managed identity path and where Key Vault fits.",
            }
        ],
        "options": [
            {"id": "managed", "label": "Managed identity with RBAC roles; Key Vault for what cannot use identity"},
            {"id": "conn", "label": "Connection strings in app settings"},
            {"id": "repo", "label": "Shared keys committed in the repository"},
            {"id": "sp", "label": "Service principal secret copied into each environment"},
        ],
        "answer": "managed",
        "explanation": "Managed identity removes keys to rotate or leak. RBAC roles scope each resource, and Key Vault keeps the few values that cannot use identity, such as the optional purge token.",
        "doc": "docs/enterprise-baseline.md",
    },
    {
        "id": "L09",
        "type": "drill",
        "title": "Cap cost for a public demo",
        "exam": "AZ-305 (also AZ-304)",
        "domain": "Design identity, governance, and monitoring solutions",
        "minutes": 5,
        "summary": "Choose the control set that limits spend on a public demo.",
        "scenario": "A demo link is shared widely. One tenant or loop must not spend the monthly budget.",
        "steps": [
            {
                "step": 1,
                "action": "Pick the best control set.",
                "expected": "The check names the turn limit, item cap, and scale-to-zero levers.",
            }
        ],
        "options": [
            {"id": "caps", "label": "Daily turn limit, per-user item cap, replica cap, and scale to zero"},
            {"id": "warm", "label": "One warm replica all day and no turn limit"},
            {"id": "token", "label": "An admin token only"},
            {"id": "logs", "label": "Log Analytics with a 90-day retention only"},
        ],
        "answer": "caps",
        "explanation": "Turn limits and item caps stop denial-of-wallet use, and scale-to-zero removes the idle replica floor. A warm replica and long log retention raise cost without a guard.",
        "doc": "docs/enterprise-baseline.md",
    },
    {
        "id": "L10",
        "type": "drill",
        "title": "Right-size a pilot on a budget",
        "exam": "AZ-305 (also AZ-304)",
        "domain": "Design infrastructure solutions",
        "minutes": 5,
        "summary": "Pick the lowest-cost setup that still meets a simple pilot requirement.",
        "scenario": "A 7B chat assistant for 200 EU users with no zone or region failure requirement and low cost.",
        "steps": [
            {
                "step": 1,
                "action": "Pick the best setup.",
                "expected": "The check names managed serverless model, scale-to-zero, and LRS when no failure requirement exists.",
            }
        ],
        "options": [
            {"id": "lean", "label": "Foundry serverless model, scale-to-zero API replicas, Standard_LRS, search off"},
            {"id": "gpu", "label": "Always-on self-hosted GPU"},
            {"id": "dr", "label": "Front Door, GZRS, and two regions"},
            {"id": "ptu", "label": "Provisioned throughput before any load measurement"},
        ],
        "answer": "lean",
        "explanation": "No failure requirement was stated, so LRS is the cheapest fit. Foundry serverless bills per token with no idle GPU, and scale-to-zero removes idle API cost. PTU and multi-region are for measured, stated needs.",
        "doc": "docs/cloud-planner.md",
    },
    # AZ-104 prerequisite labs: baseline administration skills the architect exam assumes.
    {
        "id": "L11",
        "type": "drill",
        "track": "AZ-104",
        "title": "Assign least-privilege access",
        "exam": "AZ-104 (prerequisite)",
        "domain": "Manage Azure identities and governance",
        "minutes": 5,
        "summary": "Pick the role and scope that let a developer restart app services without owning the subscription.",
        "scenario": "A developer must restart and read settings for one web app in one resource group. They must not change other resources or grant access to others.",
        "steps": [
            {
                "step": 1,
                "action": "Pick the role and scope.",
                "expected": "The check explains least privilege and scope.",
            }
        ],
        "options": [
            {"id": "owner", "label": "Owner at the subscription scope"},
            {"id": "contrib", "label": "Website Contributor at the resource group scope"},
            {"id": "reader", "label": "Reader at the resource group scope"},
            {"id": "uaa", "label": "User Access Administrator at the subscription scope"},
        ],
        "answer": "contrib",
        "explanation": "Grant the smallest role at the smallest scope that does the job. Website Contributor on the resource group allows restart and read settings for the web app, without subscription-wide ownership or access to others' permissions. Reader cannot restart; Owner and User Access Administrator are too broad.",
        "doc": "docs/az-305-mapping.md",
    },
    {
        "id": "L12",
        "type": "drill",
        "track": "AZ-104",
        "title": "Pick the right blob access tier",
        "exam": "AZ-104 (prerequisite)",
        "domain": "Implement and manage storage",
        "minutes": 5,
        "summary": "Choose the access tier for backups that are read at most once every 60 days and may be deleted early.",
        "scenario": "Monthly backups stay for 90 days. They are read only during a restore and can be deleted after 90 days. Fast access is not required.",
        "steps": [
            {
                "step": 1,
                "action": "Pick the best blob access tier.",
                "expected": "The check explains tier cost and rehydration.",
            }
        ],
        "options": [
            {"id": "hot", "label": "Hot tier: fast access, highest storage cost"},
            {"id": "cool", "label": "Cool tier: at least 30 days, lower storage cost"},
            {"id": "cold", "label": "Cold tier: at least 90 days, lower cost for occasional reads"},
            {"id": "archive", "label": "Archive tier: offline, hours to rehydrate"},
        ],
        "answer": "cool",
        "explanation": "Cool is built for data read rarely and kept at least 30 days; 90 days fits. Archive is cheaper but stays offline and needs rehydration before a restore, so it does not fit a fast restore. Hot costs more for data nobody reads.",
        "doc": "docs/az-305-mapping.md",
    },
    {
        "id": "L13",
        "type": "drill",
        "track": "AZ-104",
        "title": "Choose the right compute service",
        "exam": "AZ-104 (prerequisite)",
        "domain": "Deploy and manage Azure compute resources",
        "minutes": 5,
        "summary": "Pick the service for a small container API that should scale to zero and needs no cluster management.",
        "scenario": "A team has a container image for an HTTP API. Traffic is bursty, idle cost should be near zero, and nobody wants to manage nodes or a control plane.",
        "steps": [
            {
                "step": 1,
                "action": "Pick the best compute service.",
                "expected": "The check explains scale, operations load, and cost.",
            }
        ],
        "options": [
            {"id": "vmss", "label": "Virtual Machine Scale Set with a load balancer"},
            {"id": "aks", "label": "Azure Kubernetes Service cluster"},
            {"id": "aca", "label": "Azure Container Apps with scale to zero"},
            {"id": "vm", "label": "One always-on virtual machine"},
        ],
        "answer": "aca",
        "explanation": "Container Apps runs containers with serverless scaling to zero and no node or control-plane management. AKS adds cluster operations that nobody asked for; VM Scale Sets and a single VM keep idle compute costs and management work.",
        "doc": "docs/architecture.md",
    },
    {
        "id": "L14",
        "type": "drill",
        "track": "AZ-104",
        "title": "Close the public data path",
        "exam": "AZ-104 (prerequisite)",
        "domain": "Implement and manage virtual networking",
        "minutes": 5,
        "summary": "Choose the network change that lets only one subnet reach a storage account privately.",
        "scenario": "A storage account must be reachable from one app subnet with a private IP address. Public network access must be off. Name resolution must work inside the virtual network.",
        "steps": [
            {
                "step": 1,
                "action": "Pick the network control set.",
                "expected": "The check names the private endpoint, private DNS zone, and public access setting.",
            }
        ],
        "options": [
            {"id": "fw", "label": "Public endpoint with a storage firewall rule for the subnet"},
            {"id": "pe", "label": "Private endpoint plus a private DNS zone, with public network access off"},
            {"id": "nsg", "label": "Network security group rule only"},
            {"id": "vpn", "label": "Point-to-site VPN for each user"},
        ],
        "answer": "pe",
        "explanation": "A private endpoint gives a private IP in the subnet, Turn public network access off to close the public path, and link a private DNS zone so the storage host name resolves to that private IP. A firewall allow-list still uses a public endpoint; an NSG does not change the data path; a VPN per user does not scale.",
        "doc": "docs/network.md",
    },
    {
        "id": "L15",
        "type": "drill",
        "track": "AZ-104",
        "title": "Alert on a slow service",
        "exam": "AZ-104 (prerequisite)",
        "domain": "Monitor and maintain Azure resources",
        "minutes": 5,
        "summary": "Pick the simplest alert that fires when average CPU stays above 80% for five minutes.",
        "scenario": "An operations team wants an alert when a virtual machine's average CPU is above 80% for five minutes. They already have a Log Analytics workspace, but no query is written yet.",
        "steps": [
            {
                "step": 1,
                "action": "Pick the best alert type.",
                "expected": "The check explains metric alerts and log alerts.",
            }
        ],
        "options": [
            {"id": "metric", "label": "Azure Monitor metric alert on the CPU Percentage metric"},
            {"id": "log", "label": "Log search alert that needs a new KQL query first"},
            {"id": "activity", "label": "Activity log alert on resource write events"},
            {"id": "none", "label": "No alert; check the portal each morning"},
        ],
        "answer": "metric",
        "explanation": "A metric alert reads the built-in CPU Percentage metric and supports a five-minute window with no query. A log alert works but adds KQL work; an activity log alert covers control-plane changes, not CPU; manual checks are not monitoring.",
        "doc": "docs/az-305-mapping.md",
    },
]
for _lab in LABS:
    _lab.setdefault("track", "AZ-305")
LAB_BY_ID: dict[str, dict[str, Any]] = {lab["id"]: lab for lab in LABS}


class LearnLabNotFound(LookupError):
    """Raised when a lab id is not in the catalog."""


class LearnLabInputError(ValueError):
    """Raised when a lab answer is missing or not one of the options."""


class LearnScenarioNotFound(LookupError):
    """Raised when a simulator scenario id is not in the catalog."""


ALLOWED_REGIONS: dict[str, tuple[str, ...]] = {
    "EU": ("swedencentral", "westeurope", "northeurope", "germanywestcentral", "francecentral", "uksouth"),
    "US": ("eastus", "eastus2", "westus2", "westus3", "centralus", "southcentralus"),
}
STORAGE_SKUS: tuple[str, ...] = ("Standard_LRS", "Standard_ZRS", "Standard_GRS", "Standard_GZRS")

UNIT_ASSUMPTIONS: dict[str, float] = {
    "managed_model_base_usd_month": 25.0,
    "warm_replica_usd_month": 35.0,
    "storage_lrs_usd_month": 10.0,
    "storage_zrs_multiplier": 1.25,
    "storage_grs_multiplier": 1.6,
    "storage_gzrs_multiplier": 2.0,
    "ai_search_basic_usd_month": 75.0,
    "api_management_usd_month": 150.0,
    "purge_job_usd_month": 5.0,
    "private_endpoint_usd_month": 7.0,
    "private_endpoint_count": 4,
    "front_door_usd_month": 35.0,
    "second_region_usd_month": 60.0,
}

DEFAULT_SETUP: dict[str, Any] = {
    "users": 200,
    "residency": "EU",
    "region": "eastus2",
    "public_data_access": True,
    "private_network": False,
    "gateway": False,
    "purge_job": False,
    "storage_sku": "Standard_LRS",
    "min_replicas": 1,
    "search": True,
    "needs_knowledge": False,
    "daily_turn_limit": 0,
    "max_items_per_user": 0,
    "zone_failure_required": False,
    "region_outage_required": False,
    "second_region": False,
    "front_door": False,
}

SCENARIOS: list[dict[str, Any]] = [
    {
        "id": "startup-pilot",
        "title": "Startup pilot",
        "summary": "A public pilot with 200 EU users on eastus2, no gateway, no limits, LRS storage, and one warm replica.",
        "setup": {
            "users": 200,
            "residency": "EU",
            "region": "eastus2",
            "public_data_access": True,
            "private_network": False,
            "gateway": False,
            "purge_job": False,
            "storage_sku": "Standard_LRS",
            "min_replicas": 1,
            "search": True,
            "needs_knowledge": False,
            "daily_turn_limit": 0,
            "max_items_per_user": 0,
            "zone_failure_required": False,
            "region_outage_required": False,
            "second_region": False,
            "front_door": False,
        },
    },
    {
        "id": "eu-regulated",
        "title": "EU regulated service",
        "summary": "A private EU service with an Entra gateway, purge job, ZRS storage, limits, and search for grounded answers.",
        "setup": {
            "users": 500,
            "residency": "EU",
            "region": "swedencentral",
            "public_data_access": False,
            "private_network": True,
            "gateway": True,
            "purge_job": True,
            "storage_sku": "Standard_ZRS",
            "min_replicas": 0,
            "search": True,
            "needs_knowledge": True,
            "daily_turn_limit": 2000,
            "max_items_per_user": 500,
            "zone_failure_required": True,
            "region_outage_required": False,
            "second_region": False,
            "front_door": False,
        },
    },
    {
        "id": "over-provisioned",
        "title": "Over-provisioned pilot",
        "summary": "A small US pilot with geo-redundant storage, two warm replicas, and AI Search that nobody needs.",
        "setup": {
            "users": 80,
            "residency": "US",
            "region": "eastus2",
            "public_data_access": False,
            "private_network": True,
            "gateway": True,
            "purge_job": True,
            "storage_sku": "Standard_GZRS",
            "min_replicas": 2,
            "search": True,
            "needs_knowledge": False,
            "daily_turn_limit": 1000,
            "max_items_per_user": 500,
            "zone_failure_required": False,
            "region_outage_required": False,
            "second_region": False,
            "front_door": False,
        },
    },
    {
        "id": "zone-and-region",
        "title": "Multi-region requirement",
        "summary": "A service that must survive a zone failure and a region outage, reviewed from a single-region starting point.",
        "setup": {
            "users": 800,
            "residency": "US",
            "region": "eastus2",
            "public_data_access": False,
            "private_network": True,
            "gateway": True,
            "purge_job": True,
            "storage_sku": "Standard_LRS",
            "min_replicas": 0,
            "search": True,
            "needs_knowledge": True,
            "daily_turn_limit": 1000,
            "max_items_per_user": 500,
            "zone_failure_required": True,
            "region_outage_required": True,
            "second_region": False,
            "front_door": False,
        },
    },
]
SCENARIO_BY_ID: dict[str, dict[str, Any]] = {scenario["id"]: scenario for scenario in SCENARIOS}

Rule = dict[str, Any]
RULES: list[Rule] = [
    {
        "id": "S01",
        "severity": "high",
        "area": "Network",
        "title": "Public data access is on",
        "when": lambda s: bool(s["public_data_access"]),
        "why": "Anyone who learns the endpoint can reach the data plane. A gateway does not close this path.",
        "fix": "Set allowPublicDataAccess = false and deployPrivateNetwork = true (private endpoints).",
        "changes": lambda s: {"public_data_access": False, "private_network": True},
        "exam_domain": "Design infrastructure solutions",
        "doc": "docs/network.md",
    },
    {
        "id": "S02",
        "severity": "high",
        "area": "Identity",
        "title": "Identity comes from client headers",
        "when": lambda s: (not s["gateway"]) and s["users"] > 0,
        "why": "The API trusts X-Ecosphere-Tenant and X-Ecosphere-User headers. Without a gateway, a caller can set both.",
        "fix": "Put API Management with Entra token validation in front, or keep the service off public networks.",
        "changes": lambda s: {"gateway": True},
        "exam_domain": "Design identity, governance, and monitoring solutions",
        "doc": "SECURITY.md",
    },
    {
        "id": "S03",
        "severity": "high",
        "area": "Residency",
        "title": "Region is outside the data-residency area",
        "when": lambda s: s["residency"] in ALLOWED_REGIONS and s["region"] not in ALLOWED_REGIONS[s["residency"]],
        "why": "The named data-residency area and the deployment region do not match.",
        "fix": "Move the primary region into the residency area.",
        "changes": lambda s: {"region": ALLOWED_REGIONS[s["residency"]][0]},
        "exam_domain": "Design infrastructure solutions",
        "doc": "docs/cloud-planner.md",
    },
    {
        "id": "S04",
        "severity": "medium",
        "area": "Governance",
        "title": "Retention is not enforced",
        "when": lambda s: not s["purge_job"],
        "why": "Deleted, superseded, and expired items stay until someone purges them.",
        "fix": "Turn on the daily purge job (deployPurgeJob = true).",
        "changes": lambda s: {"purge_job": True},
        "exam_domain": "Design identity, governance, and monitoring solutions",
        "doc": "docs/enterprise-baseline.md",
    },
    {
        "id": "S05",
        "severity": "high",
        "area": "Business continuity",
        "title": "Local storage cannot survive a zone failure",
        "when": lambda s: bool(s["zone_failure_required"]) and s["storage_sku"] == "Standard_LRS",
        "why": "Standard_LRS keeps copies in one datacenter, so a zone failure can lose the data copy.",
        "fix": "Use Standard_ZRS and zone-redundant Cosmos DB.",
        "changes": lambda s: {"storage_sku": "Standard_ZRS"},
        "exam_domain": "Design business continuity solutions",
        "doc": "docs/continuity.md",
    },
    {
        "id": "S06",
        "severity": "high",
        "area": "Business continuity",
        "title": "No multi-region plan for a region-outage requirement",
        "when": lambda s: bool(s["region_outage_required"])
        and not (s["second_region"] and s["front_door"] and s["storage_sku"] in ("Standard_GRS", "Standard_GZRS")),
        "why": "A single-region service cannot fail over when the region is lost.",
        "fix": "Add a second region, Front Door, and geo-redundant storage (GZRS).",
        "changes": lambda s: {"second_region": True, "front_door": True, "storage_sku": "Standard_GZRS"},
        "exam_domain": "Design business continuity solutions",
        "doc": "docs/continuity.md",
    },
    {
        "id": "S07",
        "severity": "high",
        "area": "Cost control",
        "title": "No daily turn limit",
        "when": lambda s: s["daily_turn_limit"] <= 0,
        "why": "A loop or a hostile caller can spend the monthly budget with no cap.",
        "fix": "Set ECOSPHERE_DAILY_TURN_LIMIT to a daily turn cap.",
        "changes": lambda s: {"daily_turn_limit": 2000},
        "exam_domain": "Design identity, governance, and monitoring solutions",
        "doc": "docs/enterprise-baseline.md",
    },
    {
        "id": "S08",
        "severity": "medium",
        "area": "Cost control",
        "title": "No per-user memory item cap",
        "when": lambda s: s["max_items_per_user"] <= 0,
        "why": "One user can grow storage without a limit.",
        "fix": "Set ECOSPHERE_MAX_ITEMS_PER_USER to a per-user item cap.",
        "changes": lambda s: {"max_items_per_user": 500},
        "exam_domain": "Design identity, governance, and monitoring solutions",
        "doc": "docs/enterprise-baseline.md",
    },
    {
        "id": "S09",
        "severity": "medium",
        "area": "Data",
        "title": "A knowledge requirement has no search",
        "when": lambda s: bool(s["needs_knowledge"]) and not s["search"],
        "why": "The workload needs grounded answers but the search service is off.",
        "fix": "Set deploySearch = true and connect the knowledge index.",
        "changes": lambda s: {"search": True},
        "exam_domain": "Design data storage solutions",
        "doc": "docs/cloud-planner.md",
    },
    {
        "id": "S10",
        "severity": "low",
        "area": "Cost",
        "title": "AI Search is on with no knowledge need",
        "when": lambda s: bool(s["search"]) and not s["needs_knowledge"],
        "why": "An unused search service adds a fixed monthly cost.",
        "fix": "Set deploySearch = false unless you need grounded answers.",
        "changes": lambda s: {"search": False},
        "exam_domain": "Design data storage solutions",
        "doc": "docs/cloud-planner.md",
    },
    {
        "id": "S11",
        "severity": "low",
        "area": "Cost",
        "title": "Always-warm replica for a small audience",
        "when": lambda s: s["min_replicas"] >= 1 and s["users"] < 500,
        "why": "A small or bursty audience can scale to zero between requests.",
        "fix": "Set apiMinReplicas = 0 and let Container Apps scale to zero.",
        "changes": lambda s: {"min_replicas": 0},
        "exam_domain": "Design infrastructure solutions",
        "doc": "docs/cloud-planner.md",
    },
    {
        "id": "S12",
        "severity": "low",
        "area": "Cost",
        "title": "Geo-redundant storage without a recovery requirement",
        "when": lambda s: s["storage_sku"] in ("Standard_GRS", "Standard_GZRS")
        and not s["zone_failure_required"]
        and not s["region_outage_required"],
        "why": "Region copies cost more when no zone or region failure must be survived.",
        "fix": "Use Standard_LRS when no failure requirement was stated.",
        "changes": lambda s: {"storage_sku": "Standard_LRS"},
        "exam_domain": "Design business continuity solutions",
        "doc": "docs/cloud-planner.md",
    },
    {
        "id": "S13",
        "severity": "low",
        "area": "Cost",
        "title": "Second region without a region-outage requirement",
        "when": lambda s: (bool(s["second_region"]) or bool(s["front_door"])) and not s["region_outage_required"],
        "why": "Front Door and a second region add fixed cost when no region outage must be survived.",
        "fix": "Turn off the second region and Front Door unless a region-outage requirement exists.",
        "changes": lambda s: {"second_region": False, "front_door": False},
        "exam_domain": "Design business continuity solutions",
        "doc": "docs/cloud-planner.md",
    },
]


def _now() -> str:
    return datetime.now(timezone.utc).isoformat()


def _as_bool(value: Any, default: bool) -> bool:
    if isinstance(value, bool):
        return value
    if isinstance(value, str):
        return value.strip().lower() in ("1", "true", "yes", "on")
    if isinstance(value, (int, float)):
        return bool(value)
    return default


def _as_int(value: Any, default: int, low: int = 0, high: int = 1_000_000) -> int:
    if isinstance(value, bool):
        return default
    try:
        number = int(float(value))
    except (TypeError, ValueError):
        number = default
    return max(low, min(high, number))


def _as_residency(value: Any, default: str) -> str:
    if isinstance(value, str):
        text = value.strip().upper()
        if text in ALLOWED_REGIONS:
            return text
        if not text:
            return ""
    return default


def _as_region(value: Any, default: str) -> str:
    if isinstance(value, str):
        text = "".join(ch for ch in value.strip().lower() if ch.isalnum() or ch == "-")[:40]
        if text:
            return text
    return default


def _as_sku(value: Any, default: str) -> str:
    if isinstance(value, str):
        lookup = {sku.lower(): sku for sku in STORAGE_SKUS}
        found = lookup.get(value.strip().lower())
        if found:
            return found
    return default


def _normalize_setup(base: dict[str, Any], overrides: dict[str, Any]) -> dict[str, Any]:
    setup = dict(base)
    for key, default in DEFAULT_SETUP.items():
        if key not in overrides:
            continue
        value = overrides[key]
        if isinstance(default, bool):
            setup[key] = _as_bool(value, setup[key])
        elif isinstance(default, int):
            setup[key] = _as_int(value, setup[key])
        elif key == "residency":
            setup[key] = _as_residency(value, setup[key])
        elif key == "region":
            setup[key] = _as_region(value, setup[key])
        elif key == "storage_sku":
            setup[key] = _as_sku(value, setup[key])
    return setup


def _cost_breakdown(setup: dict[str, Any]) -> dict[str, float]:
    multipliers = {
        "Standard_LRS": 1.0,
        "Standard_ZRS": UNIT_ASSUMPTIONS["storage_zrs_multiplier"],
        "Standard_GRS": UNIT_ASSUMPTIONS["storage_grs_multiplier"],
        "Standard_GZRS": UNIT_ASSUMPTIONS["storage_gzrs_multiplier"],
    }
    return {
        "Foundry serverless base": UNIT_ASSUMPTIONS["managed_model_base_usd_month"],
        "Warm Container Apps replicas": setup["min_replicas"] * UNIT_ASSUMPTIONS["warm_replica_usd_month"],
        "Backup storage": UNIT_ASSUMPTIONS["storage_lrs_usd_month"] * multipliers[setup["storage_sku"]],
        "Azure AI Search": UNIT_ASSUMPTIONS["ai_search_basic_usd_month"] if setup["search"] else 0.0,
        "API Management": UNIT_ASSUMPTIONS["api_management_usd_month"] if setup["gateway"] else 0.0,
        "Purge job": UNIT_ASSUMPTIONS["purge_job_usd_month"] if setup["purge_job"] else 0.0,
        "Private endpoints": UNIT_ASSUMPTIONS["private_endpoint_usd_month"] * UNIT_ASSUMPTIONS["private_endpoint_count"]
        if setup["private_network"]
        else 0.0,
        "Front Door": UNIT_ASSUMPTIONS["front_door_usd_month"] if setup["front_door"] else 0.0,
        "Second region": UNIT_ASSUMPTIONS["second_region_usd_month"] if setup["second_region"] else 0.0,
    }


def _total(breakdown: dict[str, float]) -> float:
    return round(sum(breakdown.values()), 2)


def _check_memory_item(ctx: dict[str, Any]) -> tuple[list[dict[str, Any]], str]:
    items = ctx["service"].list_items(tenant_id=ctx["tenant_id"], user_id=ctx["user_id"])
    active = [item for item in items if item.status == MemoryStatus.active]
    ok = len(active) >= 1
    checks = [
        {
            "item": "At least one active memory item exists for this user",
            "ok": ok,
            "hint": "Use the Agent demo tab, or POST /v1/memory/remember with headers X-Ecosphere-Tenant and X-Ecosphere-User.",
        }
    ]
    feedback = (
        f"Found {len(active)} active item(s). Recall in a new session uses these items."
        if ok
        else "No active memory item yet. Complete step 1, then check the lab again."
    )
    return checks, feedback


def _check_superseded_item(ctx: dict[str, Any]) -> tuple[list[dict[str, Any]], str]:
    items = ctx["service"].list_items(tenant_id=ctx["tenant_id"], user_id=ctx["user_id"], include_inactive=True)
    superseded = [item for item in items if item.status == MemoryStatus.superseded]
    ok = len(superseded) >= 1
    checks = [
        {
            "item": "At least one old memory item has status superseded",
            "ok": ok,
            "hint": "Store a profile item with a key, then store a second item with the same type and key.",
        }
    ]
    feedback = (
        f"Found {len(superseded)} superseded item(s). The old value no longer leaves recall."
        if ok
        else "No superseded item yet. Write the same type and key twice with a new value."
    )
    return checks, feedback


def _check_audit_chain(ctx: dict[str, Any]) -> tuple[list[dict[str, Any]], str]:
    chain = ctx["service"].audit.verify(tenant_id=ctx["tenant_id"], user_id=ctx["user_id"])
    events = ctx["service"].audit.recent(tenant_id=ctx["tenant_id"], user_id=ctx["user_id"], limit=500)
    real_events = [event for event in events if not str(event.get("event", "")).startswith("learn.")]
    ok = bool(chain["valid"]) and len(real_events) >= 1
    checks = [
        {"item": "Audit chain is valid", "ok": bool(chain["valid"]), "hint": "Press Verify chain in Memory & audit."},
        {
            "item": "At least one non-lab audit event exists for this user",
            "ok": len(real_events) >= 1,
            "hint": "Do one audited action first, such as sending a message in Agent demo.",
        },
    ]
    feedback = (
        f"Chain is valid with {len(real_events)} event(s); head {str(chain['head'])[:16]}."
        if ok
        else "The chain has no real events yet, or it is broken. Do one action, then verify again."
    )
    return checks, feedback


def _check_secret_refusal(ctx: dict[str, Any]) -> tuple[list[dict[str, Any]], str]:
    counters = ctx["service"].telemetry.snapshot(ctx["tenant_id"], ctx["user_id"])
    events = ctx["service"].audit.recent(tenant_id=ctx["tenant_id"], user_id=ctx["user_id"], limit=500)
    refusals = counters.get("secret_refusals", 0)
    refused_events = sum(1 for event in events if event.get("event") == "memory.remember.rejected")
    ok = refusals >= 1 or refused_events >= 1
    checks = [
        {
            "item": "A secret-like write was refused and counted",
            "ok": ok,
            "hint": "Send password=hunter2 in Agent demo, or POST it to /v1/memory/remember.",
        }
    ]
    feedback = (
        f"Found {max(refusals, refused_events)} refusal(s). Nothing secret was stored."
        if ok
        else "No refusal yet. Try to store secret-like text, then check the lab again."
    )
    return checks, feedback


def _check_plan_approval(ctx: dict[str, Any]) -> tuple[list[dict[str, Any]], str]:
    events = ctx["service"].audit.recent(tenant_id=ctx["tenant_id"], user_id=ctx["user_id"], limit=500)
    names = {event.get("event") for event in events}
    created = "cloud.plan.created" in names
    approved = "cloud.plan.approved" in names
    checks = [
        {"item": "A deployment plan was created", "ok": created, "hint": "Open Cloud planner and build a plan."},
        {
            "item": "A second user approved a plan",
            "ok": approved,
            "hint": "Use a different approver id, then press Approve plan.",
        },
    ]
    feedback = (
        "Plan created and approved by a second user; both events are in the audit chain."
        if created and approved
        else "Complete the missing step: build a plan, then approve it as a different user."
    )
    return checks, feedback


_VERIFIERS: dict[str, Callable[[dict[str, Any]], tuple[list[dict[str, Any]], str]]] = {
    "memory_item": _check_memory_item,
    "superseded_item": _check_superseded_item,
    "audit_chain": _check_audit_chain,
    "secret_refusal": _check_secret_refusal,
    "plan_approval": _check_plan_approval,
}


def _public_lab(lab: dict[str, Any]) -> dict[str, Any]:
    return {key: value for key, value in lab.items() if key not in ("answer", "verify")}


def learn_catalog() -> dict[str, Any]:
    """Public catalog: labs, scenarios, exam facts, rules, and cost assumptions."""
    return {
        "version": __version__,
        "exam": EXAM_INFO,
        "tracks": TRACKS,
        "labs": [_public_lab(lab) for lab in LABS],
        "scenarios": [
            {"id": scenario["id"], "title": scenario["title"], "summary": scenario["summary"], "setup": scenario["setup"]}
            for scenario in SCENARIOS
        ],
        "rules": [
            {"id": rule["id"], "severity": rule["severity"], "area": rule["area"], "title": rule["title"]}
            for rule in RULES
        ],
        "cost_assumptions": UNIT_ASSUMPTIONS,
        "caveat": CAVEAT,
    }


def run_lab(ctx: dict[str, Any], lab_id: str, *, answer: str = "") -> dict[str, Any]:
    """Run or grade one lab against local state or a design choice."""
    lab = LAB_BY_ID.get((lab_id or "").strip().upper())
    if lab is None:
        raise LearnLabNotFound(f"Unknown lab '{lab_id}'. Choose one of: {', '.join(lab['id'] for lab in LABS)}.")
    expected: str | None = None
    if lab["type"] == "drill":
        choice = (answer or "").strip().lower()
        option_ids = [option["id"] for option in lab["options"]]
        if not choice:
            raise LearnLabInputError("Choose an option before you submit this lab.")
        if choice not in option_ids:
            raise LearnLabInputError(f"Unknown option '{answer}'. Choose one of: {', '.join(option_ids)}.")
        expected = lab["answer"]
        passed = choice == expected
        explanation = lab["explanation"]
        feedback = explanation if passed else f"Not quite. {explanation}"
        checks = [
            {
                "item": "Choose the best design option",
                "ok": passed,
                "hint": explanation if passed else "Read the explanation and try another option.",
            }
        ]
    else:
        checks, feedback = _VERIFIERS[lab["verify"]](ctx)
        passed = all(check["ok"] for check in checks)
        explanation = lab["feedback"]
    score = round(sum(1 for check in checks if check["ok"]) / len(checks) * 100) if checks else 0
    service = ctx["service"]
    service.audit.record(
        "learn.lab.run",
        tenant_id=ctx["tenant_id"],
        user_id=ctx["user_id"],
        lab_id=lab["id"],
        kind=lab["type"],
        passed=passed,
        score=score,
    )
    service.telemetry.count("learn_labs_run", tenant_id=ctx["tenant_id"], user_id=ctx["user_id"])
    if passed:
        service.telemetry.count("learn_labs_passed", tenant_id=ctx["tenant_id"], user_id=ctx["user_id"])
    return {
        "lab_id": lab["id"],
        "title": lab["title"],
        "type": lab["type"],
        "track": lab["track"],
        "exam": lab["exam"],
        "domain": lab["domain"],
        "passed": passed,
        "score": score,
        "checks": checks,
        "feedback": feedback,
        "explanation": explanation,
        "expected": expected,
        "doc": lab["doc"],
        "generated_at": _now(),
    }


def lab_progress(ctx: dict[str, Any]) -> dict[str, Any]:
    """Weak-area tracker from this user's learn.lab.run audit events."""
    events = ctx["service"].audit.recent(tenant_id=ctx["tenant_id"], user_id=ctx["user_id"], limit=500)
    by_lab: dict[str, dict[str, Any]] = {}
    for event in events:
        if event.get("event") != "learn.lab.run":
            continue
        lab_id = event.get("lab_id")
        if lab_id not in LAB_BY_ID:
            continue
        row = by_lab.setdefault(lab_id, {"attempts": 0, "passed": False, "last_passed": False, "best_score": 0})
        row["attempts"] += 1
        row["passed"] = row["passed"] or bool(event.get("passed"))
        row["last_passed"] = bool(event.get("passed"))
        row["best_score"] = max(row["best_score"], int(event.get("score", 0)))

    areas: list[dict[str, Any]] = []
    area_index: dict[tuple[str, str], dict[str, Any]] = {}
    for lab in LABS:
        key = (lab["track"], lab["domain"])
        area = area_index.get(key)
        if area is None:
            area = {
                "track": lab["track"],
                "domain": lab["domain"],
                "labs_total": 0,
                "labs_attempted": 0,
                "labs_passed": 0,
                "attempts": 0,
                "last_passed": None,
                "retry_lab": None,
            }
            area_index[key] = area
            areas.append(area)
        area["labs_total"] += 1
        row = by_lab.get(lab["id"])
        if row is None:
            continue
        area["labs_attempted"] += 1
        area["attempts"] += row["attempts"]
        area["last_passed"] = row["last_passed"]
        if row["passed"]:
            area["labs_passed"] += 1
        elif area["retry_lab"] is None:
            area["retry_lab"] = lab["id"]
    for area in areas:
        if area["labs_passed"] == area["labs_total"]:
            area["status"] = "strong"
        elif area["labs_attempted"] > 0:
            area["status"] = "weak"
        else:
            area["status"] = "not_started"
        if area["status"] == "weak" and area["retry_lab"] is None:
            area["retry_lab"] = next(
                (
                    lab["id"]
                    for lab in LABS
                    if lab["track"] == area["track"]
                    and lab["domain"] == area["domain"]
                    and not by_lab.get(lab["id"], {}).get("passed", False)
                ),
                None,
            )

    weak_areas = [area for area in areas if area["status"] == "weak"]
    untried_labs = [lab["id"] for lab in LABS if lab["id"] not in by_lab]
    passed_ids = [lab_id for lab_id, row in by_lab.items() if row["passed"]]
    next_lab = weak_areas[0]["retry_lab"] if weak_areas else (untried_labs[0] if untried_labs else None)
    tracks = []
    for track in sorted({lab["track"] for lab in LABS}):
        track_labs = [lab for lab in LABS if lab["track"] == track]
        tracks.append(
            {
                "track": track,
                "labs_total": len(track_labs),
                "labs_attempted": sum(1 for lab in track_labs if lab["id"] in by_lab),
                "labs_passed": sum(1 for lab in track_labs if lab["id"] in passed_ids),
            }
        )
    attempted = len(by_lab)
    passed = len(passed_ids)
    summary = (
        f"{passed} of {len(LABS)} labs passed. {len(weak_areas)} weak area(s), {len(untried_labs)} lab(s) not tried."
        if attempted
        else f"No labs tried yet. Start with {untried_labs[0] if untried_labs else 'a lab'}."
    )
    return {
        "version": __version__,
        "labs_total": len(LABS),
        "labs_attempted": attempted,
        "labs_passed": passed,
        "pass_rate_pct": round(passed / attempted * 100) if attempted else 0,
        "tracks": tracks,
        "areas": areas,
        "weak_areas": weak_areas,
        "untried_labs": untried_labs,
        "next_lab": next_lab,
        "summary": summary,
        "caveat": "Progress comes from this user's local learn.lab.run audit events. It resets if the local audit log is cleared; it is not synced to Azure.",
    }


def run_simulation(ctx: dict[str, Any], *, scenario_id: str = "", overrides: dict[str, Any] | None = None) -> dict[str, Any]:
    """Review a deployment setup: findings, alternatives, modeled cost, sales summary."""
    sid = (scenario_id or "").strip().lower() or SCENARIOS[0]["id"]
    scenario = SCENARIO_BY_ID.get(sid)
    if scenario is None:
        raise LearnScenarioNotFound(
            f"Unknown scenario '{sid}'. Choose one of: {', '.join(item['id'] for item in SCENARIOS)}."
        )
    base = dict(DEFAULT_SETUP)
    base.update(scenario["setup"])
    setup = _normalize_setup(base, overrides or {})

    findings: list[dict[str, Any]] = []
    alternatives: list[dict[str, Any]] = []
    recommended = dict(setup)
    current_breakdown = _cost_breakdown(setup)
    current_total = _total(current_breakdown)

    for rule in RULES:
        if not rule["when"](setup):
            continue
        findings.append(
            {
                "id": rule["id"],
                "severity": rule["severity"],
                "area": rule["area"],
                "title": rule["title"],
                "why": rule["why"],
                "fix": rule["fix"],
                "exam_domain": rule["exam_domain"],
                "doc": rule["doc"],
            }
        )
        before = _total(_cost_breakdown(recommended))
        changes = []
        for field, new_value in rule["changes"](setup).items():
            old_value = recommended[field]
            if old_value != new_value:
                recommended[field] = new_value
                changes.append({"field": field, "from": old_value, "to": new_value})
        after = _total(_cost_breakdown(recommended))
        alternatives.append(
            {
                "id": rule["id"],
                "area": rule["area"],
                "title": rule["title"],
                "why": rule["why"],
                "fix": rule["fix"],
                "changes": changes,
                "modeled_monthly_delta_usd": round(after - before, 2),
            }
        )

    recommended_breakdown = _cost_breakdown(recommended)
    recommended_total = _total(recommended_breakdown)
    net_saving = round(current_total - recommended_total, 2)
    high = [finding for finding in findings if finding["severity"] == "high"]
    exam_links = sorted({finding["exam_domain"] for finding in findings})
    if net_saving > 0:
        cost_phrase = f"modeled net saving ${net_saving:,.2f}/month"
    elif net_saving < 0:
        cost_phrase = f"modeled added cost ${abs(net_saving):,.2f}/month for the stronger controls"
    else:
        cost_phrase = "no modeled monthly cost change"
    if findings:
        headline = f"{len(findings)} finding(s), {len(high)} high severity. Recommended setup: {cost_phrase}."
    else:
        headline = "No findings. The setup matches the local baseline rules."
    talking_points = [f"{finding['severity']} - {finding['title']}: {finding['fix']}" for finding in findings]
    talking_points.append(
        f"Modeled monthly cost moves from ${current_total:,.2f} to ${recommended_total:,.2f} ({cost_phrase})."
    )
    talking_points.append(
        f"Exam domains covered: {', '.join(exam_links)}."
        if exam_links
        else "No exam domain is attached because there are no findings."
    )

    sim_id = "sim_" + uuid.uuid4().hex[:16]
    service = ctx["service"]
    service.audit.record(
        "learn.simulation.run",
        tenant_id=ctx["tenant_id"],
        user_id=ctx["user_id"],
        run_id=sim_id,
        scenario=scenario["id"],
        findings=len(findings),
        high=len(high),
    )
    service.telemetry.count("learn_simulations", tenant_id=ctx["tenant_id"], user_id=ctx["user_id"])

    return {
        "id": sim_id,
        "version": __version__,
        "generated_at": _now(),
        "scenario": {"id": scenario["id"], "title": scenario["title"], "summary": scenario["summary"]},
        "setup": setup,
        "recommended_setup": recommended,
        "findings": findings,
        "alternatives": alternatives,
        "cost": {
            "currency": "USD",
            "basis": "illustrative model from stated unit assumptions; not an Azure quote",
            "current_modeled_monthly": current_total,
            "recommended_modeled_monthly": recommended_total,
            "modeled_net_saving_usd": net_saving,
            "modeled_net_saving_annual_usd": round(net_saving * 12, 2),
            "breakdown": [
                {"item": item, "current": round(current_breakdown[item], 2), "recommended": round(recommended_breakdown[item], 2)}
                for item in current_breakdown
            ],
            "assumptions": [f"{key} = {value}" for key, value in UNIT_ASSUMPTIONS.items()],
            "not_verified": "No live Azure price was checked. Replace these assumptions with invoice data before you use the number.",
        },
        "exam_links": exam_links,
        "sales": {
            "headline": headline,
            "talking_points": talking_points,
            "disclaimer": "Modeled from local assumptions. Not a quote and not a security audit.",
        },
        "caveat": CAVEAT,
    }
