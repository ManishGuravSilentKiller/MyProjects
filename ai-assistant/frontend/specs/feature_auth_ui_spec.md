# Frontend UI Feature Specification - User Registration, Authentication & Role Views

> **Feature Key**: `auth_ui`  
> **Status**: Mandatory & Active  
> **Target**: React 18 UI Components & State Management  

---

## 1. Specification Requirements

### 1.1 Unauthenticated Visitor Landing Page
- **Clean Landing**: No technical infrastructure cards, DB status indicators, or Swagger links rendered.
- **Actions**: Displays **Home**, **Log In**, and **Register** navigation buttons.

### 1.2 User Registration Form (`RegisterForm.jsx`)
- **Fields**: First Name (`first_name`), Last Name (`last_name`), Email (`email`), Date of Birth (`date_of_birth`), Phone (`phone`), Password (`password`).
- **Submission**: Sends `POST /api/auth/register` JSON payload.
- **Feedback**: Displays inline success message on `201 Created` or error message on `400 Bad Request`.

### 1.3 User Login Form (`LoginForm.jsx`)
- **Fields**: Email (`email`), Password (`password`).
- **Submission**: Sends `POST /api/auth/login` JSON payload.
- **Session Persistence**: Stores `access_token` in `localStorage` upon `200 OK`.
- **Role Redirection**:
  - `role === "user"` -> Routes to Welcome Screen.
  - `role === "admin"` -> Routes to Welcome Screen with Admin Console Access.

### 1.4 Welcome Screen (`WelcomeScreen.jsx`)
- **Personalized Greeting**: Displays *"Hi, {first_name} {last_name}!"*.
- **Role Badging**: Displays `"REGISTERED USER"` vs `"ADMINISTRATOR ACCOUNT"`.
- **Sign Out**: Clears `localStorage` auth token and returns to Home view.

### 1.5 Role-Gated Admin Console
- **Gating**: Visible **ONLY** to authenticated users with `role === "admin"`.
- **Diagnostics**: Displays PostgreSQL 17 health, MongoDB 8.0 health, FastAPI backend health, and Swagger/ReDoc links.
