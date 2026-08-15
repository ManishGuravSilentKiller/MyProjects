# Frontend Specification: User Profile & Account Settings Feature

> **Feature Key**: `user_profile_ui`  
> **Status**: Approved / In Development (TDD)  
> **Component Target**: `AIAssistantApp.jsx` (`PROFILE` View State)  

---

## 1. UI Requirements & UX Flow
1. **Navigation Entry Point**:
   - In the top header bar, clicking the User Name pill navigates to the `'PROFILE'` view.
   - A dedicated "Edit Profile / User Info" button is provided on the Welcome screen.
2. **Immutable Email Display**:
   - Email address is displayed clearly with a subtle lock icon and disabled read-only styling with a helper note: *"Email address cannot be changed"*.
3. **Editable Details Section**:
   - **First Name**: Input field with live dirty tracking.
   - **Last Name**: Input field with live dirty tracking.
   - **Phone Number**: Input field for optional contact phone.
   - **Date of Birth**: Date input selector.
4. **Action Controls**:
   - **Save Changes Button**: Submits `PATCH /api/auth/profile` with Bearer token.
   - **Cancel / Back to Workspace Button**: Reverts uncommitted edits and returns to `'WELCOME'` view.
   - **Feedback Toast/Alert**: Displays success banner in `color-status-success` or error alert in `color-status-error`.
5. **Design System Alignment**:
   - Strictly conforms to active Light Theme design tokens (`professional_clean` or `warm_paper`) with `150ms ease-in-out` transitions.
