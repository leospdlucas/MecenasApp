# Test Credentials - Mecenas

## Production Test Accounts (DB seeded)
- **AUTHOR**: `author2@test.com` / `Test1234!`
- **READER**: `reader@test.com` / `Test1234!`
- **ADMIN**: `admin2@test.com` / `Test1234!`
- **SPONSOR**: `testsponsor@mecenas.com` / `Test1234!`

## Login API
- **Endpoint**: `POST /api/auth/login`
- **Format**: OAuth2 form-data (Content-Type: `application/x-www-form-urlencoded`)
- **Fields**: `username` (email), `password`
- **Response**: `{access_token, refresh_token, token_type}`

## Dev Mode (frontend bypass for quick testing)
- Frontend "Modo Dev" tab in login dialog
- Sends `X-Dev-Email` header with any email + role selector
- No password required

## Frontend localStorage keys (after login)
- `mecenas_access_token`
- `mecenas_refresh_token`
- `mecenas_user_email`
- `mecenas_user_role`
