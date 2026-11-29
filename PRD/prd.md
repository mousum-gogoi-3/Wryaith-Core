WRYAITH
AI-Powered Unified Cybersecurity Intelligence Platform
Product Requirements Document (PRD)
Version: 1.0
Date: 23 November 2026
Project type: AI-powered cybersecurity platform
Development strategy: Local development → Public hybrid demonstration → Full cloud production
Primary AI model: Qwen3 8B
Initial backend: Python + FastAPI
Initial frontend: React + TypeScript
Primary development OS: Windows 11
________________________________________
1. PROJECT OVERVIEW
1.1 Project vision
Wryaith is an AI-powered cybersecurity platform designed to detect, analyse, investigate and help respond to cybersecurity threats.
It will combine traditional security tools, machine learning, threat intelligence and a Large Language Model (LLM) into one unified security platform.
Wryaith should not simply report that something is suspicious. It should help explain:
•	What happened?
•	What was detected?
•	Why is it suspicious?
•	How serious is the threat?
•	What evidence supports the finding?
•	What other information should be investigated?
•	What action should the user take?
The platform will provide two main user-facing products and one developer integration product:
1.	Wryaith Web.
2.	Wryaith Desktop.
3.	Wryaith SDK/API.
All three products will use the same Wryaith security architecture and standardized interfaces.
1.2 Main objectives
1.	Develop a unified cybersecurity intelligence platform.
2.	Combine signature-based, rule-based, behavioural and ML-based detection.
3.	Use Qwen3 8B as the AI security investigator.
4.	Use MCP to provide the AI with controlled access to security tools.
5.	Provide a public web application that requires no installation.
6.	Provide a Windows desktop application for endpoint protection.
7.	Provide a developer SDK and API for integration into other software.
8.	Maintain one shared security intelligence architecture.
9.	Develop the platform locally first.
10.	Make the final production platform fully cloud-hosted for all central services.
1.3 Non-negotiable architecture decisions
•	The initial public Web Application must not require recruiters to install software.
•	The Phase 1 Security Intelligence Engine will run on the developer's laptop.
•	Public Web requests will reach the local engine through a secure cloud relay.
•	The Windows Desktop Application will be installed separately on user computers.
•	The Desktop background agent will run locally because it needs access to local system events.
•	All central intelligence and analysis services must eventually move to cloud infrastructure.
•	Qwen3 must be the primary AI investigator.
•	Qwen3 will use controlled tools through the AI Orchestrator and MCP.
•	Detection must not depend on the LLM being available.
•	Security tools must produce actual evidence; the AI must not invent scan results.
•	The architecture must be modular and cloud-migration-ready.
•	No unrestricted shell, PowerShell or filesystem access for the AI.
•	Destructive actions must require authorization and appropriate user confirmation.
________________________________________
2. PRODUCT ECOSYSTEM
Wryaith consists of three products sharing one security platform.
2.1 Wryaith Web
Purpose: A publicly accessible browser-based cybersecurity platform.
Recruiters, evaluators and users should be able to visit a public URL and interact with Wryaith without installing:
•	Python.
•	Node.js.
•	Ollama.
•	YARA.
•	ClamAV.
•	MCP packages.
•	The Wryaith Desktop Application.
•	Any other local software.
The browser communicates with the hosted web application and its backend APIs.
Main Web features
1.	Landing page.
2.	User registration and login.
3.	Security dashboard.
4.	File security analysis.
5.	URL security analysis.
6.	Threat investigation.
7.	AI security assistant.
8.	Scan history.
9.	Investigation reports.
10.	Threat intelligence information.
11.	Security analytics.
12.	User settings.
13.	API and SDK documentation.
14.	Demonstration mode.
Web application design
The interface should have a modern cybersecurity dashboard design.
Expected sections:
•	Overview.
•	File Analysis.
•	URL Analysis.
•	Investigations.
•	AI Investigator.
•	Threat Intelligence.
•	Reports.
•	Scan History.
•	Settings.
The interface should be responsive and work on desktop and mobile browsers.
2.2 Wryaith Desktop
Purpose: A locally installed Windows security application that monitors and protects the user's computer.
Unlike Wryaith Web, this application requires installation.
Desktop components
A. Desktop GUI
The graphical interface should display:
•	Security status.
•	Device health.
•	Threat alerts.
•	Recent detections.
•	Running security monitoring.
•	File scan results.
•	Network activity.
•	Process activity.
•	Investigation reports.
•	Quarantine management.
•	Protection settings.
B. Background Agent
The background agent runs independently of the GUI.
Responsibilities:
•	Collect authorized file events.
•	Monitor supported process activity.
•	Collect network connection metadata.
•	Detect relevant system changes.
•	Send events to Wryaith Cloud in production.
•	Receive security policies and updates.
•	Receive threat alerts.
•	Execute authorized local response actions.
•	Report action results.
C. Local Response System
The Desktop Agent must support controlled local actions such as:
•	Quarantine a suspicious file.
•	Restore an authorized quarantined file.
•	Terminate an authorized suspicious process.
•	Block a supported connection through an approved mechanism.
•	Notify the user.
Every action must have authorization, audit logging and a result confirmation.
The AI must not execute destructive actions independently.
2.3 Wryaith SDK/API
Purpose: Allow developers to integrate Wryaith security functionality into their applications.
The SDK will initially target Python.
Potential future SDKs:
•	Python.
•	JavaScript/TypeScript.
•	Java.
•	Go.
•	Other languages based on demand.
SDK features
•	File scanning.
•	URL analysis.
•	Hash reputation checks.
•	Security event submission.
•	Threat assessment.
•	Investigation requests.
•	Report retrieval.
•	API authentication.
•	Rate-limit handling.
•	Error handling.
•	Asynchronous requests.
The SDK will communicate with versioned Wryaith APIs.
It will not require developers to install the complete Wryaith security engine.
________________________________________
3. DEPLOYMENT STRATEGY
Wryaith has three deployment stages.
3.1 Stage A — Local development
All components are developed and tested on the developer's computer.
The local environment will contain:
•	React frontend.
•	FastAPI backend.
•	Security Intelligence Engine.
•	Qwen3 through Ollama for development testing.
•	MCP client and servers.
•	YARA.
•	ClamAV.
•	XGBoost.
•	LightGBM where justified.
•	PostgreSQL.
•	Redis.
•	Local development object storage.
•	Desktop application.
•	Background agent.
•	SDK.
The local environment must reproduce the intended production architecture through the same module boundaries and interfaces.
3.2 Stage B — Public hybrid demonstration
This is the first externally accessible deployment.
The Web Application and relay are hosted publicly.
The central Security Intelligence Engine still runs on the developer's laptop.
Recruiters can use the public website without installing anything.
Stage B architecture
Cloud-hosted components:
•	Public React Web Application.
•	Public Backend/API entry point.
•	Authentication.
•	Secure Relay Service.
•	API rate limiting.
•	Basic request management.
•	Demonstration data and documentation.
Developer laptop components:
•	Local Wryaith Security Engine.
•	Local analysis services.
•	Local Qwen3/Ollama.
•	Local AI Orchestrator.
•	Local MCP servers.
•	Local YARA.
•	Local ClamAV.
•	Local ML inference.
•	Development database and storage.
The local system must establish an authenticated outbound connection to the cloud relay.
The public relay must never directly expose the developer's FastAPI port to the internet.
Stage B request workflow
1.	Recruiter opens the public Wryaith URL.
2.	Recruiter authenticates.
3.	Recruiter submits an allowed security analysis request.
4.	Cloud API authenticates and validates the request.
5.	Cloud relay checks the connected local engine's availability.
6.	Relay forwards the permitted request over the authenticated outbound connection.
7.	Local engine performs the analysis.
8.	Local detectors return evidence.
9.	Local Qwen3 investigates the evidence when required.
10.	Results return through the relay.
11.	Cloud API returns the result to the browser.
12.	The Web Application displays the findings and report.
Availability behaviour
The Phase 1 public demonstration depends on the developer's laptop being powered on, connected to the internet and running the required Wryaith services.
If the local engine is offline:
•	The website must remain accessible.
•	Login and documentation must remain accessible.
•	Historical reports may remain available if stored in cloud storage.
•	The system must show that live analysis is unavailable.
•	It must not pretend that an analysis succeeded.
•	A demonstration mode may show clearly labelled sample results.
Stage B limitations
The local engine is a shared demonstration resource, not a production multi-tenant security service.
It must have:
•	User authentication.
•	Per-user quotas.
•	Request rate limits.
•	Maximum file size.
•	Concurrent-job limits.
•	Request timeouts.
•	Queue limits.
•	Audit logging.
•	File isolation.
•	Abuse prevention.
•	Privacy and data-retention controls.
Recruiters must never receive access to the developer's laptop, filesystem, terminal, internal network or unrestricted security tools.
3.3 Stage C — Full cloud production
After local development and the public demonstration are stable, migrate all central platform services to cloud infrastructure.
The final production architecture must host:
•	Web application.
•	Backend API.
•	Authentication.
•	PostgreSQL.
•	Redis.
•	Security Intelligence Engine.
•	Qwen3 AI Investigator.
•	AI Orchestrator.
•	MCP infrastructure.
•	YARA execution.
•	ClamAV execution.
•	XGBoost inference.
•	LightGBM inference.
•	Threat intelligence.
•	ML training and evaluation.
•	Model registry.
•	Rule distribution.
•	Report generation.
•	Object storage.
•	Monitoring and analytics.
•	SDK/API services.
No central production security processing may depend on the developer's laptop.
The Desktop GUI and Windows Background Agent remain installed on users' computers.
________________________________________
4. FINAL CLOUD ARCHITECTURE
4.1 Cloud-hosted infrastructure
Component	Final hosting
Wryaith Web	Cloud
Backend API	Cloud
PostgreSQL	Cloud
Redis	Cloud
Authentication	Cloud
Security Intelligence Engine	Cloud
Qwen3 8B	Cloud GPU
AI Orchestrator	Cloud
MCP Client	Cloud
MCP Servers	Cloud
YARA	Cloud
ClamAV	Cloud
XGBoost	Cloud
LightGBM	Cloud
ML training pipeline	Cloud
Model registry	Cloud
Threat Intelligence	Cloud
Rule distribution	Cloud
SDK/API services	Cloud
Report generation	Cloud
Object storage	Cloud
Monitoring and analytics	Cloud
4.2 User-side components
Component	Execution location
Wryaith Desktop GUI	User's Windows computer
Background Agent	User's Windows computer
Browser Extension	User's browser
Local monitoring	User's Windows computer
Local response actions	User's Windows computer
The Desktop Agent collects events and performs authorized local operations. The cloud performs central security analysis and intelligence processing.
4.3 Cloud infrastructure layers
Presentation layer
•	React.
•	TypeScript.
•	Responsive dashboard.
API layer
•	FastAPI.
•	REST APIs.
•	WebSocket or secure streaming where appropriate.
•	Authentication middleware.
•	Rate limiting.
Application layer
•	User management.
•	Device management.
•	Investigation management.
•	File analysis.
•	URL analysis.
•	Reporting.
•	SDK services.
Intelligence layer
•	Security Intelligence Engine.
•	Detection services.
•	ML inference.
•	Threat intelligence.
•	AI Investigator.
•	AI Orchestrator.
•	MCP infrastructure.
Data layer
•	PostgreSQL.
•	Redis.
•	Cloud object storage.
•	Model registry.
•	Security event storage.
Infrastructure layer
•	Cloud GPU compute.
•	Containers.
•	Secrets management.
•	Logging.
•	Monitoring.
•	Backups.
•	CI/CD.
________________________________________
5. SECURITY INTELLIGENCE ENGINE
5.1 Purpose
The Security Intelligence Engine is the central detection and analysis foundation of Wryaith.
It receives security events and analysis requests, executes appropriate detection methods, correlates evidence and produces structured security findings.
It must work independently of Qwen3.
If the AI Investigator becomes unavailable, basic detection must continue.
5.2 Core responsibilities
1.	Event ingestion.
2.	Input validation.
3.	Event normalization.
4.	Feature extraction.
5.	Detection orchestration.
6.	Rule-based detection.
7.	Signature-based detection.
8.	ML-based detection.
9.	Behavioural analysis.
10.	Threat intelligence enrichment.
11.	Evidence aggregation.
12.	Risk assessment.
13.	Investigation creation.
14.	Result generation.
15.	Audit logging.
5.3 Event normalization
Different sources will produce different data formats.
The engine must convert incoming information into a common event schema.
Example event:
•	Event ID.
•	Tenant ID.
•	User ID.
•	Device ID.
•	Event type.
•	Timestamp.
•	Source.
•	File hash.
•	File metadata.
•	Process metadata.
•	Network metadata.
•	Detection evidence.
•	Severity.
•	Analysis status.
The exact fields will depend on the event type.
5.4 Detection pipeline
Expected processing sequence:
1.	Receive request or event.
2.	Validate input.
3.	Normalize data.
4.	Extract features.
5.	Run applicable detection methods.
6.	Collect detector outputs.
7.	Enrich with threat intelligence.
8.	Correlate findings.
9.	Calculate risk.
10.	Store evidence.
11.	Create investigation when required.
12.	Return structured results.
The engine should support asynchronous jobs for long-running operations.
5.5 Detection result classification
Every finding must distinguish between:
•	Confirmed malicious.
•	Suspicious.
•	Potentially unwanted.
•	Benign.
•	Unknown.
•	Inconclusive.
A model prediction alone must not automatically be presented as confirmed malware.
The system must retain detector names, evidence, confidence, timestamps and relevant limitations.
________________________________________
6. DETECTION TECHNOLOGIES
6.1 YARA
Purpose: Identify suspicious or malicious files using configurable pattern-matching rules.
Responsibilities:
•	Scan authorized files.
•	Execute approved YARA rules.
•	Return matching rule identifiers.
•	Return rule descriptions and metadata.
•	Record scan results.
•	Support versioned rule updates.
YARA is a detection engine, not an AI model.
6.2 ClamAV
Purpose: Signature-based malware detection.
Responsibilities:
•	Scan uploaded files.
•	Identify known malware signatures.
•	Return detection names.
•	Return scan status.
•	Record evidence.
•	Support signature database updates.
6.3 XGBoost
Purpose: Machine-learning-based threat classification.
Potential features include:
•	File metadata.
•	File size.
•	File type.
•	PE metadata where applicable.
•	Extracted static features.
•	Network flow features.
•	Behavioural features.
The actual feature schema must be documented and consistent between training and inference.
XGBoost must return:
•	Predicted class.
•	Probability or calibrated confidence where supported.
•	Model version.
•	Feature schema version.
•	Inference timestamp.
6.4 LightGBM
Purpose: Additional ML detection where it provides measurable benefits.
It must not be included merely to increase the number of technologies in the project.
Use it only when evaluation shows that it improves detection quality, speed or resource efficiency for a suitable task.
6.5 Additional models
Potential future methods:
•	Isolation Forest.
•	Autoencoders.
•	Other anomaly detection models.
•	Behavioural classifiers.
•	Network intrusion detection models.
Each model must have a documented purpose, dataset, evaluation procedure and deployment interface.
6.6 Suricata
Potential network security integration.
Purpose:
•	Network intrusion detection.
•	Rule-based traffic analysis.
•	Alert collection.
•	Network event enrichment.
Its use must be limited to authorized network monitoring environments.
________________________________________
7. MACHINE LEARNING SYSTEM
7.1 ML architecture
The ML system will contain:
1.	Dataset management.
2.	Data validation.
3.	Preprocessing.
4.	Feature extraction.
5.	Model training.
6.	Model evaluation.
7.	Model versioning.
8.	Model registry.
9.	Inference service.
10.	Model monitoring.
11.	Retraining workflow.
7.2 Candidate datasets
Potential datasets include:
•	CIC-IDS2017.
•	CSE-CIC-IDS2018.
•	UNSW-NB15.
•	EMBER.
•	BODMAS.
Before using a dataset, review its licence, intended use, feature availability, quality and suitability.
Do not combine incompatible datasets without carefully documenting their schemas and labels.
7.3 Model evaluation
Evaluate using appropriate metrics:
•	Precision.
•	Recall.
•	F1-score.
•	ROC-AUC where appropriate.
•	False-positive rate.
•	False-negative rate.
•	Inference latency.
•	Resource consumption.
For cybersecurity, false negatives and false positives must be considered separately.
Avoid training and testing on overlapping or leaked samples.
7.4 Model registry
Each model must have:
•	Model name.
•	Model version.
•	Training dataset.
•	Feature schema version.
•	Training date.
•	Evaluation metrics.
•	Model artifact.
•	Approval status.
•	Deployment status.
7.5 Model deployment
In the final architecture, inference services run in the cloud.
Model training and evaluation pipelines also run in the cloud.
During development, training may be performed locally where hardware permits, but deployment interfaces must remain compatible with cloud-hosted inference.
________________________________________
8. QWEN3 AI INVESTIGATOR
8.1 Purpose
Qwen3 8B is the primary AI investigator of Wryaith.
Its responsibility is to investigate security findings, understand evidence, request additional approved analysis and explain results.
It is not a replacement for YARA, ClamAV or ML detection.
8.2 Responsibilities
•	Interpret detection results.
•	Summarize evidence.
•	Explain suspicious behaviour.
•	Identify missing evidence.
•	Request additional analysis tools.
•	Correlate related findings.
•	Generate investigation reports.
•	Explain risk.
•	Recommend remediation.
•	Answer security questions using available evidence.
8.3 Investigation example
A file is uploaded.
1.	Security Engine receives the file.
2.	YARA scans the file.
3.	ClamAV scans the file.
4.	ML models analyse extracted features.
5.	Engine aggregates the findings.
6.	AI Investigator receives structured evidence.
7.	Qwen3 evaluates the findings.
8.	Qwen3 may request more information through approved tools.
9.	AI Orchestrator validates those requests.
10.	The investigation is completed.
11.	A structured report is generated.
8.4 AI output requirements
The AI must produce structured output containing:
•	Investigation ID.
•	Summary.
•	Threat classification.
•	Severity.
•	Evidence.
•	Reasoning summary.
•	Detector results.
•	Confidence and uncertainty.
•	Missing evidence.
•	Recommended actions.
•	Investigation status.
The AI must clearly distinguish:
•	Verified facts.
•	Detector findings.
•	Model predictions.
•	Hypotheses.
•	Recommendations.
It must never fabricate tool results or claim that a scan or response action occurred without confirmation.
8.5 AI inference architecture
Development: Qwen3 8B through Ollama.
Final production: Qwen3 8B hosted on cloud GPU infrastructure.
Use a common inference interface so that changing the inference provider does not require rewriting the investigation logic.
8.6 Future fine-tuning
Fine-tuning will be performed after a reliable investigation workflow exists.
Potential approach:
•	LoRA.
•	QLoRA.
•	Curated security investigation examples.
•	Structured tool-use examples.
•	Verified security reports.
•	Evaluation datasets.
Fine-tuning must not replace safety checks, evidence validation or tool authorization.
________________________________________
9. AI ORCHESTRATOR AND MCP
9.1 AI Orchestrator
The Python-based AI Orchestrator manages communication between Qwen3 and Wryaith security services.
Responsibilities:
•	Prepare investigation context.
•	Send structured prompts to Qwen3.
•	Interpret tool requests.
•	Validate tool arguments.
•	Check authorization.
•	Enforce tool policies.
•	Invoke approved MCP tools.
•	Return results to Qwen3.
•	Manage investigation state.
•	Record audit events.
•	Prevent uncontrolled tool loops.
The Orchestrator is the control layer between the AI and security tools.
9.2 MCP purpose
Model Context Protocol provides a standardized mechanism for exposing approved tools and context to the AI.
MCP does not perform threat detection itself.
The actual detection logic remains inside Wryaith services.
9.3 MCP architecture
Qwen3 → AI Orchestrator → MCP Client → MCP Server → Wryaith Service → Detector or Data Source.
The result follows the reverse path.
9.4 Initial MCP server structure
Start with a small number of logically grouped MCP servers.
File Security MCP Server
Potential tools:
•	get_file_metadata
•	get_file_hash
•	get_yara_results
•	get_clamav_results
•	get_ml_file_prediction
•	get_file_reputation
•	get_related_file_events
Network Security MCP Server
Potential tools:
•	get_network_connections
•	get_network_event
•	analyse_url
•	get_domain_reputation
•	get_ip_reputation
•	get_related_network_events
Process Security MCP Server
Potential tools:
•	get_process_details
•	get_process_tree
•	get_process_events
•	get_related_file_activity
Threat Intelligence MCP Server
Potential tools:
•	lookup_hash
•	lookup_ip
•	lookup_domain
•	search_threat_indicators
•	retrieve_intelligence_context
Investigation MCP Server
Potential tools:
•	get_investigation
•	get_related_events
•	get_detector_results
•	update_investigation_notes
•	create_report
These are proposed capabilities. Implement only tools backed by actual Wryaith services.
9.5 MCP security
•	Read-only tools by default.
•	Strict argument validation.
•	Least-privilege access.
•	Tool allowlists.
•	Tenant authorization.
•	Execution timeouts.
•	Audit logging.
•	No unrestricted shell execution.
•	No arbitrary filesystem browsing.
•	No arbitrary code execution.
•	Explicit approval for destructive actions.
MCP servers must not directly modify unrelated modules' database tables.
________________________________________
10. FILE SECURITY MODULE
10.1 Purpose
Analyse files and identify malicious or suspicious content.
10.2 Workflow
1.	User submits a file.
2.	API validates the upload.
3.	File is assigned an analysis ID.
4.	Metadata and hashes are extracted.
5.	Applicable scanning engines are invoked.
6.	ML analysis is performed where supported.
7.	Findings are correlated.
8.	AI investigation is initiated when appropriate.
9.	Report is generated.
10.	Results are returned to the user.
10.3 Supported file formats
Initial support should prioritize common file types and safely handle unsupported formats.
Potential categories:
•	Windows executable files.
•	DLL files.
•	PDF documents.
•	Office documents.
•	Archives.
•	Scripts.
•	Text files.
•	Other supported file types.
File format support must be validated rather than assumed.
10.4 File security requirements
•	Upload size limits.
•	File type validation.
•	Hash calculation.
•	Safe temporary storage.
•	Isolated scanning.
•	Malware containment.
•	Archive extraction limits.
•	Protection against decompression bombs.
•	Timeout limits.
•	Cleanup policies.
•	Audit logging.
Never execute uploaded files to analyse them.
________________________________________
11. URL AND DOMAIN SECURITY MODULE
11.1 Purpose
Evaluate URLs and domains for phishing, malware distribution and other threats.
11.2 Analysis
•	URL syntax validation.
•	Domain extraction.
•	Domain reputation.
•	IP reputation.
•	DNS information where permitted.
•	Threat intelligence lookup.
•	Suspicious URL patterns.
•	Redirect analysis in an isolated environment.
•	Related threat indicators.
11.3 Security requirements
URL analysis must defend against:
•	SSRF.
•	Private IP access.
•	Localhost access.
•	Cloud metadata endpoint access.
•	Redirect abuse.
•	DNS rebinding.
•	Excessive redirects.
•	Malicious downloads.
•	Resource exhaustion.
Any active URL fetching must use a hardened, isolated network environment.
________________________________________
12. WEB APPLICATION REQUIREMENTS
12.1 Landing page
Must communicate:
•	What Wryaith is.
•	What security problems it addresses.
•	Its major capabilities.
•	How its products work.
•	A demonstration or dashboard preview.
•	Documentation links.
•	Login and registration.
12.2 Authentication
•	Registration.
•	Login.
•	Logout.
•	Password reset.
•	Session management.
•	Secure password hashing.
•	Role-based access.
•	Account settings.
12.3 Dashboard
Display:
•	Total scans.
•	Threats detected.
•	Suspicious files.
•	Safe files.
•	Open investigations.
•	Recent activity.
•	Threat severity distribution.
•	Detection statistics.
•	Service availability.
All statistics must be based on actual records or clearly labelled sample data.
12.4 File Analysis page
Provide:
•	File upload.
•	Upload validation.
•	Analysis progress.
•	Detection results.
•	Hash information.
•	YARA findings.
•	ClamAV findings.
•	ML predictions.
•	AI investigation summary.
•	Evidence.
•	Recommendations.
•	Report export.
12.5 URL Analysis page
Provide:
•	URL submission.
•	Analysis progress.
•	Domain information.
•	Reputation information.
•	Threat indicators.
•	Classification.
•	AI explanation.
•	Recommendations.
12.6 AI Investigator page
Provide a conversational security investigation interface.
Users should be able to:
•	Ask questions about a scan.
•	Request explanations.
•	Ask why something is suspicious.
•	Ask for supporting evidence.
•	Request a summary.
•	Ask for remediation recommendations.
The assistant must use the user's authorized investigation context and must not invent results.
12.7 Reports
Reports should contain:
•	Report ID.
•	Analysis ID.
•	Date.
•	User/device context where authorized.
•	Threat classification.
•	Severity.
•	Evidence.
•	Detector outputs.
•	AI investigation summary.
•	Recommendations.
•	Limitations.
PDF and JSON export may be introduced in stages.
12.8 Demonstration mode
Wryaith Web must offer a clearly labelled demonstration experience.
It should include:
•	Sample files or precomputed analysis records.
•	Sample investigation reports.
•	Sample dashboard statistics.
•	Guided demonstration workflow.
Sample results must never be represented as live scans.
The live analysis interface must accurately report whether the Phase 1 local engine is connected.
________________________________________
13. DESKTOP APPLICATION REQUIREMENTS
13.1 Desktop dashboard
Show:
•	Device security status.
•	Cloud connectivity.
•	Agent status.
•	Recent alerts.
•	Scan history.
•	Active investigations.
•	Protection status.
13.2 File monitoring
Collect supported file events and relevant metadata.
Do not indiscriminately upload every file from a user's computer.
Cloud analysis must be triggered according to explicit policies, user settings and authorization.
13.3 Process monitoring
Collect supported process metadata and related security events.
Potential information:
•	Process name.
•	Process ID.
•	Parent process.
•	Executable path.
•	Hash.
•	Start time.
•	Relevant relationships.
13.4 Network monitoring
Collect supported network metadata:
•	Remote IP.
•	Remote port.
•	Local port.
•	Protocol.
•	Process association.
•	Connection timestamps.
Monitoring must be transparent and authorized.
13.5 Browser protection
Potential future browser extension capabilities:
•	URL reputation checks.
•	Suspicious domain warnings.
•	Phishing alerts.
•	Unsafe download warnings.
•	Cloud-based URL analysis.
The browser extension is separate from Wryaith Desktop and must communicate with approved cloud APIs.
13.6 Cloud connectivity
The Desktop Agent must:
•	Authenticate its device.
•	Maintain secure communication with Wryaith Cloud.
•	Send permitted events.
•	Receive policies.
•	Receive alerts.
•	Receive approved rule and model updates.
•	Report local response results.
•	Handle connection loss safely.
During a cloud outage, it may collect events into a bounded encrypted local queue. It must not falsely report cloud analysis as completed.
________________________________________
14. SDK AND DEVELOPER API
14.1 Initial SDK
Python SDK first.
Example conceptual usage:
from wryaith import WryaithClient

client = WryaithClient(api_key="YOUR_API_KEY")

result = client.files.scan("sample.exe")

print(result.status)
print(result.threat_level)
The actual interface and return schema must be finalized during SDK implementation.
14.2 API categories
•	Authentication.
•	File analysis.
•	URL analysis.
•	Hash reputation.
•	Investigation.
•	Reports.
•	Device management.
•	Security events.
•	Threat intelligence.
14.3 API requirements
•	Versioned endpoints.
•	API key management.
•	Tenant isolation.
•	Rate limiting.
•	Request validation.
•	Structured errors.
•	Documentation.
•	Usage quotas.
•	Audit logs.
________________________________________
15. DATABASE AND STORAGE ARCHITECTURE
15.1 PostgreSQL
PostgreSQL is the final production relational database.
Potential entities:
•	Users.
•	Organizations.
•	Roles.
•	API keys.
•	Devices.
•	Security events.
•	File analyses.
•	URL analyses.
•	Detector results.
•	Investigations.
•	Reports.
•	Threat indicators.
•	Model versions.
•	Rule versions.
•	Audit events.
Use database migrations and a repository abstraction.
15.2 Redis
Redis may support:
•	Caching.
•	Rate limiting.
•	Short-lived job state.
•	Session-related data where appropriate.
•	Job coordination.
•	Temporary coordination between services.
Do not use Redis as the permanent source of truth for investigation records.
15.3 Object storage
Use an abstraction for file and artifact storage.
Development may use local storage or MinIO.
Production must use cloud object storage.
Potential contents:
•	Uploaded samples.
•	Quarantine artifacts.
•	Reports.
•	Evidence files.
•	Model artifacts.
•	Approved training data.
Sensitive samples must have explicit retention and deletion policies.
15.4 Data separation
Separate:
•	User and organization data.
•	Security metadata.
•	Investigation records.
•	Uploaded files.
•	Model artifacts.
•	Audit logs.
Enforce tenant isolation at the application and database access layers.
________________________________________
16. CLOUD MIGRATION AND INFRASTRUCTURE ABSTRACTIONS
Cloud migration must not require rewriting the application.
Use interfaces for:
•	Database access.
•	Cache access.
•	Object storage.
•	AI inference.
•	Authentication.
•	Job execution.
•	Messaging.
•	Configuration.
•	Secrets management.
Development and production implementations may differ, but business logic and contracts must remain consistent.
16.1 Containerization
Use Docker for repeatable environments.
Docker Compose should support local development services such as:
•	Backend.
•	PostgreSQL.
•	Redis.
•	Object storage.
•	Required security services.
Do not introduce Kubernetes or unnecessary microservices during the first development phases.
16.2 AI abstraction
Define a common interface for AI inference.
Development implementation: Ollama.
Production implementation: Cloud GPU-hosted Qwen3 service.
The AI investigation logic must not depend directly on Ollama-specific APIs.
16.3 Cloud migration validation
Before production migration:
•	Verify database migrations.
•	Test object storage integration.
•	Test authentication.
•	Test AI inference interface.
•	Test model deployment.
•	Test MCP connections.
•	Test job processing.
•	Test event ingestion.
•	Test monitoring.
•	Test backup and recovery.
•	Test cloud-to-desktop communication.
________________________________________
17. SECURITY, PRIVACY AND RELIABILITY
17.1 Authentication and authorization
•	Secure password hashing.
•	Access tokens.
•	Refresh-token rotation where applicable.
•	Device authentication.
•	Role-based access control.
•	Organization and tenant isolation.
•	API key management.
•	Session revocation.
17.2 Data protection
•	HTTPS/TLS.
•	Encryption at rest.
•	Secure secrets management.
•	Data minimization.
•	Retention controls.
•	Deletion support.
•	Audit logging.
17.3 File isolation
Uploaded samples must be treated as untrusted.
Scanning environments must use:
•	Isolation.
•	Resource limits.
•	Timeouts.
•	Restricted filesystem access.
•	Restricted network access.
•	Safe cleanup.
17.4 AI security
•	Treat uploaded files and tool results as untrusted data.
•	Defend against prompt injection.
•	Validate tool arguments.
•	Enforce authorization outside the model.
•	Prevent unrestricted tool use.
•	Log tool invocations.
•	Require approval for destructive operations.
17.5 Reliability
•	Health checks.
•	Structured logging.
•	Error tracking.
•	Retry policies.
•	Idempotent event processing.
•	Job timeouts.
•	Backup and recovery.
•	Monitoring.
•	Service availability reporting.
________________________________________
18. RECOMMENDED TECHNOLOGY STACK
Area	Technology
Web frontend	React + TypeScript
UI	Modern component-based responsive UI
Backend	Python + FastAPI
Database	PostgreSQL
Cache	Redis
AI model	Qwen3 8B
Development AI runtime	Ollama
AI orchestration	Python
Tool integration	MCP
File detection	YARA
Antivirus	ClamAV
ML	XGBoost, LightGBM where justified
Network detection	Suricata where appropriate
Desktop	Python-based Windows application initially
SDK	Python
Containers	Docker
Local orchestration	Docker Compose
Object storage	Local/MinIO in development, cloud object storage in production
Testing	Pytest and frontend testing tools
API documentation	OpenAPI/Swagger
Specific libraries and frameworks should be selected after verifying compatibility and maintenance status.
________________________________________
19. MONOREPO PROJECT STRUCTURE
Use a monorepo with clearly separated applications and shared contracts.
Proposed structure:
wryaith/
│
├── apps/
│   ├── web/
│   ├── desktop/
│   └── browser-extension/
│
├── backend/
│   ├── api/
│   ├── application/
│   ├── core/
│   ├── modules/
│   │   ├── authentication/
│   │   ├── users/
│   │   ├── devices/
│   │   ├── file_security/
│   │   ├── url_security/
│   │   ├── network_security/
│   │   ├── process_security/
│   │   ├── detection/
│   │   ├── machine_learning/
│   │   ├── threat_intelligence/
│   │   ├── investigation/
│   │   ├── ai_investigator/
│   │   ├── ai_orchestrator/
│   │   ├── mcp/
│   │   ├── reporting/
│   │   └── notifications/
│   │
│   ├── infrastructure/
│   │   ├── database/
│   │   ├── cache/
│   │   ├── storage/
│   │   ├── ai/
│   │   ├── messaging/
│   │   └── security_tools/
│   │
│   └── tests/
│
├── endpoint/
│   ├── agent/
│   ├── collectors/
│   ├── response/
│   └── communication/
│
├── sdk/
│   └── python/
│
├── ml/
│   ├── datasets/
│   ├── preprocessing/
│   ├── features/
│   ├── training/
│   ├── evaluation/
│   └── registry/
│
├── mcp_servers/
│
├── relay/
│
├── shared/
│   ├── schemas/
│   ├── contracts/
│   └── events/
│
├── infrastructure/
│   ├── docker/
│   ├── compose/
│   └── deployment/
│
├── docs/
│
├── scripts/
│
├── tests/
│
├── .env.example
├── .gitignore
├── docker-compose.yml
└── README.md
This is a proposed structure, not an instruction to create every directory immediately.
Only introduce a module when its phase begins.
________________________________________
20. DEVELOPMENT ROADMAP
Development must happen in controlled phases.
Do not ask an AI coding agent to build the entire platform in one task.
Each phase must be implemented, tested and reviewed before moving forward.
Phase 1 — Project Foundation and Public Web Demonstration
Objectives:
•	Establish repository structure.
•	Establish development environment.
•	Build backend foundation.
•	Build public Web Application.
•	Create the secure cloud relay.
•	Connect public Web to local security services.
•	Establish standardized contracts.
Deliverables:
1.	Project foundation.
2.	Backend API.
3.	React frontend.
4.	Public landing page.
5.	Registration and login foundation.
6.	Dashboard interface.
7.	Relay service.
8.	Local engine connector.
9.	Health monitoring.
10.	Demonstration mode.
11.	Basic scan history and report interface.
12.	Automated tests.
13.	Deployment documentation.
The web application must be publicly accessible without requiring recruiter installations.
At this phase, the real security engine may still run on the developer's laptop.
Acceptance criteria:
•	Recruiter can open the public URL.
•	Recruiter does not need to install any packages.
•	User can log in.
•	Dashboard loads.
•	Website can identify local engine connectivity.
•	Authorized analysis requests can travel through the relay.
•	Results return to the browser.
•	Website handles the local engine being offline.
•	Demonstration data is clearly labelled.
•	Laptop services are not directly exposed to the internet.
Phase 2 — Security Intelligence Engine
Objectives:
•	Implement event schema.
•	Implement normalization.
•	Implement feature extraction.
•	Implement detection orchestration.
•	Implement evidence aggregation.
•	Implement severity and risk calculation.
•	Implement investigation creation.
Acceptance criteria:
•	Valid events are accepted.
•	Invalid events are rejected.
•	Events are normalized consistently.
•	Detector outputs can be aggregated.
•	Results contain evidence and provenance.
•	Detection operates independently of Qwen3.
Phase 3 — File and URL Security
Objectives:
•	File upload.
•	Hash calculation.
•	Metadata extraction.
•	YARA integration.
•	ClamAV integration.
•	Initial ML integration.
•	URL analysis.
•	Report generation.
Acceptance criteria:
•	Supported files can be safely scanned.
•	Detector outputs are recorded.
•	Unsupported files are handled safely.
•	Uploaded files are isolated.
•	Reports are based on actual findings.
Phase 4 — Machine Learning System
Objectives:
•	Dataset management.
•	Preprocessing.
•	Feature extraction.
•	XGBoost training.
•	Evaluation.
•	Model registry.
•	Inference integration.
•	LightGBM evaluation if justified.
Acceptance criteria:
•	Training pipeline is reproducible.
•	Feature schemas are versioned.
•	Evaluation metrics are recorded.
•	Inference returns structured results.
•	Model versions can be identified.
Phase 5 — Qwen3 AI Investigator
Objectives:
•	Integrate Qwen3 8B.
•	Implement investigation prompts.
•	Define structured outputs.
•	Implement evidence-based explanations.
•	Implement tool-request format.
•	Implement investigation state management.
Acceptance criteria:
•	Qwen3 receives actual detector evidence.
•	Qwen3 produces structured investigations.
•	It distinguishes findings from hypotheses.
•	It does not fabricate tool results.
•	It works without unrestricted system access.
Phase 6 — AI Orchestrator and MCP
Objectives:
•	Build Python AI Orchestrator.
•	Implement MCP client.
•	Build initial File Security MCP Server.
•	Connect actual Wryaith services.
•	Implement tool validation.
•	Implement authorization.
•	Implement audit logging.
Acceptance criteria:
•	Qwen3 can request approved tools.
•	Orchestrator validates every request.
•	MCP calls reach real Wryaith services.
•	Tool results return to Qwen3.
•	Unauthorized operations are rejected.
Phase 7 — Web Application Completion
Objectives:
•	Complete dashboard.
•	File Analysis.
•	URL Analysis.
•	AI Investigator interface.
•	Reports.
•	Scan history.
•	User settings.
•	API documentation.
Acceptance criteria:
•	All displayed live results originate from backend services.
•	Sample results are clearly labelled.
•	Authentication and tenant boundaries work.
•	UI handles failures and long-running jobs.
Phase 8 — Desktop Application
Objectives:
•	Windows GUI.
•	Background Agent.
•	File monitoring.
•	Process monitoring.
•	Network event collection.
•	Secure cloud communication.
•	Notifications.
•	Local response management.
Acceptance criteria:
•	Desktop application installs and runs on Windows.
•	Background agent operates independently of GUI.
•	Only authorized events are collected.
•	Events reach the backend securely.
•	Alerts are displayed.
•	Response actions require authorization.
•	Local connectivity failures are handled safely.
Phase 9 — SDK and Developer Platform
Objectives:
•	Python SDK.
•	API key management.
•	Developer documentation.
•	Integration examples.
•	API versioning.
•	Usage limits.
Acceptance criteria:
•	Developers can authenticate.
•	Developers can submit supported requests.
•	SDK returns structured results.
•	Errors are documented.
•	Tenant isolation is enforced.
Phase 10 — Qwen3 Fine-Tuning
Objectives:
•	Collect verified investigation examples.
•	Curate tool-use examples.
•	Build evaluation datasets.
•	Fine-tune using LoRA or QLoRA.
•	Evaluate the fine-tuned model.
•	Compare against the baseline.
Acceptance criteria:
•	Model improvements are measurable.
•	Regression tests pass.
•	Tool-use reliability is evaluated.
•	The model does not bypass authorization.
Phase 11 — Cloud Migration and Production
Objectives:
•	Move central backend services to cloud.
•	Deploy PostgreSQL.
•	Deploy Redis.
•	Deploy object storage.
•	Deploy Qwen3 on GPU infrastructure.
•	Deploy Security Intelligence Engine.
•	Deploy detection services.
•	Deploy MCP.
•	Deploy ML inference and training infrastructure.
•	Migrate authentication.
•	Migrate reports and analytics.
•	Implement CI/CD.
•	Implement production monitoring.
•	Implement backup and recovery.
•	Connect Desktop Agents to production APIs.
Acceptance criteria:
•	All central production services are cloud-hosted.
•	No central production analysis depends on the developer's laptop.
•	Desktop Agent communicates securely with cloud.
•	Web and SDK use production APIs.
•	AI and detection services work in cloud.
•	Tenant isolation is verified.
•	Security and load testing pass.
•	Backup and recovery are tested.
________________________________________
21. TESTING REQUIREMENTS
Every module must have tests.
Required test categories:
•	Unit tests.
•	Integration tests.
•	API tests.
•	Security tests.
•	Authentication tests.
•	Authorization tests.
•	File upload tests.
•	Detection tests.
•	ML evaluation tests.
•	AI output validation tests.
•	MCP tool authorization tests.
•	Relay connection tests.
•	Desktop agent tests.
•	Cloud migration tests.
•	End-to-end tests.
Testing must include:
•	Invalid inputs.
•	Malformed files.
•	Oversized files.
•	Timeouts.
•	Network interruption.
•	Duplicate events.
•	Unauthorized requests.
•	Malicious tool arguments.
•	AI unavailability.
•	Detector unavailability.
•	Cloud relay disconnection.
________________________________________
22. PERFORMANCE AND SCALABILITY
The architecture must support future scaling without requiring a complete redesign.
Consider:
•	Asynchronous job processing.
•	Worker pools.
•	Request queues.
•	Caching.
•	Database indexing.
•	Object storage.
•	GPU inference capacity.
•	Per-tenant quotas.
•	Rate limiting.
•	Horizontal scaling of stateless services.
Do not introduce unnecessary distributed infrastructure before there is a measurable need.
Start with a modular monolith for the central backend.
Separate services only when scale, isolation, deployment or operational requirements justify it.
________________________________________
23. DESIGN AND USER EXPERIENCE PRINCIPLES
Wryaith must feel like a serious cybersecurity platform.
Design requirements:
•	Professional security dashboard.
•	Consistent navigation.
•	Clear threat severity indicators.
•	Evidence-first reports.
•	Real-time status indicators.
•	Responsive layouts.
•	Readable investigation timelines.
•	Clear loading and error states.
•	No fake statistics presented as real.
•	No fake detection results.
•	Clear distinction between live and demonstration data.
The Web and Desktop products may have different interfaces, but they should share the same visual identity.
________________________________________
24. FUTURE EXPANSION
Potential future capabilities:
•	Advanced endpoint detection and response.
•	Security information and event management.
•	Threat hunting.
•	Behavioural analysis.
•	Cloud workload protection.
•	API security.
•	Container security.
•	Network intrusion detection.
•	Browser protection.
•	Advanced threat intelligence.
•	Organization and team management.
•	Enterprise policy management.
•	Advanced security automation.
•	Multi-tenant managed security services.
These features must not delay the core platform.
________________________________________
25. OPEN CODE DEVELOPMENT RULES
OpenCode is the development assistant, not part of Wryaith's runtime architecture.
The coding agent must follow these rules:
1.	Read this PRD before implementing a phase.
2.	Inspect the existing repository before modifying it.
3.	Do not assume files or folders exist.
4.	Do not generate the entire platform in one task.
5.	Work on the current phase only.
6.	Explain the implementation plan before large changes.
7.	Preserve working features.
8.	Do not redesign existing interfaces unless requested.
9.	Do not introduce unnecessary dependencies.
10.	Prefer maintained, free and open-source tools where practical.
11.	Avoid paid cloud APIs during early development.
12.	Keep modules separate and testable.
13.	Use shared schemas and contracts.
14.	Write tests for new functionality.
15.	Run tests after modifications.
16.	Report actual test results.
17.	Never claim an untested feature works.
18.	Never hardcode secrets.
19.	Update documentation.
20.	Stop and request approval before making major architectural changes.
The agent must use small, reviewable implementation tasks.
________________________________________
26. FINAL PROJECT DEFINITION
Wryaith is a unified AI-powered cybersecurity platform consisting of:
Wryaith Web: A publicly accessible browser-based cybersecurity application that requires no installation.
Wryaith Desktop: A locally installed Windows security application with a background monitoring agent.
Wryaith SDK/API: A developer integration platform.
All three products share Wryaith's security architecture and standardized service contracts.
Phase 1 deployment
•	Public Web Application: Cloud.
•	Public relay and API entry point: Cloud.
•	Security Intelligence Engine: Developer laptop.
•	Qwen3: Developer laptop.
•	Detection services: Developer laptop.
•	Desktop Application: User's computer.
Recruiters can use the public website without installing anything. Live analysis is available while the local engine is connected. Demonstration data is available independently.
Final production deployment
•	Web Application: Cloud.
•	Backend: Cloud.
•	Security Intelligence Engine: Cloud.
•	Qwen3: Cloud GPU.
•	MCP: Cloud.
•	Detection engines: Cloud.
•	ML training and inference: Cloud.
•	PostgreSQL: Cloud.
•	Redis: Cloud.
•	Threat Intelligence: Cloud.
•	Object Storage: Cloud.
•	SDK/API services: Cloud.
•	Desktop Application and Background Agent: User's computer.
The user's computer is an endpoint, not the central production intelligence infrastructure.
Final architectural principle: Build Wryaith locally, demonstrate it publicly through a secure hybrid architecture, and deploy the complete central intelligence platform to the cloud for production.

