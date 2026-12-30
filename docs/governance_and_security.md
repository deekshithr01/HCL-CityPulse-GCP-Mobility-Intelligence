@'

# CityPulse – Governance and Security

## 1. Objective

This document defines the governance and security controls for the CityPulse
Real-Time Mobility Intelligence platform. The design follows role-based access
control (RBAC), least privilege, default-deny access, data protection, and
controlled access to analytical datasets.

The current implementation is a local IAM policy simulation. It demonstrates
the intended permission boundaries and does not create or configure live
Google Cloud IAM resources.

## 2. Access Control Model

CityPulse uses Role-Based Access Control (RBAC).

Security principles:

- Default policy: DENY.
- Grant only explicitly listed permissions.
- Separate ingestion, processing, and analytics responsibilities.
- Analytics users receive read-only access to approved marts.
- Unlisted roles, resources, and actions are denied.

## 3. Roles and Responsibilities

| Role       | Responsibility                 | Permitted access                                                |
| ---------- | ------------------------------ | --------------------------------------------------------------- |
| Ingestion  | Land incoming source data      | Read/write raw; write quarantine                                |
| Processing | Validate and transform data    | Read raw; read/write refined and curated; read/write quarantine |
| Analytics  | Query approved analytical data | Read marts only                                                 |

### Permission boundaries

- Ingestion cannot modify refined, curated, or mart datasets.
- Processing cannot access analytical marts unless separately authorised.
- Analytics cannot write to raw, refined, curated, or quarantine.
- Analytics cannot access raw or quarantine data.
- No role receives permissions that are not explicitly configured.

The detailed permission configuration is maintained in
`config/iam_roles.json`.

## 4. IAM and Service Account Design

For a GCP deployment, use separate service accounts:

| Service account         | Intended role |
| ----------------------- | ------------- |
| citypulse-ingestion-sa  | Ingestion     |
| citypulse-processing-sa | Processing    |
| citypulse-analytics-sa  | Analytics     |

Recommended controls:

- Assign only the IAM roles required for each workload.
- Avoid using broad project-wide Owner or Editor permissions.
- Restrict analytics access to approved BigQuery mart datasets.
- Prevent analytics identities from modifying raw and processing datasets.
- Review service-account permissions periodically.

These service accounts are a proposed deployment design; they have not
been provisioned in the current local environment.

## 5. Secrets Management

Credentials, API keys, database passwords, and service-account credentials
must not be stored in source code or committed to Git.

For a GCP deployment:

- Store secrets in Google Cloud Secret Manager.
- Grant secret access only to the service account that requires it.
- Use environment-specific secrets.
- Rotate credentials according to organisational policy.
- Avoid printing secrets in application logs or error messages.

For local development, use environment variables and an untracked `.env`
file where required. Keep `.env` excluded through `.gitignore`.
Commit only placeholder values in `.env.example`.

## 6. Data Protection and Pseudonymisation

CityPulse should use synthetic data for development and demonstrations.

For production data:

- Avoid exposing direct personal identifiers in analytical datasets.
- Replace sensitive identifiers with pseudonymous identifiers.
- Keep any re-identification mapping separate and restrict its access.
- Expose only the fields required for the analytical use case.
- Restrict raw and quarantine data to authorised workloads.

Pseudonymisation reduces direct exposure but does not make personal data
anonymous. Access to sensitive source data must remain controlled.

## 7. Dataset Access Boundaries

| Dataset layer | Ingestion    | Processing   | Analytics |
| ------------- | ------------ | ------------ | --------- |
| Raw           | Read / Write | Read         | No access |
| Refined       | No access    | Read / Write | No access |
| Curated       | No access    | Read / Write | No access |
| Quarantine    | Write        | Read / Write | No access |
| Marts         | No access    | No access    | Read      |

The local policy simulation enforces these boundaries by checking the
configured role, resource, and action before granting access.

## 8. Logging, Monitoring and Retention

A production deployment should record:

- Access attempts and denied access attempts.
- Service-account identity and the operation performed.
- Relevant dataset and resource access.
- Administrative permission changes.
- Security-relevant errors and policy violations.

Use Google Cloud Audit Logs and centralised monitoring for deployed
GCP resources. Restrict access to audit logs and protect them from
unauthorised modification.

Retention periods should follow the organisation's security, legal,
and data-governance requirements. No specific production retention
period is configured by this local simulation.

## 9. Local IAM Policy Validation

The implementation is located in:

- `config/iam_roles.json`
- `src/security/iam_policy.py`
- `tests/unit/test_iam_policy.py`

The policy evaluator checks whether a requested role has an explicitly
configured permission. Unlisted permissions are denied.

Run the tests:

```powershell
python -m pytest tests/unit/test_iam_policy.py -v
```
