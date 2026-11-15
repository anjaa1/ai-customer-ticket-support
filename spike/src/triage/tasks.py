"""Aufgaben-Steckbriefe für den Spike: Klassenbeschreibungen, Kostenmatrix, „dringend“-Klassen.

Die Beschreibungen nutzen Laya und die LLMs als Optionen; klassische Verfahren brauchen sie nicht.
"""
from __future__ import annotations

from dataclasses import dataclass, field

import numpy as np

PRODUKTE = {
    "Jira": "Jira (Jira Server / Data Center / Cloud core platform: issues, workflows, projects, fields, permissions, administration, REST API)",
    "Confluence": "Confluence (wiki and team pages, spaces, page editor, macros, attachments)",
    "Jira Software": "Jira Software (agile boards, sprints, backlog, scrum and kanban, releases, development tools integration)",
    "Jira Service Management": "Jira Service Management, formerly Jira Service Desk (customer portal, requests, queues, SLAs, agents, knowledge base)",
    "Bitbucket": "Bitbucket (Git repositories, pull requests, pipelines, code review, Bitbucket Server / Cloud)",
    "Sourcetree": "Sourcetree (desktop Git client for Windows and Mac)",
    "Bamboo": "Bamboo (continuous integration and deployment server, build plans, agents)",
    "Crowd": "Crowd (user directory, single sign-on, identity management)",
    "FishEye": "FishEye (source code repository browser and search)",
    "Crucible": "Crucible (peer code review tool)",
    "Advanced Roadmaps": "Advanced Roadmaps, formerly Portfolio for Jira (plans, roadmaps, capacity planning)",
    "Atlassian Cloud": "Atlassian Cloud platform (accounts, admin.atlassian.com, billing, cross-product cloud features)",
    "Clover": "Clover (Java code coverage tool)",
    "Jira Work Management": "Jira Work Management (business projects, list, calendar and timeline views)",
    "Automation for Jira": "Automation for Jira (automation rules, triggers, conditions, actions)",
    "Sonstige": "another Atlassian product or tool not listed",
}


@dataclass
class Task:
    id: str
    frage: str                     # Frage an Laya/LLM (Englisch, wie die Tickets)
    beschreibung: dict = field(default_factory=dict)   # Klasse -> Beschreibung für Laya/LLM
    ordnung: list | None = None    # Dringlichkeit, höchste zuerst (ordinal)
    unter: dict | None = None      # Kosten je Stufe zu niedrig, nach wahrer Stufe
    mensch: float = 0.3            # Kosten einer Prüfung durch den Menschen
    dringend: tuple = ()           # Klassen für „dringend markieren“
    retrieval: bool = False

    def describe(self, k: str) -> str:
        return self.beschreibung.get(k, k)

    def kosten(self, klassen) -> np.ndarray:
        k = list(klassen)
        if not self.ordnung:
            return 1 - np.eye(len(k))
        u = {c: len(self.ordnung) - 1 - i for i, c in enumerate(self.ordnung)}
        M = np.zeros((len(k), len(k)))
        for i, a in enumerate(k):
            for j, b in enumerate(k):
                d = u[a] - u[b]
                M[i, j] = d * self.unter.get(a, 1) if d > 0 else -d * 0.5
        return M


TASKS = {
    "E1": Task("E1", "Is this Jira ticket a bug report or a suggestion (feature request / improvement)?",
               {"Bug": "Bug: something does not work as intended or documented",
                "Suggestion": "Suggestion: a request for a new feature or an improvement of existing behaviour"}),
    "E1b": Task("E1b", "This ticket was reported as a bug. Is it a genuine product defect, or is it actually a support question, a misunderstanding or misconfiguration, or an invalid report?",
                {"echter Bug": "genuine bug: the product does not work as intended and needs a code fix",
                 "kein Bug": "not a bug: a support question, usage or configuration problem, expected behaviour or invalid report"},
                dringend=("kein Bug",)),
    "E2": Task("E2", "Will the support team have to ask the reporter for missing information (steps, version, logs, details) before they can work on this ticket?",
               {"Rückfrage": "Yes: important information is missing, someone will have to ask the reporter",
                "keine": "No: the ticket contains enough information to start working on it"},
               dringend=("Rückfrage",)),
    "E3": Task("E3", "Does the candidate ticket describe the same problem or request as the new ticket?", retrieval=True),
    "R1": Task("R1", "Which Atlassian product does this ticket belong to?", PRODUKTE),
    "R2": Task("R2", "Which component of Jira (Server / Cloud) does this ticket belong to?"),
    "R3": Task("R3", "Which team member will be assigned this ticket?"),
    "D1": Task("D1", "Which priority will the product team give this bug?",
               {"Highest": "Highest: must be fixed immediately", "High": "High: important, fix soon",
                "Medium": "Medium: normal priority", "Low": "Low: minor, fix when convenient"},
               ordnung=["Highest", "High", "Medium", "Low"], unter={"Highest": 5, "High": 3, "Medium": 1}, mensch=1.0,
               dringend=("Highest", "High")),
    "D2": Task("D2", "How severe is the impact of this bug for the customer?",
               {"Severity 1 - Critical": "Critical: outage, data loss, security problem or core functionality unusable with no workaround",
                "Severity 2 - Major": "Major: important functionality broken or badly impaired, workaround difficult",
                "Severity 3 - Minor": "Minor: cosmetic issue or limited impact, workaround available"},
               ordnung=["Severity 1 - Critical", "Severity 2 - Major", "Severity 3 - Minor"],
               unter={"Severity 1 - Critical": 5, "Severity 2 - Major": 2}, mensch=1.0, dringend=("Severity 1 - Critical",)),
    "D3": Task("D3", "Will this suggestion be among the most requested (most voted) suggestions of its year?",
               {"relevant": "Yes: many customers will vote for this suggestion", "normal": "No: an ordinary suggestion with few votes"},
               dringend=("relevant",)),
}
