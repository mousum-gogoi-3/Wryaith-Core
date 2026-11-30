Wryaith: Complete protection checklist
I've divided it into 12 categories so you can understand exactly what needs protection, why it matters, and how we'll protect it.
1. API keys, passwords and credentials
Critical — Never expose
These are the keys to your systems.
What to protect	Why
.env	May contain multiple secrets
Database passwords	Could allow database access
API keys	Could allow unauthorized API usage
JWT signing secrets	Could allow forged authentication tokens
Encryption keys	Could expose encrypted information
Cloud credentials	Could allow control of cloud infrastructure
FreeLLMAPI credentials	Could allow unauthorized use of your AI gateway
SMTP credentials	Could allow misuse of email services
Third-party service tokens	Could allow access to connected services

Protection:
- Keep secrets outside source code.
- Keep .env out of Git and Docker images.
- Use separate development and production credentials.
- Restrict permissions.
- Rotate credentials if exposed.
2. Source code and intellectual property
High priority — Protect proprietary work
This is the technology you are building.
What to protect	Why
Detection algorithms	Someone could reproduce your detection system
Proprietary YARA rules	Could reveal your detection capabilities
Threat intelligence logic	Could reveal internal security methods
Investigation workflows	Could reproduce your internal processes
AI prompts and workflows	Could copy proprietary AI behavior
Internal architecture	Could expose implementation details
Private development scripts	Could reveal internal tooling
Proprietary documentation	Could reveal sensitive implementation decisions

Protection:
- Keep your complete development repository private.
- Publish only selected code in your public portfolio repository.
- Review Git history before publishing.
- Restrict access to collaborators.
- Keep backups.
Important: Your architecture and API contracts can often be published safely after reviewing them. You don't have to hide every technical detail to protect your intellectual property.
3. AI models and training datasets
High priority
Wryaith will use Qwen3 and eventually your cybersecurity fine-tuning work.

Protect:
- Fine-tuned Qwen3 model weights.
- LoRA and QLoRA adapters.
- Proprietary training datasets.
- Curated malware intelligence datasets.
- Private evaluation datasets.
- Training labels and annotations.
- Internal model configurations.
- Model evaluation reports containing sensitive findings.
- Proprietary inference prompts.
Why?

Someone obtaining your proprietary fine-tuned model could potentially reuse your trained capabilities without doing the same training work.

Protection:
- Store proprietary model files in restricted locations.
- Keep private datasets out of public repositories.
- Check dataset licensing before redistribution.
- Restrict model downloads.
- Keep model backups protected.
The original publicly available Qwen3 model is different from your own proprietary fine-tuned model. You must also respect the original model's license.
4. Database and customer information
Critical — Customer protection
Protect both the database structure where appropriate and, especially, the actual information stored inside it.
Information	Protection needed
Customer accounts	Authentication and access control
Email addresses	Privacy and access restrictions
API keys	Secure storage and hashing
Device identities	Protected device credentials
Scan results	Tenant isolation
Malware samples	Restricted access and safe handling
Investigation reports	Authorization
Security findings	Confidentiality
Audit events	Integrity and controlled access
Database backups	Encryption and restricted access

For Wryaith, we have already approved PostgreSQL Row-Level Security (RLS) and tenant isolation.

This means one customer must not be able to access another customer's records.

We still need to implement and test those protections.
5. Docker images and containers
High priority
Protect:
- Wryaith API images.
- Detection engine images.
- Worker images.
- Proprietary model images or layers.
- Container registry credentials.
- Docker build configurations.
- Docker secrets.
- Container runtime permissions.
Protection:
- Keep proprietary images private.
- Never include .env or private keys in images.
- Use .dockerignore.
- Run containers with minimum necessary privileges.
- Scan images for known vulnerabilities.
- Restrict registry access.
Remember: private images restrict who can download them; they do not prevent authorized recipients from inspecting them.
6. Cryptographic keys and certificates
Critical — Never expose private keys
These are particularly important for Wryaith's future Windows agent and device authentication.

Protect:
- Device private keys.
- Code-signing private keys.
- TLS private keys.
- Certificate Authority (CA) private keys.
- Database encryption keys.
- Backup encryption keys.
- JWT signing keys.
Protection:
- Use Windows CNG for machine-protected device keys where appropriate.
- Use a protected certificate store.
- Use cloud KMS/HSM for production signing keys where appropriate.
- Never commit private keys to GitHub.
- Never send private keys to customers unnecessarily.
A certificate can sometimes be public. Its corresponding private key must remain protected.
7. Windows Desktop application and agent
High priority
Wryaith Desktop will eventually run on other people's computers.

Protect:
- Agent private keys.
- Device authentication credentials.
- Named-pipe communication.
- Quarantine storage.
- Configuration files.
- Local scan history.
- Update packages.
- Agent-to-server communication.
- Administrative operations.
Protection:
- Use Windows permissions and ACLs.
- Authenticate local communication.
- Keep the GUI separate from privileged agent operations.
- Verify software updates before installation.
- Prevent unauthorized processes from controlling the agent.
Our approved architecture already includes a protected Windows named pipe and a separate agent identity.
8. API and backend security
Protect:
- Authentication endpoints.
- API-key verification.
- Password-reset functionality.
- Session management.
- Authorization rules.
- File-upload endpoints.
- Internal administrative endpoints.
- Rate-limiting configuration.
- Error handling.
- Internal service communication.
Protection:
- Validate all incoming requests.
- Enforce authorization on every sensitive operation.
- Apply rate limits.
- Use HTTPS in production.
- Prevent unauthorized file access.
- Avoid revealing stack traces and secrets in API errors.
One important point: hiding an API endpoint is not security. Its access must be properly authenticated and authorized.
9. Infrastructure and cloud accounts
Critical
When Wryaith moves to the cloud, protect:
- Cloud provider account.
- Root or owner account.
- Server SSH keys.
- Firewall rules.
- Database network access.
- Storage buckets.
- Container registry.
- DNS account.
- Domain registrar.
- Backup storage.
- Monitoring and logging accounts.
Protection:
- Enable multi-factor authentication.
- Use minimum necessary permissions.
- Restrict public network access.
- Avoid exposing PostgreSQL publicly.
- Keep backups separate from production.
- Monitor suspicious activity.
10. GitHub and development environment
This is especially important because you want to make Wryaith public for your resume.

Protect:
- Private GitHub repositories.
- GitHub account credentials.
- Personal access tokens.
- SSH keys.
- Git commit history.
- GitHub Actions secrets.
- Branch protection settings.
- Pull-request permissions.
- Private development reports.
- Local environment configuration.
Protection:
- Enable GitHub two-factor authentication.
- Review every commit before pushing.
- Use secret scanning where available.
- Never publish .env.
- Review every branch and tag before making a repository public.
- Review the complete history, not only the current files.
Your current repository has a Git baseline commit, so we must inspect that history before publishing anything.
11. Logs, backups and temporary files
These are often forgotten.

Protect:
- Application logs.
- Database backups.
- PostgreSQL dumps.
- Malware samples.
- Temporary uploaded files.
- Crash reports.
- Debugging output.
- Test datasets.
- Generated investigation reports.
- Exported customer data.
Why?

A log file might accidentally contain an API key. A database backup could contain every customer's information. A temporary upload folder could contain malware samples.

Protection:
- Redact secrets from logs.
- Restrict file permissions.
- Encrypt sensitive backups.
- Define retention periods.
- Securely clean temporary files.
- Test backup restoration.
12. Software supply chain and third-party dependencies
Protect Wryaith from compromised or vulnerable software dependencies.

Examples:
- Python packages.
- PostgreSQL images.
- ClamAV images.
- YARA dependencies.
- Qwen3 model downloads.
- PySide6 packages.
- Build tools.
- Windows installers.
- Automatic update packages.
Protection:
- Use pinned dependency versions.
- Scan for known vulnerabilities.
- Download from trusted sources.
- Verify signatures and checksums where available.
- Review package licenses.
- Keep dependencies updated in a controlled way.

Your complete Wryaith protection register
Here is the consolidated checklist we'll use to track security work.
Wryaith security register
0/47 reviewed



Check an item only after we have actually reviewed and verified it. This checklist is not a claim that protections are already implemented.

1. Secrets and credentials
[ ] .env and environment secrets
[ ] Database passwords and credentials
[ ] API keys and service tokens
[ ] JWT and encryption secrets


2. Intellectual property
[ ] Private source code
[ ] Detection algorithms and YARA rules
[ ] Threat intelligence and investigation logic
[ ] Private architecture and internal documentation


3. AI and machine learning
[ ] Fine-tuned model weights and adapters
[ ] Training and evaluation datasets
[ ] Private prompts and model configurations


4. Data and database
[ ] Customer and account information
[ ] Scan results and security findings
[ ] Database credentials and backups
[ ] Tenant isolation and audit integrity


5. Docker and deployment
[ ] Private Docker images
[ ] Registry credentials
[ ] Docker build contexts and secrets
[ ] Container permissions and vulnerabilities


6. Cryptography
[ ] Device private keys
[ ] TLS and CA private keys
[ ] Code-signing keys and certificates
[ ] Backup encryption keys


7. Desktop and Windows agent
[ ] Agent identity and communication
[ ] Quarantine and local data
[ ] Software updates and configuration
[ ] Privileged operations and local permissions


8. Backend and APIs
[ ] Authentication and authorization
[ ] File upload and processing endpoints
[ ] Rate limiting and error handling
[ ] Internal administrative endpoints


9. Infrastructure
[ ] Cloud and domain accounts
[ ] SSH keys and server access
[ ] Firewall and network configuration
[ ] Storage and backup access


10. GitHub and development
[ ] GitHub account and tokens
[ ] Git history, branches and tags
[ ] CI/CD secrets and permissions
[ ] Public release review


11. Logs and temporary files
[ ] Application logs and crash reports
[ ] Temporary files and malware samples
[ ] Database exports and reports
[ ] Retention and secure deletion


12. Dependencies and releases
[ ] Python and system dependencies
[ ] Container base images
[ ] Installer and update integrity
[ ] Package licenses and vulnerability checks