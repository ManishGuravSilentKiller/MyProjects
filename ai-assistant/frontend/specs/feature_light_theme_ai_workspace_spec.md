# Frontend UI Feature Specification - Light Theme AI Assistant Workspace

> **Feature Key**: `light_theme_ai_workspace`  
> **Status**: Approved & Active  
> **Target**: React 18 Self-Contained Component (`AIAssistantApp.jsx`)  

---

## 1. Design System Tokens Specification
Supports runtime switching between two light-mode profiles:
1. `professional_clean` (Default): Modern clean corporate blue & neutral gray palette.
2. `warm_paper`: Warm cream, earthy terracotta, and olive status palette.

```json
{
  "themes": {
    "professional_clean": {
      "id": "light-professional",
      "name": "Professional Clean Light",
      "tokens": {
        "color-bg-primary": "#FFFFFF",
        "color-bg-secondary": "#F9FAFB",
        "color-bg-tertiary": "#F3F4F6",
        "color-bg-card": "#FFFFFF",
        "color-text-primary": "#1F2937",
        "color-text-secondary": "#4B5563",
        "color-text-muted": "#9CA3AF",
        "color-accent-primary": "#3B82F6",
        "color-accent-hover": "#2563EB",
        "color-accent-muted": "#DBEAFE",
        "color-border-default": "#E5E7EB",
        "color-border-error": "#EF4444",
        "color-status-success": "#10B981",
        "color-status-warning": "#F59E0B",
        "color-status-error": "#EF4444"
      }
    },
    "warm_paper": {
      "id": "light-warm",
      "name": "Warm Paper / Cream",
      "tokens": {
        "color-bg-primary": "#FDFBF7",
        "color-bg-secondary": "#F4F1EA",
        "color-bg-tertiary": "#EAE5DA",
        "color-bg-card": "#FFFFFF",
        "color-text-primary": "#2D2A29",
        "color-text-secondary": "#595450",
        "color-text-muted": "#8C857E",
        "color-accent-primary": "#C85A32",
        "color-accent-hover": "#A94420",
        "color-accent-muted": "#F7E6E0",
        "color-border-default": "#E4DEC1",
        "color-border-error": "#B84A39",
        "color-status-success": "#6A8A70",
        "color-status-warning": "#D9A05B",
        "color-status-error": "#B84A39"
      }
    }
  }
}
```

---

## 2. Authentication & Validation Logic Rules

### 2.1 Email Validation
- Valid regex pattern: `/^[^\s@]+@[^\s@]+\.[^\s@]+$/`.
- Error message: *"Please enter a valid email address."*

### 2.2 Password Validation (Login Form)
- Login password requires non-empty password entry (`password.length > 0`).
- Seamlessly permits all valid database-backed credentials including default administrative accounts (`admin@gmail.com` / `admin` and `admin@example.com` / `admin`).
- If backend returns 401 Unauthorized, displays inline error: *"Invalid email or password."*

### 2.3 Real Backend API Integration
- `POST /api/auth/login` with `{ email, password }`.
- On `200 OK`: Persists JWT token in `localStorage`, extracts user profile and role, transitions to `'WELCOME'` view.

---

## 3. View Routing & State Machine
- `'LOGIN'`: Centered login card with real-time feedback and API authorization.
- `'WELCOME'`: Personalized greeting with user role badge and 2x2 quick action chips.
- `'CHAT'`: Real-time AI chat workspace with sticky bottom composer and "Return to Hub" navigation.
- `'ADMIN_CONSOLE'`: Infrastructure diagnostics available to `role === 'admin'`.
