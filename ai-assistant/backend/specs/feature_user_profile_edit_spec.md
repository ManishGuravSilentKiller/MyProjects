# Backend Specification: User Profile Edit Feature

> **Feature Key**: `user_profile_edit`  
> **Status**: Approved / In Development (TDD)  
> **Endpoint**: `PATCH /api/auth/profile`  

---

## 1. Requirements & Security Constraints
1. **Authenticated Users Only**: Requires valid JWT Bearer token in the `Authorization: Bearer <token>` header.
2. **Immutable Email**: The email address is an immutable system identifier and CANNOT be updated through this endpoint.
3. **Editable Fields**:
   - `first_name` (string, 1-100 chars, required/optional)
   - `last_name` (string, 1-100 chars, required/optional)
   - `phone` (string | null, optional)
   - `date_of_birth` (date | null, optional)
4. **Database State**: Updates the corresponding user row in PostgreSQL 17, sets `updated_at = NOW()`, and returns the refreshed `UserResponse`.

---

## 2. API Contract

### Request Payload (`UserProfileUpdateRequest`)
```json
{
  "first_name": "Jane",
  "last_name": "Smith",
  "phone": "+1 (555) 234-5678",
  "date_of_birth": "1994-06-20"
}
```

### Success Response (`200 OK`)
```json
{
  "id": "uuid-v4",
  "email": "jane@example.com",
  "first_name": "Jane",
  "last_name": "Smith",
  "role": "user",
  "phone": "+1 (555) 234-5678",
  "date_of_birth": "1994-06-20",
  "created_at": "2026-08-15T12:00:00Z"
}
```

### Error Responses
- `401 Unauthorized`: Missing, invalid, or expired JWT.
- `404 Not Found`: User ID in token does not exist.
- `422 Unprocessable Entity`: Validation failure on input fields.
