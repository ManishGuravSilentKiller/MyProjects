---
description: Auto-Deploy Policy upon Successful Implementation and Test Verification
always_on: true
---

# Auto-Deploy Policy

Whenever a feature implementation, modification, or bug fix is completed:
1. **Run Automated Tests**: Verify all unit, integration, and service tests pass (`pytest` / `npm test`).
2. **Rebuild & Redeploy**: Automatically trigger container rebuild and deployment (`docker compose up -d --build`).
3. **Verify Live Health**: Verify containers are active and healthy via `docker ps` and `/api/health`.
