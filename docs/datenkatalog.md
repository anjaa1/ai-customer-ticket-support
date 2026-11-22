# Datenkatalog – Instanz Jira (Atlassian)

Quelle: `reports/results/schema_paths.json`, 274,545 Issues. Füllgrad = Anteil Issues mit nicht leerem Wert.

| Feld | Name | Gruppe | Füllgrad % | Typen | Problemklassen |
|---|---|---|---|---|---|
| `aggregateprogress` | Σ Progress | Zahl (Aufwand) | 100.0 | object 100% | P4 |
| `customfield_10160` | Last commented | Customfield | 100.0 | string 100% | offen |
| `customfield_10161` | Last commented by user? | Customfield | 100.0 | string 100% | offen |
| `created` | Created | Zeit | 100.0 | string 100% | P5 P6 |
| `customfield_11130` | Global Rank (Obsolete) | Customfield | 100.0 | string 100% | offen |
| `customfield_11437` | JIRA Support Rank (Obsolete) | Customfield | 100.0 | string 100% | offen |
| `customfield_11433` | Backlog Order (Obsolete) | Customfield | 100.0 | string 100% | offen |
| `customfield_11431` | Rank (Obsolete) | Customfield | 100.0 | string 100% | offen |
| `customfield_11435` | Studio Rank | Customfield | 100.0 | string 100% | offen |
| `customfield_11434` | Bugmaster Rank | Customfield | 100.0 | string 100% | offen |
| `customfield_11436` | Support Rank (Obsolete) | Customfield | 100.0 | string 100% | offen |
| `customfield_14732` | Backlog Order | Customfield | 100.0 | string 100% | offen |
| `customfield_14731` | Rank | Customfield | 100.0 | string 100% | offen |
| `customfield_20333` | Label message | Customfield | 100.0 | string 100% | offen |
| `project` | Project | Kategorie | 100.0 | object 100% | P3 |
| `summary` | Summary | Text | 100.0 | string 100% | P1 P2 P3 P5 P7 |
| `status` | Status | Kategorie (nachträglich) | 100.0 | object 100% | P4 |
| `votes` | Votes | Zahl (nachträglich) | 100.0 | object 100% | P2 |
| `watches` | Watchers | Zahl (nachträglich) | 100.0 | object 100% | P2 |
| `workratio` | Work Ratio | Zahl (Aufwand) | 100.0 | int 100%, Int64 0% | P4 |
| `updated` | Updated | Zeit (nachträglich) | 100.0 | string 100% | P4 P6 |
| `progress` | Progress | Zahl (Aufwand) | 100.0 | object 100% | P4 |
| `issuetype` | Issue Type | Kategorie | 100.0 | object 100% | P1 |
| `customfield_18730` | Development | Customfield | 100.0 | string 100% | offen |
| `customfield_14735` | Support Rank | Customfield | 100.0 | string 100% | offen |
| `customfield_14734` | JIRA Support Rank | Customfield | 100.0 | string 100% | offen |
| `customfield_14733` | Global Rank | Customfield | 100.0 | string 100% | offen |
| `customfield_10150` | Participants | Customfield | 99.9 | array 100%, array_empty 0% | offen |
| `creator` | Creator | Person | 99.6 | object 100%, null 0% | P5 P7 |
| `reporter` | Reporter | Person | 98.9 | object 99%, null 1% | P3 P5 P7 |
| `description` | Description | Text | 96.2 | string 96%, null 4%, string_empty 0% | P1 P2 P3 P5 P7 |
| `customfield_10250` | Support Request Message (IssueType:Bug) | Customfield | 89.1 | string 89%, null 4%, string_empty 0% | offen |
| `resolutiondate` | Resolved | Zeit (nachträglich) | 78.9 | string 79%, null 21% | P4 P6 |
| `resolution` | Resolution | Kategorie (nachträglich) | 78.9 | object 79%, null 21% | P1 P4 |
| `customfield_13230` | Date of First Response | Customfield | 77.5 | string 77%, null 23% | offen |
| `comments` | comments | Text/Verlauf | 75.4 | array 75%, array_empty 25% | P4 P5 P6 |
| `customfield_13231` | Time in Status | Customfield | 65.5 | string 66%, null 34% | offen |
| `components` | Component/s | Kategorie | 61.5 | array 61%, array_empty 39% | P3 |
| `labels` | Labels | Kategorie | 60.7 | array 61%, array_empty 39% | P1 P5 |
| `customfield_14930` | Feedback Policy | Customfield | 51.3 | string 51% | offen |
| `customfield_14830` | JIRA PM Suggestion Message | Customfield | 50.4 | string 50% | offen |
| `priority` | Priority | Kategorie | 49.4 | object 49%, null 0% | P2 |
| `issuelinks` | Linked Issues | Link | 46.3 | array_empty 54%, array 46% | P1 P4 |
| `customfield_19330` | Bug Fix Policy | Customfield | 43.1 | string 43%, null 7% | offen |
| `customfield_10510` | Last Touched By | Customfield | 39.9 | string 40% | offen |
| `customfield_10390` | Comments | Customfield | 30.5 | string 30% | offen |
| `customfield_16730` | Feedback About | Customfield | 29.9 | null 70%, object 30% | offen |
| `versions` | Affects Version/s | Kategorie | 26.7 | array 27%, array_empty 12% | P5 |
| `assignee` | Assignee | Person (nachträglich) | 24.7 | null 75%, object 25% | P3 P4 |
| `customfield_17130` | Symptom Severity | Customfield | 20.7 | null 79%, object 21% | offen |
| `fixVersions` | Fix Version/s | Kategorie (nachträglich) | 20.1 | array_empty 51%, array 20% | P4 |
| `customfield_10610` | Support reference count | Customfield | 17.3 | null 77%, float 17% | offen |
| `customfield_16330` | PM Suggestion Message | Customfield | 11.4 | string 11%, null 3% | offen |
| `environment` | Environment | Text | 11.4 | null 86%, string 11%, string_empty 0% | P1 P2 P5 |
| `customfield_17230` | UIS | Customfield | 10.6 | null 89%, float 11% | offen |
| `customfield_19430` | Introduced in Version | Customfield | 8.1 | null 35%, float 8% | offen |
| `customfield_20232` | Market Group Requested by | Customfield | 6.9 | null 93%, object 7% | offen |
| `customfield_19730` | External issue ID | Customfield | 6.6 | string 7%, null 1% | offen |
| `customfield_17030` | QA Kickoff Status | Customfield | 5.5 | null 20%, object 6% | offen |
| `customfield_17031` | QA Demo Status | Customfield | 5.5 | null 20%, object 6% | offen |
| `customfield_20830` | Does fix include system behavior or UI changes? | Customfield | 4.5 | null 96%, object 4% | offen |
| `customfield_10590` | Complexity | Customfield | 4.2 | object 4%, null 1% | offen |
| `customfield_10591` | Value | Customfield | 4.2 | object 4%, null 1% | offen |
| `aggregatetimeestimate` | Σ Remaining Estimate | Zahl (Aufwand) | 2.9 | null 97%, int 3% | P4 P6 |
| `timeestimate` | Remaining Estimate | Zahl (Aufwand) | 2.9 | null 97%, int 3% | P4 P6 |
| `customfield_11930` | Sprint | Customfield | 2.8 | null 97%, array 3%, array_empty 0% | offen |
| `customfield_15830` | Occurrence Factor | Customfield | 2.6 | null 97%, object 3% | offen |
| `aggregatetimeoriginalestimate` | Σ Original Estimate | Zahl (Aufwand) | 2.4 | null 98%, int 2% | P4 P6 |
| `timeoriginalestimate` | Original Estimate | Zahl (Aufwand) | 2.3 | null 98%, int 2% | P4 P6 |
| `customfield_12931` | Epic Link | Customfield | 2.1 | null 98%, string 2% | offen |
| `customfield_16130` | Sub-Component | Customfield | 1.9 | null 23%, object 2% | offen |
| `aggregatetimespent` | Σ Time Spent | Zahl (Aufwand) | 1.9 | null 98%, int 2% | P4 P6 |
| `timespent` | Time Spent | Zahl (Aufwand) | 1.8 | null 98%, int 2% | P4 P6 |
| `customfield_10681` | Current Status | Customfield | 1.3 | null 99%, string 1%, string_empty 0% | offen |
| `customfield_10653` | Story Points | Customfield | 1.3 | null 99%, float 1% | offen |
| `customfield_10432` | Internal Complexity | Customfield | 1.2 | null 29%, object 1% | offen |
| `customfield_10433` | Internal Value | Customfield | 1.2 | null 24%, object 1% | offen |
| `customfield_14531` | Support Request Message (Stash Bug) | Customfield | 1.1 | string 1% | offen |
| `customfield_14130` | Regular Expression | Customfield | 1.0 | null 99%, string 1% | offen |
| `customfield_10723` | Dev Provided By | Customfield | 1.0 | null 36%, object 1% | offen |
| `parent` | parent | Link | 0.9 | object 1% | P4 |
| `customfield_10200` | Support Request Message (IssueType:Support Request) | Customfield | 0.9 | string 1% | offen |
| `customfield_10162` | Company | Customfield | 0.9 | string 1%, string_empty 0% | offen |
| `customfield_10530` | Tester | Customfield | 0.9 | null 13%, object 1% | offen |
| `customfield_10560` | Reviewers | Customfield | 0.8 | null 46%, array 1% | offen |
| `customfield_10290` | Internal Priority | Customfield | 0.6 | null 5%, object 1% | offen |
| `customfield_10480` | Affects Clover-for-Eclipse | Customfield | 0.5 | object 1%, null 0% | offen |
| `customfield_12833` | Task Points | Customfield | 0.5 | null 99%, float 1% | offen |
| `customfield_10570` | PM Reviewed | Customfield | 0.5 | null 47%, string 0% | offen |
| `customfield_12832` | SupportRank (Obsolete) | Customfield | 0.4 | null 100%, float 0% | offen |
| `duedate` | Due Date | Zeit | 0.4 | null 100%, string 0% | P4 |
| `customfield_20131` | Fixed in Long Term Support Release/s | Customfield | 0.4 | null 100%, string 0% | offen |
| `customfield_10571` | Story Points | Customfield | 0.3 | null 35%, float 0% | offen |
| `customfield_12930` | Testing Notes | Customfield | 0.3 | null 62%, string 0%, string_empty 0% | offen |
| `customfield_19830` | Language | Customfield | 0.3 | array 0%, null 0% | offen |
| `customfield_11730` | Risk | Customfield | 0.3 | null 100%, object 0% | offen |
| `customfield_16030` | Development Effort | Customfield | 0.2 | null 100%, object 0% | offen |
| `subtasks` | Sub-Tasks | Link | 0.2 | array_empty 100%, array 0% | P4 |
| `customfield_10600` | Priority for beta phase | Customfield | 0.2 | null 25%, object 0% | offen |
| `customfield_12630` | CVSS Score | Customfield | 0.1 | null 100%, float 0% | offen |
| `customfield_10401` | To be done by | Customfield | 0.1 | null 27%, object 0% | offen |
| `customfield_19831` | Source text | Customfield | 0.1 | null 0%, string 0% | offen |
| `customfield_19832` | Target | Customfield | 0.1 | null 0%, string 0% | offen |
| `customfield_19931` | Suggested Target | Customfield | 0.1 | null 0%, string 0% | offen |
| `customfield_12231` | Tested By | Customfield | 0.1 | null 32%, object 0% | offen |
| `customfield_11631` | Themes | Customfield | 0.1 | null 100%, object 0% | offen |
| `customfield_12831` | Support Points | Customfield | 0.1 | null 100%, float 0% | offen |
| `customfield_10680` | Release Version History | Customfield | 0.1 | null 100%, object 0% | offen |
| `customfield_14230` | Confidence Level | Customfield | 0.1 | null 9%, object 0% | offen |
| `customfield_20239` | Bug/Suggestion Type | Customfield | 0.1 | null 100%, object 0% | offen |
| `customfield_11530` | Streams | Customfield | 0.0 | null 5%, object 0% | offen |
| `customfield_10580` | PM Value | Customfield | 0.0 | null 25%, float 0% | offen |
| `customfield_10410` | Risk Assessment | Customfield | 0.0 | null 5%, object 0% | offen |
| `customfield_12230` | Developed By | Customfield | 0.0 | null 32%, object 0% | offen |
| `customfield_18931` | Add-on Type | Customfield | 0.0 | null 100%, object 0% | offen |
| `customfield_12830` | Ratio | Customfield | 0.0 | null 100%, string 0% | offen |
| `customfield_20630` | CVSS Severity | Customfield | 0.0 | null 100%, object 0% | offen |
| `customfield_10651` | Epic/Theme | Customfield | 0.0 | null 100%, array 0% | offen |
| `customfield_20631` | CVE ID | Customfield | 0.0 | null 100%, string 0% | offen |
| `customfield_12530` | Release version | Customfield | 0.0 | null 25%, object 0% | offen |
| `customfield_17830` | Splunk query to find customers impacted by this bug | Customfield | 0.0 | null 100%, string 0% | offen |
| `customfield_10621` | Is | Customfield | 0.0 | null 9%, array 0% | offen |
| `customfield_15530` | Server / Client | Customfield | 0.0 | null 100%, object 0% | offen |
| `customfield_11331` | Redmine ID | Customfield | 0.0 | null 2%, float 0% | offen |
| `customfield_10650` | Flagged | Customfield | 0.0 | null 100%, array 0% | offen |
| `customfield_17930` | Unique Views | Customfield | 0.0 | null 100%, float 0% | offen |
| `customfield_10440` | Review Link | Customfield | 0.0 | null 25%, string 0% | offen |
| `customfield_10575` | Regular Expression - old | Customfield | 0.0 | null 79%, string 0% | offen |
| `customfield_19232` | Original story points | Customfield | 0.0 | null 100%, float 0% | offen |
| `customfield_18230` | Public Documentation URL | Customfield | 0.0 | null 100%, string 0% | offen |
| `customfield_18430` | Feature | Customfield | 0.0 | null 100%, object 0% | offen |
| `customfield_18231` | Product Space Name | Customfield | 0.0 | null 100%, string 0% | offen |
| `customfield_18232` | Confluence Page Id | Customfield | 0.0 | null 100%, string 0% | offen |
| `customfield_13730` | Support Hot Issues Workaround | Customfield | 0.0 | null 3%, string 0%, string_empty 0% | offen |
| `customfield_16632` | Page Path | Customfield | 0.0 | null 100%, string 0% | offen |
| `customfield_18130` | URL | Customfield | 0.0 | null 100%, string 0% | offen |
| `customfield_16630` | Project Type | Customfield | 0.0 | null 100%, object 0% | offen |
| `customfield_18030` | Expected Result | Customfield | 0.0 | null 100%, string 0% | offen |
| `customfield_18932` | Original Estimate | Customfield | 0.0 | null 100%, float 0% | offen |
| `customfield_18031` | Actual Result | Customfield | 0.0 | null 100%, string 0% | offen |
| `customfield_15331` | Quality Assistance | Customfield | 0.0 | null 100%, array 0% | offen |
| `customfield_20240` | Blocked from migrating | Customfield | 0.0 | null 100%, array 0% | offen |
| `customfield_18831` | Request Participants | Customfield | 0.0 | null 100%, array 0% | offen |
| `customfield_15532` | Performance Gain | Customfield | 0.0 | null 100%, string 0% | offen |
| `customfield_20632` | Next Review and Update | Customfield | 0.0 | null 100%, string 0% | offen |
| `customfield_18830` | EIS | Customfield | 0.0 | null 99%, float 0% | offen |
| `customfield_13830` | Plugin Info | Customfield | 0.0 | null 25%, string 0% | offen |
| `customfield_10180` | Issue Key Searcher | Customfield | 0.0 | null 100% | offen |
| `customfield_10230` | Tool Bar | Customfield | 0.0 | null 100% | offen |
| `customfield_14430` | Done Criteria | Customfield | 0.0 | null 100% | offen |
| `customfield_14330` | T-Shirt Size | Customfield | 0.0 | null 100% | offen |
| `customfield_13630` | Designer | Customfield | 0.0 | null 25% | offen |
| `customfield_13430` | Effort | Customfield | 0.0 | null 100% | offen |
| `customfield_10350` | Accept | Customfield | 0.0 | null 100% | offen |
| `customfield_17432` | Health Monitor | Customfield | 0.0 | null 100% | offen |
| `customfield_17530` | Have you used Portfolio for JIRA's new 2.0 plans? | Customfield | 0.0 | null 100% | offen |
| `customfield_17933` | Flaky Count | Customfield | 0.0 | null 100% | offen |
| `customfield_16535` | Server applicable? | Customfield | 0.0 | null 100% | offen |
| `customfield_16532` | Engineering contact | Customfield | 0.0 | null 100% | offen |
| `customfield_16531` | Release notes | Customfield | 0.0 | null 100% | offen |
| `customfield_15932` | When is this event fired? | Customfield | 0.0 | null 100% | offen |
| `customfield_14532` | Stash Bug Message Test | Customfield | 0.0 | null 100% | offen |
| `customfield_15931` | Questions you want to answer | Customfield | 0.0 | null 100% | offen |
| `customfield_15930` | Implemented in HipChat Clients | Customfield | 0.0 | null 100% | offen |
| `customfield_15430` | HipChat Team | Customfield | 0.0 | null 100% | offen |
| `customfield_16930` | Hypothesis | Customfield | 0.0 | null 100% | offen |
| `customfield_16732` | Review Status | Customfield | 0.0 | null 100% | offen |
| `customfield_16933` | Result | Customfield | 0.0 | null 100% | offen |
| `customfield_16530` | Target deployment | Customfield | 0.0 | null 100% | offen |
| `customfield_17631` | Parent Link | Customfield | 0.0 | null 100% | offen |
| `customfield_17630` | Team | Customfield | 0.0 | null 100% | offen |
| `customfield_17831` | Reason | Customfield | 0.0 | null 100% | offen |
| `customfield_16932` | Deployment Type | Customfield | 0.0 | null 100% | offen |
| `customfield_19231` | Target end | Customfield | 0.0 | null 100% | offen |
| `customfield_19230` | Target start | Customfield | 0.0 | null 100% | offen |
| `customfield_18731` | Banana PM Suggestion | Customfield | 0.0 | null 100% | offen |
| `customfield_17531` | Do you plan to migrate to new Portfolio plans within the next 3 months? | Customfield | 0.0 | null 100% | offen |
| `customfield_17335` | If you have any other thoughts please share them here: | Customfield | 0.0 | null 100% | offen |
| `customfield_17431` | Team | Customfield | 0.0 | null 100% | offen |
| `customfield_17333` | What's the main reason you're currently using Classic plans? | Customfield | 0.0 | null 100% | offen |
| `customfield_17334` | What, if any, Classic plan features are missing from new plans that are essential for your work? | Customfield | 0.0 | null 100% | offen |
| `customfield_17433` | Play | Customfield | 0.0 | null 100% | offen |
| `customfield_20030` | Product Space Key | Customfield | 0.0 | null 100% | offen |
| `customfield_20230` | Approvers | Customfield | 0.0 | null 100% | offen |
| `customfield_20031` | UTC Timezone Offset | Customfield | 0.0 | null 100% | offen |
| `customfield_20231` | R1 Due | Customfield | 0.0 | null 100% | offen |
| `customfield_20233` | Shirt Size | Customfield | 0.0 | null 100% | offen |
| `customfield_20234` | Prioritization | Customfield | 0.0 | null 100% | offen |
| `customfield_20236` | Total NB Contacts Collected | Customfield | 0.0 | null 100% | offen |
| `customfield_20930` | Have you used the new improved experience? | Customfield | 0.0 | null 100% | offen |
| `customfield_20831` | System/UI Changes | Customfield | 0.0 | null 100% | offen |
| `customfield_20730` | Partners | Customfield | 0.0 | null 100% | offen |
| `customfield_20530` | Team Central | Customfield | 0.0 | null 100% | offen |
| `customfield_20237` | Partners | Customfield | 0.0 | null 100% | offen |
| `customfield_20241` | Churned | Customfield | 0.0 | null 100% | offen |
| `customfield_20330` | Enterprise Customers | Customfield | 0.0 | null 100% | offen |
| `customfield_20430` | Target Release Date | Customfield | 0.0 | null 100% | offen |
| `customfield_20238` | Interested Team/s | Customfield | 0.0 | null 100% | offen |
| `lastViewed` | Last Viewed | Zeit (Download) | 0.0 | null 100% | - |
| `customfield_20931` | Do you intend to migrate to the new experience in the next 6 months? | Customfield | 0.0 | null 100% | offen |
| `customfield_20933` | What, if any, features are missing from the Improved experience? | Customfield | 0.0 | null 100% | offen |
| `customfield_20934` | Please share any other thoughts here: | Customfield | 0.0 | null 100% | offen |
| `customfield_21030` | Sales Blocker | Customfield | 0.0 | null 100% | offen |
| `customfield_21130` | Team | Customfield | 0.0 | null 100% | offen |
| `customfield_20932` | What's preventing you from migrating to the Improved interface? | Customfield | 0.0 | null 100% | offen |