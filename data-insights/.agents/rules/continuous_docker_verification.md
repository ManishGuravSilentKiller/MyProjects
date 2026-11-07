---
description: Automatically build and verify Docker container services after every feature implementation
always_on: true
---

# Continuous Docker Verification Rule

Whenever a feature implementation, modification, or bug fix is completed in `data-insights`:
1. **Pass All Automated Tests**:
   - Backend: `uv run pytest` (100% pass)
   - Frontend: `npm test` via Vitest (100% pass)
   - Build: `npm run build` (Exit code 0)
2. **Rebuild & Redeploy Containers**:
   - Run from `data-insights/`:
     ```powershell
     docker compose up -d --build
     ```
3. **Verify Live Container Health**:
   - Confirm all 3 services (`data_insights_postgres`, `data_insights_backend`, `data_insights_frontend`) are healthy and running via:
     ```powershell
     docker ps
     ```
   - Check API health response:
     ```powershell
     curl http://localhost:8000/api/health
     ```
