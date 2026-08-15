# Feature Specification - User Registration, Authentication & Role Governance

> **Feature Key**: `user_auth`  
> **Status**: Approved & Implemented  
> **Author**: Coding Agent  

---

## 1. Executive Summary
Provides enterprise user registration, login credential validation, role-based authorization (`user` vs `admin`), default Admin seeding, and JWT session handling stored in PostgreSQL.

---

## 2. Requirements & Data Models

### 2.1 User Entity (PostgreSQL Table: `users`)
- `id` (VARCHAR(36), PK): UUID v4 string.
- `email` (VARCHAR(255), Unique, Indexed): Case-insensitive unique user identifier.
- `hashed_password` (VARCHAR(255)): Bcrypt password hash.
- `first_name` (VARCHAR(100)): User first name.
- `last_name` (VARCHAR(100)): User last name.
- `role` (VARCHAR(20)): User role (`"user"` or `"admin"`). Default: `"user"`.
- `date_of_birth` (DATE, Optional): User birth date.
- `phone` (VARCHAR(50), Optional): Contact phone.
- `created_at`, `updated_at` (TIMESTAMP WITH TIME ZONE).

### 2.2 Default Admin Account
- Seeded automatically on startup if absent:
  - Email: `ADMIN_EMAIL` (Default: `admin@example.com`)
  - Password: `ADMIN_PASSWORD` (Default: `admin`)
  - Role: `"admin"`

---

## 3. API Contract Specifications

### 3.1 `POST /api/auth/register`
- **Request Body**: `UserRegisterRequest` (`first_name`, `last_name`, `email`, `date_of_birth`, `phone`, `password`)
- **Response**: `201 Created` with `UserResponse` (`id`, `first_name`, `last_name`, `email`, `role`, `created_at`). Strips `password`.
- **Errors**: `400 Bad Request` if `email` is already registered.

### 3.2 `POST /api/auth/login`
- **Request Body**: `UserLoginRequest` (`email`, `password`)
- **Response**: `200 OK` with `TokenResponse` (`access_token`, `token_type: "bearer"`, `user: UserResponse`)
- **Errors**: `401 Unauthorized` for invalid email or password.

### 3.3 `GET /api/auth/me`
- **Headers**: `Authorization: Bearer <JWT>`
- **Response**: `200 OK` with `UserResponse` for current token holder.
- **Errors**: `401 Unauthorized` for missing/invalid token.

---

## 4. UI Role Governance
- **Public View**: Clean landing page. No infrastructure or database connection cards displayed publicly.
- **Normal User (`role == "user"`)**: Personalized Welcome screen (*"Hi, {first_name} {last_name}!"*).
- **Admin User (`role == "admin"`)**: Welcome screen + **Admin System Console** showing live PostgreSQL 17 health, MongoDB 8.0 health, and Swagger OpenAPI links.
