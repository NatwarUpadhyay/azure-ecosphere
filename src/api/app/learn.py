"""Learning labs and setup simulator for Azure design study (AZ-304 / AZ-305).

Hands-on labs, design drills, multi-question case studies, one timed mock
scenario, and four setup simulator scenarios. Labs are checked against real
local state (memory items, audit events) or graded design choices. The
simulator reviews a deployment setup and returns findings (vulnerabilities and
gaps), better alternative settings, a modeled cost change, and a sales summary.

Honesty rules: no live Azure call, no live price, and no security scan. Cost
figures come from the stated unit assumptions and are not a quote. See
docs/learning-labs.md.
"""

from __future__ import annotations

import threading
import time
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
    # AZ-305 case-study labs: one case story with several linked design questions.
    {
        "id": "L16",
        "type": "case-study",
        "track": "AZ-305",
        "title": "Contoso payments: EU regulated service",
        "exam": "AZ-305",
        "domain": "Design infrastructure solutions",
        "domains": [
            "Design identity, governance, and monitoring solutions",
            "Design data storage solutions",
            "Design business continuity solutions",
            "Design infrastructure solutions",
        ],
        "minutes": 15,
        "summary": "Read one case story and answer four linked design questions. Each question gets a check, and you get a score at the end.",
        "scenario": "Contoso runs a payments portal for 2,000 staff in the EU. Data must stay in the EU. The service runs in one region and must survive one availability zone failure, but not a full region outage. Staff sign in with Entra ID. The API must not trust client identity headers. The team needs a knowledge base for help articles and a daily cost cap.",
        "steps": [
            {
                "step": 1,
                "action": "Read the case story and answer all four questions.",
                "expected": "Each question gets a check and a short reason.",
            },
            {
                "step": 2,
                "action": "Submit the case study.",
                "expected": "The result shows a score and the questions to retry.",
            },
        ],
        "questions": [
            {
                "id": "Q1",
                "domain": "Design identity, governance, and monitoring solutions",
                "prompt": "How should staff sign in and how should the API reach data services?",
                "options": [
                    {"id": "managed", "label": "API Management validates Entra tokens; the API uses a managed identity with RBAC for Storage and Azure SQL; Key Vault holds values that cannot use identity"},
                    {"id": "headers", "label": "The API trusts X-User and X-Tenant headers; connection strings stay in app settings"},
                    {"id": "keys", "label": "A service principal secret is copied into each app setting and rotated by hand"},
                    {"id": "open", "label": "Storage and SQL use shared keys; staff sign in with a shared local account"},
                ],
                "answer": "managed",
                "explanation": "Managed identity removes secrets to rotate or leak, and RBAC limits each resource. API Management validates the Entra token, so the API does not trust client headers. Shared keys and copied secrets are the risks the review asks you to remove.",
            },
            {
                "id": "Q2",
                "domain": "Design business continuity solutions",
                "prompt": "Which region, storage, and database choice meets EU residency and survives one zone failure at the lowest cost?",
                "options": [
                    {"id": "zrs_eu", "label": "swedencentral with Standard_ZRS storage and a zone-redundant database"},
                    {"id": "lrs_eu", "label": "swedencentral with Standard_LRS storage and a single-zone database"},
                    {"id": "eastus", "label": "eastus2 with Standard_ZRS storage and a zone-redundant database"},
                    {"id": "gzrs_eu", "label": "swedencentral with Standard_GZRS storage and two regions"},
                ],
                "answer": "zrs_eu",
                "explanation": "swedencentral keeps the data in the EU, and ZRS plus a zone-redundant database survives a zone failure. LRS stays in one datacenter. eastus2 leaves the EU. GZRS and a second region add cost for a region outage that is not required.",
            },
            {
                "id": "Q3",
                "domain": "Design identity, governance, and monitoring solutions",
                "prompt": "Which roles let the operations team restart the web app and read its logs without owning the subscription?",
                "options": [
                    {"id": "least", "label": "Website Contributor and Log Analytics Reader at the resource group scope"},
                    {"id": "owner", "label": "Owner at the subscription scope"},
                    {"id": "contrib", "label": "Contributor at the subscription scope"},
                    {"id": "uaa", "label": "User Access Administrator at the subscription scope"},
                ],
                "answer": "least",
                "explanation": "Grant the smallest role at the smallest scope that does the job. Website Contributor on the resource group allows a restart, and Log Analytics Reader allows log reads. Subscription Owner, Contributor, and User Access Administrator are wider than the task needs.",
            },
            {
                "id": "Q4",
                "domain": "Design infrastructure solutions",
                "prompt": "The storage account must be reachable only from the app subnet with a private IP and working DNS. What do you deploy?",
                "options": [
                    {"id": "pe", "label": "Private endpoint, private DNS zone linked to the virtual network, and public network access off"},
                    {"id": "fw", "label": "Storage firewall rule that allows the app subnet; the public endpoint stays on"},
                    {"id": "nsg", "label": "Network security group rule on the app subnet only"},
                    {"id": "vpn", "label": "A point-to-site VPN for each user"},
                ],
                "answer": "pe",
                "explanation": "A private endpoint gives a private IP in the subnet, a linked private DNS zone resolves the storage name to that IP, and turning public network access off closes the public path. A firewall allow-list keeps the public endpoint; an NSG does not change the data path; a VPN per user does not scale.",
            },
        ],
        "doc": "docs/learning-labs.md",
    },
    {
        "id": "L17",
        "type": "case-study",
        "track": "AZ-305",
        "title": "Fabrikam retail: survive a region outage",
        "exam": "AZ-305",
        "domain": "Design business continuity solutions",
        "domains": [
            "Design identity, governance, and monitoring solutions",
            "Design data storage solutions",
            "Design business continuity solutions",
            "Design infrastructure solutions",
        ],
        "minutes": 15,
        "summary": "Design a multi-region store, answer four linked questions, and get a check for each choice and a score at the end.",
        "scenario": "Fabrikam runs an online store for 50,000 customers in the US. A full region outage must not stop sales. The target is RTO 1 hour and RPO 15 minutes. The approved budget covers a second region and Front Door. The team must use managed identity, keep product knowledge in a search index in the US, and prove failover with a scheduled test.",
        "steps": [
            {
                "step": 1,
                "action": "Read the case story and answer all four questions.",
                "expected": "Each question gets a check and a short reason.",
            },
            {
                "step": 2,
                "action": "Submit the case study.",
                "expected": "The result shows a score and the questions to retry.",
            },
        ],
        "questions": [
            {
                "id": "Q1",
                "domain": "Design business continuity solutions",
                "prompt": "Which setup meets the RTO 1 hour and RPO 15 minutes targets for a full region outage?",
                "options": [
                    {"id": "multi", "label": "Two US regions, Azure Front Door, geo-redundant storage (GZRS), and a replicated database"},
                    {"id": "zrs", "label": "One US region with Standard_ZRS storage only"},
                    {"id": "lrs", "label": "One US region with Standard_LRS storage and nightly VM backups"},
                    {"id": "multi_lrs", "label": "Two US regions with Front Door and Standard_LRS storage, with no database replication"},
                ],
                "answer": "multi",
                "explanation": "A full region outage needs a second region, a global entry point, and replicated data. Front Door moves traffic, GZRS keeps a copy in another region, and database replication supports the 15-minute RPO. ZRS and LRS stay in one region. Two regions with local storage still lose data.",
            },
            {
                "id": "Q2",
                "domain": "Design identity, governance, and monitoring solutions",
                "prompt": "How should the app authenticate to the database, storage, and model?",
                "options": [
                    {"id": "mi", "label": "Managed identity with RBAC roles; Key Vault for values that cannot use identity"},
                    {"id": "conn", "label": "Connection strings in app settings"},
                    {"id": "shared", "label": "Shared account keys for Storage and SQL"},
                    {"id": "sp", "label": "A service principal secret copied into each region's app settings"},
                ],
                "answer": "mi",
                "explanation": "Managed identity removes keys to rotate or leak, and RBAC scopes each resource. Key Vault keeps the few values that cannot use identity. Connection strings, shared keys, and copied secrets create rotation work and leak risk in two regions.",
            },
            {
                "id": "Q3",
                "domain": "Design data storage solutions",
                "prompt": "The help assistant must answer from approved product documents and keep data in the US. What do you design?",
                "options": [
                    {"id": "index", "label": "Azure AI Search in the US region, index refreshed daily from the catalog, with citations in answers"},
                    {"id": "othergeo", "label": "Azure AI Search in another geography to save cost"},
                    {"id": "none", "label": "Turn search off and paste the full catalog into every prompt"},
                    {"id": "shared", "label": "One shared index across tenants with no access filter"},
                ],
                "answer": "index",
                "explanation": "Search in the US keeps the data in the required geography. A daily refresh keeps answers current, citations make answers checkable, and per-tenant filters keep data separate. Another geography breaks residency, pasting the catalog does not scale, and a shared unfiltered index leaks data.",
            },
            {
                "id": "Q4",
                "domain": "Design identity, governance, and monitoring solutions",
                "prompt": "How do you prove failover works and alert the team when a region fails?",
                "options": [
                    {"id": "test", "label": "Scheduled failover test in a low-traffic window, Front Door health probes, metric alerts, and a documented runbook"},
                    {"id": "sla", "label": "Rely on the Microsoft SLA with no test"},
                    {"id": "peak", "label": "Fail over in production at peak time once a year"},
                    {"id": "none", "label": "Check logs only when a customer calls"},
                ],
                "answer": "test",
                "explanation": "Failover is a tested process. Health probes move traffic, metric alerts tell the team, a low-traffic test proves the runbook and the RTO, and the runbook records the steps. An SLA is a promise, not a test. Peak-time tests cause outages, and waiting for a customer call is not monitoring.",
            },
        ],
        "doc": "docs/learning-labs.md",
    },
]
for _lab in LABS:
    _lab.setdefault("track", "AZ-305")
LAB_BY_ID: dict[str, dict[str, Any]] = {lab["id"]: lab for lab in LABS}

MOCK_SCENARIO: dict[str, Any] = {
    "id": "mock-az305-01",
    "title": "Tailwind Health timed mock",
    "minutes": 15,
    "time_limit_seconds": 900,
    "summary": "Six mixed AZ-305 questions across all four domains. The timer starts when you start the mock. You get a check for each question and a score at the end.",
    "scenario": "Tailwind Health is moving a patient portal to Azure. The portal serves 3,000 clinicians in the EU, must survive a zone failure, and must keep patient data in the EU. A public demo tenant needs hard cost caps. A help assistant answers only from approved policy documents.",
    "questions": [
        {
            "id": "Q1",
            "domain": "Design identity, governance, and monitoring solutions",
            "prompt": "Clinicians must see only records for their own department, and sign-in must require MFA. What should you design?",
            "options": [
                {"id": "rbac_ca", "label": "Entra ID groups per department, Conditional Access with MFA, and RBAC scoped to each department"},
                {"id": "shared", "label": "One shared admin account with a long password for all clinicians"},
                {"id": "headers", "label": "The app reads role names from client headers"},
                {"id": "owner", "label": "Assign Subscription Owner to every clinician"},
            ],
            "answer": "rbac_ca",
            "explanation": "Department groups with scoped RBAC limit each clinician to their records. Conditional Access enforces MFA. A shared account removes accountability, client headers can be forged, and subscription Owner is far too broad.",
        },
        {
            "id": "Q2",
            "domain": "Design data storage solutions",
            "prompt": "Telemetry is written all day. It is read often for 30 days and rarely after that, but must stay online for one year. Which lifecycle rule fits?",
            "options": [
                {"id": "hotcool", "label": "Hot for 30 days, then Cool for the rest, with the data online the whole time"},
                {"id": "archive", "label": "Archive immediately, because it is only read rarely"},
                {"id": "hot", "label": "Hot for one year with no tier change"},
                {"id": "delete", "label": "Delete the data after 30 days to save cost"},
            ],
            "answer": "hotcool",
            "explanation": "Hot covers the first 30 days of frequent reads. Cool lowers storage cost for the remaining months and keeps the data online. Archive is offline and needs rehydration, Hot for a year costs more, and deleting the data breaks the one-year requirement.",
        },
        {
            "id": "Q3",
            "domain": "Design infrastructure solutions",
            "prompt": "The portal opens in one EU region. Which choice meets EU data residency and survives a zone failure at the lowest cost?",
            "options": [
                {"id": "eu_zrs", "label": "swedencentral with zone-redundant compute and Standard_ZRS storage"},
                {"id": "east_zrs", "label": "eastus2 with zone-redundant compute and Standard_ZRS storage"},
                {"id": "eu_lrs", "label": "swedencentral with a single-zone database and Standard_LRS storage"},
                {"id": "eu_gzrs", "label": "swedencentral with two regions and Standard_GZRS storage"},
            ],
            "answer": "eu_zrs",
            "explanation": "swedencentral keeps the data in the EU, and zone-redundant compute and ZRS survive a zone failure. LRS stays in one datacenter. eastus2 leaves the EU. Two regions with GZRS add cost for a region outage that is not required.",
        },
        {
            "id": "Q4",
            "domain": "Design infrastructure solutions",
            "prompt": "Only the API subnet may reach the storage account, and it must use a private IP with working DNS. What do you deploy?",
            "options": [
                {"id": "pe", "label": "Private endpoint, private DNS zone linked to the virtual network, and public network access off"},
                {"id": "fw", "label": "Public endpoint with a firewall allow-list for the subnet"},
                {"id": "nsg", "label": "Network security group rule only"},
                {"id": "vpn", "label": "A point-to-site VPN for each clinician"},
            ],
            "answer": "pe",
            "explanation": "A private endpoint gives a private IP in the subnet, a linked private DNS zone resolves the storage name to that IP, and turning public network access off closes the public path. A firewall allow-list keeps the public endpoint, an NSG does not change the data path, and a VPN per clinician does not scale.",
        },
        {
            "id": "Q5",
            "domain": "Design identity, governance, and monitoring solutions",
            "prompt": "A public demo has 200 users and bursty traffic. There is no failure requirement and the budget must not run away. Which set fits?",
            "options": [
                {"id": "caps", "label": "Foundry serverless model, scale to zero, Standard_LRS storage, daily turn limit, and per-user item cap; search off unless knowledge is needed"},
                {"id": "warm", "label": "Two warm replicas all day, GZRS storage, and no turn limit"},
                {"id": "gpu", "label": "An always-on self-hosted GPU with no cap"},
                {"id": "ptu", "label": "Provisioned throughput bought for a year before any load data"},
            ],
            "answer": "caps",
            "explanation": "No failure requirement means LRS is the cheapest fit. Serverless billing and scale to zero remove idle cost, and the turn and item caps stop denial-of-wallet use. Always-on replicas, a GPU, and unused provisioned throughput raise cost without a guard.",
        },
        {
            "id": "Q6",
            "domain": "Design identity, governance, and monitoring solutions",
            "prompt": "Which combination proves who changed access and warns when CPU stays above 80% for five minutes?",
            "options": [
                {"id": "monitor", "label": "Azure Monitor metric alert on CPU, Activity Log for control-plane changes, and a tamper-evident audit chain verified on a schedule"},
                {"id": "manual", "label": "A portal check each Monday and screenshots of the access page"},
                {"id": "logonly", "label": "A log search alert only, with no audit trail"},
                {"id": "noalert", "label": "No alert; rely on users to report slowness"},
            ],
            "answer": "monitor",
            "explanation": "A metric alert on CPU supports a five-minute window with no query. Activity Log records control-plane changes, and the verified audit chain shows that records were not edited. Manual checks, a log query alone, and waiting for users do not meet the requirement.",
        },
    ],
}
MOCK_QUESTION_BY_ID: dict[str, dict[str, Any]] = {q["id"]: q for q in MOCK_SCENARIO["questions"]}
_MOCK_SESSIONS: dict[str, dict[str, Any]] = {}
_MOCK_LOCK = threading.Lock()
MAX_MOCK_SESSIONS = 500


class LearnLabNotFound(LookupError):
    """Raised when a lab id is not in the catalog."""


class LearnLabInputError(ValueError):
    """Raised when a lab answer is missing or not one of the options."""


class LearnScenarioNotFound(LookupError):
    """Raised when a simulator scenario id is not in the catalog."""


class LearnMockNotFound(LookupError):
    """Raised when a timed mock session is unknown, expired, or owned by another user."""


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


def _epoch() -> float:
    return time.time()


def _iso_from_epoch(value: float) -> str:
    return datetime.fromtimestamp(value, tz=timezone.utc).isoformat()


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


def _public_question(question: dict[str, Any]) -> dict[str, Any]:
    return {key: value for key, value in question.items() if key not in ("answer", "explanation")}


def _public_lab(lab: dict[str, Any]) -> dict[str, Any]:
    data = {key: value for key, value in lab.items() if key not in ("answer", "verify")}
    if "questions" in data:
        data["questions"] = [_public_question(question) for question in data["questions"]]
    return data


def _public_mock_summary() -> dict[str, Any]:
    return {
        "id": MOCK_SCENARIO["id"],
        "title": MOCK_SCENARIO["title"],
        "summary": MOCK_SCENARIO["summary"],
        "scenario": MOCK_SCENARIO["scenario"],
        "minutes": MOCK_SCENARIO["minutes"],
        "time_limit_seconds": MOCK_SCENARIO["time_limit_seconds"],
        "question_count": len(MOCK_SCENARIO["questions"]),
    }


def learn_catalog() -> dict[str, Any]:
    """Public catalog: labs, scenarios, mock summary, exam facts, rules, and cost assumptions."""
    return {
        "version": __version__,
        "exam": EXAM_INFO,
        "tracks": TRACKS,
        "labs": [_public_lab(lab) for lab in LABS],
        "mock": _public_mock_summary(),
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


def _clean_answers(answers: dict[str, Any] | None) -> dict[str, str]:
    if answers is None:
        return {}
    if not isinstance(answers, dict):
        raise LearnLabInputError("Answers must be an object that maps question ids to option ids.")
    if len(answers) > 50:
        raise LearnLabInputError("Too many answers. Submit one answer per question.")
    cleaned: dict[str, str] = {}
    for key, value in answers.items():
        if not isinstance(key, str) or not isinstance(value, str):
            raise LearnLabInputError("Each answer must map a question id to an option id.")
        cleaned[key.strip().upper()] = value.strip().lower()
    return cleaned


def _grade_questions(
    questions: list[dict[str, Any]], answers: dict[str, str]
) -> tuple[list[dict[str, Any]], int, int]:
    checks: list[dict[str, Any]] = []
    for question in questions:
        qid = question["id"]
        option_ids = [option["id"] for option in question["options"]]
        selected = answers.get(qid, "")
        if selected and selected not in option_ids:
            raise LearnLabInputError(
                f"Unknown option '{selected}' for {qid}. Choose one of: {', '.join(option_ids)}."
            )
        expected = question["answer"]
        ok = selected == expected
        checks.append(
            {
                "question_id": qid,
                "domain": question["domain"],
                "item": f"{qid} ({question['domain']}): {question['prompt']}",
                "ok": ok,
                "selected": selected or None,
                "expected": expected,
                "hint": question["explanation"],
            }
        )
    correct = sum(1 for check in checks if check["ok"])
    score = round(correct / len(questions) * 100) if questions else 0
    return checks, correct, score


def run_lab(
    ctx: dict[str, Any], lab_id: str, *, answer: str = "", answers: dict[str, Any] | None = None
) -> dict[str, Any]:
    """Run or grade one lab against local state, a design choice, or a case study."""
    lab = LAB_BY_ID.get((lab_id or "").strip().upper())
    if lab is None:
        raise LearnLabNotFound(f"Unknown lab '{lab_id}'. Choose one of: {', '.join(lab['id'] for lab in LABS)}.")
    expected: Any = None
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
    elif lab["type"] == "case-study":
        given = _clean_answers(answers)
        question_ids = [question["id"] for question in lab["questions"]]
        unknown = sorted(set(given) - set(question_ids))
        if unknown:
            raise LearnLabInputError(
                f"Unknown question '{unknown[0]}'. Choose from: {', '.join(question_ids)}."
            )
        if not any(given.get(qid) for qid in question_ids):
            raise LearnLabInputError("Answer at least one question before you submit this case study.")
        checks, correct, score = _grade_questions(lab["questions"], given)
        passed = correct == len(question_ids)
        explanation = (
            f"Case study score: {correct} of {len(question_ids)} correct ({score}%). "
            + ("All checks passed." if passed else "Review the hints and retry.")
        )
        feedback = explanation
        expected = {question["id"]: question["answer"] for question in lab["questions"]}
    else:
        checks, feedback = _VERIFIERS[lab["verify"]](ctx)
        passed = all(check["ok"] for check in checks)
        explanation = lab["feedback"]
        score = round(sum(1 for check in checks if check["ok"]) / len(checks) * 100) if checks else 0
    if lab["type"] in ("drill", "case-study"):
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


def start_mock(ctx: dict[str, Any]) -> dict[str, Any]:
    """Start the one timed mock scenario and return questions with no answer key."""
    now = _epoch()
    mock_id = "mock_" + uuid.uuid4().hex[:16]
    limit = int(MOCK_SCENARIO["time_limit_seconds"])
    session = {
        "mock_id": mock_id,
        "tenant_id": ctx["tenant_id"],
        "user_id": ctx["user_id"],
        "started_at": now,
        "expires_at": now + limit,
        "submitted": False,
    }
    with _MOCK_LOCK:
        if len(_MOCK_SESSIONS) >= MAX_MOCK_SESSIONS:
            for old_id in list(_MOCK_SESSIONS)[: max(1, len(_MOCK_SESSIONS) // 2)]:
                _MOCK_SESSIONS.pop(old_id, None)
        _MOCK_SESSIONS[mock_id] = session
    service = ctx["service"]
    service.audit.record(
        "learn.mock.start",
        tenant_id=ctx["tenant_id"],
        user_id=ctx["user_id"],
        mock_id=mock_id,
        mock=MOCK_SCENARIO["id"],
        time_limit_seconds=limit,
    )
    service.telemetry.count("learn_mocks_started", tenant_id=ctx["tenant_id"], user_id=ctx["user_id"])
    return {
        "mock_id": mock_id,
        "id": MOCK_SCENARIO["id"],
        "title": MOCK_SCENARIO["title"],
        "summary": MOCK_SCENARIO["summary"],
        "scenario": MOCK_SCENARIO["scenario"],
        "minutes": MOCK_SCENARIO["minutes"],
        "time_limit_seconds": limit,
        "started_at": _iso_from_epoch(now),
        "expires_at": _iso_from_epoch(now + limit),
        "question_count": len(MOCK_SCENARIO["questions"]),
        "questions": [_public_question(question) for question in MOCK_SCENARIO["questions"]],
        "caveat": "Timed mock runs locally. The timer uses the local server clock. This is practice, not an official Microsoft exam score. Sessions live in memory and reset when the API restarts.",
    }


def submit_mock(
    ctx: dict[str, Any], mock_id: str, answers: dict[str, Any] | None = None, *, now: float | None = None
) -> dict[str, Any]:
    """Grade a timed mock, return checks and a score, and flag a late submit."""
    mid = (mock_id or "").strip()
    questions = MOCK_SCENARIO["questions"]
    with _MOCK_LOCK:
        session = _MOCK_SESSIONS.get(mid)
        if (
            session is None
            or session["tenant_id"] != ctx["tenant_id"]
            or session["user_id"] != ctx["user_id"]
        ):
            raise LearnMockNotFound(f"Unknown or expired mock '{mock_id}'. Start a new mock.")
        if session["submitted"]:
            raise LearnLabInputError("This mock was already submitted. Start a new mock to try again.")
        given = _clean_answers(answers)
        question_ids = [question["id"] for question in questions]
        unknown = sorted(set(given) - set(question_ids))
        if unknown:
            raise LearnLabInputError(
                f"Unknown question '{unknown[0]}'. Choose from: {', '.join(question_ids)}."
            )
        checks, correct, score = _grade_questions(questions, given)
        now_value = _epoch() if now is None else now
        limit = int(MOCK_SCENARIO["time_limit_seconds"])
        elapsed = max(0, int(round(now_value - session["started_at"])))
        timed_out = now_value > session["expires_at"]
        session["submitted"] = True
        session["submitted_at"] = now_value
    answered = sum(1 for question in questions if given.get(question["id"]))
    feedback = f"{correct} of {len(questions)} correct ({score}%). Time used: {elapsed}s of {limit}s."
    if timed_out:
        feedback += " The time limit was reached, so this submit is marked timed out."
    service = ctx["service"]
    service.audit.record(
        "learn.mock.submit",
        tenant_id=ctx["tenant_id"],
        user_id=ctx["user_id"],
        mock_id=mid,
        mock=MOCK_SCENARIO["id"],
        score=score,
        correct=correct,
        total=len(questions),
        timed_out=timed_out,
        elapsed_seconds=elapsed,
    )
    service.telemetry.count("learn_mocks_submitted", tenant_id=ctx["tenant_id"], user_id=ctx["user_id"])
    return {
        "mock_id": mid,
        "id": MOCK_SCENARIO["id"],
        "title": MOCK_SCENARIO["title"],
        "score": score,
        "correct": correct,
        "total": len(questions),
        "answered": answered,
        "checks": checks,
        "feedback": feedback,
        "elapsed_seconds": elapsed,
        "time_limit_seconds": limit,
        "timed_out": timed_out,
        "started_at": _iso_from_epoch(session["started_at"]),
        "expires_at": _iso_from_epoch(session["expires_at"]),
        "submitted_at": _iso_from_epoch(now_value),
        "caveat": "Timed mock runs locally. The timer uses the local server clock. This is practice, not an official Microsoft exam score or pass result. Sessions reset when the API restarts.",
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
